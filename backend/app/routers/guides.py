from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from psycopg import Connection
from psycopg.errors import UniqueViolation

from .. import repository as repo
from ..config import today
from ..db import get_conn
from ..guide_render import markdown_to_html, rewrite_guide_links
from ..schemas import (
    GuideCreate,
    GuideDetail,
    GuideDraftUpdate,
    GuidePublish,
    GuideSearchResult,
    GuideVersion,
    GuideVersionCreate,
)
from .common import not_found, reference_date

router = APIRouter(prefix="/api/guides", tags=["Support guides"])

_CONFLICT = {409: {"description": "Conflict, e.g. the version exists or is not a draft"}}


def _detail(conn: Connection, guide: dict, on: date) -> dict:
    """Database row -> GuideDetail response (links rewritten, HTML rendered)."""
    paths, titles = repo.guide_link_index(conn, on)
    content_md, linked = rewrite_guide_links(guide.pop("content_md"), guide.pop("source_path"), paths, titles)
    return {
        **guide,
        "content_markdown": content_md,
        "content_html": markdown_to_html(content_md),
        "linked_guides": linked,
    }


def _load_version(conn: Connection, guide_id: str, version: str, on: date) -> dict:
    return _detail(conn, repo.get_guide(conn, guide_id, version, on), on)


# --- Reading -----------------------------------------------------------------------
@router.get("", response_model=list[GuideSearchResult], summary="Search support guides")
def search_guides(
    q: str | None = Query(None, description="Keywords, e.g. `loan` or `after hours`.", examples=["loan"]),
    status: Literal["published", "draft", "archived", "all"] | None = Query(
        None,
        description=(
            "Leave empty for the normal search: only guide versions in force on `on`. "
            "Set a status to list versions with that status regardless of date (`all` = everything)."
        ),
    ),
    on: date = Depends(reference_date),
    conn: Connection = Depends(get_conn),
):
    """Keyword / full-text search (PostgreSQL `tsvector`, English stemming, so `loans` also finds `loan`).
    Results are ordered by relevance. Drafts are never returned by the default search."""
    return repo.search_guides(conn, q, on, status)


@router.get("/{guide_id}", response_model=GuideDetail, summary="Open a guide")
def get_guide(
    guide_id: str,
    version: str | None = Query(None, description="Exact version, e.g. `3.0` to read a draft.", examples=["2.0"]),
    on: date = Depends(reference_date),
    conn: Connection = Depends(get_conn),
):
    """The version in force on `on` (default: today), or the exact `version`.
    Content is returned both as Markdown and as rendered HTML."""
    guide = repo.get_guide(conn, guide_id, version, on)
    if guide is None:
        if version:
            raise not_found("Guide version", f"{guide_id} {version}")
        if repo.guide_versions(conn, guide_id):
            raise HTTPException(404, f"Guide '{guide_id}' has no version in force on {on.isoformat()}")
        raise not_found("Guide", guide_id)
    return _detail(conn, guide, on)


@router.get("/{guide_id}/versions", response_model=list[GuideVersion], summary="Version history")
def get_guide_versions(guide_id: str, conn: Connection = Depends(get_conn)):
    """All versions of a guide (drafts, published, archived), newest first."""
    versions = repo.guide_versions(conn, guide_id)
    if not versions:
        raise not_found("Guide", guide_id)
    return versions


# --- Editing (wiki): draft -> edit -> publish ---------------------------------------
@router.post("", response_model=GuideDetail, status_code=201, summary="Create a new guide (draft)", responses=_CONFLICT)
def create_guide(body: GuideCreate, conn: Connection = Depends(get_conn)):
    """Creates version 1.0 of a new guide as a **draft**. It is not visible in the normal
    search until it is published."""
    guide_id = (body.guide_id or repo.next_guide_id(conn)).upper()
    if repo.guide_versions(conn, guide_id):
        raise HTTPException(409, f"Guide '{guide_id}' already exists; add a version with POST /api/guides/{guide_id}/versions")
    try:
        repo.insert_guide_draft(conn, guide_id, "1.0", body.title, body.content_markdown, today())
    except UniqueViolation:
        raise HTTPException(409, f"Guide '{guide_id}' already exists")
    return _load_version(conn, guide_id, "1.0", today())


@router.post(
    "/{guide_id}/versions",
    response_model=GuideDetail,
    status_code=201,
    summary="Start a new version (draft)",
    responses={**_CONFLICT, 404: {"description": "Guide not found"}},
)
def create_guide_version(guide_id: str, body: GuideVersionCreate, conn: Connection = Depends(get_conn)):
    """Creates a new **draft** version of an existing guide. The current published version
    stays in force until the draft is published."""
    guide_id = guide_id.upper()
    if not repo.guide_versions(conn, guide_id):
        raise not_found("Guide", guide_id)
    version = body.version or repo.next_major_version(conn, guide_id)
    try:
        repo.insert_guide_draft(conn, guide_id, version, body.title, body.content_markdown, today())
    except UniqueViolation:
        raise HTTPException(409, f"Version {version} of '{guide_id}' already exists")
    return _load_version(conn, guide_id, version, today())


@router.put(
    "/{guide_id}/versions/{version}",
    response_model=GuideDetail,
    summary="Edit a draft",
    responses={**_CONFLICT, 404: {"description": "Version not found"}},
)
def update_guide_draft(guide_id: str, version: str, body: GuideDraftUpdate, conn: Connection = Depends(get_conn)):
    """Replaces the title and content of a **draft**. Published and archived versions cannot be
    edited (409); create a new version instead, so the history stays intact."""
    guide_id = guide_id.upper()
    status = repo.get_guide_version_status(conn, guide_id, version)
    if status is None:
        raise not_found("Guide version", f"{guide_id} {version}")
    if status != "draft":
        raise HTTPException(409, f"Version {version} is {status}; only drafts can be edited")
    repo.update_guide_draft(conn, guide_id, version, body.title, body.content_markdown, today())
    return _load_version(conn, guide_id, version, today())


@router.delete(
    "/{guide_id}/versions/{version}",
    status_code=204,
    response_class=Response,
    summary="Delete a draft",
    responses={**_CONFLICT, 404: {"description": "Version not found"}},
)
def delete_guide_draft(guide_id: str, version: str, conn: Connection = Depends(get_conn)):
    """Deletes a **draft**. Published and archived versions are never deleted."""
    guide_id = guide_id.upper()
    status = repo.get_guide_version_status(conn, guide_id, version)
    if status is None:
        raise not_found("Guide version", f"{guide_id} {version}")
    if status != "draft":
        raise HTTPException(409, f"Version {version} is {status}; only drafts can be deleted")
    repo.delete_guide_draft(conn, guide_id, version)
    return Response(status_code=204)


@router.post(
    "/{guide_id}/versions/{version}/publish",
    response_model=GuideDetail,
    summary="Publish a draft",
    responses={**_CONFLICT, 404: {"description": "Version not found"}},
)
def publish_guide_draft(
    guide_id: str,
    version: str,
    body: GuidePublish | None = None,
    conn: Connection = Depends(get_conn),
):
    """Publishes a draft from `effective_from` (default today). The previously published
    version is archived and stays in force until the day before, so
    `GET /api/guides/{id}?on=<earlier date>` still returns the old text."""
    guide_id = guide_id.upper()
    status = repo.get_guide_version_status(conn, guide_id, version)
    if status is None:
        raise not_found("Guide version", f"{guide_id} {version}")
    if status != "draft":
        raise HTTPException(409, f"Version {version} is {status}; only drafts can be published")

    effective_from = (body.effective_from if body else None) or today()
    previous = repo.latest_published(conn, guide_id)
    if previous and effective_from <= previous["effective_from"]:
        raise HTTPException(
            409,
            f"effective_from must be after {previous['effective_from'].isoformat()}, "
            f"when the current version {previous['version']} took effect",
        )
    repo.publish_guide_draft(conn, guide_id, version, effective_from, today())
    return _load_version(conn, guide_id, version, effective_from)

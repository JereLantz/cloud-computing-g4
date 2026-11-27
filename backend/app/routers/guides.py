from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg import Connection

from .. import repository as repo
from ..db import get_conn
from ..guide_render import markdown_to_html, rewrite_guide_links
from ..schemas import GuideDetail, GuideSearchResult, GuideVersion
from .common import not_found, reference_date

router = APIRouter(prefix="/api/guides", tags=["Support guides"])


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

    content_md, linked = rewrite_guide_links(
        guide.pop("content_md"), guide.pop("source_path"), repo.guide_link_targets(conn)
    )
    return {
        **guide,
        "content_markdown": content_md,
        "content_html": markdown_to_html(content_md),
        "linked_guides": linked,
    }


@router.get("/{guide_id}/versions", response_model=list[GuideVersion], summary="Version history")
def get_guide_versions(guide_id: str, conn: Connection = Depends(get_conn)):
    """All versions of a guide (drafts, published, archived), newest first."""
    versions = repo.guide_versions(conn, guide_id)
    if not versions:
        raise not_found("Guide", guide_id)
    return versions

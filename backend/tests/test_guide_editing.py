"""Guide editing workflow (wiki): create draft -> edit -> publish, with history kept.

Every test uses the `restore_guides` fixture, so the sample guides are restored afterwards
and the read-only tests in test_api.py are not affected.
"""

import pytest

pytestmark = pytest.mark.usefixtures("restore_guides")

NEW_GUIDE = {
    "title": "Printer offline",
    "content_markdown": "# Printer offline\n\n## Check\nSee [after hours](/guides/GUIDE-103).",
}


def test_create_guide_gets_next_id_as_draft(client):
    r = client.post("/api/guides", json=NEW_GUIDE)
    assert r.status_code == 201
    body = r.json()
    assert (body["guide_id"], body["version"], body["status"]) == ("GUIDE-107", "1.0", "draft")
    assert body["linked_guides"][0]["guide_id"] == "GUIDE-103"
    assert "<h2>Check</h2>" in body["content_html"]
    # a draft is not in the normal search
    found = client.get("/api/guides", params={"q": "printer"}).json()
    assert found == []


def test_create_with_existing_id_conflicts(client):
    r = client.post("/api/guides", json={**NEW_GUIDE, "guide_id": "GUIDE-101"})
    assert r.status_code == 409


def test_create_validates_input(client):
    assert client.post("/api/guides", json={"title": "", "content_markdown": "x"}).status_code == 422
    assert client.post("/api/guides", json={**NEW_GUIDE, "guide_id": "bad id"}).status_code == 422


def test_edit_and_publish_new_guide(client):
    client.post("/api/guides", json=NEW_GUIDE)
    r = client.put(
        "/api/guides/GUIDE-107/versions/1.0",
        json={"title": "Printer is offline", "content_markdown": "# Printer is offline\n\nRestart the printer."},
    )
    assert r.status_code == 200
    assert r.json()["title"] == "Printer is offline"

    r = client.post("/api/guides/GUIDE-107/versions/1.0/publish", json={"effective_from": "2026-11-25"})
    assert r.status_code == 200
    assert (r.json()["status"], r.json()["effective_from"]) == ("published", "2026-11-25")

    found = client.get("/api/guides", params={"q": "printer", "on": "2026-11-25"}).json()
    assert [g["guide_id"] for g in found] == ["GUIDE-107"]
    # not yet in force the day before
    assert client.get("/api/guides", params={"q": "printer", "on": "2026-11-24"}).json() == []


def test_published_version_cannot_be_edited_or_deleted(client):
    body = {"title": "x", "content_markdown": "y"}
    assert client.put("/api/guides/GUIDE-101/versions/2.0", json=body).status_code == 409
    assert client.delete("/api/guides/GUIDE-101/versions/2.0").status_code == 409
    assert client.post("/api/guides/GUIDE-101/versions/2.0/publish").status_code == 409


def test_publish_draft_archives_previous_version(client):
    # GUIDE-101 v3.0 is the sample draft (pickup moves to Office C)
    r = client.post("/api/guides/GUIDE-101/versions/3.0/publish", json={"effective_from": "2026-12-01"})
    assert r.status_code == 200

    versions = {v["version"]: v for v in client.get("/api/guides/GUIDE-101/versions").json()}
    assert versions["3.0"]["status"] == "published"
    assert (versions["2.0"]["status"], versions["2.0"]["effective_until"]) == ("archived", "2026-11-30")

    # history still works: each date gets the text that applied then
    assert client.get("/api/guides/GUIDE-101", params={"on": "2026-11-12"}).json()["version"] == "1.0"
    assert client.get("/api/guides/GUIDE-101", params={"on": "2026-11-30"}).json()["version"] == "2.0"
    assert client.get("/api/guides/GUIDE-101", params={"on": "2026-12-01"}).json()["version"] == "3.0"


def test_publish_date_must_be_after_current_version(client):
    # v2.0 took effect on 2026-11-16
    r = client.post("/api/guides/GUIDE-101/versions/3.0/publish", json={"effective_from": "2026-11-16"})
    assert r.status_code == 409
    assert "2026-11-16" in r.json()["detail"]


def test_new_version_of_existing_guide(client):
    r = client.post(
        "/api/guides/GUIDE-103/versions",
        json={"title": "After-hours support", "content_markdown": "# After-hours support\n\nNew text."},
    )
    assert r.status_code == 201
    assert (r.json()["version"], r.json()["status"]) == ("2.0", "draft")
    # the published 1.0 is still the one in force
    assert client.get("/api/guides/GUIDE-103").json()["version"] == "1.0"
    # same version twice -> conflict
    r = client.post(
        "/api/guides/GUIDE-103/versions",
        json={"version": "2.0", "title": "x", "content_markdown": "y"},
    )
    assert r.status_code == 409


def test_delete_draft(client):
    assert client.delete("/api/guides/GUIDE-101/versions/3.0").status_code == 204
    assert [v["version"] for v in client.get("/api/guides/GUIDE-101/versions").json()] == ["2.0", "1.0"]
    assert client.delete("/api/guides/GUIDE-101/versions/3.0").status_code == 404


def test_new_version_of_unknown_guide_404(client):
    r = client.post("/api/guides/GUIDE-999/versions", json={"title": "x", "content_markdown": "y"})
    assert r.status_code == 404

"""Unit tests for Markdown link rewriting and rendering (no database needed)."""

from app.guide_render import markdown_to_html, rewrite_guide_links

PATHS = {
    "guides/current/after-hours-support.md": "GUIDE-103",
    "guides/current/loan-device-policy-v2.md": "GUIDE-101",
}
TITLES = {"GUIDE-103": "After-hours support", "GUIDE-101": "Loan device policy"}


def test_relative_link_is_rewritten():
    md, linked = rewrite_guide_links(
        "See [the procedure](after-hours-support.md).", "guides/current/x.md", PATHS, TITLES
    )
    assert md == "See [the procedure](/guides/GUIDE-103)."
    assert linked == [{"guide_id": "GUIDE-103", "title": "After-hours support", "href": "/guides/GUIDE-103"}]


def test_parent_directory_link_is_resolved():
    md, _ = rewrite_guide_links(
        "[current](../current/loan-device-policy-v2.md)", "guides/archive/old.md", PATHS, TITLES
    )
    assert md == "[current](/guides/GUIDE-101)"


def test_unknown_and_external_links_untouched():
    text = "[a](missing.md) [b](https://example.com/x.md)"
    md, linked = rewrite_guide_links(text, "guides/current/x.md", PATHS, TITLES)
    assert md == text
    assert linked == []


def test_editor_style_links_are_listed():
    # guides written in the editor (no source file) link with /guides/{id} directly
    md, linked = rewrite_guide_links(
        "[a](/guides/GUIDE-101) [b](/guides/GUIDE-101) [c](/guides/GUIDE-999)", None, PATHS, TITLES
    )
    assert [g["guide_id"] for g in linked] == ["GUIDE-101"]  # duplicates and unknown ids skipped


def test_markdown_rendering():
    html = markdown_to_html("# Title\n\n- one\n- two\n\n**bold** [link](/guides/GUIDE-1)")
    assert "<h1>Title</h1>" in html
    assert "<li>one</li>" in html
    assert "<strong>bold</strong>" in html
    assert '<a href="/guides/GUIDE-1">link</a>' in html


def test_raw_html_is_escaped():
    html = markdown_to_html("Hello <script>alert(1)</script>\n\n<div>block</div>")
    assert "<script>" not in html
    assert "<div>" not in html
    assert "&lt;script&gt;" in html

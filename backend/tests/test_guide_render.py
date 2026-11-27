"""Unit tests for Markdown link rewriting and rendering (no database needed)."""

from app.guide_render import markdown_to_html, rewrite_guide_links

TARGETS = {
    "guides/current/after-hours-support.md": {"guide_id": "GUIDE-103", "title": "After-hours support"},
    "guides/current/loan-device-policy-v2.md": {"guide_id": "GUIDE-101", "title": "Loan device policy"},
}


def test_relative_link_is_rewritten():
    md, linked = rewrite_guide_links(
        "See [the procedure](after-hours-support.md).", "guides/current/x.md", TARGETS
    )
    assert md == "See [the procedure](/guides/GUIDE-103)."
    assert linked[0]["guide_id"] == "GUIDE-103"


def test_parent_directory_link_is_resolved():
    md, _ = rewrite_guide_links(
        "[current](../current/loan-device-policy-v2.md)", "guides/archive/old.md", TARGETS
    )
    assert md == "[current](/guides/GUIDE-101)"


def test_unknown_and_external_links_untouched():
    text = "[a](missing.md) [b](https://example.com/x.md)"
    md, linked = rewrite_guide_links(text, "guides/current/x.md", TARGETS)
    assert md == text
    assert linked == []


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

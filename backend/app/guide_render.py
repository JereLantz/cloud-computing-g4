"""Turning stored Markdown guides into what the clients display.

1. Links between guides: the source files link to each other by file name,
   e.g. [after-hours procedure](after-hours-support.md). Clients do not know
   file names, so those links are rewritten to /guides/{guide_id}
   (e.g. /guides/GUIDE-103). Clients open that guide via GET /api/guides/{id}.
2. HTML: the Markdown is also rendered to HTML so a client can show it
   without its own Markdown library. Raw HTML inside the Markdown is escaped,
   so a guide cannot inject scripts into the web frontend.
"""

import posixpath
import re

import markdown

# [text](target.md) or [text](../dir/target.md#section)
_MD_LINK = re.compile(r"\[(?P<text>[^\]]+)\]\((?P<target>[^)\s#]+\.md)(?P<anchor>#[^)\s]*)?\)")


def rewrite_guide_links(
    content_md: str, source_path: str | None, targets: dict[str, dict]
) -> tuple[str, list[dict]]:
    """Return (markdown with rewritten links, list of linked guides)."""
    linked: dict[str, dict] = {}
    base_dir = posixpath.dirname(source_path) if source_path else ""

    def replace(match: re.Match) -> str:
        target = match.group("target")
        if "://" in target:  # external link, leave untouched
            return match.group(0)
        resolved = posixpath.normpath(posixpath.join(base_dir, target))
        info = targets.get(resolved)
        if info is None:  # unknown file: keep the original link
            return match.group(0)
        href = f"/guides/{info['guide_id']}"
        linked.setdefault(info["guide_id"], {**info, "href": href})
        return f"[{match.group('text')}]({href})"

    return _MD_LINK.sub(replace, content_md), list(linked.values())


def markdown_to_html(content_md: str) -> str:
    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])
    # Disable raw HTML pass-through (block and inline): it is escaped instead.
    md.preprocessors.deregister("html_block")
    md.inlinePatterns.deregister("html")
    return md.convert(content_md)

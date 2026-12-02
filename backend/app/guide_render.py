"""Turning stored Markdown guides into what the clients display.

1. Links between guides: the imported source files link to each other by file
   name, e.g. [after-hours procedure](after-hours-support.md). Clients do not
   know file names, so those links are rewritten to /guides/{guide_id}
   (e.g. /guides/GUIDE-103). Guides written in the editor use /guides/{id}
   directly. Clients open such a link via GET /api/guides/{id}.
2. HTML: the Markdown is also rendered to HTML so a client can show it
   without its own Markdown library. Raw HTML inside the Markdown is escaped,
   so a guide cannot inject scripts into the web frontend.
"""

import posixpath
import re

import markdown

# [text](target.md) or [text](../dir/target.md#section)
_MD_FILE_LINK = re.compile(r"\[(?P<text>[^\]]+)\]\((?P<target>[^)\s#]+\.md)(?P<anchor>#[^)\s]*)?\)")
# [text](/guides/GUIDE-103)
_GUIDE_LINK = re.compile(r"\]\(/guides/(?P<id>[A-Za-z0-9_-]+)\)")


def rewrite_guide_links(
    content_md: str,
    source_path: str | None,
    paths: dict[str, str],
    titles: dict[str, str],
) -> tuple[str, list[dict]]:
    """Return (markdown with file links rewritten, list of linked guides).

    paths:  original file path -> guide_id   (e.g. guides/current/x.md -> GUIDE-103)
    titles: guide_id -> current title
    """
    base_dir = posixpath.dirname(source_path) if source_path else ""

    def replace(match: re.Match) -> str:
        target = match.group("target")
        if "://" in target:  # external link, leave untouched
            return match.group(0)
        guide_id = paths.get(posixpath.normpath(posixpath.join(base_dir, target)))
        if guide_id is None:  # unknown file: keep the original link
            return match.group(0)
        return f"[{match.group('text')}](/guides/{guide_id})"

    rewritten = _MD_FILE_LINK.sub(replace, content_md)

    linked: dict[str, dict] = {}
    for match in _GUIDE_LINK.finditer(rewritten):
        guide_id = match.group("id")
        if guide_id in titles and guide_id not in linked:
            linked[guide_id] = {"guide_id": guide_id, "title": titles[guide_id], "href": f"/guides/{guide_id}"}
    return rewritten, list(linked.values())


def markdown_to_html(content_md: str) -> str:
    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])
    # Disable raw HTML pass-through (block and inline): it is escaped instead.
    md.preprocessors.deregister("html_block")
    md.inlinePatterns.deregister("html")
    return md.convert(content_md)

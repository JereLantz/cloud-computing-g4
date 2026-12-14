//@ts-check
import { apiGet } from "./modules/api.js"
import { badge, el, getParam, initLayout, showError } from "./modules/ui.js"

initLayout()

/** Div element on the page for displaying data */
const container = /** @type {HTMLElement} */ (document.getElementById("data_container"))

const input = /** @type {HTMLInputElement} */ (el("input", { type: "search", placeholder: "Search guides, e.g. loan or after hours" }))
const list = el("ul", { class: "guide-list" })
const results = el("section", { class: "card" }, el("h3", { text: "Results" }), list)
const viewer = el("section", { class: "card guide-content" },
    el("p", { class: "muted", text: "Select a guide to read it." }))
const status = el("div")

container.replaceChildren(
    el("form", {
        class: "search",
        onsubmit: (/** @type {Event} */ e) => { e.preventDefault(); search(input.value.trim()) },
    }, input, el("button", { class: "btn", type: "submit", text: "Search" })),
    status,
    el("div", { class: "guides" }, results, viewer),
)

/**
 * The search snippet marks matches with <b>…</b>. Build it from text nodes and <strong>
 * elements instead of inserting it as HTML.
 * @param {string} snippet
 */
function snippetNode(snippet) {
    const node = el("div", { class: "snippet" })
    snippet.split(/(<b>.*?<\/b>)/g).forEach((part) => {
        if (part.startsWith("<b>")) node.append(el("strong", { text: part.slice(3, -4) }))
        else node.append(part.replace(/[#*\[\]]|\(\S+\.md\)/g, ""))  // drop Markdown syntax
    })
    return node
}

/** Search the guides in force today (drafts are never returned). Empty query = all guides. */
async function search(/** @type {string} */ q) {
    status.replaceChildren()
    let guides
    try {
        guides = await apiGet("/api/guides" + (q ? `?q=${encodeURIComponent(q)}` : ""))
    } catch (err) {
        showError(status, err)
        return
    }
    if (!guides.length) {
        list.replaceChildren(el("li", { class: "muted", text: "No guides found." }))
        return
    }
    list.replaceChildren(...guides.map((g) => el("li", {
        "data-id": g.guide_id,
        onclick: () => openGuide(g.guide_id),
    }, el("strong", { text: g.title }), el("div", { class: "muted", text: `${g.guide_id} · v${g.version}` }),
        q ? snippetNode(g.snippet) : null)))
}

/** Show the version of a guide that is in force today. Content is HTML rendered and escaped by the backend. */
async function openGuide(/** @type {string} */ guideId) {
    list.querySelectorAll("li").forEach((li) => li.classList.toggle("active", li.dataset.id === guideId))
    let g
    try {
        g = await apiGet(`/api/guides/${encodeURIComponent(guideId)}`)
    } catch (err) {
        showError(viewer, err)
        return
    }
    history.replaceState(null, "", `?id=${encodeURIComponent(g.guide_id)}`)
    const content = el("div")
    content.innerHTML = g.content_html  // safe: the backend escapes raw HTML in guides
    viewer.replaceChildren(
        el("p", { class: "muted" }, `${g.guide_id} · Version ${g.version} · `, badge(g.status),
            g.effective_from ? ` · in force since ${g.effective_from}` : ""),
        content,
    )
}

// Links between guides look like /guides/GUIDE-103: open them here instead of leaving the page.
viewer.addEventListener("click", (e) => {
    const link = /** @type {HTMLElement} */ (e.target).closest("a")
    const href = link ? link.getAttribute("href") || "" : ""
    if (href.startsWith("/guides/")) {
        e.preventDefault()
        openGuide(href.slice("/guides/".length))
    }
})

search("")
const id = getParam("id")
if (id) openGuide(id)

//@ts-check
/** Helpers shared by all pages: building elements, tables, badges, errors, the sidebar. */
import { getApiKey, openPdf } from "./api.js"

/**
 * Create an element. Text is always set with textContent, so data from the API
 * can never be interpreted as HTML.
 * @param {string} tag
 * @param {Record<string, any>} [props] class, text, href, on<event>, or any attribute
 * @param {...(Node|string|number|null|undefined|Array<any>)} children
 * @returns {HTMLElement}
 */
export function el(tag, props = {}, ...children) {
    const node = document.createElement(tag)
    for (const [key, value] of Object.entries(props)) {
        if (value === undefined || value === null) continue
        if (key === "class") node.className = value
        else if (key === "text") node.textContent = String(value)
        else if (key.startsWith("on")) node.addEventListener(key.slice(2), value)
        else node.setAttribute(key, String(value))
    }
    for (const child of children.flat()) {
        if (child === null || child === undefined) continue
        node.append(child instanceof Node ? child : document.createTextNode(String(child)))
    }
    return node
}

const BADGE_KIND = {
    current: "ok", expired: "off", upcoming: "info",
    active: "ok", in_repair: "warn", retired: "off",
    open: "warn", in_progress: "info", resolved: "ok", closed: "off",
    published: "ok", archived: "off", draft: "info",
}

/** Coloured status label, e.g. "current" (green), "expired" (grey). @param {string} status */
export function badge(status) {
    const kind = BADGE_KIND[/** @type {keyof typeof BADGE_KIND} */ (status)] || "off"
    return el("span", { class: `badge ${kind}`, text: status.replace("_", " ") })
}

/** "2026-11-20T17:30:00+02:00" -> "2026-11-20" @param {string} iso */
export function shortDate(iso) {
    return iso ? iso.slice(0, 10) : ""
}

/** Value of a URL query parameter, e.g. ?id=LT-1042 @param {string} name */
export function getParam(name) {
    return new URLSearchParams(location.search).get(name)
}

/**
 * A table. Each column: {label, value: row => string|Node, nowrap?}. If onRowClick is given,
 * rows are clickable. nowrap keeps IDs and dates on one line.
 * @param {{label: string, value: (row: any) => any, nowrap?: boolean}[]} columns
 * @param {any[]} rows
 * @param {(row: any) => void} [onRowClick]
 */
export function table(columns, rows, onRowClick) {
    const cls = (/** @type {{nowrap?: boolean}} */ c) => (c.nowrap ? "nowrap" : undefined)
    const head = el("tr", {}, columns.map((c) => el("th", { text: c.label, class: cls(c) })))
    const body = rows.map((row) => el(
        "tr",
        onRowClick ? { class: "clickable", onclick: () => onRowClick(row) } : {},
        columns.map((c) => el("td", { class: cls(c) }, c.value(row))),
    ))
    return el("div", { class: "table-wrap" }, el("table", {}, el("thead", {}, head), el("tbody", {}, body)))
}

/** A white card with a title. @param {string} title @param {...any} children */
export function card(title, ...children) {
    return el("section", { class: "card" }, el("h3", { text: title }), ...children)
}

/** Search field that calls onInput with the text on every change. */
export function searchBox(placeholder, onInput) {
    const input = /** @type {HTMLInputElement} */ (el("input", { type: "search", placeholder, "aria-label": placeholder }))
    input.addEventListener("input", () => onInput(input.value.trim().toLowerCase()))
    return el("div", { class: "search" }, input)
}

/** @param {HTMLElement} container */
export function showLoading(container) {
    container.replaceChildren(el("p", { class: "muted", text: "Loading…" }))
}

/** Show an error message (with a link to the front page when the key is the problem). */
export function showError(container, err) {
    const needsKey = err && (err.status === 401 || (err.status === 0 && !getApiKey()))
    container.replaceChildren(el("div", { class: "notice error" },
        err && err.message ? err.message : String(err),
        needsKey ? [" ", el("a", { href: "/", text: "Set the API key" })] : null,
    ))
}

/** Button that opens an agreement PDF (stops the click from opening the table row). */
export function pdfButton(pdfUrl) {
    return el("button", {
        class: "btn small",
        type: "button",
        text: "Open PDF",
        onclick: async (/** @type {Event} */ event) => {
            event.stopPropagation()
            try {
                await openPdf(pdfUrl)
            } catch (err) {
                alert(err.message)
            }
        },
    })
}

/** Highlight the current page in the menu and show whether an API key is set. */
export function initLayout() {
    const path = location.pathname === "/index.html" ? "/" : location.pathname
    document.querySelectorAll("#navigation_bar a").forEach((a) => {
        if (a.getAttribute("href") === path) a.classList.add("active")
    })
    updateKeyStatus()
}

export function updateKeyStatus() {
    const status = document.getElementById("key_status")
    if (!status) return
    const hasKey = getApiKey() !== ""
    status.textContent = hasKey ? "API key set ✓" : "No API key: set it here"
    status.classList.toggle("missing", !hasKey)
}

//@ts-check
import { apiPost, openPdf } from "./modules/api.js"
import { el, initLayout, showError } from "./modules/ui.js"

initLayout()

/** Div element on the page for displaying data */
const container = /** @type {HTMLElement} */ (document.getElementById("data_container"))

const EXAMPLES = [
    { label: "LT-1042 on Friday evening", question: "Laptop LT-1042 will not start. Does the customer's agreement include a loan laptop, and who handles the request on Friday evening?", on: "2026-11-20" },
    { label: "Loan laptop for CUST-001?", question: "Can CUST-001 get a loan laptop?", on: "" },
    { label: "Pickup point on 12 Nov", question: "Where is the loan laptop pickup point?", on: "2026-11-12" },
    { label: "Ticket HD-210", question: "What happened in HD-210?", on: "" },
]

const question = /** @type {HTMLTextAreaElement} */ (el("textarea", { id: "question", placeholder: "Ask a question, e.g. Does LT-1042 qualify for a loan laptop on Friday evening?" }))
const date = /** @type {HTMLInputElement} */ (el("input", { type: "date", id: "on" }))
const output = el("div")

container.replaceChildren(
    el("form", {
        class: "card",
        onsubmit: (/** @type {Event} */ e) => { e.preventDefault(); ask() },
    },
        el("div", { class: "form-row" },
            el("label", {}, "Question", question),
            el("label", {}, "Date (optional)", date),
            el("button", { class: "btn", type: "submit", text: "Ask" })),
        el("div", { class: "chips" }, el("span", { class: "muted", text: "Examples:" }),
            EXAMPLES.map((x) => el("button", {
                class: "btn secondary small",
                type: "button",
                text: x.label,
                onclick: () => { question.value = x.question; date.value = x.on; ask() },
            })))),
    output,
)

/** Where a source opens: the PDF, the guide, or the record page. */
function sourceAction(/** @type {any} */ s) {
    if (s.source_type === "agreement") {
        return el("button", {
            class: "btn small", type: "button", text: "Open PDF",
            onclick: async () => { try { await openPdf(s.url) } catch (err) { alert(err.message) } },
        })
    }
    const href = {
        guide: `/support_guides.html?id=${encodeURIComponent(s.source_id)}`,
        device: `/devices.html?id=${encodeURIComponent(s.source_id)}`,
        customer: `/customers.html?id=${encodeURIComponent(s.source_id)}`,
        ticket: `/tickets.html?q=${encodeURIComponent(s.source_id)}`,
    }[s.source_type]
    return href ? el("a", { href, text: "Open" }) : null
}

async function ask() {
    const q = question.value.trim()
    if (q.length < 3) {
        output.replaceChildren(el("div", { class: "notice error", text: "Please write a question." }))
        return
    }
    output.replaceChildren(el("p", { class: "muted", text: "Searching the sources…" }))
    let r
    try {
        r = await apiPost("/api/ask", date.value ? { question: q, on: date.value } : { question: q })
    } catch (err) {
        showError(output, err)
        return
    }

    const answer = el("section", { class: "card answer" }, el("h3", { text: "Answer" }),
        r.insufficient_evidence ? el("div", { class: "notice info", text: "The data has no answer to this question." }) : null,
        r.sentences.map((/** @type {any} */ s) => el("p", {}, s.text,
            s.refs.length ? el("sup", {}, s.refs.map((/** @type {number} */ n) => el("a", { href: `#source-${n}`, text: `[${n}]` }))) : null)),
        el("p", { class: "muted", text: `Answer for ${r.on}. Built from database facts and sentences quoted from the sources (no AI text generation).` }))

    const sources = r.sources.length
        ? el("section", { class: "card" }, el("h3", { text: "Sources" }),
            el("ol", { class: "sources" }, r.sources.map((/** @type {any} */ s) => el("li", { id: `source-${s.ref}` },
                el("span", { class: "num", text: `[${s.ref}]` }),
                el("span", { class: "src" }, el("strong", { text: s.title }), s.section ? ` · ${s.section}` : ""),
                sourceAction(s)))))
        : null

    output.replaceChildren(answer, sources || "")
}

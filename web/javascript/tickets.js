//@ts-check
import { apiGet } from "./modules/api.js"
import { ticketsTable } from "./modules/records.js"
import { el, getParam, initLayout, searchBox, showError, showLoading } from "./modules/ui.js"

initLayout()

/** Div element on the page for displaying data */
const container = /** @type {HTMLElement} */ (document.getElementById("data_container"))

/** All tickets (newest first) in a searchable table. ?q=HD-230 pre-fills the search. */
async function showTickets() {
    showLoading(container)
    let tickets
    try {
        tickets = await apiGet("/api/tickets")
    } catch (err) {
        showError(container, err)
        return
    }
    const results = el("div")
    const render = (/** @type {string} */ q) => {
        const rows = tickets.filter((t) =>
            `${t.ticket_id} ${t.customer_id} ${t.device_id || ""} ${t.title} ${t.description} ${t.status}`
                .toLowerCase().includes(q))
        results.replaceChildren(rows.length
            ? ticketsTable(rows)
            : el("p", { class: "muted", text: "No tickets match the search." }))
    }
    const box = searchBox("Search by ticket, customer, laptop, text or status", render)
    container.replaceChildren(box, results)
    const initial = (getParam("q") || "").toLowerCase()
    const input = box.querySelector("input")
    if (input) input.value = initial
    render(initial)
}

showTickets()

//@ts-check
import { apiGet } from "./modules/api.js"
import { agreementsTable, devicesTable, openCustomer, ticketsTable } from "./modules/records.js"
import { card, el, getParam, initLayout, searchBox, showError, showLoading, table } from "./modules/ui.js"

initLayout()

/** Div element on the page for displaying data */
const container = /** @type {HTMLElement} */ (document.getElementById("data_container"))

const id = getParam("id")
if (id) showCustomer(id)
else showCustomerList()

/** All customers in a searchable table; a click opens the customer record. */
async function showCustomerList() {
    showLoading(container)
    let customers
    try {
        customers = await apiGet("/api/customers")
    } catch (err) {
        showError(container, err)
        return
    }
    const results = el("div")
    const render = (/** @type {string} */ q) => {
        const rows = customers.filter((c) =>
            `${c.customer_id} ${c.organisation_name} ${c.site} ${c.support_email}`.toLowerCase().includes(q))
        results.replaceChildren(rows.length
            ? table([
                { label: "ID", value: (c) => el("strong", { text: c.customer_id }) },
                { label: "Organisation", value: (c) => c.organisation_name },
                { label: "Site", value: (c) => c.site },
                { label: "Support email", value: (c) => c.support_email },
            ], rows, (c) => openCustomer(c.customer_id))
            : el("p", { class: "muted", text: "No customers match the search." }))
    }
    container.replaceChildren(searchBox("Search by organisation name or customer ID", render), results)
    render("")
}

/** One customer: agreements (with PDF), laptops and tickets, like in the UI mockup. */
async function showCustomer(/** @type {string} */ customerId) {
    showLoading(container)
    let c
    try {
        c = await apiGet(`/api/customers/${encodeURIComponent(customerId)}`)
    } catch (err) {
        showError(container, err)
        return
    }
    document.title = `${c.organisation_name} · Company Brain`
    container.replaceChildren(
        el("a", { class: "back", href: "/customers.html", text: "← All customers" }),
        el("header", { class: "record-header" },
            el("h2", { text: c.organisation_name }),
            el("p", { class: "muted", text: `${c.customer_id} · ${c.site} · ${c.support_email}` })),
        card("Support agreements", agreementsTable(c.agreements)),
        card("Registered laptops", devicesTable(c.devices, { showCustomer: false })),
        card("Tickets", ticketsTable(c.tickets, { showCustomer: false })),
    )
}

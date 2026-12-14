//@ts-check
import { apiGet } from "./modules/api.js"
import { agreementsTable, customerLink, devicesTable, ticketsTable } from "./modules/records.js"
import { badge, card, el, getParam, initLayout, searchBox, showError, showLoading } from "./modules/ui.js"

initLayout()

/** Div element on the page for displaying data */
const container = /** @type {HTMLElement} */ (document.getElementById("data_container"))

const id = getParam("id")
if (id) showDevice(id)
else showDeviceList()

/** All laptops in a searchable table; a click opens the laptop record. */
async function showDeviceList() {
    showLoading(container)
    let devices
    try {
        devices = await apiGet("/api/devices")
    } catch (err) {
        showError(container, err)
        return
    }
    const results = el("div")
    const render = (/** @type {string} */ q) => {
        const rows = devices.filter((d) =>
            `${d.device_id} ${d.customer_id} ${d.manufacturer} ${d.model} ${d.serial_number} ${d.site} ${d.status}`
                .toLowerCase().includes(q))
        results.replaceChildren(rows.length
            ? devicesTable(rows)
            : el("p", { class: "muted", text: "No laptops match the search." }))
    }
    container.replaceChildren(searchBox("Search by device ID, model, serial number or customer", render), results)
    render("")
}

/** One laptop: owner, the customer's agreement in force and the laptop's tickets. */
async function showDevice(/** @type {string} */ deviceId) {
    showLoading(container)
    let d
    try {
        d = await apiGet(`/api/devices/${encodeURIComponent(deviceId)}`)
    } catch (err) {
        showError(container, err)
        return
    }
    document.title = `${d.device_id} · Company Brain`
    container.replaceChildren(
        el("a", { class: "back", href: "/devices.html", text: "← All laptops" }),
        el("header", { class: "record-header" },
            el("h2", { text: `${d.device_id} · ${d.manufacturer} ${d.model}` }),
            el("p", {}, "Owned by ", customerLink(d.customer.customer_id, d.customer.organisation_name),
                ` (${d.customer.customer_id}) · `, badge(d.status))),
        card("Laptop",
            el("dl", { class: "facts" },
                el("div", {}, el("dt", { text: "Serial number" }), el("dd", { text: d.serial_number })),
                el("div", {}, el("dt", { text: "Operating system" }), el("dd", { text: d.operating_system })),
                el("div", {}, el("dt", { text: "Site" }), el("dd", { text: d.site })),
                el("div", {}, el("dt", { text: "Support contact" }), el("dd", { text: d.customer.support_email })))),
        card("Agreement in force", agreementsTable(d.current_agreements)),
        card("Tickets for this laptop", ticketsTable(d.tickets, { showCustomer: false, showDevice: false })),
    )
}

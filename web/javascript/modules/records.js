//@ts-check
/** Tables for records that appear on several pages: agreements, laptops and tickets. */
import { badge, el, pdfButton, shortDate, table } from "./ui.js"

const openCustomer = (/** @type {string} */ id) => { location.href = `/customers.html?id=${encodeURIComponent(id)}` }
const openDevice = (/** @type {string} */ id) => { location.href = `/devices.html?id=${encodeURIComponent(id)}` }

/** Link to a customer page. @param {string} id @param {string} [label] */
export function customerLink(id, label) {
    return el("a", { href: `/customers.html?id=${encodeURIComponent(id)}`, text: label || id, onclick: (e) => e.stopPropagation() })
}

/** Link to a laptop page, or "—" for tickets without a laptop. @param {string|null} id */
export function deviceLink(id) {
    return id
        ? el("a", { href: `/devices.html?id=${encodeURIComponent(id)}`, text: id, onclick: (e) => e.stopPropagation() })
        : el("span", { class: "muted", text: "—" })
}

/** Support agreements with their state (current / expired / upcoming) and the PDF. */
export function agreementsTable(agreements) {
    if (!agreements.length) return el("p", { class: "muted", text: "No agreements." })
    return table([
        { label: "Agreement", value: (a) => [a.title, el("small", { text: a.support_plan + " plan" })] },
        { label: "ID", value: (a) => a.agreement_id, nowrap: true },
        { label: "Valid", value: (a) => [a.valid_from, el("small", { text: "until " + a.valid_until })], nowrap: true },
        { label: "State", value: (a) => badge(a.state), nowrap: true },
        { label: "", value: (a) => pdfButton(a.pdf_url), nowrap: true },
    ], agreements)
}

/** Laptops; a click opens the laptop page. */
export function devicesTable(devices, { showCustomer = true } = {}) {
    if (!devices.length) return el("p", { class: "muted", text: "No laptops." })
    const columns = [
        { label: "Device ID", value: (d) => el("strong", { text: d.device_id }), nowrap: true },
        { label: "Model", value: (d) => `${d.manufacturer} ${d.model}` },
        { label: "Serial number", value: (d) => d.serial_number },
        { label: "Operating system", value: (d) => d.operating_system },
        { label: "Site", value: (d) => d.site },
        { label: "Status", value: (d) => badge(d.status), nowrap: true },
    ]
    if (showCustomer) columns.splice(1, 0, { label: "Customer", value: (d) => customerLink(d.customer_id), nowrap: true })
    return table(columns, devices, (d) => openDevice(d.device_id))
}

/** Tickets with description and resolution under the title. */
export function ticketsTable(tickets, { showCustomer = true, showDevice = true } = {}) {
    if (!tickets.length) return el("p", { class: "muted", text: "No tickets." })
    const columns = [
        { label: "Ticket", value: (t) => el("strong", { text: t.ticket_id }), nowrap: true },
        { label: "Opened", value: (t) => shortDate(t.opened_at), nowrap: true },
        {
            label: "Problem",
            value: (t) => [
                t.title,
                el("small", { text: t.description }),
                t.resolution ? el("small", { text: "Resolution: " + t.resolution }) : null,
            ],
        },
        { label: "Status", value: (t) => badge(t.status), nowrap: true },
    ]
    if (showDevice) columns.splice(2, 0, { label: "Laptop", value: (t) => deviceLink(t.device_id), nowrap: true })
    if (showCustomer) columns.splice(2, 0, { label: "Customer", value: (t) => customerLink(t.customer_id), nowrap: true })
    return table(columns, tickets)
}

export { openCustomer, openDevice }

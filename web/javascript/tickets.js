//@ts-check

import { API_KEY_COOKIE_NAME, getCookie } from "./modules/cookies.js";

/**
 * Div element on the page for displaying data
 */
const dataContainer = document.getElementById("data_container")

/**
 * fetch all customer data from the backend
 * @returns {Promise<{customer_id: string, description: string, device_id: string, opened_at: Date, resolution: string, status: string, ticket_id: string, title: string}[]>}
 * @throws {Error}
 */
async function getTickets() {
    const apiKey = getCookie(API_KEY_COOKIE_NAME)
    if(apiKey == "") {
        throw new Error("cookie does not exist")
    }

    const res = await fetch("/api/tickets", {headers: { "X-API-Key": apiKey }})
    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    return res.json()
}

/** 
 * render the inputted tickets to a table on the page
    * @param {Object[]} tickets
    * @param {string} tickets[].customer_id
    * @param {string} tickets[].description
    * @param {string} tickets[].device_id
    * @param {Date} tickets[].opened_at
    * @param {string} tickets[].resolution
    * @param {string} tickets[].status
    * @param {string} tickets[].ticket_id
    * @param {string} tickets[].title
    */
function renderTicketsTable(tickets){
    if(dataContainer === null) {
        console.log("data container is null")
        return
    }

    if(tickets.length < 1) {
        dataContainer.textContent = "No customer data available"
        return
    }

    dataContainer.innerHTML = ""

    const table = document.createElement("table")
    dataContainer?.appendChild(table)

    const headRow = document.createElement("tr")
    table.appendChild(headRow)

    const header1 = document.createElement("th")
    header1.textContent = "Title"
    headRow.appendChild(header1)

    const header2 = document.createElement("th")
    header2.textContent = "Description"
    headRow.appendChild(header2)

    const header3 = document.createElement("th")
    header3.textContent = "Device ID"
    headRow.appendChild(header3)

    const header4 = document.createElement("th")
    header4.textContent = "Opened at"
    headRow.appendChild(header4)

    const header5 = document.createElement("th")
    header5.textContent = "Resolution"
    headRow.appendChild(header5)

    const header6 = document.createElement("th")
    header6.textContent = "Status"
    headRow.appendChild(header6)

    const header7 = document.createElement("th")
    header7.textContent = "Ticket ID"
    headRow.appendChild(header7)

    const header8 = document.createElement("th")
    header8.textContent = "Customer ID"
    headRow.appendChild(header8)

    for (let i = 0; i < tickets.length; i++){
        const row = document.createElement("tr")
        table.appendChild(row)

        const titleCell = document.createElement("td")
        titleCell.textContent = tickets[i].title
        row.appendChild(titleCell)

        const descCell = document.createElement("td")
        descCell.textContent = tickets[i].description
        row.appendChild(descCell)

        const devIDCell = document.createElement("td")
        devIDCell.textContent = tickets[i].device_id
        row.appendChild(devIDCell)

        const openedAtCell = document.createElement("td")
        const date = new Date(tickets[i].opened_at)
        if(!Number.isNaN(date.getTime)) {
            openedAtCell.textContent = date.toLocaleString("fi-FI", {timeZone: "Europe/Helsinki"})
        } else {
            openedAtCell.textContent = "Received invalid date"
        }
        row.appendChild(openedAtCell)

        const resolutionCell = document.createElement("td")
        resolutionCell.textContent = tickets[i].resolution
        row.appendChild(resolutionCell)

        const statusCell = document.createElement("td")
        statusCell.textContent = tickets[i].status
        row.appendChild(statusCell)

        const ticketIdCell = document.createElement("td")
        ticketIdCell.textContent = tickets[i].ticket_id
        row.appendChild(ticketIdCell)

        const customerIdCell = document.createElement("td")
        customerIdCell.textContent = tickets[i].customer_id
        row.appendChild(customerIdCell)
    }
}

/**
 * function that executes on page load.
 * It fetches the customer data and displays it on the screen
 */
async function onPageLoad(){
    let ticketData
    try {
        ticketData = await getTickets()
    }
    catch(err) {
        console.log(err)
        if(dataContainer != null) {
            dataContainer.textContent = /** @type {string}*/ (err)
        }
        return
    }

    renderTicketsTable(ticketData)
} onPageLoad()

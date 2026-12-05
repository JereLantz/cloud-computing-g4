//@ts-check

import { API_KEY_COOKIE_NAME, getCookie } from "./modules/cookies.js";

/**
 * Div element on the page for displaying data
 */
const dataContainer = document.getElementById("data_container")

/**
 * fetch all customer data from the backend
 * @returns {Promise<{device_id: string, customer_id: string, manufacturer: string, model: string, serial_number: string, operating_system: string, site: string, status: string}[]>}
 * @throws {Error}
 */
async function getDevices() {
    const apiKey = getCookie(API_KEY_COOKIE_NAME)
    if(apiKey == "") {
        throw new Error("cookie does not exist")
    }

    const res = await fetch("/api/devices", {headers: { "X-API-Key": apiKey }})
    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    return res.json()
}

/** 
 * render the customers to a table on the page
    * @param {Object[]} devices
    * @param {string} devices[].device_id
    * @param {string} devices[].customer_id
    * @param {string} devices[].manufacturer
    * @param {string} devices[].model
    * @param {string} devices[].serial_number
    * @param {string} devices[].operating_system
    * @param {string} devices[].site
    * @param {string} devices[].status
    */
function renderDeviceTable(devices){
    if(dataContainer === null) {
        console.log("data container is null")
        return
    }

    if(devices.length < 1) {
        dataContainer.textContent = "No device data available"
        return
    }

    dataContainer.innerHTML = ""

    const table = document.createElement("table")
    dataContainer?.appendChild(table)

    const headRow = document.createElement("tr")
    table.appendChild(headRow)

    const header1 = document.createElement("th")
    header1.textContent = "Device ID"
    headRow.appendChild(header1)

    const header2 = document.createElement("th")
    header2.textContent = "Customer ID"
    headRow.appendChild(header2)

    const header3 = document.createElement("th")
    header3.textContent = "Manufacturer"
    headRow.appendChild(header3)

    const header4 = document.createElement("th")
    header4.textContent = "Model"
    headRow.appendChild(header4)

    const header5 = document.createElement("th")
    header5.textContent = "Serial Number"
    headRow.appendChild(header5)

    const header6 = document.createElement("th")
    header6.textContent = "Operating System"
    headRow.appendChild(header6)

    const header7 = document.createElement("th")
    header7.textContent = "Site"
    headRow.appendChild(header7)

    const header8 = document.createElement("th")
    header8.textContent = "Status"
    headRow.appendChild(header8)

    for (let i = 0; i < devices.length; i++){
        const row = document.createElement("tr")
        table.appendChild(row)

        const deviceIDCell = document.createElement("td")
        deviceIDCell.textContent = devices[i].device_id
        row.appendChild(deviceIDCell)

        const custIDCell = document.createElement("td")
        custIDCell.textContent = devices[i].customer_id
        row.appendChild(custIDCell)

        const manufacturerCell = document.createElement("td")
        manufacturerCell.textContent = devices[i].manufacturer
        row.appendChild(manufacturerCell)

        const modelCell = document.createElement("td")
        modelCell.textContent = devices[i].model
        row.appendChild(modelCell)

        const serialCell = document.createElement("td")
        serialCell.textContent = devices[i].serial_number
        row.appendChild(serialCell)

        const osCell = document.createElement("td")
        osCell.textContent = devices[i].operating_system
        row.appendChild(osCell)

        const siteCell = document.createElement("td")
        siteCell.textContent = devices[i].site
        row.appendChild(siteCell)

        const statusCell = document.createElement("td")
        statusCell.textContent = devices[i].status
        row.appendChild(statusCell)
    }
}

/**
 * function that executes on page load.
 * It fetches the customer data and displays it on the screen
 */
async function onPageLoad(){
    let data
    try {
        data = await getDevices()
    }
    catch(err) {
        console.log(err)
        if(dataContainer != null) {
            dataContainer.textContent = /** @type {string}*/ (err)
        }
        return
    }

    renderDeviceTable(data)
} onPageLoad()

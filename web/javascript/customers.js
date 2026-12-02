//@ts-check

/**
 * fetch all customer data from the backend
 * @returns {Promise<{customer_id: string, organisation_name: string, site: string, support_email: string}[]>}
 */
async function getCustomers() {
    //TODO: Code for getting the api key
    const res = await fetch("/api/customers", {headers: { "X-API-Key": "" }})
    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    return res.json()
}

/** 
 * render the customers to a table on the page
    * @param {Object[]} customers
    * @param {string} customers[].customer_id
    * @param {string} customers[].organisation_name
    * @param {string} customers[].site
    * @param {string} customers[].support_email
    */
function renderCustomerTable(customers){
    const dataContainer = document.getElementById("data_container")

    if(dataContainer === null) {
        console.log("data container is null")
        return
    }

    if(customers.length < 1) {
        dataContainer.textContent = "No customer data available"
        return
    }

    dataContainer.innerHTML = ""

    const table = document.createElement("table")
    dataContainer?.appendChild(table)

    const headRow = document.createElement("tr")
    table.appendChild(headRow)

    const header1 = document.createElement("th")
    header1.textContent = "ID"
    headRow.appendChild(header1)

    const header2 = document.createElement("th")
    header2.textContent = "Organisation name"
    headRow.appendChild(header2)

    const header3 = document.createElement("th")
    header3.textContent = "Site"
    headRow.appendChild(header3)

    const header4 = document.createElement("th")
    header4.textContent = "Email address"
    headRow.appendChild(header4)

    for (let i = 0; i < customers.length; i++){
        const row = document.createElement("tr")
        table.appendChild(row)

        const idCell = document.createElement("td")
        idCell.textContent = customers[i].customer_id
        row.appendChild(idCell)

        const orgCell = document.createElement("td")
        orgCell.textContent = customers[i].organisation_name
        row.appendChild(orgCell)

        const siteCell = document.createElement("td")
        siteCell.textContent = customers[i].site
        row.appendChild(siteCell)

        const emailCell = document.createElement("td")
        emailCell.textContent = customers[i].support_email
        row.appendChild(emailCell)
    }
}

document.body.addEventListener("load", async () => {
    const customerData = await getCustomers()

    renderCustomerTable(customerData)
})

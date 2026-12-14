//@ts-check
import { apiGet, getApiKey } from "./modules/api.js"
import { deleteCookie, setCookie } from "./modules/cookies.js"
import { el, initLayout, updateKeyStatus } from "./modules/ui.js"

initLayout()

const container = /** @type {HTMLElement} */ (document.getElementById("data_container"))
const feedback = el("div", { id: "api_key_feedback" })
const input = /** @type {HTMLInputElement} */ (el("input", {
    type: "password", id: "api_key_input", placeholder: "Paste the API key", autocomplete: "off",
}))

/** @param {"ok"|"error"|"info"} kind @param {...any} content */
function say(kind, ...content) {
    feedback.replaceChildren(el("div", { class: `notice ${kind}` }, ...content))
}

/** Check the key against the API before saving it, so a wrong key is noticed right away. */
async function saveKey() {
    const key = input.value.trim()
    if (!key) {
        say("error", "Please enter an API key.")
        return
    }
    say("info", "Checking the key…")
    try {
        await apiGet("/api/customers", key)
    } catch (err) {
        say("error", err.status === 401 ? "This API key is not valid." : err.message)
        return
    }
    setCookie(key)
    input.value = ""
    updateKeyStatus()
    showState()
    say("ok", "API key saved ✓  ", el("a", { href: "/customers.html", text: "Open customers →" }))
}

function removeKey() {
    deleteCookie()
    updateKeyStatus()
    showState()
    say("info", "API key removed.")
}

const state = el("p")
function showState() {
    state.replaceChildren(getApiKey()
        ? el("span", {}, "An API key is set for this browser. ",
            el("button", { class: "btn secondary small", type: "button", text: "Remove key", onclick: removeKey }))
        : el("span", { class: "muted", text: "No API key is set yet." }))
}
showState()

input.addEventListener("keydown", (e) => { if (e.key === "Enter") saveKey() })

container.replaceChildren(
    el("p", { class: "muted", text: "Look up customers, laptops, tickets and support guides of Ember Island IT Services." }),
    el("section", { class: "card" },
        el("h3", { text: "API key" }),
        el("p", { text: "A valid API key is required for fetching data. It is stored only in this browser." }),
        el("div", { class: "search" }, input,
            el("button", { class: "btn", type: "button", id: "set_api_key_button", text: "Save key", onclick: saveKey })),
        feedback,
        state,
    ),
    el("section", { class: "card" },
        el("h3", { text: "Start here" }),
        el("ul", {},
            el("li", {}, el("a", { href: "/devices.html?id=LT-1042", text: "Laptop LT-1042" }), ": owner, agreement in force and tickets"),
            el("li", {}, el("a", { href: "/customers.html", text: "Customers" }), ": agreements (with PDF), laptops and tickets"),
            el("li", {}, el("a", { href: "/support_guides.html", text: "Support guides" }), ": search and read the current version"),
            el("li", {}, el("a", { href: "/ask.html", text: "Ask" }), ": a question in plain English, answered with sources"),
        ),
    ),
)

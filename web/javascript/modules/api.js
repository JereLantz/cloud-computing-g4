//@ts-check
/**
 * Small client for the Company Brain API (same origin: Nginx forwards /api to the backend).
 * Every request sends the API key from the cookie in the X-API-Key header and turns
 * error responses into readable messages.
 */
import { API_KEY_COOKIE_NAME, getCookie } from "./cookies.js"

export class ApiError extends Error {
    /** @param {number} status 0 = no key / no connection, otherwise the HTTP status @param {string} message */
    constructor(status, message) {
        super(message)
        this.status = status
    }
}

/** @returns {string} the stored API key, or "" */
export function getApiKey() {
    return getCookie(API_KEY_COOKIE_NAME)
}

/** @param {number} status @param {string} detail */
function friendlyMessage(status, detail) {
    switch (status) {
        case 401: return "The API key is missing or wrong. Set it again on the front page."
        case 404: return detail || "Not found."
        case 422: return "The request was not valid."
        case 503: return "The database is temporarily unavailable. Try again in a moment."
        default: return `Server error ${status}${detail ? ": " + detail : ""}`
    }
}

/**
 * @param {string} path e.g. "/api/customers"
 * @param {RequestInit} [options]
 * @param {string} [key] use this key instead of the stored one (to test a new key)
 * @returns {Promise<Response>}
 */
async function request(path, options = {}, key = getApiKey()) {
    if (!key) {
        throw new ApiError(0, "No API key set. Set it on the front page first.")
    }
    let res
    try {
        res = await fetch(path, { ...options, headers: { ...(options.headers || {}), "X-API-Key": key } })
    } catch {
        throw new ApiError(0, "Cannot reach the server. Check the connection.")
    }
    if (!res.ok) {
        let detail = ""
        try {
            const body = await res.json()
            if (typeof body.detail === "string") detail = body.detail
        } catch { /* not JSON */ }
        throw new ApiError(res.status, friendlyMessage(res.status, detail))
    }
    return res
}

/** GET a JSON resource. @param {string} path @param {string} [key] */
export async function apiGet(path, key) {
    return (await request(path, {}, key)).json()
}

/** POST JSON and return the JSON response. @param {string} path @param {object} body */
export async function apiPost(path, body) {
    return (await request(path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
    })).json()
}

/**
 * Open an agreement PDF in a new tab. A normal link cannot send the API key header,
 * so the PDF is downloaded with fetch and shown from a blob URL.
 * The tab is opened right away (inside the click) so the browser does not block it.
 * @param {string} url e.g. "/api/agreements/AGR-002-2026B/pdf"
 */
export async function openPdf(url) {
    const tab = window.open("", "_blank")
    try {
        const blob = await (await request(url)).blob()
        const blobUrl = URL.createObjectURL(blob)
        if (tab) tab.location.href = blobUrl
        else window.location.href = blobUrl
    } catch (err) {
        if (tab) tab.close()
        throw err
    }
}

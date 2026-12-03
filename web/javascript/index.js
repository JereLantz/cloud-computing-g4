//@ts-check
import {setCookie} from "./modules/cookies.js"

/**
 * Field on the page for displaying feedback about the inputted API key
 */
const feedbackField = document.getElementById("api_key_feedback")

document.getElementById("set_api_key_button")?.addEventListener("click", () => {
    const apiKeyInput = /** @type {HTMLInputElement}*/ (document.getElementById("api_key_input"))
    if(apiKeyInput === null) return

    const input = apiKeyInput.value.trim()
    if(input.length < 1) {
        if(feedbackField === null) return
        feedbackField.textContent = "Please enter valid API key"
        return
    }

    setCookie(input)

    if(feedbackField === null) return
    feedbackField.textContent = ""
})

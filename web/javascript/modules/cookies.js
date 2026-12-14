//@ts-check

/**
 * The name of the cookie used in the app
 * @readonly
 */
export const API_KEY_COOKIE_NAME = "company-brain-api-cookie"

/**
    * Get the value stored in a cookie with name specified in the input
    * Source: https://www.w3schools.com/js/js_cookies.asp
    * @param {string} cname - name of the cookie
    * @returns {string} Either the value stored in the cookie, or empty string
    */
export function getCookie(cname) {
  let name = cname + "=";
  let decodedCookie = decodeURIComponent(document.cookie);
  let ca = decodedCookie.split(';');
  for(let i = 0; i <ca.length; i++) {
    let c = ca[i];
    while (c.charAt(0) == ' ') {
      c = c.substring(1);
    }
    if (c.indexOf(name) == 0) {
      return c.substring(name.length, c.length);
    }
  }
  return "";
}

/**
    * Set the API Key cookie to the value specified in the input.
    * path=/        -> the same key is used on every page
    * Secure        -> only sent over HTTPS
    * SameSite      -> not sent with requests started by other sites
    * max-age       -> kept for 30 days
    * @param {string} cvalue - value for the cookie
    */
export function setCookie(cvalue) {
    document.cookie = API_KEY_COOKIE_NAME + "=" + encodeURIComponent(cvalue)
        + "; path=/; max-age=" + 60 * 60 * 24 * 30 + "; SameSite=Strict"
        + (location.protocol === "https:" ? "; Secure" : "")
}

/** Remove the API key cookie. */
export function deleteCookie() {
    document.cookie = API_KEY_COOKIE_NAME + "=; path=/; max-age=0; SameSite=Strict"
}

# Android client: HTTPS with our self-signed certificate

How the Android app (`android/`, Java) should trust the server **properly**, instead of
`FetchData.trustAllCertificates()`. That method currently accepts *any* certificate and *any* host name.

| What | Value |
|---|---|
| Base URL | `https://vamk.net:33010` (`FetchData.BASE_URL`) |
| API key | entered in the app (`SetApiKeyActivity`), sent as `X-API-Key`. Never put it in the source code or Git. |
| Endpoints | [api.md](api.md). Try them at `https://vamk.net:33010/docs` → **Authorize** |

## Why `trustAllCertificates` is a problem

Our server uses a self-signed certificate, which Android does not trust by default. `trustAllCertificates()` makes
the connection work by switching all checks off: the app would also talk to a fake server, for example someone on the
same Wi-Fi pretending to be `vamk.net`, and send it the API key. The right fix is to trust **exactly our certificate,
for `vamk.net` only**. Android supports this without any code: a *network security config*.

## Step 1: certificate with the right name (LXC 1, once)

Android checks that the certificate is issued for the host name in its *subjectAltName* (SAN). The current
certificate is issued for `CN=companybrain.local` without a SAN, so even a trusted copy of it fails with
`Hostname vamk.net not verified`. Regenerate it on LXC 1 (command also in [deployment.md](deployment.md#lxc-1-nginx)):
```bash
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout /etc/ssl/private/companybrain.key -out /etc/ssl/certs/companybrain.crt \
  -subj "/CN=vamk.net" -addext "subjectAltName=DNS:vamk.net,IP:10.0.3.110"
nginx -t && systemctl reload nginx
```
Check from any computer: the output must contain `DNS:vamk.net`.
```bash
openssl s_client -connect vamk.net:33010 -servername vamk.net </dev/null 2>/dev/null | openssl x509 -noout -ext subjectAltName
```

## Step 2: put the public certificate into the app

Download the *public* certificate (safe to commit, the private key stays on LXC 1):
```bash
openssl s_client -connect vamk.net:33010 -servername vamk.net </dev/null 2>/dev/null \
  | openssl x509 -outform PEM > android/app/src/main/res/raw/companybrain.crt
```
(create the folder `res/raw` if it does not exist). **If the certificate on LXC 1 is ever regenerated, repeat this step.**

## Step 3: network security config

`android/app/src/main/res/xml/network_security_config.xml`:
```xml
<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
    <domain-config cleartextTrafficPermitted="false">
        <domain includeSubdomains="false">vamk.net</domain>
        <trust-anchors>
            <certificates src="@raw/companybrain" />
            <certificates src="system" />
        </trust-anchors>
    </domain-config>
</network-security-config>
```
`AndroidManifest.xml`: add one attribute to `<application>` (the `INTERNET` permission is already there):
```xml
<application
    android:networkSecurityConfig="@xml/network_security_config"
    ... >
```

## Step 4: remove `trustAllCertificates` from `FetchData.java`

`HttpsURLConnection` uses the network security config automatically, so the code gets *smaller*:
1. Delete the two calls:
   ```java
   if (connection instanceof HttpsURLConnection) {
       trustAllCertificates((HttpsURLConnection) connection);
   }
   ```
2. Delete the method `private static void trustAllCertificates(HttpsURLConnection connection)`.
3. Delete the now unused imports: `SSLContext`, `TrustManager`, `X509TrustManager`, `X509Certificate`,
   `HostnameVerifier`, `SSLSession` (and `HttpsURLConnection` if nothing else uses it).

Rebuild and test: customers, a laptop (LT-1042), tickets, guides and the agreement PDF must still load.

## Troubleshooting

| Error (Logcat) | Cause | Fix |
|---|---|---|
| `Trust anchor for certification path not found` | The app does not trust the certificate | Step 2 + 3: `res/raw/companybrain.crt`, and `networkSecurityConfig` in the manifest |
| `Hostname vamk.net not verified` | The certificate has no `vamk.net` in its SAN | Step 1, then step 2 again with the new certificate |
| `CLEARTEXT communication ... not permitted` | The URL starts with `http://` | Use `https://vamk.net:33010` |
| HTTP 401 | API key missing or wrong | Set the Android key in the app |
| HTTP 503 | Database temporarily unavailable | Show "try again" |

**Order matters:** do step 1 first. As long as the certificate has no SAN, steps 2–4 cannot work, and the app needs
`trustAllCertificates` to connect at all. Until then, it is a known limitation (see [demo.md](demo.md)).

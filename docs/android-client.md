# Android client: connecting to the Company Brain API

How the Android app (Java, `com.emberisland.companybrain`, minSdk 26) talks to the backend over HTTPS
with our self-signed certificate and an API key. Endpoints and JSON fields: [api.md](api.md).

| What | Value |
|---|---|
| Base URL | `https://vamk.net:33010` (Nginx on LXC 1 → backend on LXC 2) |
| API key | header `X-API-Key: <android key>`. You get the key privately from the backend owner, **never in Git**. |
| Try requests in a browser | `https://vamk.net:33010/docs` → **Authorize** → paste the key |

Five steps: internet permission, trust our certificate, API key from `local.properties`, an HTTP client, then the screens.

---

## 1. Permission and network security config

`app/src/main/AndroidManifest.xml`:
```xml
<manifest ...>
    <uses-permission android:name="android.permission.INTERNET" />

    <application
        android:networkSecurityConfig="@xml/network_security_config"
        ... >
```

## 2. Trust our self-signed certificate

Android does not trust a self-signed certificate by default, so we tell it to trust **our** certificate, but only for `vamk.net`.

1. Copy [`deploy/certs/companybrain.crt`](../deploy/certs/companybrain.crt) to `app/src/main/res/raw/companybrain.crt`.
   This is the *public* certificate, so it is safe in Git. The private key stays on LXC 1.
2. Create `app/src/main/res/xml/network_security_config.xml`:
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

> The certificate must contain `vamk.net` in its *subjectAltName*. Otherwise the connection fails with
> `Hostname vamk.net not verified`, even when the certificate is trusted (see [deployment.md](deployment.md#lxc-1-nginx)).

## 3. API key from `local.properties` (not in Git)

`local.properties` is git-ignored, so each developer puts the key there:
```properties
companybrain.apiKey=PASTE-THE-ANDROID-KEY-HERE
```

`app/build.gradle.kts`: read it into `BuildConfig`:
```kotlin
import java.util.Properties

val localProps = Properties().apply {
    val file = rootProject.file("local.properties")
    if (file.exists()) file.inputStream().use { load(it) }
}

android {
    buildFeatures { buildConfig = true }

    defaultConfig {
        // ...existing settings...
        buildConfigField("String", "API_BASE_URL", "\"https://vamk.net:33010\"")
        buildConfigField("String", "API_KEY", "\"${localProps.getProperty("companybrain.apiKey", "")}\"")
    }
}
```

## 4. HTTP client (OkHttp)

`gradle/libs.versions.toml`:
```toml
[versions]
okhttp = "4.12.0"

[libraries]
okhttp = { group = "com.squareup.okhttp3", name = "okhttp", version.ref = "okhttp" }
```
`app/build.gradle.kts` → `dependencies { implementation(libs.okhttp) }`

JSON is parsed with `org.json`, which is built into Android (no extra library).

`app/src/main/java/com/emberisland/companybrain/api/ApiClient.java`:
```java
package com.emberisland.companybrain.api;

import android.os.Handler;
import android.os.Looper;

import com.emberisland.companybrain.BuildConfig;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;
import okhttp3.ResponseBody;

/** Calls the Company Brain API off the main thread and delivers results on the main thread. */
public final class ApiClient {

    public interface Callback<T> {
        void onSuccess(T result);
        void onError(ApiException error);
    }

    /** status: HTTP status code, 0 = no connection, -1 = unexpected response. */
    public static final class ApiException extends Exception {
        public final int status;
        ApiException(int status, String message) { super(message); this.status = status; }
    }

    private interface Parser<T> { T parse(String body) throws JSONException; }

    private static final ApiClient INSTANCE = new ApiClient();
    public static ApiClient get() { return INSTANCE; }

    private final OkHttpClient http = new OkHttpClient.Builder()
            // every request gets the API key header
            .addInterceptor(chain -> chain.proceed(chain.request().newBuilder()
                    .header("X-API-Key", BuildConfig.API_KEY)
                    .build()))
            .build();
    private final ExecutorService executor = Executors.newFixedThreadPool(2);
    private final Handler mainThread = new Handler(Looper.getMainLooper());

    private ApiClient() { }

    /** e.g. getObject("/api/devices/LT-1042", cb) */
    public void getObject(String path, Callback<JSONObject> cb) { get(path, JSONObject::new, cb); }

    /** e.g. getArray("/api/customers?q=west", cb) */
    public void getArray(String path, Callback<JSONArray> cb) { get(path, JSONArray::new, cb); }

    /** Downloads a PDF (pdf_url from an agreement) into `target`. */
    public void downloadPdf(String path, File target, Callback<File> cb) {
        executor.execute(() -> {
            try (Response res = http.newCall(request(path)).execute()) {
                ResponseBody body = res.body();
                if (!res.isSuccessful() || body == null) {
                    fail(cb, error(res.code(), body == null ? "" : body.string()));
                    return;
                }
                File dir = target.getParentFile();
                if (dir != null) dir.mkdirs();
                try (InputStream in = body.byteStream(); OutputStream out = new FileOutputStream(target)) {
                    byte[] buffer = new byte[8192];
                    int n;
                    while ((n = in.read(buffer)) != -1) out.write(buffer, 0, n);
                }
                mainThread.post(() -> cb.onSuccess(target));
            } catch (IOException e) {
                fail(cb, new ApiException(0, "No connection: " + e.getMessage()));
            }
        });
    }

    private <T> void get(String path, Parser<T> parser, Callback<T> cb) {
        executor.execute(() -> {
            try (Response res = http.newCall(request(path)).execute()) {
                ResponseBody body = res.body();
                String text = body == null ? "" : body.string();
                if (!res.isSuccessful()) {
                    fail(cb, error(res.code(), text));
                    return;
                }
                T result = parser.parse(text);
                mainThread.post(() -> cb.onSuccess(result));
            } catch (IOException e) {
                fail(cb, new ApiException(0, "No connection: " + e.getMessage()));
            } catch (JSONException e) {
                fail(cb, new ApiException(-1, "Unexpected response: " + e.getMessage()));
            }
        });
    }

    private static Request request(String path) {
        return new Request.Builder().url(BuildConfig.API_BASE_URL + path).build();
    }

    /** Turns an error response into a message for the user. The API always sends {"detail": ...}. */
    private static ApiException error(int status, String body) {
        String detail = "";
        try {
            Object d = new JSONObject(body).opt("detail");
            if (d instanceof String) detail = (String) d;
        } catch (JSONException ignored) { }
        switch (status) {
            case 401: return new ApiException(status, "Wrong or missing API key");
            case 404: return new ApiException(status, detail.isEmpty() ? "Not found" : detail);
            case 503: return new ApiException(status, "Database unavailable, try again in a moment");
            default:  return new ApiException(status, "Server error " + status + (detail.isEmpty() ? "" : ": " + detail));
        }
    }

    private <T> void fail(Callback<T> cb, ApiException e) { mainThread.post(() -> cb.onError(e)); }
}
```

## 5. Using it in a screen

**Laptop lookup** (the LT-1042 scenario). Always encode IDs and search text with `Uri.encode`:
```java
String id = deviceIdInput.getText().toString().trim();
ApiClient.get().getObject("/api/devices/" + Uri.encode(id), new ApiClient.Callback<JSONObject>() {
    @Override public void onSuccess(JSONObject device) {
        JSONObject customer = device.optJSONObject("customer");
        titleView.setText(device.optString("device_id") + " · " + device.optString("model"));
        ownerView.setText(customer == null ? "" : customer.optString("organisation_name"));
        JSONArray agreements = device.optJSONArray("current_agreements");   // usually exactly one
        JSONArray tickets = device.optJSONArray("tickets");                  // newest first
        // ...fill the lists...
    }
    @Override public void onError(ApiClient.ApiException e) {
        Toast.makeText(MainActivity.this, e.getMessage(), Toast.LENGTH_LONG).show();
    }
});
```
For the demo, the scenario date can be fixed with `?on=2026-11-20`, e.g. `"/api/devices/LT-1042?on=2026-11-20"`.

**Open an agreement PDF**: download it with the key, then open it with a PDF viewer through a `FileProvider`.

Manifest, inside `<application>`:
```xml
<provider
    android:name="androidx.core.content.FileProvider"
    android:authorities="${applicationId}.files"
    android:exported="false"
    android:grantUriPermissions="true">
    <meta-data
        android:name="android.support.FILE_PROVIDER_PATHS"
        android:resource="@xml/file_paths" />
</provider>
```
`res/xml/file_paths.xml`:
```xml
<?xml version="1.0" encoding="utf-8"?>
<paths>
    <cache-path name="pdf" path="pdf/" />
</paths>
```
Code (`agreement` is one object from `agreements` / `current_agreements`):
```java
File pdf = new File(getCacheDir(), "pdf/" + agreement.optString("agreement_id") + ".pdf");
ApiClient.get().downloadPdf(agreement.optString("pdf_url"), pdf, new ApiClient.Callback<File>() {
    @Override public void onSuccess(File file) {
        Uri uri = FileProvider.getUriForFile(MainActivity.this, getPackageName() + ".files", file);
        Intent intent = new Intent(Intent.ACTION_VIEW)
                .setDataAndType(uri, "application/pdf")
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        startActivity(Intent.createChooser(intent, "Open agreement"));
    }
    @Override public void onError(ApiClient.ApiException e) {
        Toast.makeText(MainActivity.this, e.getMessage(), Toast.LENGTH_LONG).show();
    }
});
```
> An emulator image may have no PDF app. Install one, or show the file inside the app with `android.graphics.pdf.PdfRenderer`.

**Show a guide**: `content_html` is ready-made, safe HTML. Links to other guides look like `/guides/GUIDE-103`:
```java
webView.setWebViewClient(new WebViewClient() {
    @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
        Uri url = request.getUrl();
        String path = url.getPath();
        if (path != null && path.startsWith("/guides/")) {
            openGuide(url.getLastPathSegment());   // calls GET /api/guides/{id} again
            return true;
        }
        return false;
    }
});

void showGuide(JSONObject guide) {
    titleView.setText(guide.optString("title") + "  v" + guide.optString("version"));
    webView.loadDataWithBaseURL(BuildConfig.API_BASE_URL, guide.optString("content_html"),
            "text/html", "utf-8", null);
}
```

---

## Troubleshooting

| Error (Logcat) | Cause | Fix |
|---|---|---|
| `Trust anchor for certification path not found` | Android does not trust the certificate | Step 2: `res/raw/companybrain.crt` and `networkSecurityConfig` in the manifest |
| `Hostname vamk.net not verified` | The certificate has no `vamk.net` in subjectAltName | Regenerate the certificate on LXC 1 (deployment.md) and copy the new `.crt` into `res/raw` |
| `CLEARTEXT communication ... not permitted` | The URL starts with `http://` | Use `https://vamk.net:33010` |
| `java.net.UnknownHostException` | No internet, or `INTERNET` permission missing | Step 1, and check the emulator's network |
| `NetworkOnMainThreadException` | Network call on the UI thread | Use `ApiClient` (it runs calls on a background thread) |
| HTTP 401 | Key missing or wrong | `companybrain.apiKey` in `local.properties`, then **Rebuild** (BuildConfig is generated at build time) |
| HTTP 503 | Database temporarily unavailable | Show "try again" |

**Against a local backend** (optional, during development): the emulator reaches your computer at `http://10.0.2.2:8000`.
That is plain HTTP, so allow it for that host only, in a debug build:
`<domain-config cleartextTrafficPermitted="true"><domain includeSubdomains="false">10.0.2.2</domain></domain-config>`.

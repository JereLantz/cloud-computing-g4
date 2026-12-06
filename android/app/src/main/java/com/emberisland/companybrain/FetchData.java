package com.emberisland.companybrain;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;

import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLContext;
import javax.net.ssl.TrustManager;
import javax.net.ssl.X509TrustManager;
import java.security.cert.X509Certificate;
import javax.net.ssl.HostnameVerifier;
import javax.net.ssl.SSLSession;

public class FetchData {
    private static String API_KEY;
    private final static String BASE_URL = "https://vamk.net:33010";
    private final static String CUSTOMERS_ENDPOINT = "/api/customers";
    private final static String DEVICES_ENDPOINT = "/api/devices";
    private final static String TICKETS_ENDPOINT = "/api/tickets";

    public static void setApiKey(String apiKey){
        API_KEY = apiKey;
    }

    public static String getApiKey() {
        return API_KEY;
    }

    public static ArrayList<Customer> fetchCustomers() throws Exception {
        String jsonResponse = makeGetRequest(CUSTOMERS_ENDPOINT);
        JSONArray jsonArray = new JSONArray(jsonResponse);
        ArrayList<Customer> customers = new ArrayList<>();

        for (int i = 0; i < jsonArray.length(); i++) {
            JSONObject obj = jsonArray.getJSONObject(i);
            String customerId = obj.optString("customer_id", "");
            String organisationName = obj.optString("organisation_name", obj.optString("organisationName", ""));
            String email = obj.optString("support_email", "");
            String site = obj.optString("site", "");

            customers.add(new Customer(customerId, organisationName, email, site));
        }
        return customers;
    }

    public static ArrayList<Device> fetchDevices() throws Exception {
        String jsonResponse = makeGetRequest(DEVICES_ENDPOINT);
        JSONArray jsonArray = new JSONArray(jsonResponse);
        ArrayList<Device> devices = new ArrayList<>();

        for (int i = 0; i < jsonArray.length(); i++) {
            JSONObject obj = jsonArray.getJSONObject(i);
            String deviceId = obj.optString("device_id","");
            String customerId = obj.optString("customer_id", "");
            String manufacturer = obj.optString("manufacturer","");
            String model = obj.optString("model", "");
            String serialNumber = obj.optString("serial_number", "");
            String operatingSystem = obj.optString("operating_system", "");
            String site = obj.optString("site", "");
            String status = obj.optString("status", "");

            devices.add(new Device(deviceId, customerId, manufacturer, model, serialNumber, operatingSystem, site, status));
        }
        return devices;
    }

    public static ArrayList<Ticket> fetchTickets() throws Exception {
        String jsonResponse = makeGetRequest(TICKETS_ENDPOINT);
        JSONArray jsonArray = new JSONArray(jsonResponse);
        ArrayList<Ticket> tickets = new ArrayList<>();

        for (int i = 0; i < jsonArray.length(); i++) {
            JSONObject obj = jsonArray.getJSONObject(i);
            String ticketId = obj.optString("ticket_id", obj.optString("id", ""));
            String customerId = obj.optString("customer_id", obj.optString("customerID", ""));
            String deviceId = obj.optString("device_id", obj.optString("deviceID", ""));
            String openedAt = obj.optString("opened_at", obj.optString("openedAt", ""));
            String title = obj.optString("title", "");
            String description = obj.optString("description", "");
            String status = obj.optString("status", "");
            String resolution = obj.optString("resolution", "");

            tickets.add(new Ticket(ticketId, customerId, deviceId, openedAt, title, description, status, resolution));
        }
        return tickets;
    }

    private static String makeGetRequest(String endpoint) throws Exception {
        URL url = new URL(BASE_URL + endpoint);
        HttpURLConnection connection = (HttpURLConnection) url.openConnection();
        if (connection instanceof HttpsURLConnection) {
            trustAllCertificates((HttpsURLConnection) connection);
        }
        try {
            connection.setRequestMethod("GET");
            connection.setRequestProperty("Accept", "application/json");
            if (API_KEY == null || API_KEY.isEmpty()) {
                throw new Exception("API key not set");
            }
            connection.setRequestProperty("X-api-key", API_KEY);

            int responseCode = connection.getResponseCode();
            if (responseCode != HttpURLConnection.HTTP_OK) {
                throw new Exception("HTTP error code: " + responseCode);
            }

            BufferedReader reader = new BufferedReader(new InputStreamReader(connection.getInputStream()));
            StringBuilder response = new StringBuilder();
            String line;
            while ((line = reader.readLine()) != null) {
                response.append(line);
            }
            reader.close();
            return response.toString();
        } finally {
            connection.disconnect();
        }
    }

    private static void trustAllCertificates(HttpsURLConnection connection) throws Exception {
        TrustManager[] trustAllCerts = new TrustManager[]{
                new X509TrustManager() {
                    public X509Certificate[] getAcceptedIssuers() {
                        return null;
                    }
                    public void checkClientTrusted(X509Certificate[] certs, String authType) {
                    }
                    public void checkServerTrusted(X509Certificate[] certs, String authType) {
                    }
                }
        };

        SSLContext sc = SSLContext.getInstance("TLS");
        sc.init(null, trustAllCerts, new java.security.SecureRandom());
        connection.setSSLSocketFactory(sc.getSocketFactory());
        connection.setHostnameVerifier(new HostnameVerifier() {
            public boolean verify(String hostname, SSLSession session) {
                return true;
            }
        });
    }
}

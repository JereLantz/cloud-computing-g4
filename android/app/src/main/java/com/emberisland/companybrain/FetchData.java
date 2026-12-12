package com.emberisland.companybrain;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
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
    private final static String GUIDES_ENDPOINT = "/api/guides";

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

    public static DetailedCustomer fetchCustomerDetails(String customerId) throws Exception {
        String jsonResponse = makeGetRequest(CUSTOMERS_ENDPOINT + "/" + customerId);
        JSONObject obj = new JSONObject(jsonResponse);

        String custId = obj.optString("customer_id", customerId);
        String organisationName = obj.optString("organisation_name", obj.optString("organisationName", ""));
        String email = obj.optString("support_email", "");
        String site = obj.optString("site", "");

        ArrayList<Device> devices = new ArrayList<>();
        JSONArray devicesArray = obj.optJSONArray("devices");
        if (devicesArray != null) {
            for (int i = 0; i < devicesArray.length(); i++) {
                JSONObject devObj = devicesArray.getJSONObject(i);
                String deviceId = devObj.optString("device_id", devObj.optString("id", ""));
                String devCustomerId = devObj.optString("customer_id", devObj.optString("customerID", ""));
                String manufacturer = devObj.optString("manufacturer", "");
                String model = devObj.optString("model", "");
                String serialNumber = devObj.optString("serial_number", "");
                String operatingSystem = devObj.optString("operating_system", "");
                String devSite = devObj.optString("site", "");
                String status = devObj.optString("status", "");

                devices.add(new Device(deviceId, devCustomerId, manufacturer, model, serialNumber, operatingSystem, devSite, status));
            }
        }

        ArrayList<AgreementMetadata> agreements = new ArrayList<>();
        JSONArray agreementsArray = obj.optJSONArray("agreements");
        if (agreementsArray == null) {
            agreementsArray = obj.optJSONArray("current_agreements");
        }
        if (agreementsArray != null) {
            for (int i = 0; i < agreementsArray.length(); i++) {
                JSONObject agrObj = agreementsArray.getJSONObject(i);
                String agreementId = agrObj.optString("agreement_id", "");
                String agrCustomerId = agrObj.optString("customer_id", "");
                String title = agrObj.optString("title", "");
                String supportPlan = agrObj.optString("support_plan", "");
                String validFrom = agrObj.optString("valid_from", "");
                String validUntil = agrObj.optString("valid_until", "");
                String agrState = agrObj.optString("state", "");
                String pdfUrl = agrObj.optString("pdf_url", "");

                agreements.add(new AgreementMetadata(agreementId, agrCustomerId, title, supportPlan, validFrom, validUntil, agrState, pdfUrl));
            }
        }

        ArrayList<Ticket> tickets = new ArrayList<>();
        JSONArray ticketsArray = obj.optJSONArray("tickets");
        if (ticketsArray != null) {
            for (int i = 0; i < ticketsArray.length(); i++) {
                JSONObject ticketObj = ticketsArray.getJSONObject(i);
                String ticketId = ticketObj.optString("ticket_id", ticketObj.optString("id", ""));
                String ticketCustId = ticketObj.optString("customer_id", ticketObj.optString("customerID", ""));
                String ticketDevId = ticketObj.optString("device_id", ticketObj.optString("deviceID", ""));
                String openedAt = ticketObj.optString("opened_at", ticketObj.optString("openedAt", ""));
                String title = ticketObj.optString("title", "");
                String description = ticketObj.optString("description", "");
                String ticketStatus = ticketObj.optString("status", "");
                String resolution = ticketObj.optString("resolution", "");

                tickets.add(new Ticket(ticketId, ticketCustId, ticketDevId, openedAt, title, description, ticketStatus, resolution));
            }
        }

        return new DetailedCustomer(custId, organisationName, email, site, devices, agreements, tickets);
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

    public static ArrayList<Device> fetchDevicesWithQuery(String query) throws Exception {
        String jsonResponse = makeGetRequest(DEVICES_ENDPOINT + "?q=" + query);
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

    public static DetailedDevice fetchDetailedDevice(String deviceId) throws Exception {
        String jsonResponse = makeGetRequest(DEVICES_ENDPOINT + "/" + deviceId);
        JSONObject obj = new JSONObject(jsonResponse);

        String devId = obj.optString("device_id", obj.optString("id", ""));
        String customerId = obj.optString("customer_id", "");
        String manufacturer = obj.optString("manufacturer", "");
        String model = obj.optString("model", "");
        String serialNumber = obj.optString("serial_number", "");
        String operatingSystem = obj.optString("operating_system", "");
        String site = obj.optString("site", "");
        String status = obj.optString("status", "");

        Customer customer = null;
        JSONObject customerObj = obj.optJSONObject("customer");
        if (customerObj != null) {
            String custId = customerObj.optString("customer_id", "");
            String orgName = customerObj.optString("organisation_name", customerObj.optString("organisationName", ""));
            String email = customerObj.optString("support_email", "");
            String custSite = customerObj.optString("site", "");
            customer = new Customer(custId, orgName, email, custSite);
        }

        ArrayList<AgreementMetadata> agreements = new ArrayList<>();
        JSONArray agreementsArray = obj.optJSONArray("current_agreements");
        if (agreementsArray == null) {
            agreementsArray = obj.optJSONArray("agreements");
        }
        if (agreementsArray != null) {
            for (int i = 0; i < agreementsArray.length(); i++) {
                JSONObject agrObj = agreementsArray.getJSONObject(i);
                String agreementId = agrObj.optString("agreement_id", "");
                String agrCustomerId = agrObj.optString("customer_id", "");
                String title = agrObj.optString("title", "");
                String supportPlan = agrObj.optString("support_plan", "");
                String validFrom = agrObj.optString("valid_from", "");
                String validUntil = agrObj.optString("valid_until", "");
                String agrState = agrObj.optString("state", "");
                String pdfUrl = agrObj.optString("pdf_url", "");

                agreements.add(new AgreementMetadata(agreementId, agrCustomerId, title, supportPlan, validFrom, validUntil, agrState, pdfUrl));
            }
        }

        ArrayList<Ticket> tickets = new ArrayList<>();
        JSONArray ticketsArray = obj.optJSONArray("tickets");
        if (ticketsArray != null) {
            for (int i = 0; i < ticketsArray.length(); i++) {
                JSONObject ticketObj = ticketsArray.getJSONObject(i);
                String ticketId = ticketObj.optString("ticket_id", ticketObj.optString("id", ""));
                String ticketCustId = ticketObj.optString("customer_id", ticketObj.optString("customerID", ""));
                String ticketDevId = ticketObj.optString("device_id", ticketObj.optString("deviceID", ""));
                String openedAt = ticketObj.optString("opened_at", ticketObj.optString("openedAt", ""));
                String title = ticketObj.optString("title", "");
                String description = ticketObj.optString("description", "");
                String ticketStatus = ticketObj.optString("status", "");
                String resolution = ticketObj.optString("resolution", "");

                tickets.add(new Ticket(ticketId, ticketCustId, ticketDevId, openedAt, title, description, ticketStatus, resolution));
            }
        }

        return new DetailedDevice(devId, customerId, manufacturer, model, serialNumber, operatingSystem, site, status, customer, tickets, agreements);
    }
    public static ArrayList<Guide> fetchGuides(String query) throws Exception {
        if(query.trim().isEmpty()){
            return fetchGuides();
        }
        return fetchGuidesData(GUIDES_ENDPOINT + "?q=" + query);
    }
    public static ArrayList<Guide> fetchGuides() throws Exception {
        return fetchGuidesData(GUIDES_ENDPOINT);
    }

    private static ArrayList<Guide> fetchGuidesData(String endpoint) throws Exception {
        String jsonResponse = makeGetRequest(endpoint);
        JSONArray jsonArray = new JSONArray(jsonResponse);
        ArrayList<Guide> guides = new ArrayList<>();

        for (int i = 0; i < jsonArray.length(); i++) {
            JSONObject obj = jsonArray.getJSONObject(i);
            String guideId = obj.optString("guide_id", obj.optString("id", ""));
            String version = obj.optString("version", "");
            String title = obj.optString("title", "");
            String status = obj.optString("status", "");
            String effectiveFrom = obj.optString("effective_from", "");
            String effectiveUntil = obj.isNull("effective_until") ? null : obj.optString("effective_until", "");
            String snippet = obj.optString("snippet", "");
            double rank = obj.optDouble("rank", 0.0);

            guides.add(new Guide(guideId, version, title, status, effectiveFrom, effectiveUntil, snippet, rank));
        }
        return guides;
    }

    public static DetailedGuide fetchDetailedGuide(String guideID) throws Exception {
        String jsonResponse = makeGetRequest(GUIDES_ENDPOINT + "/" + guideID);
        JSONObject obj = new JSONObject(jsonResponse);

        String guideId = obj.optString("guide_id", obj.optString("id", ""));
        String version = obj.optString("version", "");
        String title = obj.optString("title", "");
        String status = obj.optString("status", "");
        String effectiveFrom = obj.optString("effective_from", "");
        String effectiveUntil = obj.isNull("effective_until") ? null : obj.optString("effective_until", "");
        String snippet = obj.isNull("snippet") ? null : obj.optString("snippet", "");
        double rank = obj.optDouble("rank", 0.0);

        String updatedOn = obj.isNull("updated_on") ? null : obj.optString("updated_on", "");
        String contentMarkdown = obj.optString("content_markdown", "");
        String contentHtml = obj.optString("content_html", "");

        ArrayList<SimpleGuide> linkedGuides = new ArrayList<>();
        JSONArray linkedArray = obj.optJSONArray("linked_guides");
        if (linkedArray != null) {
            for (int i = 0; i < linkedArray.length(); i++) {
                JSONObject item = linkedArray.getJSONObject(i);
                String linkedGuideId = item.optString("guide_id", item.optString("id", ""));
                String linkedTitle = item.optString("title", "");
                String linkedHref = item.optString("href", "");
                linkedGuides.add(new SimpleGuide(linkedGuideId, linkedTitle, linkedHref));
            }
        }

        return new DetailedGuide(guideId, version, title, status, effectiveFrom, effectiveUntil, snippet, rank, updatedOn, contentMarkdown, contentHtml, linkedGuides);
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

    public static void downloadPdf(String pdfEndpointOrUrl, File outputFile) throws Exception {
        String fullUrl = pdfEndpointOrUrl.startsWith("http") ? pdfEndpointOrUrl : BASE_URL + pdfEndpointOrUrl;
        URL url = new URL(fullUrl);
        HttpURLConnection connection = (HttpURLConnection) url.openConnection();
        if (connection instanceof HttpsURLConnection) {
            trustAllCertificates((HttpsURLConnection) connection);
        }
        try {
            connection.setRequestMethod("GET");
            if (API_KEY == null || API_KEY.isEmpty()) {
                throw new Exception("API key not set");
            }
            connection.setRequestProperty("X-api-key", API_KEY);

            int responseCode = connection.getResponseCode();
            if (responseCode != HttpURLConnection.HTTP_OK) {
                throw new Exception("HTTP error code: " + responseCode);
            }

            try (InputStream inputStream = connection.getInputStream();
                 FileOutputStream outputStream = new FileOutputStream(outputFile)) {
                byte[] buffer = new byte[4096];
                int bytesRead;
                while ((bytesRead = inputStream.read(buffer)) != -1) {
                    outputStream.write(buffer, 0, bytesRead);
                }
            }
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

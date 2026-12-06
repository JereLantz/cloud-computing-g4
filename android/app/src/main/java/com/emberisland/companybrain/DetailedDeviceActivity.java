package com.emberisland.companybrain;

import android.os.Bundle;
import android.widget.Button;
import android.widget.TextView;

import androidx.activity.EdgeToEdge;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;

public class DetailedDeviceActivity extends AppCompatActivity {

    private TextView txtDeviceDetailsStatus;
    private TextView txtDeviceContent;
    private Button btnBack;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        setContentView(R.layout.activity_detailed_device);

        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main), (v, insets) -> {
            Insets systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom);
            return insets;
        });

        txtDeviceDetailsStatus = findViewById(R.id.txtDeviceDetailsStatus);
        txtDeviceContent = findViewById(R.id.txtDeviceContent);
        btnBack = findViewById(R.id.btnBack);

        btnBack.setOnClickListener(v -> finish());

        String deviceId = getIntent().getStringExtra("device_id");
        if (deviceId == null || deviceId.isEmpty()) {
            txtDeviceDetailsStatus.setText("Error: No device ID provided.");
            return;
        }

        fetchAndDisplayDevice(deviceId);
    }

    private void fetchAndDisplayDevice(String deviceId) {
        txtDeviceDetailsStatus.setText("Fetching device details...");

        new Thread(() -> {
            try {
                DetailedDevice device = FetchData.fetchDetailedDevice(deviceId);

                StringBuilder sb = new StringBuilder();
                sb.append("Device ID: ").append(device.getId()).append("\n");
                sb.append("Manufacturer: ").append(device.getManufacturer()).append("\n");
                sb.append("Model: ").append(device.getModel()).append("\n");
                sb.append("Serial Number: ").append(device.getSerialNumber()).append("\n");
                sb.append("Operating System: ").append(device.getOperatingSystem()).append("\n");
                sb.append("Site: ").append(device.getSite()).append("\n");
                sb.append("Status: ").append(device.getStatus()).append("\n\n");

                if (device.getCustomer() != null) {
                    Customer c = device.getCustomer();
                    sb.append("--- Customer ---\n");
                    sb.append("Organisation: ").append(c.getOrganisationName()).append("\n");
                    sb.append("Customer ID: ").append(c.getCustomerId()).append("\n");
                    sb.append("Support Email: ").append(c.getEmail()).append("\n");
                    sb.append("Site: ").append(c.getSite()).append("\n\n");
                }

                if (device.getAgreements() != null && !device.getAgreements().isEmpty()) {
                    sb.append("--- Agreements ---\n");
                    for (AgreementMetadata agr : device.getAgreements()) {
                        sb.append("Agreement ID: ").append(agr.getAgreementId()).append("\n");
                        sb.append("Title: ").append(agr.getTitle()).append("\n");
                        sb.append("Support Plan: ").append(agr.getSupportPlan()).append("\n");
                        sb.append("Valid: ").append(agr.getValidFrom()).append(" to ").append(agr.getValidUntil()).append("\n");
                        sb.append("State: ").append(agr.getState()).append("\n\n");
                    }
                }

                if (device.getTickets() != null && !device.getTickets().isEmpty()) {
                    sb.append("--- Tickets ---\n");
                    for (Ticket t : device.getTickets()) {
                        sb.append("Ticket ID: ").append(t.getId()).append("\n");
                        sb.append("Title: ").append(t.getTitle()).append("\n");
                        sb.append("Status: ").append(t.getStatus()).append("\n");
                        sb.append("Opened: ").append(t.getOpenedAt()).append("\n");
                        if (t.getResolution() != null && !t.getResolution().isEmpty()) {
                            sb.append("Resolution: ").append(t.getResolution()).append("\n");
                        }
                        sb.append("\n");
                    }
                }

                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) return;
                    txtDeviceDetailsStatus.setText("");
                    txtDeviceContent.setText(sb.toString());
                });

            } catch (Exception e) {
                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) return;
                    txtDeviceDetailsStatus.setText("Failed to fetch device details: " + e.getMessage());
                });
            }
        }).start();
    }
}

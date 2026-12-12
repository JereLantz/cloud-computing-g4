package com.emberisland.companybrain;

import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import androidx.activity.EdgeToEdge;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.FileProvider;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;

import java.io.File;
import java.util.ArrayList;

public class DetailedCustomerActivity extends AppCompatActivity {

    private TextView txtCustomerTitleHeader;
    private TextView txtCustomerDetailsStatus;
    private TextView txtCustomerBasicInfo;
    private TextView lblAgreementsHeader;
    private LinearLayout containerAgreements;
    private TextView lblDevicesHeader;
    private LinearLayout containerDevices;
    private TextView lblTicketsHeader;
    private LinearLayout containerTickets;
    private Button btnBack;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        setContentView(R.layout.activity_detailed_customer);

        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main), (v, insets) -> {
            Insets systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom);
            return insets;
        });

        txtCustomerTitleHeader = findViewById(R.id.txtCustomerTitleHeader);
        txtCustomerDetailsStatus = findViewById(R.id.txtCustomerDetailsStatus);
        txtCustomerBasicInfo = findViewById(R.id.txtCustomerBasicInfo);
        lblAgreementsHeader = findViewById(R.id.lblAgreementsHeader);
        containerAgreements = findViewById(R.id.containerAgreements);
        lblDevicesHeader = findViewById(R.id.lblDevicesHeader);
        containerDevices = findViewById(R.id.containerDevices);
        lblTicketsHeader = findViewById(R.id.lblTicketsHeader);
        containerTickets = findViewById(R.id.containerTickets);
        btnBack = findViewById(R.id.btnBack);

        btnBack.setOnClickListener(v -> finish());

        String customerId = getIntent().getStringExtra("customer_id");
        if (customerId == null || customerId.isEmpty()) {
            txtCustomerDetailsStatus.setText("Error: No customer ID provided.");
            return;
        }

        fetchAndDisplayCustomer(customerId);
    }

    private void fetchAndDisplayCustomer(String customerId) {
        txtCustomerDetailsStatus.setText("Fetching customer details...");

        new Thread(() -> {
            try {
                DetailedCustomer customer = FetchData.fetchCustomerDetails(customerId);

                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) return;

                    txtCustomerDetailsStatus.setText("");

                    if (customer.getOrganisationName() != null && !customer.getOrganisationName().isEmpty()) {
                        txtCustomerTitleHeader.setText(customer.getOrganisationName());
                    }

                    StringBuilder basicSb = new StringBuilder();
                    basicSb.append("Customer ID: ").append(customer.getCustomerId()).append("\n");
                    basicSb.append("Organisation: ").append(customer.getOrganisationName()).append("\n");
                    basicSb.append("Support Email: ").append(customer.getEmail()).append("\n");
                    basicSb.append("Site: ").append(customer.getSite());

                    txtCustomerBasicInfo.setText(basicSb.toString());

                    displayAgreements(customer.getAgreements());
                    displayDevices(customer.getDevices());
                    displayTickets(customer.getTickets());
                });

            } catch (Exception e) {
                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) return;
                    txtCustomerDetailsStatus.setText("Failed to fetch customer details: " + e.getMessage());
                });
            }
        }).start();
    }

    private void displayAgreements(ArrayList<AgreementMetadata> agreements) {
        containerAgreements.removeAllViews();
        if (agreements == null || agreements.isEmpty()) {
            lblAgreementsHeader.setVisibility(View.GONE);
            return;
        }

        lblAgreementsHeader.setVisibility(View.VISIBLE);

        for (AgreementMetadata agreement : agreements) {
            LinearLayout card = new LinearLayout(this);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setBackgroundColor(0xFFFFFFFF);
            card.setPadding(24, 24, 24, 24);

            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            );
            lp.setMargins(0, 0, 0, 16);
            card.setLayoutParams(lp);

            TextView txtInfo = new TextView(this);
            txtInfo.setTextColor(0xFF17293D);
            txtInfo.setTextSize(15);

            StringBuilder sb = new StringBuilder();
            sb.append("Agreement ID: ").append(agreement.getAgreementId()).append("\n");
            sb.append("Title: ").append(agreement.getTitle()).append("\n");
            sb.append("Support Plan: ").append(agreement.getSupportPlan()).append("\n");
            sb.append("Valid: ").append(agreement.getValidFrom()).append(" to ").append(agreement.getValidUntil()).append("\n");
            sb.append("State: ").append(agreement.getState());
            txtInfo.setText(sb.toString());

            card.addView(txtInfo);

            if (agreement.getPdfUrl() != null && !agreement.getPdfUrl().isEmpty()) {
                Button btnPdf = new Button(this);
                btnPdf.setText("View PDF Agreement");
                btnPdf.setTextColor(0xFFFFFFFF);
                btnPdf.setBackgroundTintList(android.content.res.ColorStateList.valueOf(0xFFB44926));

                LinearLayout.LayoutParams btnLp = new LinearLayout.LayoutParams(
                        LinearLayout.LayoutParams.MATCH_PARENT,
                        LinearLayout.LayoutParams.WRAP_CONTENT
                );
                btnLp.setMargins(0, 12, 0, 0);
                btnPdf.setLayoutParams(btnLp);

                btnPdf.setOnClickListener(v -> openAgreementPdf(agreement));
                card.addView(btnPdf);
            }

            containerAgreements.addView(card);
        }
    }

    private void openAgreementPdf(AgreementMetadata agreement) {
        Toast.makeText(this, "Downloading PDF...", Toast.LENGTH_SHORT).show();

        new Thread(() -> {
            try {
                String filename = "agreement_" + agreement.getAgreementId() + ".pdf";
                File pdfFile = new File(getCacheDir(), filename);

                FetchData.downloadPdf(agreement.getPdfUrl(), pdfFile);

                Uri pdfUri = FileProvider.getUriForFile(
                        DetailedCustomerActivity.this,
                        getPackageName() + ".fileprovider",
                        pdfFile
                );

                Intent intent = new Intent(Intent.ACTION_VIEW);
                intent.setDataAndType(pdfUri, "application/pdf");
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);

                runOnUiThread(() -> {
                    try {
                        startActivity(intent);
                    } catch (ActivityNotFoundException e) {
                        Toast.makeText(DetailedCustomerActivity.this, "No PDF viewer app found on device.", Toast.LENGTH_LONG).show();
                    }
                });

            } catch (Exception e) {
                runOnUiThread(() -> {
                    Toast.makeText(DetailedCustomerActivity.this, "Failed to download PDF: " + e.getMessage(), Toast.LENGTH_LONG).show();
                });
            }
        }).start();
    }

    private void displayDevices(ArrayList<Device> devices) {
        containerDevices.removeAllViews();
        if (devices == null || devices.isEmpty()) {
            lblDevicesHeader.setVisibility(View.GONE);
            return;
        }

        lblDevicesHeader.setVisibility(View.VISIBLE);

        for (Device device : devices) {
            LinearLayout card = new LinearLayout(this);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setBackgroundColor(0xFFFFFFFF);
            card.setPadding(24, 24, 24, 24);

            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            );
            lp.setMargins(0, 0, 0, 16);
            card.setLayoutParams(lp);

            TextView txtInfo = new TextView(this);
            txtInfo.setTextColor(0xFF17293D);
            txtInfo.setTextSize(15);

            StringBuilder sb = new StringBuilder();
            sb.append("Device ID: ").append(device.getId()).append("\n");
            sb.append("Manufacturer: ").append(device.getManufacturer()).append("\n");
            sb.append("Model: ").append(device.getModel()).append("\n");
            sb.append("Status: ").append(device.getStatus()).append("\n");
            sb.append("Site: ").append(device.getSite());
            txtInfo.setText(sb.toString());

            card.addView(txtInfo);

            card.setOnClickListener(v -> {
                Intent intent = new Intent(DetailedCustomerActivity.this, DetailedDeviceActivity.class);
                intent.putExtra("device_id", device.getId());
                startActivity(intent);
            });

            containerDevices.addView(card);
        }
    }

    private void displayTickets(ArrayList<Ticket> tickets) {
        containerTickets.removeAllViews();
        if (tickets == null || tickets.isEmpty()) {
            lblTicketsHeader.setVisibility(View.GONE);
            return;
        }

        lblTicketsHeader.setVisibility(View.VISIBLE);

        for (Ticket ticket : tickets) {
            LinearLayout card = new LinearLayout(this);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setBackgroundColor(0xFFFFFFFF);
            card.setPadding(24, 24, 24, 24);

            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
            );
            lp.setMargins(0, 0, 0, 16);
            card.setLayoutParams(lp);

            TextView txtInfo = new TextView(this);
            txtInfo.setTextColor(0xFF17293D);
            txtInfo.setTextSize(15);

            StringBuilder sb = new StringBuilder();
            sb.append("Ticket ID: ").append(ticket.getId()).append("\n");
            sb.append("Title: ").append(ticket.getTitle()).append("\n");
            sb.append("Status: ").append(ticket.getStatus()).append("\n");
            sb.append("Opened: ").append(ticket.getOpenedAt());
            if (ticket.getDescription() != null && !ticket.getDescription().isEmpty()) {
                sb.append("\nDescription: ").append(ticket.getDescription());
            }
            if (ticket.getResolution() != null && !ticket.getResolution().isEmpty()) {
                sb.append("\nResolution: ").append(ticket.getResolution());
            }
            txtInfo.setText(sb.toString());

            card.addView(txtInfo);

            containerTickets.addView(card);
        }
    }
}

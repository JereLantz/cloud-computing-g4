package com.emberisland.companybrain;

import android.os.Bundle;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ListView;
import android.widget.TextView;

import androidx.activity.EdgeToEdge;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;

import java.util.ArrayList;
import java.util.Locale;

public class TicketSearchActivity extends AppCompatActivity {

    private EditText ticketFilterInput;
    private TextView txtSearchStatus;
    private ListView listTickets;
    private Button btnApplyFilter;
    private ArrayList<Ticket> displayedTickets = new ArrayList<>();

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        setContentView(R.layout.activity_ticket_search);
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main), (v, insets) -> {
            Insets systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom);
            return insets;
        });

        ticketFilterInput = findViewById(R.id.ticketFilterInput);
        txtSearchStatus = findViewById(R.id.txtSearchStatus);
        listTickets = findViewById(R.id.listTickets);
        btnApplyFilter = findViewById(R.id.btnApplyFilter);

        btnApplyFilter.setOnClickListener(v -> searchTickets());

        findViewById(R.id.btnBack).setOnClickListener(v -> finish());

        searchTickets();
    }

    private void searchTickets() {
        if (FetchData.getApiKey() == null || FetchData.getApiKey().trim().isEmpty()) {
            txtSearchStatus.setText("Please set the API key first.");
            return;
        }

        txtSearchStatus.setText("Fetching tickets...");
        btnApplyFilter.setEnabled(false);
        listTickets.setAdapter(null);
        displayedTickets.clear();

        new Thread(() -> {
            try {
                ArrayList<Ticket> tickets = FetchData.fetchTickets();
                ArrayList<Ticket> filteredTickets = new ArrayList<>();
                ArrayList<String> results = new ArrayList<>();

                String query = ticketFilterInput.getText().toString().trim().toLowerCase(Locale.ROOT);

                for (Ticket ticket : tickets) {
                    boolean matches = query.isEmpty()
                            || (ticket.getTitle() != null && ticket.getTitle().toLowerCase(Locale.ROOT).contains(query))
                            || (ticket.getDescription() != null && ticket.getDescription().toLowerCase(Locale.ROOT).contains(query))
                            || (ticket.getStatus() != null && ticket.getStatus().toLowerCase(Locale.ROOT).contains(query))
                            || (ticket.getId() != null && ticket.getId().toLowerCase(Locale.ROOT).contains(query))
                            || (ticket.getCustomerID() != null && ticket.getCustomerID().toLowerCase(Locale.ROOT).contains(query))
                            || (ticket.getDeviceID() != null && ticket.getDeviceID().toLowerCase(Locale.ROOT).contains(query))
                            || (ticket.getResolution() != null && ticket.getResolution().toLowerCase(Locale.ROOT).contains(query));

                    if (matches) {
                        filteredTickets.add(ticket);
                        StringBuilder sb = new StringBuilder();
                        if (ticket.getTitle() != null && !ticket.getTitle().isEmpty()) {
                            sb.append("Title: ").append(ticket.getTitle());
                        }
                        if (ticket.getId() != null && !ticket.getId().isEmpty()) {
                            if (sb.length() > 0) sb.append("\n");
                            sb.append("ID: ").append(ticket.getId());
                        }
                        if (ticket.getStatus() != null && !ticket.getStatus().isEmpty()) {
                            if (sb.length() > 0) sb.append("\n");
                            sb.append("Status: ").append(ticket.getStatus());
                        }
                        if (ticket.getOpenedAt() != null && !ticket.getOpenedAt().isEmpty()) {
                            if (sb.length() > 0) sb.append("\n");
                            sb.append("Opened at: ").append(ticket.getOpenedAt());
                        }
                        if (ticket.getCustomerID() != null && !ticket.getCustomerID().isEmpty()) {
                            if (sb.length() > 0) sb.append("\n");
                            sb.append("Customer ID: ").append(ticket.getCustomerID());
                        }
                        if (ticket.getDeviceID() != null && !ticket.getDeviceID().isEmpty()) {
                            if (sb.length() > 0) sb.append("\n");
                            sb.append("Device ID: ").append(ticket.getDeviceID());
                        }
                        if (ticket.getDescription() != null && !ticket.getDescription().isEmpty()) {
                            if (sb.length() > 0) sb.append("\n");
                            sb.append("Description: ").append(ticket.getDescription());
                        }
                        if (ticket.getResolution() != null && !ticket.getResolution().isEmpty()) {
                            if (sb.length() > 0) sb.append("\n");
                            sb.append("Resolution: ").append(ticket.getResolution());
                        }
                        results.add(sb.toString().trim());
                    }
                }

                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) {
                        return;
                    }

                    displayedTickets = filteredTickets;

                    ArrayAdapter<String> adapter = new ArrayAdapter<>(
                            this,
                            R.layout.list_item,
                            results
                    );

                    listTickets.setAdapter(adapter);

                    if (results.isEmpty()) {
                        txtSearchStatus.setText("No tickets found.");
                    } else {
                        txtSearchStatus.setText(results.size() + " ticket(s) found.");
                    }

                    btnApplyFilter.setEnabled(true);
                });

            } catch (Exception e) {
                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) {
                        return;
                    }

                    txtSearchStatus.setText("Fetch failed: " + e.getMessage());
                    btnApplyFilter.setEnabled(true);
                });
            }
        }).start();
    }
}

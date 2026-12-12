
package com.emberisland.companybrain;

import android.content.Intent;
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

public class CustomerActivity extends AppCompatActivity {

    private EditText editCustomerSearch;
    private TextView txtSearchStatus;
    private ListView listCustomers;
    private Button btnSearchCustomer;
    private ArrayList<Customer> displayedCustomers = new ArrayList<>();

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        setContentView(R.layout.activity_customer);

        ViewCompat.setOnApplyWindowInsetsListener(
                findViewById(R.id.main), (v, insets) -> {
                    Insets systemBars = insets.getInsets(
                            WindowInsetsCompat.Type.systemBars());
                    v.setPadding(systemBars.left, systemBars.top,
                            systemBars.right, systemBars.bottom);
                    return insets;
                });

        editCustomerSearch = findViewById(R.id.editCustomerSearch);
        txtSearchStatus = findViewById(R.id.txtSearchStatus);
        listCustomers = findViewById(R.id.listCustomers);
        btnSearchCustomer = findViewById(R.id.btnSearchCustomer);

        btnSearchCustomer.setOnClickListener(v -> searchCustomers());

        findViewById(R.id.btnBack).setOnClickListener(v -> finish());

        listCustomers.setOnItemClickListener((parent, view, position, id) -> {
            if (displayedCustomers != null && position >= 0 && position < displayedCustomers.size()) {
                Customer selectedCustomer = displayedCustomers.get(position);
                Intent intent = new Intent(CustomerActivity.this, DetailedCustomerActivity.class);
                intent.putExtra("customer_id", selectedCustomer.getCustomerId());
                startActivity(intent);
            }
        });
    }

    private void searchCustomers() {
        String query = editCustomerSearch.getText()
                .toString().trim().toLowerCase(Locale.ROOT);

        if (FetchData.getApiKey() == null ||
                FetchData.getApiKey().trim().isEmpty()) {
            txtSearchStatus.setText("Please set the API key first.");
            return;
        }

        txtSearchStatus.setText("Searching...");
        btnSearchCustomer.setEnabled(false);
        listCustomers.setAdapter(null);
        displayedCustomers.clear();

        new Thread(() -> {
            try {
                ArrayList<Customer> customers =
                        FetchData.fetchCustomers();

                ArrayList<String> results = new ArrayList<>();
                ArrayList<Customer> matchingCustomers = new ArrayList<>();

                for (Customer customer : customers) {

                    String name = customer.getOrganisationName()
                            .toLowerCase(Locale.ROOT);

                    String id = customer.getCustomerId()
                            .toLowerCase(Locale.ROOT);

                    if (name.contains(query) || id.contains(query)) {
                        matchingCustomers.add(customer);
                        results.add(
                                customer.getOrganisationName()
                                        + "\nID: " + customer.getCustomerId()
                                        + "\nEmail: " + customer.getEmail()
                                        + "\nSite: " + customer.getSite()
                        );
                    }
                }

                runOnUiThread(() -> {

                    if (isFinishing() || isDestroyed()) {
                        return;
                    }

                    displayedCustomers = matchingCustomers;

                    ArrayAdapter<String> adapter =
                            new ArrayAdapter<>(
                                    this,
                                    R.layout.list_item,
                                    results
                            );

                    listCustomers.setAdapter(adapter);

                    if (results.isEmpty()) {
                        txtSearchStatus.setText("No customers found.");
                    } else {
                        txtSearchStatus.setText(
                                results.size() + " customer(s) found."
                        );
                    }

                    btnSearchCustomer.setEnabled(true);
                });

            } catch (Exception e) {

                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) {
                        return;
                    }

                    txtSearchStatus.setText(
                            "Search failed: " + e.getMessage()
                    );

                    btnSearchCustomer.setEnabled(true);
                });
            }

        }).start();
    }
}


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

public class CustomerActivity extends AppCompatActivity {

    private EditText editCustomerSearch;
    private TextView txtSearchStatus;
    private ListView listCustomers;
    private Button btnSearchCustomer;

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
    }

    private void searchCustomers() {

        String query = editCustomerSearch.getText()
                .toString().trim().toLowerCase(Locale.ROOT);

        if (query.isEmpty()) {
            txtSearchStatus.setText("Enter a customer name or ID.");
            return;
        }

        if (FetchData.getApiKey() == null ||
                FetchData.getApiKey().trim().isEmpty()) {
            txtSearchStatus.setText("Please set the API key first.");
            return;
        }

        txtSearchStatus.setText("Searching...");
        btnSearchCustomer.setEnabled(false);
        listCustomers.setAdapter(null);

        new Thread(() -> {
            try {
                ArrayList<Customer> customers =
                        FetchData.fetchCustomers();

                ArrayList<String> results = new ArrayList<>();

                for (Customer customer : customers) {

                    String name = customer.getOrganisationName()
                            .toLowerCase(Locale.ROOT);

                    String id = customer.getCustomerId()
                            .toLowerCase(Locale.ROOT);

                    if (name.contains(query) || id.contains(query)) {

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

                    ArrayAdapter<String> adapter =
                            new ArrayAdapter<>(
                                    this,
                                    android.R.layout.simple_list_item_1,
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

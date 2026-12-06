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

public class LaptopSearchActivity extends AppCompatActivity {

    private EditText laptopIdFilterInput;
    private TextView txtSearchStatus;
    private ListView listCustomers;
    private Button btnApplyFilter;
    private ArrayList<Device> displayedDevices = new ArrayList<>();

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        setContentView(R.layout.activity_laptop_search);
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main), (v, insets) -> {
            Insets systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom);
            return insets;
        });

        laptopIdFilterInput = findViewById(R.id.laptopIdFilterInput);
        txtSearchStatus = findViewById(R.id.txtSearchStatus);
        listCustomers = findViewById(R.id.listCustomers);
        btnApplyFilter = findViewById(R.id.btnApplyFilter);

        btnApplyFilter.setOnClickListener(v -> searchLaptops());

        findViewById(R.id.btnBack).setOnClickListener(v -> finish());

        listCustomers.setOnItemClickListener((parent, view, position, id) -> {
            if (displayedDevices != null && position >= 0 && position < displayedDevices.size()) {
                Device selectedDevice = displayedDevices.get(position);
                Intent intent = new Intent(LaptopSearchActivity.this, DetailedDeviceActivity.class);
                intent.putExtra("device_id", selectedDevice.getId());
                startActivity(intent);
            }
        });

        searchLaptops();
    }

    private void searchLaptops() {
        if (FetchData.getApiKey() == null || FetchData.getApiKey().trim().isEmpty()) {
            txtSearchStatus.setText("Please set the API key first.");
            return;
        }

        String query = laptopIdFilterInput.getText().toString().trim();

        txtSearchStatus.setText("Fetching devices...");
        btnApplyFilter.setEnabled(false);
        listCustomers.setAdapter(null);
        displayedDevices.clear();

        new Thread(() -> {
            try {
                ArrayList<Device> devices;
                if(laptopIdFilterInput.getText().toString().trim().isEmpty()){
                    devices = FetchData.fetchDevices();
                } else {
                    devices = FetchData.fetchDevicesWithQuery(query);
                }
                //ArrayList<Device> devices = FetchData.fetchDevicesWithQuery(query);
                ArrayList<String> results = new ArrayList<>();

                for (Device device : devices) {
                    results.add(
                            "ID: " + device.getId()
                                    + "\nManufacturer: " + device.getManufacturer()
                                    + "\nModel: " + device.getModel()
                                    + "\nStatus: " + device.getStatus()
                                    + "\nSite: " + device.getSite()
                    );
                }

                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) {
                        return;
                    }

                    displayedDevices = devices;

                    ArrayAdapter<String> adapter = new ArrayAdapter<>(
                            this,
                            android.R.layout.simple_list_item_1,
                            results
                    );

                    listCustomers.setAdapter(adapter);

                    if (results.isEmpty()) {
                        txtSearchStatus.setText("No devices found.");
                    } else {
                        txtSearchStatus.setText(results.size() + " device(s) found.");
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

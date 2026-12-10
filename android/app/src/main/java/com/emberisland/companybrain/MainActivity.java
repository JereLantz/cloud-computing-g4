package com.emberisland.companybrain;

import android.content.Intent;
import android.os.Bundle;
import android.util.Log;
import android.widget.Button;

import androidx.activity.EdgeToEdge;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;

import java.util.ArrayList;

public class MainActivity extends AppCompatActivity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        setContentView(R.layout.activity_main);
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main), (v, insets) -> {
            Insets systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom);
            return insets;
        });

        findViewById(R.id.btnApiKeySetup).setOnClickListener(view -> {
            Intent intent = new Intent(MainActivity.this, SetApiKeyActivity.class);
            startActivity(intent);
        });
        findViewById(R.id.btnCustomers).setOnClickListener(view -> {
            Intent intent = new Intent(MainActivity.this, CustomerActivity.class);
            startActivity(intent);
        });
        findViewById(R.id.btnLaptops).setOnClickListener(view -> {
            Intent intent = new Intent(MainActivity.this, LaptopSearchActivity.class);
            startActivity(intent);
        });
        findViewById(R.id.btnGuides).setOnClickListener(view -> {
            Intent intent = new Intent(MainActivity.this, GuideSearchActivity.class);
            startActivity(intent);
        });
        findViewById(R.id.btnTickets).setOnClickListener(view -> {
            Intent intent = new Intent(MainActivity.this, TicketSearchActivity.class);
            startActivity(intent);
        });
    }
}
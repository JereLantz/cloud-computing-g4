package com.emberisland.companybrain;

import android.content.Intent;
import android.os.Bundle;
import android.widget.EditText;
import android.widget.TextView;

import androidx.activity.EdgeToEdge;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;

public class SetApiKeyActivity extends AppCompatActivity {
    private EditText input;
    private TextView infoText;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        setContentView(R.layout.activity_set_api_key);
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main), (v, insets) -> {
            Insets systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom);
            return insets;
        });

        input = findViewById(R.id.set_api_key_input);
        infoText = findViewById(R.id.setApiKeyInfo);
        if(FetchData.getApiKey() != null){
            String text = "Api key set to: " + FetchData.getApiKey();
            infoText.setText(text);
        }

        findViewById(R.id.set_api_key_back_btn).setOnClickListener(view -> {
            finish();
        });

        findViewById(R.id.set_api_key_set_btn).setOnClickListener(view -> {
            String inputText = input.getText().toString().trim();
            if(!inputText.isEmpty()) {
                FetchData.setApiKey(inputText);
                String text = "Api key set to: " + FetchData.getApiKey();
                infoText.setText(text);
                input.setText("");
            }
        });
    }
}
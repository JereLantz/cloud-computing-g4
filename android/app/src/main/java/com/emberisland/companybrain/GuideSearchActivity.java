package com.emberisland.companybrain;

import android.os.Bundle;
import android.text.Html;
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

public class GuideSearchActivity extends AppCompatActivity {

    private EditText guideFilterInput;
    private TextView txtSearchStatus;
    private ListView listGuides;
    private Button btnApplyFilter;
    private ArrayList<Guide> displayedGuides = new ArrayList<>();

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        setContentView(R.layout.activity_guide_search);
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main), (v, insets) -> {
            Insets systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom);
            return insets;
        });

        guideFilterInput = findViewById(R.id.guideFilterInput);
        txtSearchStatus = findViewById(R.id.txtSearchStatus);
        listGuides = findViewById(R.id.listGuides);
        btnApplyFilter = findViewById(R.id.btnApplyFilter);

        btnApplyFilter.setOnClickListener(v -> searchGuides());

        findViewById(R.id.btnBack).setOnClickListener(v -> finish());

        listGuides.setOnItemClickListener((parent, view, position, id) -> {
            if (displayedGuides != null && position >= 0 && position < displayedGuides.size()) {
                Guide selectedGuide = displayedGuides.get(position);
                android.content.Intent intent = new android.content.Intent(GuideSearchActivity.this, DetailedGuideActivity.class);
                intent.putExtra("guide_id", selectedGuide.getGuideId());
                startActivity(intent);
            }
        });

        searchGuides();
    }

    private void searchGuides() {
        if (FetchData.getApiKey() == null || FetchData.getApiKey().trim().isEmpty()) {
            txtSearchStatus.setText("Please set the API key first.");
            return;
        }

        String query = guideFilterInput.getText().toString().trim();

        txtSearchStatus.setText("Fetching guides...");
        btnApplyFilter.setEnabled(false);
        listGuides.setAdapter(null);
        displayedGuides.clear();

        new Thread(() -> {
            try {
                ArrayList<Guide> guides = FetchData.fetchGuides(query);
                ArrayList<String> results = new ArrayList<>();

                for (Guide guide : guides) {
                    StringBuilder sb = new StringBuilder();
                    sb.append("Title: ").append(guide.getTitle());
                    sb.append("\nID: ").append(guide.getGuideId());
                    if (guide.getVersion() != null && !guide.getVersion().isEmpty()) {
                        sb.append("\nVersion: ").append(guide.getVersion());
                    }
                    if (guide.getStatus() != null && !guide.getStatus().isEmpty()) {
                        sb.append("\nStatus: ").append(guide.getStatus());
                    }
                    if (guide.getEffectiveFrom() != null && !guide.getEffectiveFrom().isEmpty()) {
                        sb.append("\nEffective from: ").append(guide.getEffectiveFrom());
                    }
                    if (guide.getSnippet() != null && !guide.getSnippet().isEmpty()) {
                        CharSequence formattedSnippet = Html.fromHtml(guide.getSnippet(), Html.FROM_HTML_MODE_LEGACY);
                        sb.append("\nSnippet: ").append(formattedSnippet);
                    }
                    results.add(sb.toString());
                }

                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) {
                        return;
                    }

                    displayedGuides = guides;

                    ArrayAdapter<String> adapter = new ArrayAdapter<>(
                            this,
                            android.R.layout.simple_list_item_1,
                            results
                    );

                    listGuides.setAdapter(adapter);

                    if (results.isEmpty()) {
                        txtSearchStatus.setText("No guides found.");
                    } else {
                        txtSearchStatus.setText(results.size() + " guide(s) found.");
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

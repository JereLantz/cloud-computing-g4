package com.emberisland.companybrain;

import android.os.Bundle;
import android.text.Html;
import android.text.method.LinkMovementMethod;
import android.widget.Button;
import android.widget.TextView;

import androidx.activity.EdgeToEdge;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;

public class DetailedGuideActivity extends AppCompatActivity {

    private TextView txtGuideTitleHeader;
    private TextView txtGuideDetailsStatus;
    private TextView txtGuideMeta;
    private TextView txtGuideContentHtml;
    private TextView txtLinkedGuides;
    private Button btnBack;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        setContentView(R.layout.activity_detailed_guide);

        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main), (v, insets) -> {
            Insets systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom);
            return insets;
        });

        txtGuideTitleHeader = findViewById(R.id.txtGuideTitleHeader);
        txtGuideDetailsStatus = findViewById(R.id.txtGuideDetailsStatus);
        txtGuideMeta = findViewById(R.id.txtGuideMeta);
        txtGuideContentHtml = findViewById(R.id.txtGuideContentHtml);
        txtLinkedGuides = findViewById(R.id.txtLinkedGuides);
        btnBack = findViewById(R.id.btnBack);

        txtGuideContentHtml.setMovementMethod(LinkMovementMethod.getInstance());
        txtLinkedGuides.setMovementMethod(LinkMovementMethod.getInstance());

        btnBack.setOnClickListener(v -> finish());

        String guideId = getIntent().getStringExtra("guide_id");
        if (guideId == null || guideId.isEmpty()) {
            txtGuideDetailsStatus.setText("Error: No guide ID provided.");
            return;
        }

        fetchAndDisplayGuide(guideId);
    }

    private void fetchAndDisplayGuide(String guideId) {
        txtGuideDetailsStatus.setText("Fetching guide details...");

        new Thread(() -> {
            try {
                DetailedGuide guide = FetchData.fetchDetailedGuide(guideId);

                StringBuilder metaSb = new StringBuilder();
                metaSb.append("ID: ").append(guide.getGuideId());
                if (guide.getVersion() != null && !guide.getVersion().isEmpty()) {
                    metaSb.append(" | Version: ").append(guide.getVersion());
                }
                if (guide.getStatus() != null && !guide.getStatus().isEmpty()) {
                    metaSb.append(" | Status: ").append(guide.getStatus());
                }
                if (guide.getEffectiveFrom() != null && !guide.getEffectiveFrom().isEmpty()) {
                    metaSb.append("\nEffective: ").append(guide.getEffectiveFrom());
                    if (guide.getEffectiveUntil() != null && !guide.getEffectiveUntil().isEmpty()) {
                        metaSb.append(" to ").append(guide.getEffectiveUntil());
                    }
                }
                if (guide.getUpdatedOn() != null && !guide.getUpdatedOn().isEmpty()) {
                    metaSb.append("\nUpdated: ").append(guide.getUpdatedOn());
                }

                String contentHtmlStr = guide.getContentHtml();
                CharSequence formattedHtml = contentHtmlStr != null ? Html.fromHtml(contentHtmlStr, Html.FROM_HTML_MODE_LEGACY) : "";

                StringBuilder linkedSb = new StringBuilder();
                if (guide.getLinkedGuides() != null && !guide.getLinkedGuides().isEmpty()) {
                    linkedSb.append("Linked Guides:\n");
                    for (SimpleGuide sg : guide.getLinkedGuides()) {
                        linkedSb.append("• ").append(sg.getTitle()).append(" (").append(sg.getGuideId()).append(")\n");
                    }
                }

                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) return;
                    txtGuideDetailsStatus.setText("");
                    if (guide.getTitle() != null && !guide.getTitle().isEmpty()) {
                        txtGuideTitleHeader.setText(guide.getTitle());
                    }
                    txtGuideMeta.setText(metaSb.toString());
                    txtGuideContentHtml.setText(formattedHtml);
                    txtLinkedGuides.setText(linkedSb.toString());
                });

            } catch (Exception e) {
                runOnUiThread(() -> {
                    if (isFinishing() || isDestroyed()) return;
                    txtGuideDetailsStatus.setText("Failed to fetch guide details: " + e.getMessage());
                });
            }
        }).start();
    }
}

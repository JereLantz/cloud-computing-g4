package com.emberisland.companybrain;

public class Guide {
    private String guideId;
    private String version;
    private String title;
    private String status;
    private String effectiveFrom;
    private String effectiveUntil;
    private String snippet;
    private double rank;


    public Guide(String guideId, String version, String title, String status, String effectiveFrom, String effectiveUntil, String snippet, double rank) {
        this.guideId = guideId;
        this.version = version;
        this.title = title;
        this.status = status;
        this.effectiveFrom = effectiveFrom;
        this.effectiveUntil = effectiveUntil;
        this.snippet = snippet;
        this.rank = rank;
    }

    public String getGuideId() {
        return guideId;
    }

    public String getId() {
        return guideId;
    }

    public String getVersion() {
        return version;
    }

    public String getTitle() {
        return title;
    }

    public String getStatus() {
        return status;
    }

    public String getEffectiveFrom() {
        return effectiveFrom;
    }

    public String getEffectiveUntil() {
        return effectiveUntil;
    }

    public String getSnippet() {
        return snippet;
    }

    public double getRank() {
        return rank;
    }

    @Override
    public String toString() {
        return "Guide{" +
                "guideId='" + guideId + '\'' +
                ", version='" + version + '\'' +
                ", title='" + title + '\'' +
                ", status='" + status + '\'' +
                ", effectiveFrom='" + effectiveFrom + '\'' +
                ", effectiveUntil='" + effectiveUntil + '\'' +
                ", snippet='" + snippet + '\'' +
                ", rank=" + rank +
                '}';
    }
}


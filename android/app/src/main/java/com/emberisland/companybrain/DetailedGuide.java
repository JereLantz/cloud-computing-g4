package com.emberisland.companybrain;

import java.util.ArrayList;

public class DetailedGuide extends Guide {
    private String updatedOn;
    private String contentMarkdown;
    private String contentHtml;
    private ArrayList<SimpleGuide> linkedGuides;

    public DetailedGuide(String guideId, String version, String title, String status, String effectiveFrom, String effectiveUntil, String snippet, double rank, String updatedOn, String contentMarkdown, String contentHtml, ArrayList<SimpleGuide> linkedGuides) {
        super(guideId, version, title, status, effectiveFrom, effectiveUntil, snippet, rank);
        this.updatedOn = updatedOn;
        this.contentMarkdown = contentMarkdown;
        this.contentHtml = contentHtml;
        this.linkedGuides = linkedGuides;
    }

    public DetailedGuide(String guideId, String version, String title, String status, String effectiveFrom, String effectiveUntil, String updatedOn, String contentMarkdown, String contentHtml, ArrayList<SimpleGuide> linkedGuides) {
        this(guideId, version, title, status, effectiveFrom, effectiveUntil, null, 0.0, updatedOn, contentMarkdown, contentHtml, linkedGuides);
    }

    public String getUpdatedOn() {
        return updatedOn;
    }

    public String getContentMarkdown() {
        return contentMarkdown;
    }

    public String getContentHtml() {
        return contentHtml;
    }

    public ArrayList<SimpleGuide> getLinkedGuides() {
        return linkedGuides;
    }

    @Override
    public String toString() {
        return "DetailedGuide{" +
                super.toString() +
                "updatedOn='" + updatedOn + '\'' +
                ", contentMarkdown='" + contentMarkdown + '\'' +
                ", contentHtml='" + contentHtml + '\'' +
                ", linkedGuides=" + linkedGuides +
                '}';
    }
}


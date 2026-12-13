package com.emberisland.companybrain;

public class SimpleGuide {
    private String guideId;
    private String title;
    private String href;

    public SimpleGuide(String guideId, String title, String href){
        this.guideId = guideId;
        this.title = title;
        this.href = href;
    }

    public String getTitle() {
        return title;
    }

    public String getGuideId() {
        return guideId;
    }

    public String getHref() {
        return href;
    }

    @Override
    public String toString() {
        return "SimpleGuide{" +
                "guideId='" + guideId + '\'' +
                ", title='" + title + '\'' +
                ", href='" + href + '\'' +
                '}';
    }
}

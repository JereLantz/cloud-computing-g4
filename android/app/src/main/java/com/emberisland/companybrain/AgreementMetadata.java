package com.emberisland.companybrain;

public class AgreementMetadata {
    private String agreementId;
    private String customerId;
    private String title;
    private String supportPlan;
    private String validFrom;
    private String validUntil;
    private String state;
    private String pdfUrl;

    public AgreementMetadata(String agreementId, String customerId, String title, String supportPlan, String validFrom, String validUntil, String state, String pdfUrl) {
        this.agreementId = agreementId;
        this.customerId = customerId;
        this.title = title;
        this.supportPlan = supportPlan;
        this.validFrom = validFrom;
        this.validUntil = validUntil;
        this.state = state;
        this.pdfUrl = pdfUrl;
    }

    public String getAgreementId() {
        return agreementId;
    }

    public String getCustomerId() {
        return customerId;
    }

    public String getTitle() {
        return title;
    }

    public String getSupportPlan() {
        return supportPlan;
    }

    public String getValidFrom() {
        return validFrom;
    }

    public String getValidUntil() {
        return validUntil;
    }

    public String getState() {
        return state;
    }

    public String getPdfUrl() {
        return pdfUrl;
    }
}

package com.emberisland.companybrain;

public class Ticket {
    private String id;
    private String customerID;
    private String deviceID;
    //TODO: Change this to a localized datetime type. Or have the getter convert this to the datetime type?
    private String openedAt;
    private  String title;
    private String description;
    private String status;
    private String resolution;

    public String getStatus() {
        return status;
    }

    public String getCustomerID() {
        return customerID;
    }

    public String getId() {
        return id;
    }

    public String getDescription() {
        return description;
    }

    public String getDeviceID() {
        return deviceID;
    }

    public String getOpenedAt() {
        return openedAt;
    }

    public String getResolution() {
        return resolution;
    }

    public String getTitle() {
        return title;
    }
}

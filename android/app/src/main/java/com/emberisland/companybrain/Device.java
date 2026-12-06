package com.emberisland.companybrain;

public class Device {
    private String id;
    private String customerID;
    private String manufacturer;
    private String model;
    private String serialNumber;
    private String operatingSystem;
    private String site;
    private String status;

    public String getId() {
        return id;
    }

    public String getCustomerID() {
        return customerID;
    }

    public String getSite() {
        return site;
    }

    public String getManufacturer() {
        return manufacturer;
    }

    public String getModel() {
        return model;
    }

    public String getOperatingSystem() {
        return operatingSystem;
    }

    public String getSerialNumber() {
        return serialNumber;
    }

    public String getStatus() {
        return status;
    }
}

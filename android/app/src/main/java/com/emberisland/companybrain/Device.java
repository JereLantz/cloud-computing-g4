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

    public Device(String id, String customerID, String manufacturer, String model, String serialNumber, String operatingSystem, String site, String status){
        this.id = id;
        this.customerID = customerID;
        this.manufacturer = manufacturer;
        this.model = model;
        this.serialNumber = serialNumber;
        this.operatingSystem = operatingSystem;
        this.site = site;
        this.status = status;
    }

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

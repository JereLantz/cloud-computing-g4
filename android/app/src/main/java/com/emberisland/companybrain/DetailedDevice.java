package com.emberisland.companybrain;

import java.util.ArrayList;

public class DetailedDevice extends Device {
    private Customer customer;
    private ArrayList<Ticket> tickets;
    private ArrayList<AgreementMetadata> agreements;
    public DetailedDevice(String id,
                          String customerID,
                          String manufacturer,
                          String model,
                          String serialNumber,
                          String operatingSystem,
                          String site,
                          String status,
                          Customer customer,
                          ArrayList<Ticket> tickets,
                          ArrayList<AgreementMetadata> agreements){
        super(id, customerID, manufacturer, model, serialNumber, operatingSystem, site, status);
        this.tickets = tickets;
        this.customer = customer;
        this.agreements = agreements;
    }

    public Customer getCustomer() {
        return customer;
    }

    public ArrayList<Ticket> getTickets() {
        return tickets;
    }

    public ArrayList<AgreementMetadata> getAgreements() {
        return agreements;
    }
}

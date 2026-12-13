package com.emberisland.companybrain;

import java.util.ArrayList;

public class DetailedCustomer extends Customer {
    private ArrayList<AgreementMetadata> agreements;
    private ArrayList<Device> devices;
    private ArrayList<Ticket> tickets;

    public DetailedCustomer(
            String customerId,
            String organisationName,
            String email,
            String site,
            ArrayList<Device> devices,
            ArrayList<AgreementMetadata> agreements,
            ArrayList<Ticket> tickets){
        super(customerId, organisationName, email, site);
        this.agreements = agreements;
        this.devices = devices;
        this.tickets = tickets;
    }

    public ArrayList<AgreementMetadata> getAgreements() {
        return agreements;
    }

    public ArrayList<Ticket> getTickets() {
        return tickets;
    }

    public ArrayList<Device> getDevices() {
        return devices;
    }
}
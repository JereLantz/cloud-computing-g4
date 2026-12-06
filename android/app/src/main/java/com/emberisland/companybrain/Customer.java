package com.emberisland.companybrain;

import androidx.annotation.NonNull;

public class Customer {
    private String customerId;
    private String organisationName;
    private String email;
    private String site;

    public Customer(String customerId, String organisationName, String email, String site){
        this.customerId = customerId;
        this.organisationName = organisationName;
        this.email = email;
        this.site = site;
    }

    public String getCustomerId() {
        return customerId;
    }

    public String getEmail() {
        return email;
    }

    public String getOrganisationName() {
        return organisationName;
    }

    public String getSite() {
        return site;
    }
}

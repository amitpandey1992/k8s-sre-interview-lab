package com.fixedincome.bondpricing;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class BondPricingApplication {
    public static void main(String[] args) {
        if ("true".equalsIgnoreCase(System.getenv("FAIL_STARTUP"))) {
            throw new IllegalStateException("FATAL: FAIL_STARTUP=true or missing REQUIRED_CONFIG");
        }
        SpringApplication.run(BondPricingApplication.class, args);
    }
}

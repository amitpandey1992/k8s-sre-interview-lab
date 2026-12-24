package com.fixedincome.bondpricing.config;

import com.fixedincome.bondpricing.model.BondQuote;
import com.fixedincome.bondpricing.repository.BondRepository;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.math.BigDecimal;
import java.util.List;

@Configuration
public class DataSeeder {
    @Bean
    CommandLineRunner seedBonds(BondRepository repo) {
        return args -> {
            if (repo.count() == 0) {
                repo.saveAll(List.of(
                    new BondQuote("US912828YV68", "US Treasury 10Y", new BigDecimal("4.25"), new BigDecimal("4.18"), new BigDecimal("100.562")),
                    new BondQuote("US912828Z948", "US Treasury 2Y", new BigDecimal("4.60"), new BigDecimal("4.45"), new BigDecimal("100.281")),
                    new BondQuote("IN0020230085", "India G-Sec 10Y", new BigDecimal("7.18"), new BigDecimal("7.05"), new BigDecimal("100.910")),
                    new BondQuote("XS2591827364", "JPMorgan Senior 5Y", new BigDecimal("5.15"), new BigDecimal("5.02"), new BigDecimal("100.580"))
                ));
            }
        };
    }
}

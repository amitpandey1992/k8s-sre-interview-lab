package com.fixedincome.bondpricing.repository;

import com.fixedincome.bondpricing.model.BondQuote;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.Optional;

public interface BondRepository extends JpaRepository<BondQuote, Long> {
    Optional<BondQuote> findByIsin(String isin);
}

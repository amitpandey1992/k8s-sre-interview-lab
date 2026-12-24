package com.fixedincome.bondpricing.model;

import jakarta.persistence.*;
import java.math.BigDecimal;

@Entity
@Table(name = "bond_quotes")
public class BondQuote {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(unique = true, nullable = false, length = 32)
    private String isin;

    @Column(nullable = false, length = 100)
    private String issuer;

    @Column(name = "coupon_pct", nullable = false, precision = 5, scale = 2)
    private BigDecimal couponPct;

    @Column(name = "yield_pct", nullable = false, precision = 5, scale = 2)
    private BigDecimal yieldPct;

    @Column(nullable = false, precision = 8, scale = 3)
    private BigDecimal price;

    public BondQuote() {}

    public BondQuote(String isin, String issuer, BigDecimal couponPct, BigDecimal yieldPct, BigDecimal price) {
        this.isin = isin;
        this.issuer = issuer;
        this.couponPct = couponPct;
        this.yieldPct = yieldPct;
        this.price = price;
    }

    public Long getId() { return id; }
    public String getIsin() { return isin; }
    public void setIsin(String isin) { this.isin = isin; }
    public String getIssuer() { return issuer; }
    public void setIssuer(String issuer) { this.issuer = issuer; }
    public BigDecimal getCouponPct() { return couponPct; }
    public void setCouponPct(BigDecimal couponPct) { this.couponPct = couponPct; }
    public BigDecimal getYieldPct() { return yieldPct; }
    public void setYieldPct(BigDecimal yieldPct) { this.yieldPct = yieldPct; }
    public BigDecimal getPrice() { return price; }
    public void setPrice(BigDecimal price) { this.price = price; }
}

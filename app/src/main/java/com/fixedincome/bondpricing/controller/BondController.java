package com.fixedincome.bondpricing.controller;

import com.fixedincome.bondpricing.model.BondQuote;
import com.fixedincome.bondpricing.repository.BondRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
public class BondController {

    private final BondRepository repo;
    private final JdbcTemplate jdbc;

    @Value("${app.version:v1}")
    private String appVersion;

    public BondController(BondRepository repo, JdbcTemplate jdbc) {
        this.repo = repo;
        this.jdbc = jdbc;
    }

    @GetMapping("/healthz")
    public ResponseEntity<Map<String, String>> healthz() {
        try {
            jdbc.queryForObject("SELECT 1", Integer.class);
            return ResponseEntity.ok(Map.of("status", "ok", "db", "connected", "version", appVersion));
        } catch (Exception e) {
            return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE)
                .body(Map.of("status", "error", "db", e.getMessage(), "version", appVersion));
        }
    }

    @GetMapping("/api/bonds")
    public Map<String, Object> listBonds() {
        List<BondQuote> bonds = repo.findAll();
        return Map.of("version", appVersion, "count", bonds.size(), "bonds", bonds);
    }

    @PostMapping("/api/bonds")
    @ResponseStatus(HttpStatus.CREATED)
    public BondQuote upsertBond(@RequestBody BondQuote incoming) {
        return repo.findByIsin(incoming.getIsin())
            .map(existing -> {
                existing.setIssuer(incoming.getIssuer());
                existing.setCouponPct(incoming.getCouponPct());
                existing.setYieldPct(incoming.getYieldPct());
                existing.setPrice(incoming.getPrice());
                return repo.save(existing);
            })
            .orElseGet(() -> repo.save(incoming));
    }

    @GetMapping("/simulate-500")
    public ResponseEntity<Map<String, String>> simulate500() {
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
            .body(Map.of("error", "simulated downstream pricing timeout"));
    }

    @GetMapping(value = "/", produces = MediaType.TEXT_HTML_VALUE)
    public String dashboard() {
        List<BondQuote> bonds = repo.findAll();
        StringBuilder rows = new StringBuilder();
        for (BondQuote b : bonds) {
            rows.append("<tr><td>").append(b.getIsin()).append("</td><td>")
                .append(b.getIssuer()).append("</td><td>").append(b.getCouponPct())
                .append("%</td><td>").append(b.getYieldPct()).append("%</td><td>")
                .append(b.getPrice()).append("</td></tr>");
        }
        return """
            <!DOCTYPE html>
            <html>
            <head>
              <title>Fixed Income Bond Pricing (%s)</title>
              <style>
                body { font-family: Arial, sans-serif; background: #0f172a; color: #e2e8f0; margin: 40px; }
                h1 { color: #38bdf8; }
                .badge { background: #1e293b; border: 1px solid #38bdf8; padding: 4px 10px; border-radius: 6px; }
                table { border-collapse: collapse; width: 100%%; margin-top: 20px; background: #1e293b; }
                th, td { border: 1px solid #334155; padding: 10px; text-align: left; }
                th { background: #0f172a; color: #94a3b8; }
              </style>
            </head>
            <body>
              <h1>Fixed Income Bond Pricing Desk (Spring Boot + PostgreSQL) <span class="badge">%s — Live Auto-Deployed via GitHub Actions + ArgoCD</span></h1>
              <p><a style="color:#38bdf8" href="/api/bonds">JSON API</a> | <a style="color:#38bdf8" href="/actuator/prometheus">Prometheus Metrics</a> | <a style="color:#38bdf8" href="/healthz">Healthz</a></p>
              <table>
                <tr><th>ISIN</th><th>Issuer</th><th>Coupon</th><th>Yield</th><th>Clean Price</th></tr>
                %s
              </table>
            </body>
            </html>
            """.formatted(appVersion, appVersion, rows.toString());
    }
}

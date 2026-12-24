import os
import time
from contextlib import asynccontextmanager
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel

APP_VERSION = os.getenv("APP_VERSION", "v1")
DB_HOST = os.getenv("DB_HOST", "bond-pricing-db")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "fixed_income")
DB_USER = os.getenv("DB_USER", "bonduser")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

if os.getenv("FAIL_STARTUP", "false").lower() == "true":
    raise RuntimeError("FATAL: FAIL_STARTUP=true or missing REQUIRED_CONFIG")

METRICS = {"req_200": 0, "req_500": 0}


def get_conn():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        connect_timeout=3,
    )


def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS bond_quotes (
                    id SERIAL PRIMARY KEY,
                    isin VARCHAR(32) UNIQUE NOT NULL,
                    issuer VARCHAR(100) NOT NULL,
                    coupon_pct NUMERIC(5,2) NOT NULL,
                    yield_pct NUMERIC(5,2) NOT NULL,
                    price NUMERIC(8,3) NOT NULL,
                    updated_at TIMESTAMP DEFAULT NOW()
                );
                """
            )
            cur.execute("SELECT COUNT(*) FROM bond_quotes;")
            if cur.fetchone()[0] == 0:
                cur.executemany(
                    """
                    INSERT INTO bond_quotes (isin, issuer, coupon_pct, yield_pct, price)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    [
                        ("US912828YV68", "US Treasury 10Y", 4.25, 4.18, 100.562),
                        ("US912828Z948", "US Treasury 2Y", 4.60, 4.45, 100.281),
                        ("IN0020230085", "India G-Sec 10Y", 7.18, 7.05, 100.910),
                        ("XS2591827364", "JPMorgan Senior 5Y", 5.15, 5.02, 100.580),
                    ],
                )
        conn.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Fixed Income Bond Pricing API", version=APP_VERSION, lifespan=lifespan)


class BondIn(BaseModel):
    isin: str
    issuer: str
    coupon_pct: float
    yield_pct: float
    price: float


@app.get("/healthz")
def healthz():
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
        return {"status": "ok", "db": "connected", "version": APP_VERSION}
    except Exception as exc:
        METRICS["req_500"] += 1
        raise HTTPException(status_code=503, detail=f"DB unavailable: {exc}")


@app.get("/api/bonds")
def list_bonds():
    try:
        with get_conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT id, isin, issuer, coupon_pct, yield_pct, price, updated_at FROM bond_quotes ORDER BY id;")
                rows = cur.fetchall()
        METRICS["req_200"] += 1
        return {"version": APP_VERSION, "count": len(rows), "bonds": rows}
    except Exception as exc:
        METRICS["req_500"] += 1
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/bonds", status_code=201)
def upsert_bond(bond: BondIn):
    try:
        with get_conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    INSERT INTO bond_quotes (isin, issuer, coupon_pct, yield_pct, price)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (isin) DO UPDATE SET
                      issuer = EXCLUDED.issuer,
                      coupon_pct = EXCLUDED.coupon_pct,
                      yield_pct = EXCLUDED.yield_pct,
                      price = EXCLUDED.price,
                      updated_at = NOW()
                    RETURNING id, isin, issuer, coupon_pct, yield_pct, price;
                    """,
                    (bond.isin, bond.issuer, bond.coupon_pct, bond.yield_pct, bond.price),
                )
                row = cur.fetchone()
            conn.commit()
        METRICS["req_200"] += 1
        return {"version": APP_VERSION, "bond": row}
    except Exception as exc:
        METRICS["req_500"] += 1
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return (
        "# HELP http_requests_total Total HTTP requests\n"
        "# TYPE http_requests_total counter\n"
        f'http_requests_total{{service="bond-pricing",status="200"}} {METRICS["req_200"]}\n'
        f'http_requests_total{{service="bond-pricing",status="500"}} {METRICS["req_500"]}\n'
    )


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    data = list_bonds()
    rows_html = "".join(
        f"<tr><td>{b['isin']}</td><td>{b['issuer']}</td><td>{b['coupon_pct']}%</td>"
        f"<td>{b['yield_pct']}%</td><td>{b['price']}</td></tr>"
        for b in data["bonds"]
    )
    return f"""<!DOCTYPE html>
<html>
<head>
  <title>Fixed Income Bond Pricing ({APP_VERSION})</title>
  <style>
    body {{ font-family: Arial, sans-serif; background: #0f172a; color: #e2e8f0; margin: 40px; }}
    h1 {{ color: #38bdf8; }}
    .badge {{ background: #1e293b; border: 1px solid #38bdf8; padding: 4px 10px; border-radius: 6px; }}
    table {{ border-collapse: collapse; width: 100%; margin-top: 20px; background: #1e293b; }}
    th, td {{ border: 1px solid #334155; padding: 10px; text-align: left; }}
    th {{ background: #0f172a; color: #94a3b8; }}
  </style>
</head>
<body>
  <h1>Fixed Income Bond Pricing Desk <span class="badge">{APP_VERSION}</span></h1>
  <p>Backed by <b>PostgreSQL StatefulSet</b> ({DB_HOST}:{DB_PORT}/{DB_NAME}) | <a style="color:#38bdf8" href="/api/bonds">JSON API</a> | <a style="color:#38bdf8" href="/metrics">Prometheus Metrics</a></p>
  <table>
    <tr><th>ISIN</th><th>Issuer</th><th>Coupon</th><th>Yield</th><th>Clean Price</th></tr>
    {rows_html}
  </table>
</body>
</html>"""

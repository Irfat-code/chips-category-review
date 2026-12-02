"""Chips category analysis: cleaning, metrics and charts.

Pure pandas/NumPy/Matplotlib so the notebook, `scripts/run_analysis.py` and the
Dash app (`dashboard/app.py`) all share the same numbers.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "QVI_transaction_data.csv.gz"
FIGURES = ROOT / "figures"
RESULTS = ROOT / "results"

# Products that are dips, not chips (they contain "salsa" and are 300g jars or tubs).
# "Red Rock Deli SR Salsa & Mzzrlla" and "Smiths Crinkle Cut Tomato Salsa" are chip flavours and stay.
DIP_PRODUCTS = [
    "Old El Paso Salsa Dip Tomato Mild 300g",
    "Old El Paso Salsa Dip Tomato Med 300g",
    "Old El Paso Salsa Dip Chnky Tom Ht300g",
    "Doritos Salsa Medium 300g",
    "Doritos Salsa Mild 300g",
    "Woolworths Mild Salsa 300g",
    "Woolworths Medium Salsa 300g",
]
BULK_BUYER_CARD = 226000
# Two weeks when two-thirds of purchases were single packs (normally 8%) at almost every store
SINGLE_PACK_WEEKS = [("2018-08-14", "2018-08-20"), ("2019-05-14", "2019-05-20")]  # bought 200 packs in each of two transactions

# First word(s) of PROD_NAME -> one brand name
BRANDS = {
    "Burger": "Burger Rings", "CCs": "CCs", "Cheetos": "Cheetos", "Cheezels": "Cheezels", "Cobs": "Cobs",
    "Dorito": "Doritos", "Doritos": "Doritos", "French": "French Fries", "Grain": "Grain Waves",
    "GrnWves": "Grain Waves", "Infuzions": "Infuzions", "Infzns": "Infuzions", "Kettle": "Kettle",
    "NCC": "Natural Chip Co", "Natural": "Natural Chip Co", "Pringles": "Pringles", "RRD": "Red Rock Deli",
    "Red": "Red Rock Deli", "Smith": "Smiths", "Smiths": "Smiths", "Snbts": "Sunbites", "Sunbites": "Sunbites",
    "Thins": "Thins", "Tostitos": "Tostitos", "Twisties": "Twisties", "Tyrrells": "Tyrrells",
    "WW": "Woolworths", "Woolworths": "Woolworths",
}


# --------------------------------------------------------------------------- #
# Cleaning
# --------------------------------------------------------------------------- #
def load_raw(path: Path = RAW) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["DATE"])


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (clean transactions, cleaning log)."""
    log = []
    df = raw.copy()
    df["PROD_NAME"] = df["PROD_NAME"].str.replace(r"\s+", " ", regex=True).str.strip()

    def step(name, mask, why):
        nonlocal df
        log.append({"step": name, "rows removed": int(mask.sum()),
                    "sales removed ($)": round(float(df.loc[mask, "TOT_SALES"].sum()), 2), "why": why})
        df = df.loc[~mask].copy()

    log.append({"step": "Raw file", "rows removed": 0, "sales removed ($)": 0.0,
                "why": f"{len(df):,} rows, {df['DATE'].min():%d %b %Y} to {df['DATE'].max():%d %b %Y}"})
    step("Exact duplicate rows", df.duplicated(), "Same date, store, card, transaction, product, qty and sales")
    step("Salsa dips", df["PROD_NAME"].isin(DIP_PRODUCTS), "Dips, not chips (7 products)")
    step("Bulk buyer", df["LYLTY_CARD_NBR"] == BULK_BUYER_CARD,
         "One card bought 200 packs twice ($650 each): a commercial purchase, not a shopper")

    df["PACK_SIZE_G"] = df["PROD_NAME"].str.extract(r"(\d+)\s*[gG]")[0].astype(int)
    df["BRAND"] = df["PROD_NAME"].str.split().str[0].map(BRANDS)
    df["UNIT_PRICE"] = df["TOT_SALES"] / df["PROD_QTY"]
    df["PRICE_PER_100G"] = df["UNIT_PRICE"] / df["PACK_SIZE_G"] * 100
    df["MONTH"] = df["DATE"].dt.to_period("M").dt.to_timestamp()
    df["WEEKDAY"] = df["DATE"].dt.day_name()
    df["PACK_BAND"] = pd.cut(df["PACK_SIZE_G"], [0, 140, 200, 400],
                             labels=["Small (≤140g)", "Medium (150–200g)", "Large (210g+)"])
    assert df["BRAND"].notna().all(), "unmapped brand"
    log.append({"step": "Clean file", "rows removed": 0, "sales removed ($)": 0.0,
                "why": f"{len(df):,} rows, {df['PROD_NAME'].nunique()} products, {df['BRAND'].nunique()} brands"})
    return df.reset_index(drop=True), pd.DataFrame(log)


def full_year_stores(df: pd.DataFrame, min_months: int = 12) -> pd.Index:
    months = df.groupby("STORE_NBR")["MONTH"].nunique()
    return months[months >= min_months].index


# --------------------------------------------------------------------------- #
# Metrics (used by the notebook and the dashboard)
# --------------------------------------------------------------------------- #
def kpis(df: pd.DataFrame) -> dict:
    txns = df["TXN_ID"].nunique()
    customers = df["LYLTY_CARD_NBR"].nunique()
    return {
        "sales": df["TOT_SALES"].sum(),
        "transactions": txns,
        "customers": customers,
        "packs": int(df["PROD_QTY"].sum()),
        "spend_per_txn": df["TOT_SALES"].sum() / txns,
        "txns_per_customer": txns / customers,
        "packs_per_txn": df["PROD_QTY"].sum() / txns,
        "avg_unit_price": df["TOT_SALES"].sum() / df["PROD_QTY"].sum(),
    }


def daily_sales(df: pd.DataFrame) -> pd.Series:
    s = df.groupby("DATE")["TOT_SALES"].sum()
    return s.reindex(pd.date_range(s.index.min(), s.index.max()), fill_value=0.0)


def monthly_drivers(df: pd.DataFrame) -> pd.DataFrame:
    """Sales per trading day = customers/day × txns per customer × spend per txn."""
    g = df.groupby("MONTH").agg(sales=("TOT_SALES", "sum"), days=("DATE", "nunique"),
                                customers=("LYLTY_CARD_NBR", "nunique"), txns=("TXN_ID", "nunique"))
    g["sales_per_day"] = g["sales"] / g["days"]
    g["customers_per_day"] = g["customers"] / g["days"]
    g["txns_per_customer"] = g["txns"] / g["customers"]
    g["spend_per_txn"] = g["sales"] / g["txns"]
    return g


def single_pack_weeks(df: pd.DataFrame) -> pd.DataFrame:
    """Daily single-pack share, sales and transactions, flagging the two unusual weeks."""
    d = df.groupby("DATE").agg(single_pack_share=("PROD_QTY", lambda q: (q == 1).mean()),
                               sales=("TOT_SALES", "sum"), transactions=("TXN_ID", "nunique"))
    d["single_pack_week"] = False
    for a, b in SINGLE_PACK_WEEKS:
        d.loc[a:b, "single_pack_week"] = True
    return d


def customer_table(df: pd.DataFrame) -> pd.DataFrame:
    end = df["DATE"].max()
    c = df.groupby("LYLTY_CARD_NBR").agg(last=("DATE", "max"), frequency=("TXN_ID", "nunique"),
                                         monetary=("TOT_SALES", "sum"), packs=("PROD_QTY", "sum"))
    c["recency_days"] = (end - c["last"]).dt.days
    return c.drop(columns="last")


def concentration(cust: pd.DataFrame) -> pd.DataFrame:
    """Cumulative share of sales by share of customers, biggest spenders first."""
    m = cust["monetary"].sort_values(ascending=False).to_numpy()
    return pd.DataFrame({"customer_share": np.arange(1, len(m) + 1) / len(m), "sales_share": m.cumsum() / m.sum()})


def share_of_sales_from_top(cust: pd.DataFrame, top: float) -> float:
    con = concentration(cust)
    return float(con.loc[con["customer_share"] <= top, "sales_share"].iloc[-1])


SEGMENT_ORDER = ["Champions", "Loyal", "Promising", "Needs attention", "At risk", "Lapsed", "Occasional"]


def rfm_segments(cust: pd.DataFrame) -> pd.DataFrame:
    """Score recency and frequency 1–5 (5 = best) and name segments from the two.

    Frequency is heavily tied (many customers buy once or twice), so it is scored on
    explicit visit counts rather than quantiles. Monetary tracks frequency closely
    (r ≈ 0.9), so it is reported per segment rather than used to split.
    """
    c = cust.copy()
    c["R"] = pd.cut(c["recency_days"], [-1, 30, 60, 120, 210, 400], labels=[5, 4, 3, 2, 1]).astype(int)
    c["F"] = pd.cut(c["frequency"], [0, 1, 2, 4, 7, 1000], labels=[1, 2, 3, 4, 5]).astype(int)

    def name(r, f):
        if r >= 4 and f >= 4:
            return "Champions"
        if r >= 3 and f >= 3:
            return "Loyal"
        if r >= 4 and f <= 2:
            return "Promising"
        if r == 3:
            return "Needs attention"
        if r <= 2 and f >= 3:
            return "At risk"
        if r == 2:
            return "Lapsed"
        return "Occasional"

    c["segment"] = [name(r, f) for r, f in zip(c["R"], c["F"])]
    return c


def segment_summary(rfm: pd.DataFrame) -> pd.DataFrame:
    s = rfm.groupby("segment").agg(customers=("frequency", "size"), sales=("monetary", "sum"),
                                   avg_visits=("frequency", "mean"), avg_spend=("monetary", "mean"),
                                   avg_days_since=("recency_days", "mean"))
    s["customer_share"] = s["customers"] / s["customers"].sum()
    s["sales_share"] = s["sales"] / s["sales"].sum()
    return s.reindex([x for x in SEGMENT_ORDER if x in s.index])


def brand_table(df: pd.DataFrame) -> pd.DataFrame:
    b = df.groupby("BRAND").agg(sales=("TOT_SALES", "sum"), packs=("PROD_QTY", "sum"),
                                products=("PROD_NAME", "nunique"), price_100g=("PRICE_PER_100G", "mean"))
    b["share"] = b["sales"] / b["sales"].sum()
    return b.sort_values("sales", ascending=False)


def pack_table(df: pd.DataFrame) -> pd.DataFrame:
    p = df.groupby("PACK_SIZE_G").agg(sales=("TOT_SALES", "sum"), packs=("PROD_QTY", "sum"),
                                      products=("PROD_NAME", "nunique"), price_100g=("PRICE_PER_100G", "mean"))
    p["share"] = p["sales"] / p["sales"].sum()
    return p


def store_table(df: pd.DataFrame) -> pd.DataFrame:
    s = df.groupby("STORE_NBR").agg(sales=("TOT_SALES", "sum"), customers=("LYLTY_CARD_NBR", "nunique"),
                                    txns=("TXN_ID", "nunique"), months=("MONTH", "nunique"))
    s["txns_per_customer"] = s["txns"] / s["customers"]
    s["spend_per_txn"] = s["sales"] / s["txns"]
    return s.sort_values("sales", ascending=False)


def log_variance_share(store: pd.DataFrame) -> pd.Series:
    """How much of the store-to-store spread in log(sales) each driver accounts for.

    log(sales) = log(customers) + log(txns per customer) + log(spend per txn), so the
    variance splits into each part's covariance with log(sales).
    """
    y = np.log(store["sales"])
    parts = {"Number of customers": np.log(store["customers"]),
             "Visits per customer": np.log(store["txns_per_customer"]),
             "Spend per visit": np.log(store["spend_per_txn"])}
    return pd.Series({k: np.cov(v, y)[0, 1] / y.var() for k, v in parts.items()})

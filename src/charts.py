"""Static charts for the notebook and README (Matplotlib)."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import chips

ACCENT, ACCENT_DARK, WARM, GREY = "#257de0", "#1a5aa6", "#f47230", "#9a9a9a"
INK, INK_2, GRID = "#191919", "#666666", "#e6e6e6"


def set_style() -> None:
    plt.rcParams.update({
        "font.family": ["Inter", "DejaVu Sans"], "font.size": 10,
        "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "axes.titlesize": 12, "axes.titleweight": "bold",
        "axes.titlecolor": INK, "axes.titlelocation": "left", "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "xtick.color": INK_2, "ytick.color": INK_2, "figure.dpi": 110, "savefig.dpi": 150,
        "savefig.bbox": "tight", "figure.facecolor": "white",
    })


def _save(fig, name):
    if name:
        chips.FIGURES.mkdir(exist_ok=True)
        fig.savefig(chips.FIGURES / f"{name}.png")
    return fig


def _suptitle(fig, text):
    fig.suptitle(text, x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK)


def fig_daily(df, name=None):
    s = chips.daily_sales(df)
    roll = s.replace(0, np.nan).rolling(7, center=True, min_periods=4).mean()
    fig, ax = plt.subplots(figsize=(10, 4.0))
    for a, b in chips.SINGLE_PACK_WEEKS:
        ax.axvspan(pd.Timestamp(a) - pd.Timedelta(hours=12), pd.Timestamp(b) + pd.Timedelta(hours=12),
                   color=WARM, alpha=0.15, lw=0)
    ax.plot(s.index, s.where(s > 0), color=ACCENT, alpha=0.3, lw=1)
    ax.plot(roll.index, roll, color=ACCENT_DARK, lw=2)
    ax.annotate("Week before Christmas: +23%", (pd.Timestamp("2018-12-20"), 6450),
                xytext=(pd.Timestamp("2018-09-20"), 6850), fontsize=9, color=INK,
                arrowprops={"arrowstyle": "-", "color": INK_2, "lw": 0.8})
    for (a, _), x in zip(chips.SINGLE_PACK_WEEKS, ["2018-09-05", "2019-02-01"]):
        ax.annotate("Single-pack week: −19%", (pd.Timestamp(a) + pd.Timedelta(days=3), 4100),
                    xytext=(pd.Timestamp(x), 4180), fontsize=9, color=WARM,
                    arrowprops={"arrowstyle": "-", "color": WARM, "lw": 0.8})
    ax.set_ylim(3600, 7200)
    ax.set_ylabel("Chip sales per day ($)")
    ax.yaxis.set_major_formatter(lambda v, _: f"${v/1000:.1f}k")
    ax.set_title("Sales are flat all year, apart from Christmas and two weeks when shoppers bought single packs")
    ax.text(0, -0.15, "Pale line: daily sales. Dark line: 7-day average. Shaded: 14–20 Aug 2018 and 14–20 May 2019. "
            "Closed 25 Dec.", transform=ax.transAxes, fontsize=8.5, color=INK_2)
    return _save(fig, name)


def fig_monthly_drivers(df, name=None):
    md = chips.monthly_drivers(df)
    cols = [("sales_per_day", "Sales per day"), ("customers_per_day", "Customers per day"),
            ("txns_per_customer", "Visits per customer"), ("spend_per_txn", "Spend per visit")]
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.1), sharey=True)
    for ax, (c, lab) in zip(axes, cols):
        idx = md[c] / md[c].mean() * 100
        ax.bar(md.index.strftime("%b"), idx, color=ACCENT, width=0.7)
        ax.axhline(100, color=INK_2, lw=0.8, ls="--")
        ax.set_title(lab, fontsize=10)
        ax.tick_params(axis="x", labelsize=7, rotation=90)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylim(80, 110)
    axes[0].set_ylabel("Index (year average = 100)")
    _suptitle(fig, "Per trading day, no month is more than about 5% off average; the August and May dips are spend per visit, not fewer shoppers")
    fig.tight_layout()
    return _save(fig, name)


def fig_concentration(cust, name=None):
    con = chips.concentration(cust)
    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    ax.plot(con["customer_share"] * 100, con["sales_share"] * 100, color=ACCENT, lw=2.2)
    ax.plot([0, 100], [0, 100], color=GREY, lw=1, ls="--")
    for top in (0.2, 0.5):
        v = chips.share_of_sales_from_top(cust, top) * 100
        ax.plot(top * 100, v, "o", color=ACCENT_DARK, ms=7, mec="white", mew=1.2)
        ax.annotate(f"Top {top:.0%} of customers → {v:.0f}% of sales", (top * 100, v),
                    xytext=(top * 100 + 4, v - 9), fontsize=9, color=INK)
    v25 = chips.share_of_sales_from_top(cust, 0.25) * 100
    ax.plot(25, 75, "o", ms=8, mfc="none", mec=WARM, mew=2)
    ax.annotate(f"v1 claimed top 25% → 75%\n(actual: {v25:.0f}%)", (25, 75), xytext=(30, 88), fontsize=9, color=WARM,
                arrowprops={"arrowstyle": "-", "color": WARM, "lw": 0.8})
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 102)
    ax.set_xlabel("Customers, biggest spenders first (%)")
    ax.set_ylabel("Cumulative share of sales (%)")
    ax.set_title("Sales are spread wider than v1 said")
    return _save(fig, name)


def fig_segments(seg, name=None):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    y = np.arange(len(seg))[::-1]
    for ax, col, title, color in [(axes[0], "customer_share", "Share of customers", GREY),
                                  (axes[1], "sales_share", "Share of sales", ACCENT)]:
        ax.barh(y, seg[col] * 100, color=color, height=0.66)
        for yi, v in zip(y, seg[col] * 100):
            ax.text(v + 0.8, yi, f"{v:.0f}%", va="center", fontsize=9, color=INK)
        ax.set_title(title, fontsize=10)
        ax.set_xlim(0, 48)
        ax.grid(axis="y", visible=False)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
    axes[0].set_yticks(y, [f"{s}  ({n:,})" for s, n in zip(seg.index, seg["customers"])])
    _suptitle(fig, "Champions and Loyal shoppers are 45% of customers and 72% of sales; 6,000 'At risk' regulars hold another 10%")
    fig.tight_layout()
    return _save(fig, name)


def fig_brands(bt, name=None, top=12):
    b = bt.head(top).iloc[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    y = np.arange(len(b))
    axes[0].barh(y, b["share"] * 100, color=ACCENT, height=0.66)
    for yi, v in zip(y, b["share"] * 100):
        axes[0].text(v + 0.3, yi, f"{v:.1f}%", va="center", fontsize=8.5, color=INK)
    axes[0].set_title("Share of chip sales", fontsize=10)
    axes[0].set_xlim(0, 25)
    axes[1].barh(y, b["price_100g"], color=GREY, height=0.66)
    for yi, v in zip(y, b["price_100g"]):
        axes[1].text(v + 0.05, yi, f"${v:.2f}", va="center", fontsize=8.5, color=INK)
    axes[1].set_title("Average price per 100g", fontsize=10)
    axes[1].set_xlim(0, 4.2)
    for ax in axes:
        ax.grid(axis="y", visible=False)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
    axes[0].set_yticks(y, b.index)
    _suptitle(fig, "Kettle leads with 21% of sales at a premium price: shoppers pay up for brand")
    fig.tight_layout()
    return _save(fig, name)


def fig_packs(df, pt, name=None):
    band = df.groupby("PACK_BAND", observed=True)["TOT_SALES"].sum()
    band = band / band.sum() * 100
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.9), gridspec_kw={"width_ratios": [1, 1.5]})
    axes[0].bar(range(len(band)), band.values, color=[GREY, ACCENT, GREY], width=0.66)
    for x, v in enumerate(band.values):
        axes[0].text(x, v + 1, f"{v:.0f}%", ha="center", fontsize=10, fontweight="bold", color=INK)
    axes[0].set_xticks(range(len(band)), [b.replace(" (", "\n(") for b in band.index], fontsize=8.5)
    axes[0].set_ylim(0, 70)
    axes[0].set_title("Share of sales by pack size", fontsize=10)
    axes[0].grid(axis="x", visible=False)
    sizes = pt["sales"] / pt["sales"].max() * 600 + 20
    axes[1].scatter(pt.index, pt["price_100g"], s=sizes, color=ACCENT, alpha=0.75, edgecolor="white", lw=1)
    axes[1].set_xlabel("Pack size (g); bubble = sales")
    axes[1].set_ylabel("Price per 100g ($)")
    axes[1].set_ylim(0, 4)
    axes[1].set_title("Bigger packs are cheaper per gram", fontsize=10)
    _suptitle(fig, "Mid-size 150–200g packs earn 60% of sales, not the large packs v1 highlighted")
    fig.tight_layout()
    return _save(fig, name)


def store_groups(df, threshold=6000):
    fy = chips.full_year_stores(df)
    st = chips.store_table(df[df["STORE_NBR"].isin(fy)])
    st["group"] = np.where(st["sales"] >= threshold, "High-sales stores", "Low-sales stores")
    d = df[df["STORE_NBR"].isin(fy)].merge(st[["group"]], left_on="STORE_NBR", right_index=True)
    single = d.groupby("group").apply(lambda x: (x["PROD_QTY"] == 1).mean(), include_groups=False)
    days = d.groupby(["group", "STORE_NBR"])["DATE"].nunique().groupby("group").mean()
    summary = st.groupby("group").agg(stores=("sales", "size"), avg_sales=("sales", "mean"),
                                      customers=("customers", "mean"), visits=("txns_per_customer", "mean"),
                                      spend=("spend_per_txn", "mean"))
    summary["single_pack_share"] = single
    summary["days_with_sales"] = days
    summary["share_of_sales"] = st.groupby("group")["sales"].sum() / st["sales"].sum()
    return st, summary


def fig_stores(st, summary, name=None):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.0), gridspec_kw={"width_ratios": [1.3, 1]})
    bins = np.arange(0, 17500, 500)
    lo = st[st["group"] == "Low-sales stores"]["sales"]
    hi = st[st["group"] == "High-sales stores"]["sales"]
    axes[0].hist(lo, bins=bins, color=GREY, edgecolor="white")
    axes[0].hist(hi, bins=bins, color=ACCENT, edgecolor="white")
    axes[0].set_xlabel("Annual chip sales per store ($)")
    axes[0].set_ylabel("Stores")
    axes[0].xaxis.set_major_formatter(lambda v, _: f"${v/1000:.0f}k")
    axes[0].text(2000, 24, f"{len(lo)} low-sales\nstores", color=INK_2, fontsize=9, fontweight="bold")
    axes[0].text(11500, 24, f"{len(hi)} high-sales\nstores", color=ACCENT_DARK, fontsize=9, fontweight="bold")
    axes[0].set_title("Full-year stores fall into two groups", fontsize=10)
    axes[0].grid(axis="x", visible=False)
    rows = [("Customers per store", "customers", "{:.0f}"), ("Visits per customer", "visits", "{:.1f}"),
            ("Spend per visit", "spend", "${:.2f}"), ("Single-pack purchases", "single_pack_share", "{:.0%}"),
            ("Days with chip sales", "days_with_sales", "{:.0f}")]
    ax = axes[1]
    ax.axis("off")
    ax.set_title("What separates them", fontsize=10)
    ax.text(0.55, 0.92, "Low", ha="center", fontsize=9.5, fontweight="bold", color=INK_2, transform=ax.transAxes)
    ax.text(0.85, 0.92, "High", ha="center", fontsize=9.5, fontweight="bold", color=ACCENT_DARK, transform=ax.transAxes)
    for i, (lab, col, fmt) in enumerate(rows):
        yy = 0.78 - i * 0.16
        ax.text(0.0, yy, lab, fontsize=9.5, color=INK, transform=ax.transAxes, va="center")
        ax.text(0.55, yy, fmt.format(summary.loc["Low-sales stores", col]), ha="center", fontsize=10.5,
                color=INK_2, transform=ax.transAxes, va="center")
        ax.text(0.85, yy, fmt.format(summary.loc["High-sales stores", col]), ha="center", fontsize=10.5,
                fontweight="bold", color=ACCENT_DARK, transform=ax.transAxes, va="center")
    _suptitle(fig, "Stores have similar customer numbers; high-sales stores win on repeat visits and 2-pack baskets")
    fig.tight_layout()
    return _save(fig, name)


def fig_basket(df, name=None):
    q = df["PROD_QTY"].value_counts(normalize=True).sort_index() * 100
    price = pd.cut(df["UNIT_PRICE"], [0, 2, 3, 4, 5, 7])
    two = df.groupby(price, observed=True)["PROD_QTY"].apply(lambda x: (x == 2).mean() * 100)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    axes[0].bar(q.index.astype(str), q.values, color=[GREY, ACCENT, GREY, GREY, GREY], width=0.66)
    for x, v in zip(range(len(q)), q.values):
        axes[0].text(x, v + 1.5, f"{v:.0f}%" if v >= 1 else f"{v:.1f}%", ha="center", fontsize=9, color=INK)
    axes[0].set_xlabel("Packs bought of the product")
    axes[0].set_ylabel("Share of purchases (%)")
    axes[0].set_ylim(0, 100)
    axes[0].grid(axis="x", visible=False)
    axes[0].set_title("Nine in ten purchases are exactly 2 packs", fontsize=10)
    axes[1].bar([f"${i.left:.0f}–{i.right:.0f}" for i in two.index], two.values, color=ACCENT, width=0.66)
    for x, v in enumerate(two.values):
        axes[1].text(x, v + 1.5, f"{v:.0f}%", ha="center", fontsize=9, color=INK)
    axes[1].set_ylim(0, 100)
    axes[1].set_xlabel("Price per pack")
    axes[1].set_ylabel("Purchases that are 2 packs (%)")
    axes[1].grid(axis="x", visible=False)
    axes[1].set_title("…at every price point", fontsize=10)
    _suptitle(fig, "Price doesn't change how many packs people buy: the 2-pack habit does")
    fig.tight_layout()
    return _save(fig, name)

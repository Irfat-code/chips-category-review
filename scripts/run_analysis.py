"""Regenerate every chart and the summary tables without opening the notebook.

Run from the project root:  python scripts/run_analysis.py
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import charts  # noqa: E402
import chips  # noqa: E402


def main() -> None:
    charts.set_style()
    df, log = chips.clean(chips.load_raw())
    chips.RESULTS.mkdir(exist_ok=True)
    log.to_csv(chips.RESULTS / "cleaning_log.csv", index=False)

    cust = chips.customer_table(df)
    seg = chips.segment_summary(chips.rfm_segments(cust))
    seg.to_csv(chips.RESULTS / "rfm_segments.csv")
    chips.brand_table(df).to_csv(chips.RESULTS / "brands.csv")
    chips.pack_table(df).to_csv(chips.RESULTS / "pack_sizes.csv")
    chips.monthly_drivers(df).to_csv(chips.RESULTS / "monthly_drivers.csv")
    st, groups = charts.store_groups(df)
    st.to_csv(chips.RESULTS / "full_year_stores.csv")
    groups.to_csv(chips.RESULTS / "store_groups.csv")

    charts.fig_daily(df, "01_daily_sales")
    charts.fig_monthly_drivers(df, "02_monthly_drivers")
    charts.fig_basket(df, "03_two_pack_habit")
    charts.fig_concentration(cust, "04_customer_concentration")
    charts.fig_segments(seg, "05_rfm_segments")
    charts.fig_brands(chips.brand_table(df), "06_brands")
    charts.fig_packs(df, chips.pack_table(df), "07_pack_sizes")
    charts.fig_stores(st, groups, "08_store_groups")

    k = chips.kpis(df)
    print(f"{len(df):,} clean rows | sales ${k['sales']:,.0f} | {k['customers']:,} customers")
    print(f"Charts in {chips.FIGURES}, tables in {chips.RESULTS}")


if __name__ == "__main__":
    main()

# Chips Category Review: Customers, Products and Stores

A retail category review of one year of chip sales (July 2018 – June 2019) using Python: 264,836 purchases across 272 stores from the Quantium virtual experience transaction data.

This is **version 2** of my first portfolio project. Version 1 ([`v1/`](v1/)) answered 19 business questions with a long notebook and a Dash dashboard. Coming back to it, I found several headline claims didn't match the data and the cleaning it needed had been skipped. Version 2 cleans the data properly, re-tests each claim, finds what actually drives sales, and rebuilds the dashboard.

📓 **[Read the full analysis notebook](Chips%20Category%20Review%20-%20Analysis.ipynb)** · 📊 **[Run the dashboard](#run-the-dashboard)**

## Bottom line

**Chip sales run on the 2-pack purchase. When shoppers buy single packs, whether chain-wide for a week or all year at low-sales stores, sales fall.**

- **$1.82M category with no real seasonality.** Sales per trading day sit within about 5% of average every month. The only peak is the week before Christmas (+23%).
- **89% of purchases are exactly 2 packs**, at every price point. In two weeks (14–20 Aug 2018 and 14–20 May 2019), two-thirds of purchases became single packs at almost every store. Shopper numbers didn't change, but **sales fell 19%** (about $13.5k over 14 days). That pattern fits a multi-buy deal being switched off.
- **Stores split into two groups.** 135 high-sales stores average $10.8k a year; 124 low-sales stores average $2.9k. Both groups have similar numbers of customers. High-store customers come back **5.1 times a year against 1.6**, and buy single packs 4% of the time against 33%.
- **The top 25% of customers bring in 52% of sales, not the 75% v1 reported.** Champions and Loyal shoppers (45% of customers) bring in 72%, and **6,033 lapsing regulars hold $186k**.
- **Mid-size packs and premium brands lead.** 150–200g packs earn 60% of sales, and Kettle is the top brand (21%) at a 34% price premium per 100g.

![Daily sales: flat all year except Christmas week (+23%) and two single-pack weeks (−19%)](figures/01_daily_sales.png)

![Nine in ten purchases are exactly 2 packs, at every price point](figures/03_two_pack_habit.png)

![Full-year stores fall into two groups separated by repeat visits and single-pack buying](figures/08_store_groups.png)

![Customer segments: share of customers vs share of sales](figures/05_rfm_segments.png)

![Brand share of sales and price per 100g](figures/06_brands.png)

![Mid-size packs earn 60% of sales; bigger packs are cheaper per gram](figures/07_pack_sizes.png)

## What changed from version 1

| Version 1 said | What the data shows |
|---|---|
| Top 25% of customers generate 75% of sales | 52% |
| Larger pack sizes dominate sales | Mid-size 150–200g packs earn 60%; 330g+ packs earn 12% |
| Clear seasonality: strongest in Q3, dips in early Q1 | Flat per trading day. February only looks low because it has 28 days. The real movements are Christmas week (+23%) and two single-pack weeks (−19%) |
| Certain stores significantly outperform others | True, but 12 part-year stores were ranked alongside full-year ones. The real pattern is two store groups that differ by repeat visits |
| Loyal customers drive 60%+ of revenue | Champions + Loyal: 72% of sales from 45% of customers (rebuilt RFM rules) |
| Price doesn't always lower quantity | Price has no effect because 89% of purchases are 2 packs at every price |
| ARIMA forecast of monthly sales | Removed: 12 monthly points are too few to fit a forecast, and the series is flat |
| Salsa dips counted as chips; a 400-pack bulk buyer counted as a customer | Removed (15,169 rows, $114,637 of sales) |
| — | **New:** the 2-pack habit and the two single-pack weeks |
| — | **New:** the two store groups and what separates them |

The project itself was also cleaned up: one notebook instead of three, no hard-coded `C:\Users\...` paths, and shared code in `src/` so the notebook and dashboard always agree.

## Recommendations

1. **Protect the 2-pack mechanic.** If the August and May weeks were a paused multi-buy offer, the pause cost about $13.5k in 14 days. Check the promotion calendar and avoid gaps.
2. **Investigate the 124 low-sales stores.** Their shoppers buy single packs a third of the time and come back 1.6 times a year. Check whether the multi-buy offer and full range run there first.
3. **Win back the "At risk" regulars.** 6,033 customers who bought about 4 times a year haven't been back for 5–6 months. They're reachable through their loyalty cards.
4. **Range around mid-size packs and premium brands.** Kettle, Doritos, Smiths and Pringles take 56% of sales, and shoppers pay for brand rather than trading up to bigger packs.
5. **Plan stock for Christmas week only.** No other seasonal peak exists.

## Run the dashboard

An interactive Dash app with date, store group, brand and pack-size filters. It shows KPI cards, daily sales with the single-pack weeks marked, basket size, the store distribution, customer segments, brands and pack sizes.

![Dashboard: filters, KPI cards and daily sales with the two single-pack weeks shaded](dashboard/screenshots/01_overview.png)

![Dashboard: packs bought per purchase, and full-year stores by annual sales](dashboard/screenshots/02_baskets_and_stores.png)

![Dashboard: sales by customer segment, top brands and pack size](dashboard/screenshots/03_segments_brands_packs.png)

To run it locally:

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python dashboard/app.py           # then open http://127.0.0.1:8050
```

## Methods

- **Cleaning:** removed one duplicate row, 7 salsa dip products and one bulk-buying card. Standardised 8 brand-name variants, and parsed pack size, including names with a capital "G".
- **Sales drivers:** monthly sales per trading day split into customers per day × visits per customer × spend per visit.
- **2-pack analysis:** daily share of single-pack purchases, comparing the two unusual weeks with all other days.
- **Customers:** a concentration curve, plus RFM segments built from recency and frequency thresholds. Quartiles don't work here because most customers buy only 1–3 times, and spend tracks frequency (r = 0.96).
- **Stores:** full-year stores only (259 of 271). The store-to-store spread in log sales is split into number of customers, visits per customer and spend per visit.

## Repository structure

```
chips-category-review/
├── Chips Category Review - Analysis.ipynb   # the full analysis, 8 sections
├── src/
│   ├── chips.py                # cleaning and metrics, shared by notebook and dashboard
│   └── charts.py               # Matplotlib charts for the notebook and README
├── dashboard/
│   ├── app.py                  # Dash app
│   ├── screenshots/            # dashboard screenshots
│   └── assets/style.css
├── scripts/
│   └── run_analysis.py         # regenerates figures/ and results/
├── data/
│   └── QVI_transaction_data.csv.gz
├── figures/                    # charts used in the notebook and this README
├── results/                    # summary tables written by run_analysis.py
├── v1/                         # version 1 notebook, deck and dashboard
├── requirements.txt
├── LICENSE
└── README.md
```

## Data

`data/QVI_transaction_data.csv.gz`: 264,836 rows, one per product per purchase, with date, store, loyalty card, transaction, product, quantity and sales. It comes from the Quantium Data Analytics virtual experience. The companion customer file (life stage and premium/budget segment) isn't included, so segments here are based on behaviour only.

## Limitations

- It's a training dataset and may be simplified compared with real retail data.
- It has no customer demographics, promotions, store formats or locations. The single-pack weeks and the store groups are strong patterns to investigate, not proven causes.
- One year of data can't separate seasonality from one-off events.

## License

Code under the [MIT License](LICENSE). The dataset belongs to Quantium and is not covered by this licence.

## Tech

Python · pandas · NumPy · Matplotlib · Dash · Plotly · Jupyter

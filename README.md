# Supply Chain Demand Forecasting & Inventory Optimization

An end-to-end Python analytics project that forecasts daily retail demand for high-revenue UK SKUs and translates predictions into **actionable inventory replenishment policies** (safety stock, reorder points, and EOQ) using real transaction data.

![Forecast and inventory results](outputs/forecast_and_inventory.png)

---

## Key Results

* **Forecast accuracy:** Selected models achieved an unweighted average holdout MAE of **48.1 units/day**, compared to **85.8 units/day** for the weekly seasonal naive baseline (**~44% reduction** in average error).
* **Model selection discipline:** Gradient boosting outperformed the baseline on **5 of 10 SKUs** based strictly on validation MAE—without peeking at the holdout test set.
* **Largest gains on high-volume SKUs:**
  * `85099B`: test MAE reduced from **270.6 → 83.9 units/day** (WAPE: 201.0% → 62.3%).
  * `84879`: test MAE reduced from **263.1 → 87.2 units/day** (WAPE: 193.8% → 64.3%).
* **Exception flagged for planners:** SKU `22502` recorded **zero demand** across both validation and holdout periods. Rather than blindly automating replenishment, it is flagged for stockout/discontinuation review.
* **Inventory recommendations:** Under the planning scenario (7-day lead time, 95% service target), reorder points range from **0 to 1,322 units** across the 10 SKUs.

---

## Business Questions Answered

1. Can a lag-feature gradient boosting model outperform a 7-day seasonal naive baseline on real retail sales?
2. How much **safety stock**, what **reorder point**, and what **order quantity (EOQ)** should planners set for each SKU?
3. Which SKUs exhibit zero or volatile demand and require manual review instead of automated replenishment?

---

## Model & Inventory Results Summary

### Holdout Forecast Performance (28-day untouched test window)

| SKU | Selected Model (by Val MAE) | Naive Test MAE | GB Test MAE | Selected Test WAPE |
|---|---|---:|---:|---:|
| `22423` | `weekly_naive` | 27.82 | 16.16 | 95.6% |
| `47566` | `weekly_naive` | 21.82 | 22.94 | 82.0% |
| `85123A` | `gradient_boosting` | 64.18 | 75.57 | 68.2% |
| `23166` | `gradient_boosting` | 24.36 | 23.12 | 90.7% |
| `85099B` | `gradient_boosting` | 270.64 | 83.92 | 62.3% |
| `22502` | `weekly_naive` | 0.00 | 0.19 | N/A (zero demand) |
| `84879` | `gradient_boosting` | 263.07 | 87.25 | 64.3% |
| `79321` | `weekly_naive` | 77.14 | 57.37 | 109.3% |
| `22386` | `gradient_boosting` | 79.57 | 55.15 | 112.7% |
| `23298` | `weekly_naive` | 29.61 | 26.94 | 99.4% |

*(Full validation and test metrics are available in [`outputs/model_comparison.csv`](outputs/model_comparison.csv).)*

### Illustrative Inventory Policy (7-day lead time, 95% service target)

| SKU | Selected Model | Daily Forecast | Safety Stock | Reorder Point | EOQ |
|---|---|---:|---:|---:|---:|
| `85099B` | `gradient_boosting` | 109.5 | 555 | 1,322 | 2,262 |
| `84879` | `gradient_boosting` | 105.4 | 545 | 1,283 | 2,435 |
| `79321` | `weekly_naive` | 62.3 | 625 | 1,061 | 1,041 |
| `85123A` | `gradient_boosting` | 71.5 | 415 | 915 | 1,533 |
| `22386` | `gradient_boosting` | 52.4 | 363 | 729 | 1,551 |
| `22423` | `weekly_naive` | 39.1 | 197 | 471 | 528 |
| `23298` | `weekly_naive` | 11.9 | 287 | 370 | 457 |
| `47566` | `weekly_naive` | 15.0 | 262 | 367 | 499 |
| `23166` | `gradient_boosting` | 6.6 | 233 | 279 | 761 |
| `22502` | `weekly_naive` | 0.0 | 0 | 0 | 0 |

*(All values are illustrative planning outputs—see Assumptions & Limitations below. Full table in [`outputs/inventory_policy.csv`](outputs/inventory_policy.csv).)*

---

## Methodology

1. **Data preparation:** Aggregates positive-quantity, positive-price UK merchandise transactions (5-digit product codes with optional letter suffix) to daily SKU-level sales. Days without observed sales are filled with zero; the final partial trading day is excluded.
2. **Leakage-free split:** Ranks and selects the top 10 highest-revenue SKUs *before* validation/testing, then reserves the final two 28-day windows for **validation** and **untouched holdout testing**.
3. **Modeling & recursive forecasting:** Compares:
   * **Weekly seasonal naive baseline** (7-day lag)
   * **Gradient Boosting** using 1/7/14/28-day lags, trailing means, day of week, and month
   
   Multi-step predictions recursively feed forecasted values back into future lag features—holdout actuals are never leaked.
4. **Evaluation & selection:** Selects the winning model per SKU strictly by **validation MAE**. Reports holdout **MAE** and **WAPE** (`N/A` where total actual demand is zero).
5. **Inventory policy formulas:** Refits on all available history to generate a 28-day forecast and estimates replenishment parameters under the planning scenario (**7-day lead time**, **95% nominal service target**, **£25 ordering cost**, **20% annual holding rate** using historical selling price as a proxy):
   * **Safety Stock** = $z \times \sigma_{\text{residual}} \times \sqrt{L}$
   * **Reorder Point (ROP)** = $(\hat{d} \times L) + \text{Safety Stock}$
   * **Economic Order Quantity (EOQ)** = $\sqrt{\frac{2 D S}{H}}$

---

## Project Structure

```text
supply-chain-demand-forecasting/
├── data/
│   └── daily_uk_sales.csv.gz        # Aggregated daily UK merchandise sales
├── outputs/
│   ├── business_summary.md          # Key findings and operational caveats
│   ├── forecast_and_inventory.png   # Visual report
│   ├── future_forecasts.csv         # 28-day forward forecasts per SKU
│   ├── holdout_forecasts.csv        # Holdout actuals vs. predictions
│   ├── inventory_policy.csv         # Safety stock, reorder point, EOQ per SKU
│   └── model_comparison.csv         # Validation & test metrics per SKU
├── tests/
│   └── test_project.py              # Unit tests
├── requirements.txt
└── run.py                           # End-to-end pipeline script
```

---

## Quick Start

Requires **Python 3.10+**.

```powershell
# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
python -m unittest discover -s tests
```

On macOS/Linux, activate the virtual environment with `source .venv/bin/activate`.

### Tech Stack
`Python` · `pandas` · `NumPy` · `SciPy` · `scikit-learn` · `Matplotlib` · `unittest`

---

## Assumptions, Limitations & Next Steps

* **Observed sales ≠ unconstrained demand:** The source dataset does not track stockouts, promotions, lead times, or cost of goods sold.
* **Illustrative inventory figures:** Selling price is used as a holding-cost proxy, ordering cost is fixed at £25, and forecast errors are treated as independent. Validate real supplier lead times and costs before applying operationally.
* **Planned improvements:**
  * Rolling-origin cross-validation across multiple time folds.
  * Sensitivity analysis varying lead times (e.g., 5–14 days) and service levels (90%–99%).
  * Intermittent-demand models (e.g., Croston / SBA) for low-velocity SKUs.

---

## Data Source & Attribution

Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository.  
DOI: [10.24432/C5BW33](https://doi.org/10.24432/C5BW33) · License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · Source: [archive.ics.uci.edu/dataset/352/online+retail](https://archive.ics.uci.edu/dataset/352/online+retail).

The included dataset (`data/daily_uk_sales.csv.gz`) is transformed from the original source with attribution retained. *(Note: This portfolio repository was prepared with AI assistance; be sure to run, review, and adapt the code so you can explain every modeling and business decision.)*

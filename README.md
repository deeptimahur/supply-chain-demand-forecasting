# Supply Chain Demand Forecasting & Inventory Optimization

Predict observed demand for high-revenue UK products and translate forecasts into **inventory policy recommendations**. This portfolio implementation was prepared with AI assistance; reproduce it and explain the decisions before using it in interviews.

![Forecast and inventory results](outputs/forecast_and_inventory.png)

## Business questions
- Can a lag-feature gradient boosting model improve on a weekly seasonal naive baseline?
- How many units should inventory planners hold as safety stock? When and how much should they reorder?
- Which SKUs require further investigation rather than automatic replenishment?

## How to run
Use Python 3.10+.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
python -m unittest discover -s tests
```

On macOS/Linux use `source .venv/bin/activate`.

## Workflow
1. The included daily data is aggregated from positive-quantity, positive-price UK merchandise transactions. Dates with no observed sales for a SKU are filled with zero. Final partial trading day is excluded.
2. Choose the ten highest-revenue SKUs **before** validation/test. Reserve the final two 28-day periods for validation and untouched holdout testing.
3. Compare a seven-day naive baseline and gradient boosting with 1/7/14/28-day lag features, trailing means, weekday and month. Each prediction recursively feeds future lag features; holdout actuals are never used in the forecast.
4. Choose the model by validation MAE. Evaluate both models on holdout MAE and WAPE (undefined where total actual demand is zero).
5. Generate a fresh 28-day forecast after refitting. Estimate replenishment using safety stock, reorder point and EOQ:
   - Safety stock = z × daily forecast residual SD × square root of lead time
   - Reorder point = expected daily demand × lead time + safety stock
   - EOQ = square root of (2 × annualized demand × ordering cost / annual unit holding cost)
6. Review the inventory policy and business summary. The planning scenario uses 7-day lead time, 95% nominal service target, £25 ordering cost and annual holding rate of 20% of historical selling price as a proxy.

## Outputs
| File | Purpose |
|---|---|
| model_comparison.csv | Validation and test accuracy per SKU, model chosen |
| holdout_forecasts.csv | Actual vs forecast observations |
| future_forecasts.csv | 28 future dates and quantities per SKU |
| inventory_policy.csv | EOQ, reorder point, safety stock |
| business_summary.md | Measured results and caveats |
| forecast_and_inventory.png | Visual report |

The summary uses real observations, not simulated performance. Improve the project by adding sensitivity analysis for lead times and service levels, and compare multiple rolling-origin folds.

## Source and limitations
Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33 — [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source: https://archive.ics.uci.edu/dataset/352/online+retail. Data transformed by aggregating daily units and revenue for positive UK merchandise lines (five-digit product codes with an optional letter). The included data is derived from the source; attribution retained.

This is historical observed sales, not unconstrained demand. No stockouts, lead times, cost of goods, or procurement data are provided. Inventory figures are **illustrative**, not measured savings or a guaranteed service level. Demand spikes may produce unstable estimates; investigate inactive SKUs. Forecast uncertainty is approximated using independent forecast errors.

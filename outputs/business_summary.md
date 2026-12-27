# Business summary
- Selected 10 UK product SKUs by revenue before the validation/test periods.
- Selected-model average holdout MAE: **48.1 units/day**; seasonal naive comparison: **85.8**. This is an unweighted SKU average, not aggregate error.
- Gradient boosting was selected for 5 of 10 SKUs based only on validation MAE.
- Reorder points range from 0 to 1,322 units under the assumed seven-day lead time and 95% service target.
- Use the output inventory policy to prioritize supplier discussions and stock planning; validate actual costs, lead times and stockout history before using operationally. Investigate zero-demand SKUs for possible discontinuation or stockouts before treating them as inactive.
- Observed sales are not unconstrained demand; the data lacks stock availability and procurement costs. Forecast errors are volatile, EOQ is a scenario, not a measured savings claim.

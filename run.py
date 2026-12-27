"""Original, reproducible retail demand and replenishment analysis."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from scipy.stats import norm

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"outputs"
H=28
# Costs and lead times are scenario assumptions, not observed in retail source.
ORDER_COST=25.0
HOLDING_RATE=.20
LEAD_DAYS=7
SERVICE_LEVEL=.95

def features(history, date):
    a=np.asarray(history,dtype=float)
    return [a[-1],a[-7],a[-14],a[-28],a[-7:].mean(),a[-28:].mean(),date.dayofweek,date.month]

def forecast(train, dates, model_name):
    hist=list(train.astype(float))
    if model_name=="gradient_boosting":
        X=[features(hist[:i],train.index[i]) for i in range(28,len(hist))]
        y=hist[28:]
        model=GradientBoostingRegressor(n_estimators=100,max_depth=2,learning_rate=.05,random_state=42,loss="huber").fit(X,y)
    result=[]
    for date in dates:
        prediction=hist[-7] if model_name=="weekly_naive" else model.predict([features(hist,date)])[0]
        prediction=max(0,float(prediction)); result.append(prediction); hist.append(prediction)
    return np.array(result)

def mae(actual,pred):
    return float(np.mean(np.abs(np.asarray(actual)-pred)))

def run():
    OUT.mkdir(exist_ok=True)
    df=pd.read_csv(ROOT/"data/daily_uk_sales.csv.gz",parse_dates=["date"],dtype={"StockCode":str})
    full=pd.date_range(df.date.min(),df.date.max(),freq="D")
    # Exclude final day (partial trading day); by calendar convention, closed days are zero observed sales.
    full=full[:-1]
    train_cut=full[-2*H]
    top=(df[df.date<train_cut].groupby("StockCode").revenue.sum().nlargest(10).index)
    model_rows=[]; records=[]; inventory=[]; future_rows=[]
    future=pd.date_range(full[-1]+pd.Timedelta(days=1),periods=H)
    for sku in top:
        subset=df[df.StockCode==sku].set_index("date").sort_index()
        y=subset.units.reindex(full,fill_value=0)
        initial=y.iloc[:-2*H]; val=y.iloc[-2*H:-H]; test=y.iloc[-H:]
        models=["weekly_naive","gradient_boosting"]
        val_scores={m:mae(val,forecast(initial,val.index,m)) for m in models}
        best=min(models,key=val_scores.get)
        train=y.iloc[:-H]
        test_preds={m:forecast(train,test.index,m) for m in models}
        for m in models:
            pred=test_preds[m]; error=np.abs(test.values-pred).sum()
            model_rows.append({"sku":sku,"model":m,"validation_mae":val_scores[m],"test_mae":mae(test,pred),"test_wape_pct":100*error/test.sum() if test.sum()>0 else np.nan,"selected":m==best})
        prediction=test_preds[best]
        for date,a,b in zip(test.index,test.values,prediction):
            records.append({"sku":sku,"date":date,"actual_units":a,"forecast_units":b})
        next_pred=forecast(y,future,best)
        for date,b in zip(future,next_pred):
            future_rows.append({"sku":sku,"date":date,"forecast_units":b})
        # Heuristic independent daily forecast-error assumption; selling price used as proxy for unit cost.
        error_sd=float(np.std(test.values-prediction,ddof=1))
        price=float(subset.revenue.sum()/subset.units.sum())
        daily=float(next_pred.mean())
        annual=daily*365
        hold=max(.01,price*HOLDING_RATE)
        safety=norm.ppf(SERVICE_LEVEL)*error_sd*np.sqrt(LEAD_DAYS)
        rop=int(np.ceil(daily*LEAD_DAYS+safety))
        eoq=int(np.ceil(np.sqrt(2*annual*ORDER_COST/hold)))
        inventory.append({"sku":sku,"selected_model":best,"daily_forecast":daily,"annualized_units":annual,"price_proxy_gbp":price,"lead_days_assumed":LEAD_DAYS,"service_target":SERVICE_LEVEL,"safety_stock_units":int(np.ceil(safety)),"reorder_point_units":rop,"eoq_units":eoq})
    scores=pd.DataFrame(model_rows); inv=pd.DataFrame(inventory); hist=pd.DataFrame(records); forecasts=pd.DataFrame(future_rows)
    assert len(scores)==20 and len(inv)==10 and (inv.reorder_point_units>=inv.safety_stock_units).all()
    for name,frame in [("model_comparison",scores),("holdout_forecasts",hist),("future_forecasts",forecasts),("inventory_policy",inv)]:
        frame.to_csv(OUT/f"{name}.csv",index=False,float_format="%.4f")
    fig,axs=plt.subplots(2,1,figsize=(10,7),layout="constrained")
    sample=hist[hist.sku==top[0]]
    axs[0].plot(sample.date,sample.actual_units,label="Observed",color="#155e75"); axs[0].plot(sample.date,sample.forecast_units,label="Forecast",color="#ea580c"); axs[0].set_title(f"Holdout: SKU {top[0]}"); axs[0].legend(); axs[0].set_ylabel("Units"); axs[0].xaxis.set_major_locator(mdates.DayLocator(interval=7)); axs[0].xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    inv.sort_values("reorder_point_units").plot.barh(x="sku",y="reorder_point_units",ax=axs[1],legend=False,color="#155e75"); axs[1].set_title("Illustrative reorder points"); axs[1].set_xlabel("Units"); axs[1].set_ylabel("Product SKU")
    fig.savefig(OUT/"forecast_and_inventory.png",dpi=150); plt.close(fig)
    chosen=scores[scores.selected]; base=scores[scores.model=="weekly_naive"]
    selected_mae=chosen.test_mae.mean(); baseline_mae=base.test_mae.mean()
    (OUT/"business_summary.md").write_text(f"""# Business summary
- Selected 10 UK product SKUs by revenue before the validation/test periods.
- Selected-model average holdout MAE: **{selected_mae:.1f} units/day**; seasonal naive comparison: **{baseline_mae:.1f}**. This is an unweighted SKU average, not aggregate error.
- Gradient boosting was selected for {sum(chosen.model=='gradient_boosting')} of 10 SKUs based only on validation MAE.
- Reorder points range from {inv.reorder_point_units.min():,} to {inv.reorder_point_units.max():,} units under the assumed seven-day lead time and 95% service target.
- Use the output inventory policy to prioritize supplier discussions and stock planning; validate actual costs, lead times and stockout history before using operationally. Investigate zero-demand SKUs for possible discontinuation or stockouts before treating them as inactive.
- Observed sales are not unconstrained demand; the data lacks stock availability and procurement costs. Forecast errors are volatile, EOQ is a scenario, not a measured savings claim.
""",encoding="utf-8")
    print(f"Validated {len(inv)} SKU policies. Avg MAE {selected_mae:.2f} vs naive {baseline_mae:.2f}")
if __name__=="__main__": run()

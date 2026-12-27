import unittest
from pathlib import Path
import pandas as pd
import numpy as np
from run import forecast,mae
ROOT=Path(__file__).resolve().parents[1]
class ProjectTests(unittest.TestCase):
    def test_naive(self):
        dates=pd.date_range("2020-01-01",periods=35)
        hist=pd.Series(np.arange(35),index=dates)
        future=pd.date_range(dates[-1]+pd.Timedelta(days=1),periods=14)
        self.assertTrue(np.allclose(forecast(hist,future,"weekly_naive"),np.tile(np.arange(28,35),2)))
    def test_artifacts(self):
        p=pd.read_csv(ROOT/"outputs/inventory_policy.csv")
        m=pd.read_csv(ROOT/"outputs/model_comparison.csv")
        f=pd.read_csv(ROOT/"outputs/future_forecasts.csv")
        self.assertEqual(len(p),10)
        self.assertTrue((p.reorder_point_units>=p.safety_stock_units).all())
        self.assertEqual(len(m[m.selected]),10)
        self.assertTrue((f.groupby("sku").size()==28).all())
if __name__=="__main__": unittest.main()

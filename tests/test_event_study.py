import sys
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from event_study import market_model,exact_window,test_car as car_test,holm,summarize,verify_report_tables,verify_reference

class EventStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events=pd.read_csv(ROOT/"data/event_level_car.csv")
        cls.aar=pd.read_csv(ROOT/"data/daily_aar_caar.csv")
        cls.summary=summarize(cls.events)
    def test_ols_exact_synthetic(self):
        m=np.linspace(-.03,.03,40)
        a,b,r2=market_model(.002+1.4*m,m)
        self.assertAlmostEqual(a,.002)
        self.assertAlmostEqual(b,1.4)
        self.assertAlmostEqual(r2,1)
    def test_window_rejects_duplicate(self):
        f=pd.DataFrame({"tau":[-1,-1,1],"stock_return":[.1,.1,.1],"market_return":[0.,0.,0.]})
        with self.assertRaises(ValueError): exact_window(f,-1,1)
    def test_reference_and_t_tests(self):
        verify_report_tables(self.events);verify_reference(self.summary)
    def test_date_alignment_and_counts(self):
        self.assertEqual(len(self.events),22)
        self.assertEqual(sum(self.events.tickers.str.split(",").str.len()),24)
        moved=self.events[self.events.shift_trading_days==1]
        self.assertEqual(set(moved.tickers),{"ADBE","CSCO","ORCL","NKE","SBUX"})
        self.assertEqual(self.events.aligned_day0.nunique(),20)
        unchanged=self.events[self.events.shift_trading_days==0]
        np.testing.assert_allclose(unchanged.original_main,unchanged.aligned_main,atol=1e-12)
    def test_aar_car_identity(self):
        for method,lo,hi,car in [("original",-1,1,"original_main"),("original",-5,5,"original_wide"),
                                 ("aligned",-1,1,"aligned_main"),("aligned",-5,4,"aligned_wide_common")]:
            a=self.aar[(self.aar.method==method)&self.aar.tau.between(lo,hi)]
            self.assertAlmostEqual(a.aar.sum(),self.events[car].mean(),places=12)
    def test_inference_and_holm(self):
        x=self.summary.query("method=='aligned_date_grouped' and window_name=='post_common'").iloc[0]
        self.assertAlmostEqual(x.p_value,.03124970749,places=8)
        self.assertAlmostEqual(x.holm_p_within_grouped_family,.09374912248,places=8)
        np.testing.assert_allclose(holm([.03,.25,.1]),[.09,.25,.2])
        self.assertTrue(car_test([-.1,.05,.03])["ci_low"] < 0 < car_test([-.1,.05,.03])["ci_high"])

if __name__=="__main__": unittest.main()

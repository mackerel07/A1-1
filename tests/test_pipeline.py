from pathlib import Path
import unittest
import numpy as np
import pandas as pd
from src.pipeline import DataAnalyzer


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.a = DataAnalyzer(Path(__file__).resolve().parents[1] / 'data' / 'retail.csv.gz')

    def test_axes(self):
        x = np.array([[[0, 2], [0, 2]], [[4, 4], [4, 4]]])
        mean, std = self.a.image_stats(x)
        np.testing.assert_allclose(mean, [1, 4])
        np.testing.assert_allclose(std, [1, 0])

    def test_group_and_fallback(self):
        self.a.df = pd.DataFrame(dict(stock_code=list('aaabc'), word_count=[1,3,None,9,None]))
        self.assertEqual(self.a.handle_missing_values().word_count.tolist(), [1,3,2,9,3])

    def test_iqr(self):
        x = pd.DataFrame({'x': [0,1,2,3,8]})
        out, b = self.a.detect_outliers('x', frame=x)
        self.assertEqual(b['upper'], 6)
        self.assertEqual(out.flag.sum(), 1)
        self.assertEqual(out.after.max(), 6)
        self.assertEqual(x.x.max(), 8)
        self.assertEqual(self.a.detect_outliers('x', 2.5, x)[0].flag.sum(), 0)

    def test_date_orders_and_ties(self):
        sample = pd.DataFrame(dict(customer_id=list('aabc'), order_id=['1','1','2','3'],
                                   order_date=pd.to_datetime(['2021-02-01 23:00']*3+['2021-02-03 00:00']),
                                   amount=[1,2,3,4]))
        r = self.a.calculate_rfm(frame=sample,reference_date='2021-02-02')
        self.assertEqual(r.index.tolist(), ['a','b'])
        self.assertEqual(r.loc['a',['R','F','M']].tolist(), [1,1,3])
        self.assertEqual(r.M_score.nunique(), 1)

    def test_snapshot(self):
        self.assertEqual(self.a.load_data().shape, (541909,8))
        self.a.add_features()
        d = self.a.handle_missing_values()
        self.assertEqual(d.photo_mean.count(), 1639)
        self.assertTrue(d[['image_mean','image_std','word_count']].notna().all().all())
        sales = self.a.purchases()
        r = self.a.calculate_rfm(frame=sales)
        self.assertEqual((len(sales),len(r),r.F.sum()), (396337,4334,18402))
        self.assertAlmostEqual(r.M.sum(),8761066.65,places=2)
        self.assertEqual(r.segment.nunique(),6)
        self.assertEqual(r.loc['17850','segment'],'At risk')
        self.assertEqual(r.loc['12347','segment'],'VIP')
        self.assertEqual(r.segment.eq('VIP').sum(),642)

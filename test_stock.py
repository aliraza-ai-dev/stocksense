import unittest
import pandas as pd
import numpy as np
from fastapi.testclient import TestClient
from api import app
from forecast import choose, daily, predictors, simple, metrics
from policy import plan, tune

client = TestClient(app)
log = pd.read_csv('reports/backtest.csv')


class Checks(unittest.TestCase):
    def test_coverage(self):
        x = daily(pd.read_csv('data/lines.csv',dtype={'sku':str}))
        self.assertEqual(x.shape,(373,10))
        self.assertEqual(int(x.sum().sum()),206772)

    def test_week(self):
        a = pd.DataFrame({'units':range(28)})
        np.testing.assert_array_equal(simple(a)['Repeat week'][:7,0],range(21,28))

    def test_lags(self):
        a = np.arange(1,29).reshape(-1,1)
        np.testing.assert_allclose(predictors(a,0)[0,-5:],[28,22,15,25,14.5])

    def test_no_test_selection(self):
        copy = log.copy()
        copy.loc[copy.stage=='test','actual'] = 0
        self.assertEqual(choose(copy),choose(log))
        self.assertEqual(tune(copy,choose(log)),tune(log,choose(log)))

    def test_backtest(self):
        self.assertEqual(len(log),840)
        self.assertEqual(choose(log),'ARIMA')
        self.assertAlmostEqual(metrics(log[log.stage=='test']).loc[('ARIMA',30),'wape'],.30383,4)

    def test_supply_gap(self):
        p = plan([10]*30,15,3,20,1)
        self.assertEqual((p['lead_gap'],p['review_order'],p['reorder_point']),(15,345,90))

    def test_excess(self):
        p = plan([10]*30,400,7,20,2)
        self.assertEqual((p['review_order'],p['holding_cost']),(0,80))

    def test_api(self):
        self.assertEqual(len(client.get('/catalog').json()),10)
        self.assertEqual(client.post('/plan',json={'sku':'21181','stock':500}).json()['review_order'],642)

    def test_bad_values(self):
        for values, status in [({'lead':31},422),({'stock':-1},422),({'sku':'none'},404)]:
            self.assertEqual(client.post('/plan',json={'sku':'21181','stock':500}|values).status_code,status)

"""Daily unit forecasts with expanding training windows."""
import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from xgboost import XGBRegressor

HORIZONS = (7, 14, 30)


def daily(lines):
    d = lines.copy()
    d['date'] = pd.to_datetime(d.date)
    assert d.notna().all().all() and d.units.gt(0).all()
    totals = d.groupby(['date','sku']).units.sum().unstack(fill_value=0)
    dates = pd.date_range('2010-12-01','2011-12-08')
    return totals.reindex(dates,fill_value=0).sort_index(axis=1)


def simple(history):
    a = history.to_numpy(dtype=float)
    return {'Repeat week':np.tile(a[-7:],(5,1))[:30],
            'Mean 28':np.tile(a[-28:].mean(axis=0),(30,1))}


def arima(history):
    # ARIMA(1,0,0) with a constant. Estimate separately per product.
    paths = []
    for sku in history:
        fit = ARIMA(history[sku].to_numpy(dtype=float),order=(1,0,0)).fit()
        paths.append(fit.forecast(30))
    return np.maximum(0,np.column_stack(paths))


def predictors(past, weekday):
    n = past.shape[1]
    return np.column_stack([np.eye(n), np.tile(np.eye(7)[weekday],(n,1)),
                            past[-1],past[-7],past[-14],
                            past[-7:].mean(0),past[-28:].mean(0)])


def boosted(history):
    a = history.to_numpy(dtype=float)
    x = np.vstack([predictors(a[:i],history.index[i].weekday())
                   for i in range(28,len(a))])
    model = XGBRegressor(n_estimators=100, max_depth=3, learning_rate=.06,
                         objective='count:poisson', n_jobs=1, random_state=42)
    model.fit(x,a[28:].ravel())
    for step in range(1,31):
        wd = (history.index[-1].weekday()+step)%7
        pred = model.predict(predictors(a,wd))
        a = np.vstack([a,pred])
    return a[-30:]


def candidates(history):
    return {**simple(history),'ARIMA':arima(history),'XGBoost':boosted(history)}


def backtest(sales):
    rows = []
    for cut in range(len(sales)-210,len(sales),30):
        history, future = sales.iloc[:cut], sales.iloc[cut:cut+30]
        stage = 'validation' if cut < len(sales)-90 else 'test'
        for method, path in candidates(history).items():
            for h in HORIZONS:
                actual = future.iloc[:h].sum()
                for sku, pred in zip(sales.columns,path[:h].sum(axis=0)):
                    rows.append([stage,str(future.index[0].date()),method,
                                 h,sku,actual[sku],pred])
    return pd.DataFrame(rows,columns=['stage','start','method','days',
                                     'sku','actual','pred'])


def metrics(frame):
    t = frame.assign(error=(frame.pred-frame.actual).abs(),
                     signed=frame.pred-frame.actual)
    g = t.groupby(['method','days'])[['error','actual','signed']].sum()
    return g.assign(wape=g.error/g.actual,bias=g.signed/g.actual)


def choose(log):
    scores = metrics(log[log.stage=='validation'])
    return scores.wape.groupby('method').mean().idxmin()

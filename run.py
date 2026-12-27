from forecast import daily, backtest, choose, metrics, candidates, pd
from policy import tune, costs
import json
from pathlib import Path


def run():
    lines = pd.read_csv('data/lines.csv',dtype={'sku':str})
    sales = daily(lines)
    print(sales.shape, sales.sum().sum(), sales.index[-210])
    log = backtest(sales)
    winner = choose(log)
    print(winner)
    for phase in ['validation','test']:
        print(metrics(log[log.stage==phase]).round(4))
    log.to_csv('reports/backtest.csv',index=False)
    plans = candidates(sales)
    print(pd.DataFrame(plans[winner].sum(0),index=sales.columns))
    names = lines.groupby('sku').item.first()
    items = [dict(sku=s, name=names[s], history=sales[s].iloc[-56:].tolist(),
                  path=plans[winner][:,i].round(6).tolist()) for i,s in enumerate(sales)]
    buffer, grid = tune(log,winner)
    test = log[log.stage=='test']
    sample = test[(test.method==winner)&(test.days==30)]
    print(buffer,costs(sample,0),costs(sample,buffer))
    summary = metrics(test).reset_index().to_dict('records')
    payload = dict(model=winner,items=items,buffer=buffer,summary=summary,
                   unbuffered=costs(sample,0),buffered=costs(sample,buffer))
    page = Path('web/template.html').read_text(encoding='utf8')
    Path('web/index.html').write_text(page.replace('__BUNDLE__',json.dumps(payload)),encoding='utf8')
    Path('reports/forecast.json').write_text(json.dumps(payload,indent=2))


if __name__=='__main__':
    run()

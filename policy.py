"""One-period cost comparison and a lead-time aware review rule."""
from math import ceil


def costs(rows, buffer_pct, shortage=4, holding=1):
    target = rows.pred.map(ceil) + (rows.pred*buffer_pct/100).map(ceil)
    return float(((rows.actual-target).clip(lower=0)*shortage +
                  (target-rows.actual).clip(lower=0)*holding).sum())


def tune(log, winner):
    rows = log[(log.method==winner) & (log.days==30)]
    valid = rows[rows.stage=='validation']
    grid = {pct:costs(valid,pct) for pct in range(0,101,5)}
    return min(grid,key=grid.get),grid


def plan(path, stock, lead, buffer_pct, holding, factor=1.0):
    if not (0 <= stock and 1 <= lead <= 30 and 0 <= buffer_pct <= 100
            and len(path)==30 and holding>=0 and factor>0):
        raise ValueError('Invalid planning inputs')
    units = [x*factor for x in path]
    total = sum(units)
    safety = ceil(total*buffer_pct/100)
    target = ceil(total)+safety
    arrival = sum(units[:lead])
    trigger = ceil(arrival)+safety
    excess = max(0,stock-target)
    return dict(d7=round(sum(units[:7]),2), d14=round(sum(units[:14]),2),
                d30=round(total,2),safety=safety,target=target,
                reorder_point=trigger,review_order=max(0,target-stock),
                lead_gap=max(0,ceil(arrival)-stock), excess=excess,
                holding_cost=round(excess*holding,2))

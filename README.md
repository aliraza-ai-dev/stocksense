# StockSense | Sales forecasts and replenishment

[Interactive demo](https://alirazaml.me/demos/stocksense/) · [Notebook](StockSense.ipynb) · [Case study](https://alirazaml.me/#/projects/stocksense)

Ali Raza · Time series · Retail planning

The best average forecast still underestimated sales. I compared four forecasting methods on ten frequently purchased UK products, then tested how much inventory buffer made sense under an explicit cost assumption.

![StockSense interactive replay](preview.png)

## Try it
Open web/index.html directly. Product 21181 starts at 500 assumed units. Reduce stock to 100 to see the gap before delivery, then try 1,300 to see excess. Change the supplier delay or simulate a demand shock. This is a historical replay as of 8 December 2011. No purchases are placed.

## Held-out WAPE
| Method | 7 days | 14 days | 30 days |
|---|---:|---:|---:|
| ARIMA(1,0,0) | 47.59% | 38.76% | 30.38% |
| Mean of past 28 days | 55.69% | 45.31% | 31.63% |
| Repeat last week | 78.70% | 82.74% | 75.81% |
| Recursive XGBoost | 58.24% | 50.91% | 33.81% |

WAPE sums absolute errors on SKU-level horizon totals divided by total observed units. The three horizons overlap and are scored separately. The first four expanding windows selected ARIMA on average WAPE. Three subsequent 30-day test windows began on September 10, October 10 and November 9, 2011. Models refit at each origin. The final forecast through January 7, 2012 has no evaluation labels here.

ARIMA had -22.23% signed bias at 30 days. In the last test window SKU 84879 sold 5,312 units against a forecast of about 2,482. A single year is insufficient to establish annual effects.

## Inventory assumptions
Each period starts at a hypothetical target of rounded-up 30-day sales plus a separately rounded-up safety buffer. Validation compared 21 buffers (0–100% by 5 points) under a shortage penalty of four per unit versus one for excess. A 20% buffer reduced simulated held-out mismatch cost from 66,538 to 47,611 (28.45%). These are cost units, not measured financial savings. There is no carryover or supplier simulation in the cost comparison.

At a scheduled review, suggested order = max(0, target - on hand). Separately monitor the reorder point (rounded lead-time sales + safety) between reviews. There are no pending orders, backorders, pack constraints or stock corrections. The gap before delivery is the projected shortfall over the first lead days. The holding-cost scenario applies to stock above target only.

## Run
Python 3.12 in a clean environment. Linux x86-64 reference. On other platforms substitute xgboost of the same version if xgboost-cpu has no compatible wheel.

    python -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python run.py
    python -m unittest -v
    python -m uvicorn api:app

On Windows use .venv\Scripts\activate. StockSense.ipynb embeds the filtered CSV. forecast.py builds daily matrices and rolling forecasts. policy.py evaluates stock targets. run.py overwrites reports and web/index.html using web/template.html. Restart the API after rebuilding.

Visit http://127.0.0.1:8000/docs to inspect GET /catalog or POST /plan with:

    {"sku":"21181","stock":500,"lead":7,"buffer_pct":20,"holding":1,"factor":1}

Expected review order is 642. This demo serves saved forecasts without retraining per request. Optional local container:

    docker build -t stocksense .
    docker run --rm -p 127.0.0.1:8000:8000 stocksense

## Provenance and limitations
Chen, D. (2015). [Online Retail](https://doi.org/10.24432/C5BW33). UCI Machine Learning Repository. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The supplied subset removes customer identifiers, keeps positive non-cancelled priced UK merchandise with descriptions, drops the potentially partial final date, and selects ten SKUs by distinct selling dates before May 2011. Display names use the most frequent early description. The sales extract contains 13,527 lines, 206,772 units and 373 calendar days after aggregation. For a fresh extract download the [source ZIP](https://archive.ics.uci.edu/static/public/352/online+retail.zip) and run python prepare.py path/to/archive.zip before python run.py.

Zero-filled dates reflect no eligible recorded sale. Closures and unobserved stockouts can suppress sales. No actual inventory records, supplier commitments or regional forecasts are implied. Before using a new dataset update fixed dates, catalogue selection, dashboard labels and reference tests, then validate on later local data.

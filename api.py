import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from policy import plan

app = FastAPI(title="StockSense • historical planning demo")
bundle = json.loads(Path('reports/forecast.json').read_text())
catalog = {item['sku']:item for item in bundle['items']}


class Scenario(BaseModel):
    model_config = ConfigDict(extra='forbid',strict=True,allow_inf_nan=False)
    sku: str
    stock: int = Field(ge=0, le=1000000)
    lead: int = Field(default=7, ge=1, le=30)
    buffer_pct: int = Field(default=bundle['buffer'],ge=0,le=100)
    holding: float = Field(default=1,ge=0,le=10000)
    factor: float = Field(default=1,ge=.5,le=2)


@app.get('/catalog')
def products():
    return {k:v['name'] for k,v in catalog.items()}


@app.post('/plan')
def scenario(s: Scenario):
    if s.sku not in catalog:
        raise HTTPException(404,'Unknown product')
    return dict(as_of='2011-12-08',sku=s.sku,model=bundle['model'],
                **plan(catalog[s.sku]['path'],**s.model_dump(exclude={'sku'})))

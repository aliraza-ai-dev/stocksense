"""Optional rebuild from the original Online Retail ZIP, no customer IDs exported."""
from pathlib import Path
from zipfile import ZipFile
import io
import sys
import pandas as pd


def prepare(archive):
    with ZipFile(archive) as z:
        data = pd.read_excel(io.BytesIO(z.read("Online Retail.xlsx")),
            usecols=['InvoiceNo','StockCode','Description','Quantity','InvoiceDate','UnitPrice','Country'],
            dtype={'StockCode':str, 'InvoiceNo':str})
    d = data.rename(columns={'StockCode':'sku','Quantity':'units','Description':'item'})
    d['date'] = d.InvoiceDate.dt.normalize()
    keep = (d.Country.eq('United Kingdom') & d.sku.str.fullmatch(r'\d{5}[A-Za-z]*',na=False)
            & ~d.InvoiceNo.str.upper().str.startswith('C') & d.units.gt(0)
            & d.UnitPrice.gt(0) & d.date.lt('2011-12-09') & d.item.notna())
    lines = d[keep].copy()
    # Select the catalogue before the first backtest origin.
    early = lines[lines.date < '2011-05-01']
    days = early.groupby('sku').date.nunique().sort_values(ascending=False,kind='stable')
    ids = days.head(10).index
    names = early[early.sku.isin(ids)].groupby('sku').item.agg(lambda s:s.mode().iat[0])
    small = lines[lines.sku.isin(ids)][['date','sku','units']].copy()
    small['item'] = small.sku.map(names)
    small.to_csv('data/lines.csv', index=False)
    print(len(data),len(lines),len(small),names)


if __name__ == '__main__':
    prepare(sys.argv[1])

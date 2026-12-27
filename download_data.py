"""Download public daily mean observations from the USGS Water Data API.
Only used to refresh bundled files; the application runs offline.
"""
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
import time
import pandas as pd
import io
ROOT=Path(__file__).parent
SITES={'01646500':'Potomac River · Little Falls', '01638500':'Potomac River · Point of Rocks', '01463500':'Delaware River · Trenton'}
PARAMS={'63680':'turbidity','00060':'discharge','00010':'temperature','00095':'conductivity','00300':'oxygen','00400':'ph'}
BASE='https://api.waterdata.usgs.gov/ogcapi/v0/collections/daily/items'
def download(site,param):
    p=ROOT/'data'/'raw'/f'{site}_{param}.csv'
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists(): return site,param,len(pd.read_csv(p))
    url=BASE+'?'+urlencode(dict(monitoring_location_id='USGS-'+site,parameter_code=param,statistic_id='00003',time='2020-01-01/2025-12-31',limit=5000,f='csv'))
    for i in range(3):
        try:
            with urlopen(url,timeout=40) as r: raw=r.read()
            if not raw.strip(): return site,param,0
            d=pd.read_csv(io.BytesIO(raw))
            d.to_csv(p,index=False)
            return site,param,len(d)
        except pd.errors.EmptyDataError: return site,param,0
        except Exception as e:
            if i==2: return site,param,str(e)
            time.sleep(i+1)
def main():
    with ThreadPoolExecutor(max_workers=5) as pool:
        for result in pool.map(lambda x:download(*x),[(s,p) for s in SITES for p in PARAMS]):print(*result,flush=True)
if __name__=='__main__':main()

import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from train import load_station,transform,FEATURES,SITE_IDS
from app import app
import pandas as pd
D=json.loads((ROOT/'site/assets/dataset.json').read_text())
def test_data_dates_and_no_future_feature():
    for site in SITE_IDS:
        f,_=load_station(site)
        assert (f.target_date==f.index+pd.Timedelta(days=1)).all()
        pd.testing.assert_series_equal(f.turbidity.shift(1),f.turbidity_lag1,check_names=False)
        pd.testing.assert_series_equal(f.turbidity.shift(-1),f.target,check_names=False)
        pd.testing.assert_series_equal(f.turbidity.shift(1).rolling(7,min_periods=5).mean(),f.turbidity_avg7,check_names=False)
        assert f.dropna(subset=FEATURES).shape[0]>100

def test_split_and_model_selection():
    assert D['rows']['total']==sum(D['rows'][k] for k in ('train','validation','test'))
    assert D['winner']==min(D['validation_metrics'],key=lambda x:D['validation_metrics'][x]['mae'])
    assert D['test_metrics'][D['winner']]['mae']>=0
    assert len(D['stations'])==3
    assert 0<=D['test_interval_coverage']<=1
    assert all(s['inputs']['turbidity_today']>=0 for s in D['stations'])

def test_server():
    with app.test_client() as client:
        assert client.get('/').status_code==200
        assert client.get('/assets/bundle.js').status_code==200
        assert client.get('/assets/model.js').status_code==200

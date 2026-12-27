"""Train next-day mean river turbidity models. No external service needed.
Training 2020–23, model selection & interval calibration 2024, test 2025.
Only approved measurements; no target-date data used for feature construction.
"""
from pathlib import Path
import json, math, warnings
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.inspection import permutation_importance
from xgboost import XGBRegressor
from download_data import SITES, PARAMS
ROOT=Path(__file__).parent
OUT=ROOT/'site'/'assets'
OUT.mkdir(parents=True,exist_ok=True)
SITE_IDS=list(SITES)
BASE_FEATURES=['turbidity_today','turbidity_lag1','turbidity_lag2','turbidity_avg7','discharge_today','discharge_lag1','temperature','conductivity','oxygen','season_sin','season_cos']
FEATURES=BASE_FEATURES+['station_'+s for s in SITE_IDS]
LOG_FEATURES=BASE_FEATURES[:6]
LABELS=['Current turbidity','Previous-day turbidity','Two-day lag','Past-week turbidity','Current river flow','Previous-day flow','Water temperature','Conductivity','Dissolved oxygen','Season (sin)','Season (cos)']+list(SITES.values())

def clean_num(x):
 return round(float(x),4) if pd.notna(x) and np.isfinite(x) else None

def load_station(site):
    dates=pd.date_range('2020-01-01','2025-12-31',freq='D')
    frame=pd.DataFrame(index=dates); coords=None
    for code,name in PARAMS.items():
        path=ROOT/'data'/'raw'/f'{site}_{code}.csv'
        if not path.exists(): continue
        d=pd.read_csv(path, dtype={'monitoring_location_id':str}); coords=[float(d.x.iloc[0]),float(d.y.iloc[0])]
        d['time']=pd.to_datetime(d.time)
        d=d[d.approval_status.eq('Approved')].copy()
        # USGS quality flags are retained in raw data; flagged equipment/maintenance rows excluded.
        flag=d.qualifier.fillna('').astype(str)
        d=d[~flag.str.contains('EQUIP|MAINT',regex=True)]
        if name in ['turbidity','discharge','conductivity','oxygen']: d=d[d.value>=0]
        if d.time.duplicated().any(): raise ValueError(f'Ambiguous time series for {site} {code}')
        frame[name]=d.set_index('time').value.reindex(dates)
    assert coords is not None
    frame['station']=site
    frame['turbidity_today']=frame.turbidity
    frame['turbidity_lag1']=frame.turbidity.shift(1)
    frame['turbidity_lag2']=frame.turbidity.shift(2)
    frame['turbidity_avg7']=frame.turbidity.shift(1).rolling(7,min_periods=5).mean()
    frame['discharge_today']=frame.discharge
    frame['discharge_lag1']=frame.discharge.shift(1)
    phase=2*np.pi*(frame.index.dayofyear-1)/365.25
    frame['season_sin']=np.sin(phase);frame['season_cos']=np.cos(phase)
    for s in SITE_IDS:frame['station_'+s]=float(site==s)
    frame['target']=frame.turbidity.shift(-1)
    frame['target_date']=frame.index+pd.Timedelta(days=1)
    return frame,coords

def transform(d):
    x=d[FEATURES].copy()
    x[LOG_FEATURES]=np.log1p(x[LOG_FEATURES].clip(lower=0))
    return x.to_numpy(dtype=np.float64)

def forecast(model,x): return np.maximum(0,np.expm1(model.predict(x)))

def metrics(y,p):
    return {'mae':round(float(mean_absolute_error(y,p)),3),'rmse':round(float(np.sqrt(mean_squared_error(y,p))),3),'r2':round(float(r2_score(y,p)),3)}

def tree_export(est):
    t=est.tree_
    return {'feature':t.feature.tolist(),'threshold':t.threshold.tolist(),'left':t.children_left.tolist(),'right':t.children_right.tolist(),'value':t.value[:,0,0].tolist()}

def export(m):
    if isinstance(m,LinearRegression): return {'type':'linear','coef':m.coef_.tolist(),'intercept':float(m.intercept_)}
    if isinstance(m,RandomForestRegressor): return {'type':'forest','trees':[tree_export(t) for t in m.estimators_]}
    if isinstance(m,GradientBoostingRegressor):return {'type':'boost','base':float(m.init_.constant_[0,0]),'rate':m.learning_rate,'trees':[tree_export(t[0]) for t in m.estimators_]}
    if isinstance(m,XGBRegressor):
        booster=m.get_booster(); conf=json.loads(booster.save_config())
        base=float(conf['learner']['learner_model_param']['base_score'].strip('[]').split(',')[0])
        return {'type':'xgb','base':base,'trees':[json.loads(t) for t in booster.get_dump(dump_format='json')]}
    raise TypeError(m)

def main():
    stations={s:load_station(s) for s in SITE_IDS}
    full=pd.concat([t[0] for t in stations.values()]).sort_index()
    rows=full.dropna(subset=FEATURES+['target'])
    # Split by target time, which is exactly one calendar day after observation.
    train=rows[rows.target_date<'2024-01-01']; val=rows[(rows.target_date>='2024-01-01')&(rows.target_date<'2025-01-01')]; test=rows[rows.target_date>='2025-01-01']
    assert len(train)>1000 and len(val)>300 and len(test)>300
    print('Train/val/test',len(train),len(val),len(test))
    xtr,xv,xt=map(transform,[train,val,test]); ytr=np.log1p(train.target.to_numpy()); yv=val.target.to_numpy();yt=test.target.to_numpy()
    models={'Linear Regression':LinearRegression(),'Random Forest':RandomForestRegressor(n_estimators=72,max_depth=8,min_samples_leaf=6,random_state=42,n_jobs=2),'Gradient Boosting':GradientBoostingRegressor(n_estimators=110,max_depth=3,min_samples_leaf=8,learning_rate=.05,random_state=42),'XGBoost':XGBRegressor(n_estimators=120,max_depth=4,learning_rate=.045,subsample=.85,colsample_bytree=.9,reg_lambda=2,n_jobs=2,random_state=42,base_score=float(ytr.mean()),objective='reg:squarederror')}
    val_scores={}; test_scores={}; predictions={}; exports={}
    val_scores['Persistence baseline']=metrics(yv,val.turbidity.to_numpy());test_scores['Persistence baseline']=metrics(yt,test.turbidity.to_numpy())
    for key,m in models.items():
        m.fit(xtr,ytr); pv=forecast(m,xv); pt=forecast(m,xt)
        val_scores[key]=metrics(yv,pv);test_scores[key]=metrics(yt,pt);predictions[key]=pt;exports[key]=export(m)
        print(key,val_scores[key],test_scores[key],flush=True)
    best=min(models,key=lambda k:val_scores[k]['mae']); model=models[best]
    # Persistence is the default if none of the trained models improves validation MAE.
    winner=min(val_scores,key=lambda k:val_scores[k]['mae'])
    valp=val.turbidity.to_numpy() if winner=='Persistence baseline' else forecast(models[winner],xv)
    testp=test.turbidity.to_numpy() if winner=='Persistence baseline' else predictions[winner]
    delta=float(np.quantile(np.abs(yv-valp),.8)); coverage=float(np.mean(np.abs(yt-testp)<=delta))
    # Global model sensitivity on validation log target, using permutation importance.
    pi=permutation_importance(model,xv,np.log1p(yv),n_repeats=5,random_state=42,scoring='neg_mean_absolute_error',n_jobs=2)
    important=[{'feature':lab,'value':round(max(float(v),0),6)} for lab,v in zip(LABELS,pi.importances_mean)];important.sort(key=lambda i:-i['value'])
    test=test.copy();test['prediction']=testp
    station_data=[]
    parity=[]
    for site,(d,coords) in stations.items():
        latest=d.dropna(subset=FEATURES).iloc[-1]; latestdate=d.dropna(subset=FEATURES).index[-1]; xx=transform(pd.DataFrame([latest]))
        vals={k:float(latest[k]) for k in FEATURES}; reference=train.loc[train.station==site,'turbidity'].quantile(.9)
        hist=[]
        for dt,row in d.iterrows():
            record=[dt.strftime('%Y-%m-%d')]+[clean_num(row.get(k)) for k in ['turbidity','discharge','temperature','conductivity','oxygen']]
            if any(x is not None for x in record[1:]):hist.append(record)
        st=test[test.station==site]
        tested=[[(t.strftime('%Y-%m-%d')),clean_num(a),clean_num(p)] for t,a,p in zip(st.target_date,st.target,st.prediction)]
        f={k:float(forecast(m,xx)[0]) for k,m in models.items()};f['Persistence baseline']=float(latest.turbidity)
        station_data.append({'id':site,'name':SITES[site],'coords':coords,'latest_date':latestdate.strftime('%Y-%m-%d'),'forecast_date':(latestdate+pd.Timedelta(days=1)).strftime('%Y-%m-%d'),'inputs':vals,'forecasts':f,'reference_p90':float(reference),'history':hist,'test_pairs':tested,'test_count':len(st),'test_metrics':metrics(st.target,st.prediction)})
        parity.append({'station':site,'features':vals,'expected':f})
    output={'version':1,'target':'Next-calendar-day mean turbidity (FNU)','source':'USGS Water Data for the Nation','source_url':'https://waterdata.usgs.gov/','features':FEATURES,'feature_labels':LABELS,'log_features':LOG_FEATURES,'stations':station_data,'rows':{'train':len(train),'validation':len(val),'test':len(test),'total':len(rows)},'periods':{'train':'2020–2023','validation':'2024','test':'2025'},'validation_metrics':val_scores,'test_metrics':test_scores,'winner':winner,'best_ml':best,'interval_abs_error_80':delta,'test_interval_coverage':coverage,'importance':important,'history_columns':['date','turbidity_fnu','discharge_cfs','temperature_c','conductivity_us_cm','oxygen_mg_l'],'models':exports,'parity':parity}
    (OUT/'dataset.json').write_text(json.dumps(output,separators=(',',':'),allow_nan=False))
    (ROOT/'data'/'metrics.json').write_text(json.dumps({k:output[k] for k in ['target','rows','periods','validation_metrics','test_metrics','winner','best_ml','interval_abs_error_80','test_interval_coverage']},indent=2))
    print('Selected:',winner,'80% validation error radius:',delta,'test coverage:',coverage,'artifact MB:',(OUT/'dataset.json').stat().st_size/1e6)
if __name__=='__main__':main()

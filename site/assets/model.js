/* Portable inference for exported scikit-learn and XGBoost estimators. */
(function(root){
  function tree(t,x){let i=0;while(t.left[i]!==-1){i=Math.fround(x[t.feature[i]])<=t.threshold[i]?t.left[i]:t.right[i]}return t.value[i]}
  function xgbTree(node,x){while(node.leaf===undefined){const idx=Number(node.split.replace(/^f/,''));const next=Math.fround(x[idx])<Math.fround(node.split_condition)?node.yes:node.no;node=node.children.find(c=>c.nodeid===next)}return node.leaf}
  function predict(data,name,values){
    if(name==='Persistence baseline')return Math.max(0,values.turbidity_today);
    const m=data.models[name];if(!m)throw Error('Unknown model');
    const x=data.features.map(k=>{const v=Number(values[k]);if(!Number.isFinite(v))throw Error('Invalid measurement: '+k);return data.log_features.includes(k)?Math.log1p(Math.max(0,v)):v});let y;
    switch(m.type){case 'linear':y=m.intercept+x.reduce((s,v,i)=>s+v*m.coef[i],0);break;case 'forest':y=m.trees.reduce((s,t)=>s+tree(t,x),0)/m.trees.length;break;case 'boost':y=m.base+m.rate*m.trees.reduce((s,t)=>s+tree(t,x),0);break;case 'xgb':y=m.base+m.trees.reduce((s,t)=>s+xgbTree(t,x),0);break;default:throw Error('Unknown model type')}
    return Math.max(0,Math.expm1(y));
  }
  const api={predict};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.WaterModel=api;
})(typeof window!=='undefined'?window:globalThis);

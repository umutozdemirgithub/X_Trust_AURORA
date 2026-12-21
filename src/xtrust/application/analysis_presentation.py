"""Verified train receipt presentation; no new statistical inference."""
import math
from xtrust.domain.artifacts import canonical_json, digest


def presentation(receipt):
    p = receipt['payload']
    if digest(canonical_json(p)) != receipt['sha256'] or p['scope'] != 'TRAIN_CAPSULE_INTERNAL':
        raise ValueError('Invalid train receipt')
    result = p['result']; method = p['method']; rows = []
    def flatten(value, path=''):
        if len(rows) >= 200: return
        if isinstance(value, dict):
            for k,v in value.items(): flatten(v, f'{path}.{k}' if path else k)
        elif isinstance(value, list):
            for i,v in enumerate(value):
                if len(rows)>=200: break
                flatten(v, f'{path}[{i}]')
        else: rows.append({'label':path or 'Result','value':str(value) if value is not None else 'Unavailable'})
    flatten(result)
    pairs=[]; xlabel=''; ylabel=''; style='line'
    if method=='kde': pairs=result['points']; xlabel='Value'; ylabel='Density'
    elif method=='normal_qq': pairs=result; xlabel='Theoretical quantile'; ylabel='Observed quantile'; style='scatter'
    elif method=='acf': pairs=list(enumerate(result)); xlabel='Lag'; ylabel='Autocorrelation'; style='scatter'
    elif method=='welch': pairs=list(zip(result['frequency'],result['values'])); xlabel='Frequency (Hz)'; ylabel=result['unit']
    elif method=='pca': pairs=list(enumerate(result['explained_ratio'],1)); xlabel='Component'; ylabel='Explained variance ratio'; style='scatter'
    points=[{'x':float(x),'y':float(y)} for x,y in pairs if math.isfinite(x) and math.isfinite(y)]
    if len(points)>512: points=[points[round(i*(len(points)-1)/511)] for i in range(512)]
    matrix=[]; labels=[]
    if method in ('pearson','spearman','kendall'):
        labels=list(p['columns']); n=len(labels)
        if not 1<=n<=32 or len(result)!=n or any(len(row)!=n for row in result): raise ValueError('Invalid correlation matrix')
        matrix=[[float(v) for v in row] for row in result]
        if any(not math.isfinite(v) or abs(v)>1.00000001 for row in matrix for v in row): raise ValueError('Invalid correlation coefficient')
    advice=[p['limitations']]
    if matrix:
        advice.append('Correlation is not causation; assess collinearity before model selection.')
    if method in ('hypotheses','blueprint') and isinstance(result,list):
        advice.extend(str(v) for v in result)
    if method=='class_balance' and result['ratio']>2:
        advice.append('Class imbalance detected; consider stratified validation and balanced metrics.')
    if p['complete_cases']<p['train_rows']: advice.append('Incomplete observations excluded from complete-case calculations; review missingness.')
    return dict(rows=rows,points=points,matrix=matrix,labels=labels,xlabel=xlabel,ylabel=ylabel,style=style,advice=advice,method=method,sha256=receipt['sha256'],train_rows=p['train_rows'],complete_cases=p['complete_cases'])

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
        if isinstance(value, (dict, list)) and not value:
            message = 'No entries returned'
            if not path and method == 'target_copy':
                message = 'No target-copy candidates detected in the selected training columns; this does not rule out other leakage.'
            elif not path and method in ('hypotheses', 'blueprint'):
                message = 'No recommendations triggered by the current screening rules; further scientific review may be needed.'
            rows.append({'label': path or 'Screening result', 'value': message})
        elif isinstance(value, dict):
            for k,v in value.items(): flatten(v, f'{path}.{k}' if path else k)
        elif isinstance(value, list):
            for i,v in enumerate(value):
                if len(rows)>=200: break
                flatten(v, f'{path}[{i}]')
        else: rows.append({'label':path or 'Result','value':str(value) if value is not None else 'Unavailable'})
    flatten({k:v for k,v in result.items() if k not in ('histogram','boxplot','density')} if method in ('summary','iqr_outliers') and isinstance(result,dict) else result)
    pairs=[]; xlabel=''; ylabel=''; style='line'
    if method in ('summary','iqr_outliers') and 'histogram' in result:
        h=result['histogram']; edges=h['edges']; counts=h['counts']
        if len(edges)!=len(counts)+1 or any(b<=a for a,b in zip(edges,edges[1:])) or any(type(c) is not int or c<0 for c in counts) or sum(counts)!=p['complete_cases']:
            raise ValueError('Invalid histogram')
        pairs=[((a+b)/2,c) for a,b,c in zip(edges,edges[1:],counts)]; xlabel='Training feature value'; ylabel='Frequency'; style='bar'
    elif method=='kde': pairs=result['points']; xlabel='Value'; ylabel='Density'
    elif method=='normal_qq': pairs=result; xlabel='Theoretical quantile'; ylabel='Observed quantile'; style='scatter'
    elif method=='acf': pairs=list(enumerate(result)); xlabel='Lag'; ylabel='Autocorrelation'; style='scatter'
    elif method=='welch': pairs=list(zip(result['frequency'],result['values'])); xlabel='Frequency (Hz)'; ylabel=result['unit']
    elif method=='pca': pairs=list(enumerate(result['explained_ratio'],1)); xlabel='Component'; ylabel='Explained variance ratio'; style='scatter'
    elif method=='seasonality': pairs=list(enumerate(result['seasonal'],1)); xlabel='Phase'; ylabel='Seasonal component'
    elif method in ('isolation_forest','lof') and isinstance(result,dict): pairs=list(enumerate(result.get('scores',[]))); xlabel='Observation'; ylabel='Exploratory anomaly score'
    elif method=='class_balance':
        labels=list(result['counts']); pairs=list(enumerate(result['counts'].values(),1)); xlabel='Class index'; ylabel='Count'; style='bar'
    elif method=='tsne' and isinstance(result,dict): pairs=result.get('embedding',[]); xlabel='Embedding dimension 1'; ylabel='Embedding dimension 2'; style='scatter'
    elif method=='missingness' and isinstance(result,dict):
        counts=result.get('column_missing_counts',result.get('missing_counts',{}));
        if isinstance(counts,list): pairs=list(enumerate(counts,1)); xlabel='Column index'; ylabel='Missing observations'; style='bar'
        if isinstance(counts,dict): pairs=list(enumerate(counts.values(),1)); xlabel='Column index'; ylabel='Missing observations'; style='bar'
    elif method=='vif' and isinstance(result,list): pairs=list(enumerate(result,1)); xlabel='Feature index'; ylabel='Variance inflation factor'; style='bar'
    elif method=='feature_target' and isinstance(result,list): pairs=list(enumerate(result,1)); xlabel='Feature index'; ylabel='Pearson association with target'; style='bar'
    elif method=='stationarity_screen' and isinstance(result,dict):
        pairs=[(1,result['first_mean']),(2,result['second_mean'])]; xlabel='Train window half'; ylabel='Observed mean'; style='bar'
    elif method=='trend' and isinstance(result,dict) and 'slope' in result:
        pairs=[(0,float(result['intercept'])),(1,float(result['intercept'])+float(result['slope']))]
        xlabel='Unit time step'; ylabel='Linear trend (extrapolation for illustration only)'
    elif method=='temporal_gaps' and isinstance(result,dict):
        # The receipt stores positions, not gap durations.
        pairs=[(i,1) for i in result.get('gap_indices',[])]; xlabel='Gap position (train interval index)'; ylabel='Detected gap indicator'; style='scatter'
    elif method in ('bootstrap_mean','mean_interval') and isinstance(result,dict):
        lo,hi=result['ci']; estimate=result.get('estimate',result.get('mean'))
        if not all(type(v) in (int,float) and math.isfinite(v) for v in (lo,hi,estimate)) or lo>hi:
            raise ValueError('Invalid confidence interval')
        pairs=[(lo,1),(hi,1)]; xlabel='Mean confidence interval bounds'; ylabel='Interval'; style='line'
    points=[{'x':float(x),'y':float(y)} for x,y in pairs if type(x) in (float,int) and type(y) in (float,int) and math.isfinite(x) and math.isfinite(y)]
    original_points=len(points)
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
    view=dict(original_plot_points=original_points,plot_downsampled=original_points>len(points),histogram_edges=result['histogram']['edges'] if method in ('summary','iqr_outliers') and 'histogram' in result else [],rows=rows,points=points,matrix=matrix,labels=labels,xlabel=xlabel,ylabel=ylabel,style=style,advice=advice,method=method,sha256=receipt['sha256'],train_rows=p['train_rows'],complete_cases=p['complete_cases'])
    box = result.get('boxplot', {}) if method in ('summary','iqr_outliers') else {}
    if box:
        keys = ('low','q1','median','q3','high')
        vals = [box[k] for k in keys]
        if any(type(v) not in (int,float) or not math.isfinite(v) for v in vals) or vals != sorted(vals) or type(box['outlier_count']) is not int or not 0 <= box['outlier_count'] <= p['complete_cases']:
            raise ValueError('Invalid box plot')
        view['rows'].extend({'label': 'Box plot: '+k, 'value': str(box[k])} for k in (*keys,'outlier_count'))
    view['boxplot'] = box
    view['plot_status'] = 'AVAILABLE' if points or matrix or box else 'TABLE_ONLY'
    view['plot_note'] = '' if view['plot_status']=='AVAILABLE' else 'No verified graphical series in this receipt; use the statistical results.'
    density = result.get('density', {}).get('points', []) if method in ('summary','iqr_outliers') else []
    if len(density)>256 or any(len(pair)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in pair) or pair[1]<0 for pair in density) or any(b[0]<=a[0] for a,b in zip(density,density[1:])):
        raise ValueError('Invalid density grid')
    view['density'] = [{'x':float(x),'y':float(y)} for x,y in density]
    # Q-Q receipt contains normal quantiles at empirical plotting positions.
    # Fit location/scale to observed quantiles for a descriptive normal P-P plot.
    view['pp'] = []
    if method == 'normal_qq' and len(result)>1:
        from statistics import mean, stdev, NormalDist
        observed=[y for _,y in result]
        sd=stdev(observed)
        if sd>0 and math.isfinite(sd):
            normal=NormalDist(mean(observed),sd)
            pp=[{'x':normal.cdf(y),'y':(i+.5)/len(observed)} for i,y in enumerate(observed)]
            view['pp']=pp if len(pp)<=512 else [pp[round(i*(len(pp)-1)/511)] for i in range(512)]
    # Titles are derived exclusively from the verified receipt, not UI selection.
    titles = {'summary': 'Training distribution', 'iqr_outliers': 'IQR outlier screening', 'kde': 'Kernel density estimate',
              'normal_qq': 'Normal Q-Q plot', 'acf': 'Autocorrelation function',
              'welch': 'Welch power spectral density', 'pca': 'PCA explained variance',
              'pearson': 'Pearson correlation', 'spearman': 'Spearman rank correlation',
              'kendall': 'Kendall rank correlation', 'tsne': 't-SNE embedding'}
    columns = p.get('columns', [])
    feature = str(columns[0]) if len(columns) == 1 else ''
    view['plot_title'] = titles.get(method, method.replace('_', ' ').capitalize())
    if feature:
        view['plot_title'] += ' — ' + feature
    view['feature_label'] = feature or 'Training feature value'
    category_labels = []
    if method == 'class_balance': category_labels = list(result['counts'])
    elif method == 'missingness':
        counts = result.get('column_missing_counts', result.get('missing_counts', {}))
        category_labels = list(counts) if isinstance(counts, dict) else list(columns)
    elif method == 'vif': category_labels = list(columns)
    elif method == 'feature_target': category_labels = list(columns[:-1])
    view['category_labels'] = [str(v) for v in category_labels] if len(category_labels) == len(points) else []
    if feature and method in ('summary', 'iqr_outliers', 'kde'):
        view['xlabel'] = feature
    if view['plot_downsampled']:
        view['advice'].append(f'Preview shows {len(points)} of {original_points} verified points (deterministic sampling); exported plot is also sampled.')
    from xtrust.application.scientific_advisor import details
    view['advisor_details']=details(method,view)
    return view

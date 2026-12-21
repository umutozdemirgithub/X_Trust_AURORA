"""Bounded parameterized scientific kernels; not an execution authorization."""
from collections import Counter, defaultdict
import hashlib
import math
import re
import unicodedata
from difflib import SequenceMatcher
from io import BytesIO
from .artifacts import canonical_json, digest


def fuzzy_duplicates(values, *, threshold=.9):
    """Normalized text similarity, exhaustive only for small corpora."""
    if not 0.5 <= threshold <= 1 or not 2 <= len(values) <= 300:
        raise ValueError('2-300 text values and threshold 0.5-1 required')
    if any(type(v) is not str or not v.strip() or len(v)>256 for v in values):
        raise ValueError('Nonempty strings of <=256 characters required')
    norm = [' '.join(unicodedata.normalize('NFKC',v).casefold().split()) for v in values]
    matches=[]
    for i,x in enumerate(norm):
        for j in range(i):
            r=SequenceMatcher(None,x,norm[j],autojunk=False)
            if r.quick_ratio()>=threshold:
                score=r.ratio()
                if score>=threshold:
                    matches.append({'left':j,'right':i,'similarity':score})
    return {'rows':len(values),'pairs':matches,'threshold':threshold,'note':'Complete-case positions; similarity candidates, not confirmed duplicates.'}


def label_conflicts(rows):
    """Count contradictory labels at EXACT matching feature vectors."""
    if not 2<=len(rows)<=10000 or any(len(r)<2 for r in rows):
        raise ValueError('At least one feature and a label required')
    by=defaultdict(Counter)
    for r in rows:
        by[canonical_json(r[:-1])][canonical_json(r[-1])]+=1
    conflicts=[c for c in by.values() if len(c)>1]
    return {'groups':len(by),'conflicting_groups':len(conflicts),
            'rows_in_conflicting_groups':sum(sum(c.values()) for c in conflicts),
            'minimum_disagreements':sum(sum(c.values())-max(c.values()) for c in conflicts),
            'note':'Conflicting labels are a review signal, not proof of corruption.'}


def embedding_shift(rows):
    """Descriptive centroid drift for ordered numeric embedding windows."""
    import numpy as np
    x=np.asarray(rows,dtype=float)
    if x.ndim!=2 or not 6<=len(x)<=10000 or not 1<=x.shape[1]<=256 or not np.isfinite(x).all():
        raise ValueError('Bounded finite embedding matrix required')
    a,b=np.array_split(x,2)
    ma,mb=a.mean(0),b.mean(0)
    d=float(np.linalg.norm(mb-ma))
    na,nb=float(np.linalg.norm(ma)),float(np.linalg.norm(mb))
    return {'reference_n':len(a),'current_n':len(b),'centroid_l2':d,
            'centroid_cosine_distance':float(1-np.clip(np.dot(ma,mb)/(na*nb),-1,1)) if na and nb else None,
            'note':'Ordered train windows; no semantic model or concept-drift significance implied.'}


def proxy_association(data,kinds,plan,*,protected,feature,min_group=10):
    """Aggregate-only protected attribute association, train-only; no group labels returned."""
    from .dataset_contract import bind_contract,require_train_only
    from .dataset import Role
    from scipy.stats import chi2_contingency
    import numpy as np
    if type(min_group) is not int or not 10<=min_group<=1000: raise ValueError('Minimum group 10-1000')
    c=bind_contract(data,kinds)
    if protected not in c.sensitive_columns or feature not in c.features:
        raise PermissionError('Explicit sensitive and feature roles required')
    rows=require_train_only(data,plan,c,plan.train)
    i,j=data.columns.index(protected),data.columns.index(feature)
    pairs=[(canonical_json(r[i]),canonical_json(r[j])) for r in rows if r[i] is not None and r[j] is not None]
    ga=Counter(g for g,v in pairs); fa=Counter(v for g,v in pairs)
    # Every cell must have adequate support: prevent small-cell disclosure.
    if not 2<=len(ga)<=20 or not 2<=len(fa)<=20 or min(ga.values(),default=0)<min_group or min(fa.values(),default=0)<min_group:
        raise ValueError('Insufficient group support or categorical cardinality')
    crosstab=Counter(pairs)
    table=np.array([[crosstab[g,v] for v in sorted(fa)] for g in sorted(ga)])
    if table.min()<min_group or len(pairs)<=1: raise ValueError('Small or empty contingency cells suppressed')
    chi,p,_,_=chi2_contingency(table,correction=False)
    v=math.sqrt(chi/(len(pairs)*min(table.shape[0]-1,table.shape[1]-1)))
    return {'metric':'Cramers V','value':v,'pvalue':float(p),'n':len(pairs),
            'group_count':len(ga),'category_count':len(fa),'scope':'TRAIN_ONLY_INTERNAL',
            'dataset_hash':data.version_hash,'split_hash':plan.split_hash,
            'note':'Association, not a fairness, causal or legal conclusion; no category names returned.'}


def inspect_image(payload, expected_sha256=None):
    """Bounded PNG/JPEG bytes: verify decode, then RGB summary, no file paths."""
    from PIL import Image
    import numpy as np
    if type(payload) is not bytes or not 0<len(payload)<=8_000_000: raise ValueError('Image byte budget')
    sha=hashlib.sha256(payload).hexdigest()
    if expected_sha256 is not None and expected_sha256!=sha: raise ValueError('Artifact hash mismatch')
    try:
        with Image.open(BytesIO(payload),formats=['PNG','JPEG']) as im:
            if im.width*im.height>4_000_000 or im.width<1 or im.height<1 or getattr(im,'n_frames',1)!=1:
                raise ValueError('Image pixel/frame budget')
            im.verify()
        with Image.open(BytesIO(payload),formats=['PNG','JPEG']) as im:
            im.load(); rgb=np.asarray(im.convert('RGB'),dtype=np.uint8)
            return {'sha256':sha,'format':im.format,'width':im.width,'height':im.height,
                    'channel_mean':rgb.mean(axis=(0,1)).tolist(),
                    'channel_std':rgb.std(axis=(0,1)).tolist(),'bytes':len(payload),
                    'decoded':True,'note':'Structural decode and color statistics, not forensic authenticity.'}
    except (OSError,SyntaxError,Image.DecompressionBombError) as exc:
        raise ValueError('Invalid or unsupported image') from exc


def rolling_windows(data,kinds,plan,*,initial,validation,gap=0,step=None):
    """Expanding-window CV using only the outer training partition."""
    from .dataset_contract import bind_contract,require_train_only
    c=bind_contract(data,kinds)
    rows=require_train_only(data,plan,c,plan.train)
    if plan.method not in ('temporal','rolling') or len(c.time_columns)!=1 or tuple(sorted(plan.train))!=plan.train:
        raise ValueError('Chronological outer training partition required')
    step=validation if step is None else step
    if any(type(x) is not int for x in (initial,validation,gap,step)) or initial<2 or validation<1 or gap<0 or step<1:
        raise ValueError('Invalid rolling parameters')
    ti=data.columns.index(c.time_columns[0])
    if any(type(r[ti]) not in (int,float) for r in rows) or any(a[ti]>=b[ti] for a,b in zip(rows,rows[1:])):
        raise ValueError('Strictly increasing numeric timestamps required')
    folds=[]
    for end in range(initial,len(rows)-gap-validation+1,step):
        if len(folds)>=100: raise ValueError('Fold budget exceeded')
        folds.append({'train':plan.train[:end],'validation':plan.train[end+gap:end+gap+validation]})
    if not folds: raise ValueError('Insufficient outer train rows')
    return {'outer_split':plan.split_hash,'folds':folds,'gap':gap,'scope':'OUTER_TRAIN_ONLY','trusted':False}

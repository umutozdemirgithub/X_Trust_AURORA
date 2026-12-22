import unittest
from copy import deepcopy
from xtrust.domain.dataset import Dataset,Role
from xtrust.domain.schema import Kind
from xtrust.domain.split_generation import generate_split
from xtrust.domain.train_capsule import create_capsule
from xtrust.domain.cv_preregistration import draft_protocol
from xtrust.domain.capsule_cv import evaluate,validate_receipt,advise
from xtrust.domain.artifacts import canonical_json,digest

class CapsuleCVTests(unittest.TestCase):
    def fixture(self, classification=False):
        d=Dataset(('x','cat','y'),tuple((i,None if i%5==0 else str(i%3),i%2 if classification else 3*i+2) for i in range(160)),(Role.FEATURE,Role.FEATURE,Role.TARGET))
        kinds=(Kind.INTEGER,Kind.CATEGORY,Kind.INTEGER)
        raw,sha=create_capsule(d,kinds,generate_split(d,kinds,method='random'))
        proof=draft_protocol(raw,sha,problem='classification' if classification else 'regression',method='stratified' if classification else 'kfold',folds=4,metrics=['accuracy','f1_macro','log_loss','balanced_accuracy'] if classification else ['mae','rmse','r2'])
        return raw,sha,{'protocol':proof,'models':['dummy','logistic' if classification else 'ridge','random_forest']}
    def test_regression_real_metrics(self):
        raw,sha,options=self.fixture()
        r=evaluate(raw,sha,options); validate_receipt(r,raw,sha,options)
        models=r['payload']['scores']
        self.assertLess(models[1]['summary']['rmse']['mean'],models[0]['summary']['rmse']['mean'])
        self.assertGreater(models[1]['summary']['r2']['mean'],.95)
        self.assertEqual(evaluate(raw,sha,options),r)
        self.assertIsNone(r['payload']['champion'])
        self.assertEqual(r['payload']['holdout_access'],'BLOCKED')
    def test_classification(self):
        raw,sha,options=self.fixture(True)
        r=evaluate(raw,sha,options); validate_receipt(r,raw,sha,options)
        self.assertEqual(len(r['payload']['scores']),3)
        self.assertEqual(len(r['payload']['scores'][0]['fold_scores']),4)
    def test_changed_fold_rehashed_rejected(self):
        raw,sha,options=self.fixture()
        p=options['protocol'];p['payload']['folds'][0]['train'].reverse();p['sha256']=digest(canonical_json(p['payload']))
        with self.assertRaises(PermissionError):evaluate(raw,sha,options)
    def test_tampered_result(self):
        raw,sha,options=self.fixture()
        r=evaluate(raw,sha,options)
        for field,value in [('holdout_access','OPEN'),('champion','ridge')]:
            bad=deepcopy(r);bad['payload'][field]=value;bad['sha256']=digest(canonical_json(bad['payload']))
            with self.assertRaises(ValueError):validate_receipt(bad,raw,sha,options)
        r['payload']['scores'][0]['summary']['mae']['mean']=0
        r['sha256']=digest(canonical_json(r['payload']))
        with self.assertRaises(ValueError):validate_receipt(r,raw,sha,options)
    def test_unsupported_model(self):
        raw,sha,options=self.fixture();options['models']=['unknown']
        with self.assertRaises(ValueError):evaluate(raw,sha,options)
    def test_duplicate_features(self):
        d=Dataset(('x','y'),tuple((i%3,i) for i in range(100)),(Role.FEATURE,Role.TARGET))
        kinds=(Kind.INTEGER,Kind.INTEGER)
        raw,sha=create_capsule(d,kinds,generate_split(d,kinds,method='random'))
        p=draft_protocol(raw,sha,problem='regression',method='kfold',folds=3,metrics=['mae'])
        with self.assertRaises(PermissionError):evaluate(raw,sha,{'protocol':p,'models':['ridge']})

    def test_advisor_no_baseline(self):
        raw,sha,options=self.fixture();options['models']=['ridge']
        result=advise(evaluate(raw,sha,options),raw,sha,options)
        self.assertEqual(result['next_action'],'ADD_DUMMY_BASELINE')
        self.assertEqual(result['comparisons'],[])
        self.assertFalse(result['auto_execute'])

    def test_selection_counts_bound_to_cv_receipt(self):
        raw,sha,options=self.fixture()
        p=options['protocol']['payload']
        options['protocol']=draft_protocol(raw,sha,problem=p['problem'],method=p['method'],folds=4,metrics=p['metrics'],preprocessing={'selection':'f_regression_50'})
        options['models']=['ridge']
        r=evaluate(raw,sha,options)
        validate_receipt(r,raw,sha,options)
        counts=r['payload']['scores'][0]['selection_counts']
        self.assertEqual(len(counts),4)
        self.assertTrue(all(0<c['selected_count']<c['input_count'] for c in counts))
        for change in ('missing','invalid'):
            bad=deepcopy(r)
            entry=bad['payload']['scores'][0]
            if change=='missing': del entry['selection_counts']
            else: entry['selection_counts'][0]['selected_count']=999999
            bad['sha256']=digest(canonical_json(bad['payload']))
            with self.assertRaises(ValueError): validate_receipt(bad,raw,sha,options)

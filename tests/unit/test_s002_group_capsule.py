import unittest,json
from xtrust.domain.dataset import Dataset,Role
from xtrust.domain.schema import Kind
from xtrust.domain.split_generation import generate_split
from xtrust.domain.train_capsule import create_capsule,decode_capsule
from xtrust.domain.cv_preregistration import draft_protocol
from xtrust.domain.capsule_cv import evaluate,validate_receipt
from xtrust.domain.artifacts import canonical_json,digest

class GroupCapsuleTests(unittest.TestCase):
    def setUp(self):
        data=Dataset(('x','y','group_secret'),tuple((i,i*4+2,'PRIVATE_GROUP_'+str(i//8)) for i in range(160)),(Role.FEATURE,Role.TARGET,Role.GROUP))
        kinds=(Kind.INTEGER,Kind.INTEGER,Kind.TEXT)
        self.raw,self.sha=create_capsule(data,kinds,generate_split(data,kinds,method='group'))
    def draft(self,method='group_kfold'):
        return draft_protocol(self.raw,self.sha,problem='regression',method=method,folds=4,metrics=['mae','rmse'])
    def test_group_projection(self):
        data,_,meta=decode_capsule(self.raw,self.sha)
        self.assertEqual(data.columns,('x','y'))
        self.assertNotIn(b'PRIVATE_GROUP',self.raw)
        self.assertEqual(len(meta['train_group_codes']),len(data.rows))
        self.assertEqual(len(set(meta['train_group_codes'])),12)
    def test_group_folds_disjoint(self):
        _,_,meta=decode_capsule(self.raw,self.sha)
        codes=meta['train_group_codes']
        for f in self.draft()['payload']['folds']:
            self.assertFalse({codes[i] for i in f['train']}&{codes[i] for i in f['validation']})
    def test_random_cv_denied(self):
        with self.assertRaises(PermissionError):self.draft('kfold')
    def test_group_cv_actual_fit(self):
        options={'protocol':self.draft(),'models':['dummy','ridge']}
        result=evaluate(self.raw,self.sha,options)
        validate_receipt(result,self.raw,self.sha,options)
        self.assertLess(result['payload']['scores'][1]['summary']['rmse']['mean'],result['payload']['scores'][0]['summary']['rmse']['mean'])
    def test_invalid_codes(self):
        for replacement in (True,1,-1,'0'):
            obj=json.loads(self.raw);obj['train_group_codes'][0]=replacement
            raw=canonical_json(obj)
            with self.assertRaises(ValueError):decode_capsule(raw,digest(raw))
    def test_legacy_group_remains_blocked(self):
        obj=json.loads(self.raw);obj.pop('train_group_codes');obj['format']='xtrust.train.capsule.v1'
        raw=canonical_json(obj)
        with self.assertRaises(PermissionError):draft_protocol(raw,digest(raw),problem='regression',method='group_kfold',folds=3,metrics=['mae'])

import unittest
from xtrust.domain.data_intelligence import MODULES_V22, catalog, qualification_summary, Readiness
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.schema import Kind
from xtrust.domain.dataset_contract import bind_contract, plan_split, require_train_only
from xtrust.domain.scientific_inference import bootstrap_mean, adjust_pvalues, hedges_g, mean_interval
from xtrust.application.execution_policy import ExecutionPolicy, Operation


class ArchitectureV22Tests(unittest.TestCase):
    def test_full_catalog(self):
        c=catalog()
        self.assertEqual(len(c),18)
        self.assertEqual(sum(len(e['tabs']) for e in c),72)
        self.assertEqual(sum(e['workspace']=='Data Hub' for e in c),8)
        self.assertEqual(sum(e['workspace']=='Scientific Data Analysis' for e in c),10)
        self.assertTrue(all(e['readiness']=='SPECIFIED' for e in c))

    def test_no_fabricated_qualification(self):
        q=qualification_summary()
        self.assertEqual(q['scientific_access'],'BLOCKED')
        self.assertEqual(q['implemented_sub_tabs'],0)
        self.assertIsNone(q['quality_score'])
        with self.assertRaises(PermissionError):ExecutionPolicy().authorize(Operation.SCIENTIFIC)


class ContractV22Tests(unittest.TestCase):
    def setUp(self):
        self.dataset=Dataset(('x','target','group','timestamp'),tuple((i,i*2,'a' if i<3 else 'b',i) for i in range(6)),(Role.FEATURE,Role.TARGET,Role.GROUP,Role.TIME))
        self.contract=bind_contract(self.dataset,(Kind.INTEGER,Kind.INTEGER,Kind.CATEGORY,Kind.INTEGER))

    def test_bindings(self):
        self.assertEqual(self.contract.targets,('target',))
        self.assertEqual(self.contract.features,('x',))
        self.assertEqual(len(self.contract.contract_hash),64)

    def test_plan_and_guard(self):
        plan=plan_split(self.dataset,self.contract,(0,1),(2,3),(4,5),method='random',seed=11)
        self.assertFalse(plan.trusted)
        self.assertEqual(len(plan.split_hash),64)
        self.assertEqual(require_train_only(self.dataset,plan,self.contract,(1,)),(self.dataset.rows[1],))
        for ix in ((1,2),(4,),(-1,),('1',)):
            with self.assertRaises(PermissionError):require_train_only(self.dataset,plan,self.contract,ix)

    def test_overlap_omitted_and_boundaries(self):
        for parts in [((0,1),(1,2),(3,4,5)),((0,1),(2,3),(4,))]:
            with self.assertRaises(ValueError):plan_split(self.dataset,self.contract,*parts,method='random')
        with self.assertRaises(ValueError):plan_split(self.dataset,self.contract,(0,3),(1,4),(2,5),method='group')
        with self.assertRaises(ValueError):plan_split(self.dataset,self.contract,(3,4),(0,1),(2,5),method='temporal')
        plan=plan_split(self.dataset,self.contract,(0,1),(2,3),(4,5),method='temporal')
        self.assertEqual(plan.method,'temporal')

    def test_schema_change_changes_contract(self):
        altered=bind_contract(self.dataset,(Kind.FLOAT,Kind.INTEGER,Kind.CATEGORY,Kind.INTEGER))
        self.assertNotEqual(self.contract.contract_hash,altered.contract_hash)


class InferenceV22Tests(unittest.TestCase):
    def test_holm(self):
        self.assertEqual(adjust_pvalues([.01,.04,.03], 'holm')['adjusted'],[.03,.06,.06])

    def test_bh(self):
        adj=adjust_pvalues([.01,.04,.03],'benjamini-hochberg')['adjusted']
        for a,b in zip(adj,[.03,.04,.04]):self.assertAlmostEqual(a,b)

    def test_bootstrap_reproducible(self):
        self.assertEqual(bootstrap_mean([1,2,3,4,5],resamples=300,seed=5),bootstrap_mean([1,2,3,4,5],resamples=300,seed=5))

    def test_bca(self):
        r=bootstrap_mean([1,2,3,4,5,8],resamples=500,seed=7,method='bca')
        self.assertLessEqual(r['ci'][0],r['estimate'])
        self.assertGreaterEqual(r['ci'][1],r['estimate'])

    def test_hedges(self):
        self.assertLess(hedges_g([1,2,3],[4,5,6])['estimate'],0)
        with self.assertRaises(ValueError):hedges_g([1,1],[2,2])

    def test_student_t_optional(self):
        try: import scipy
        except ImportError:
            with self.assertRaises(RuntimeError):mean_interval([1,2,3])
        else:
            r=mean_interval([1,2,3]);self.assertAlmostEqual(r['mean'],2)
            self.assertTrue(r['ci'][0]<2<r['ci'][1])

if __name__=='__main__':unittest.main()

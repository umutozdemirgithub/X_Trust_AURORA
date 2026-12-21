import unittest
import numpy as np
from xtrust.domain.closure_science import seasonality, morlet_cwt, standardized_drift
from xtrust.domain.consolidated_science import synthetic_preview

class ClosureScienceTests(unittest.TestCase):
    def test_seasonality(self):
        r=seasonality([float(i%4) for i in range(40)],4)
        self.assertEqual(len(r['seasonal']),4)
        self.assertAlmostEqual(sum(r['seasonal']),0)
    def test_invalid_period(self):
        with self.assertRaises(ValueError): seasonality([1,2,3,4],3)
    def test_cwt_frequency(self):
        x=np.sin(np.arange(512)*.5).tolist()
        r=morlet_cwt(x,[3,12,24]); self.assertEqual(np.argmax([np.mean(p[150:-150]) for p in r['power']]),1)
    def test_invalid_scale(self):
        with self.assertRaises(ValueError): morlet_cwt([1,2,3,4],[0])
    def test_drift(self):
        self.assertEqual(standardized_drift([[1],[2],[3]],[[2],[3],[4]]),[1.0])
    def test_constant_reference(self):
        with self.assertRaises(ValueError): standardized_drift([[1],[1],[1]],[[2],[3],[4]])
    def test_preview(self):
        for method in ('Seasonality','Morlet CWT','Mean drift'):
            self.assertEqual(synthetic_preview(method)['method'],method)

class AdditionalClosureTests(unittest.TestCase):
    def test_anomaly_scores(self):
        from xtrust.domain.closure_science import anomaly_detection
        rows=[[float(i),float(i%3)] for i in range(20)]+[[1000.,1000.]]
        for method in ('isolation-forest','lof'):
            r=anomaly_detection(rows,method,5)
            self.assertEqual(len(r['scores']),21)
            self.assertEqual(np.argmax(r['scores']),20)
            self.assertEqual(r,anomaly_detection(rows,method,5))
    def test_invalid_neighbors(self):
        from xtrust.domain.closure_science import anomaly_detection
        with self.assertRaises(ValueError): anomaly_detection([[i] for i in range(5)],'lof',5)
    def test_missingness(self):
        from xtrust.domain.closure_science import missingness_profile
        r=missingness_profile([[1,None],[None,2],[3,4]])
        self.assertEqual(r['column_missing_counts'],[1,1]); self.assertEqual(r['complete_rows'],1)
    def test_missingness_invalid(self):
        from xtrust.domain.closure_science import missingness_profile
        with self.assertRaises(ValueError): missingness_profile([[float('inf')]])
    def test_additional_preview(self):
        for method in ('Isolation Forest','LOF','Missingness'):
            self.assertEqual(synthetic_preview(method)['method'],method)

class LatentDriftTests(unittest.TestCase):
    def test_tsne(self):
        from xtrust.domain.closure_science import latent_tsne
        x=[[float(i),float(i%3)] for i in range(20)]
        r=latent_tsne(x)
        self.assertEqual(np.asarray(r['embedding']).shape,(20,2))
        self.assertTrue(np.isfinite(r['embedding']).all())
        np.testing.assert_allclose(r['embedding'],latent_tsne(x)['embedding'])
    def test_tsne_invalid(self):
        from xtrust.domain.closure_science import latent_tsne
        with self.assertRaises(ValueError): latent_tsne([[i] for i in range(8)],8)
    def test_ks(self):
        from xtrust.domain.closure_science import distribution_drift
        self.assertEqual(distribution_drift(list(range(20)),list(range(20)))['statistic'],0)
        self.assertEqual(distribution_drift(list(range(20)),list(range(20,40)))['statistic'],1)
    def test_preview(self):
        for method in ('t-SNE','KS drift'):
            self.assertEqual(synthetic_preview(method)['method'],method)

class FairnessTests(unittest.TestCase):
    def test_rates(self):
        from xtrust.domain.closure_science import fairness_rates
        r=fairness_rates([1,0,1,0],[1,0,0,0],['A','A','B','B'])
        self.assertEqual(r['selection_rate_gap'],.5)
        self.assertEqual(r['groups']['A']['tpr'],1)
        self.assertEqual(r['groups']['B']['tpr'],0)
    def test_undefined(self):
        from xtrust.domain.closure_science import fairness_rates
        r=fairness_rates([1,0],[1,0],['A','B'])
        self.assertIsNone(r['groups']['A']['fpr'])
        self.assertIsNone(r['groups']['B']['tpr'])
    def test_invalid(self):
        from xtrust.domain.closure_science import fairness_rates
        with self.assertRaises(ValueError): fairness_rates([1,2],[1,0],['A','B'])
    def test_preview(self):
        self.assertEqual(synthetic_preview('Fairness rates')['method'],'Fairness rates')

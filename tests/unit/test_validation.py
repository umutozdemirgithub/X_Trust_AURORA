import unittest
from xtrust.domain.validation import data_contract, split_plan
from xtrust.domain.artifacts import digest, canonical_json

class ValidationTests(unittest.TestCase):
    def setUp(self):
        h=digest(b"fixture")
        self.contract=dict(dataset=h,columns=["x","y"],targets=["y"],features=["x"],problem="regression")
        self.split=dict(dataset=h,contract=h,rows=["a","b","c"],train=["a"],validation=["b"],calibration=[],test=["c"],method="random")
    def test_contract(self):
        self.assertTrue(data_contract(canonical_json(self.contract)))
    def test_overlap_roles(self):
        self.contract["features"]=["y"]
        self.assertFalse(data_contract(canonical_json(self.contract)))
    def test_unknown_feature(self):
        self.contract["features"]=["z"]
        self.assertFalse(data_contract(canonical_json(self.contract)))
    def test_split(self):
        self.assertTrue(split_plan(canonical_json(self.split)))
    def test_overlap(self):
        self.split["test"]=["a","c"]
        self.assertFalse(split_plan(canonical_json(self.split)))
    def test_missing_row(self):
        self.split["rows"].append("d")
        self.assertFalse(split_plan(canonical_json(self.split)))
    def test_group_leakage(self):
        self.split.update(method="group",groups={"a":"g","b":"g","c":"h"})
        self.assertFalse(split_plan(canonical_json(self.split)))
    def test_time_leakage(self):
        self.split.update(method="chronological",timestamps={"a":2,"b":1,"c":3})
        self.assertFalse(split_plan(canonical_json(self.split)))
    def test_time_valid(self):
        self.split.update(method="chronological",timestamps={"a":1,"b":2,"c":3})
        self.assertTrue(split_plan(canonical_json(self.split)))
    def test_malformed(self):
        self.assertFalse(data_contract(b"bad"))
        self.assertFalse(split_plan(b"bad"))

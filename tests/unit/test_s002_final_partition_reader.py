import unittest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.schema import Kind
from xtrust.domain.split_generation import generate_split
from xtrust.domain.vault_package import seal_vault
from xtrust.domain.final_partition_reader import read_test_projection
from xtrust.domain.artifacts import digest

class FinalPartitionReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.b = [rsa.generate_private_key(public_exponent=65537,key_size=3072) for _ in range(2)]
        pem = lambda k: k.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode('ascii')
        data = Dataset(('x','y','time','secret'),tuple((i,i*2,i,str(i)) for i in range(30)),(Role.FEATURE,Role.TARGET,Role.TIME,Role.SENSITIVE))
        kinds = (Kind.INTEGER,Kind.INTEGER,Kind.INTEGER,Kind.TEXT)
        plan = generate_split(data,kinds,method='temporal')
        cls.capsule,cls.raw = seal_vault(data,kinds,plan,pem(cls.a),pem(cls.b))
        cls.expected = tuple(tuple(data.rows[i][:3]) for i in plan.test)
    def test_projection(self):
        result = read_test_projection(self.raw,digest(self.raw),self.capsule,self.b)
        self.assertEqual(result.columns,('x','y','time'))
        self.assertEqual(result.rows,self.expected)
    def test_wrong_custodian(self):
        with self.assertRaises(PermissionError):
            read_test_projection(self.raw,digest(self.raw),self.capsule,self.a)
    def test_tampered_package(self):
        with self.assertRaises(ValueError):
            read_test_projection(self.raw+b' ',digest(self.raw),self.capsule,self.b)

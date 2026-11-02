import unittest, random
from aesqc.aes_ref import encrypt, SBOX
from aesqc.sbox import verify_sbox
from aesqc.aes_circuit import verify, mixcolumn_matrix, linear_inplace_cnots
from aesqc.cost_model import *

class T(unittest.TestCase):
    def test_fips197(self):
        pt = bytes.fromhex("00112233445566778899aabbccddeeff")
        self.assertEqual(encrypt(pt, bytes(range(16))).hex(), "69c4e0d86a7b0430d8cdb78070b4c55a")
        self.assertEqual(encrypt(pt, bytes(range(24))).hex(), "dda97ca4864cdfe06eaf70a0ec0d7191")
        self.assertEqual(encrypt(pt, bytes(range(32))).hex(), "8ea2b7ca516745bfeafc49904b496089")

    def test_fips197_appendix_a_key_expansion(self):
        from aesqc.aes_ref import expand_key
        # Appendix A.1: AES-128
        w128, nr128 = expand_key(bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c"))
        self.assertEqual(nr128, 10)
        self.assertEqual(bytes(w128[4]).hex(), "a0fafe17")
        self.assertEqual(bytes(w128[7]).hex(), "2a6c7605")
        self.assertEqual(bytes(w128[40]).hex(), "d014f9a8")
        self.assertEqual(bytes(w128[43]).hex(), "b6630ca6")

        # Appendix A.2: AES-192
        w192, nr192 = expand_key(bytes.fromhex("8e73b0f7da0e6452c810f32b809079e562f8ead2522c6b7b"))
        self.assertEqual(nr192, 12)
        self.assertEqual(bytes(w192[48]).hex(), "e98ba06f")
        self.assertEqual(bytes(w192[51]).hex(), "01002202")

        # Appendix A.3: AES-256
        w256, nr256 = expand_key(bytes.fromhex("603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dff4"))
        self.assertEqual(nr256, 14)
        self.assertEqual(bytes(w256[56]).hex(), "fe4890d1")
        self.assertEqual(bytes(w256[59]).hex(), "706c631e")
    def test_sbox_exhaustive(self):
        ok, tof, cx, x, bad = verify_sbox("msb"); self.assertTrue(ok); self.assertEqual(tof, 55); self.assertEqual(x, 4)
    def test_mixcolumn(self):
        ops = linear_inplace_cnots(mixcolumn_matrix()); self.assertGreater(len(ops), 0)
    def test_circuits(self):
        for k in (128, 192, 256):
            for p in (3, 20):
                self.assertTrue(verify(k, p, 3, inplace_key=False)[0], f"baseline k={k} p={p}")
                self.assertTrue(verify(k, p, 3, inplace_key=True)[0], f"inplace k={k} p={p}")

    def test_fault_tolerant(self):
        res = fault_tolerant_estimate(1888, 11810, 3760, 128)
        self.assertGreater(res['code_distance'], 15)
        self.assertGreater(res['physical_qubits'], 1000000)
        self.assertGreater(res['time_years'], 1000)
    def test_part1_numbers(self):
        inp = load_inputs()
        for k, (c, pub, e) in langenberg_check(inp).items(): self.assertAlmostEqual(c, pub, delta=0.01)
        j = inp['jiang2025_frontiers_physics']
        self.assertEqual(metrics_row(j['pipeline_fwd_plus_adj_table8']['128'])['FDW'], 5183840)

if __name__ == "__main__": unittest.main()

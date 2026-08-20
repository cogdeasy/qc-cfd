#################################################################################################
#                                                                                               #
# Copyright (c) 2024 Rolls-Royce plc                                                            #
#                                                                                               #
# Licensed under the 3-Clause Modified BSD Licence                                              #
# (https://opensource.org/licenses/BSD-3-Clause).                                               #
#                                                                                               #
#################################################################################################

"""Smoke tests for the Rolls-Royce Quantum CFD Toolkit demo and branding."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "demo"))

from rr_branding import RR_BLUE, RR_SERIES, banner, brand_figure, install, show_or_save

import hhl
import rr_demo


class BrandingTest(unittest.TestCase):
    def test_theme_uses_rolls_royce_blue(self):
        install()
        self.assertEqual(RR_BLUE, "#10069F")
        self.assertEqual(RR_SERIES[0], RR_BLUE)
        cycle = plt.rcParams["axes.prop_cycle"].by_key()["color"]
        self.assertEqual(cycle[0], RR_BLUE)
        self.assertEqual(plt.rcParams["axes.titlecolor"], RR_BLUE)

    def test_logo_asset_is_committed(self):
        self.assertTrue((REPO_ROOT / "docs/assets/rolls-royce-logo.png").is_file())

    def test_banner_is_branded(self):
        self.assertIn("ROLLS-ROYCE", banner("Demo", "strapline"))

    def test_branded_figure_is_written(self):
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1])
        brand_figure(fig, "Heading", "Subheading")
        with tempfile.TemporaryDirectory() as tmp:
            show_or_save("test-figure", fig=fig, outdir=tmp)
            self.assertTrue(Path(tmp, "test-figure.png").is_file())


class HHLTest(unittest.TestCase):
    def test_hermitian_embedding_is_hermitian(self):
        a = np.array([[1.0, 2.0], [0.0, 3.0]])
        embedded = hhl.hermitian_embedding(a)
        np.testing.assert_allclose(embedded, embedded.conj().T)

    def test_solve_recovers_classical_solution(self):
        rng = np.random.default_rng(0)
        a = rng.normal(size=(4, 4))
        a = a @ a.T + 4.0 * np.eye(4)
        b = rng.normal(size=4)
        result = hhl.solve(a, b, nclock=10, x_exact=np.linalg.solve(a, b))
        self.assertGreater(result.fidelity, 0.99)
        self.assertLess(result.rel_error, 5.0e-2)

    def test_qubit_estimate_scales_with_dimension(self):
        small = hhl.qubit_estimate(16, 10.0)
        large = hhl.qubit_estimate(1024, 10.0)
        self.assertGreater(large, small)


class DemoTest(unittest.TestCase):
    def test_cavity_system_loads(self):
        matrix, rhs, solution = rr_demo.load_system("8x8")
        self.assertEqual(matrix.shape[0], matrix.shape[1])
        self.assertEqual(matrix.shape[0], rhs.size)
        self.assertEqual(rhs.size, solution.size)

    def test_demo_emits_branded_plots(self):
        with tempfile.TemporaryDirectory() as tmp:
            rr_demo.main(["--outdir", tmp, "--mesh", "8x8", "--skip-nozzle",
                          "--max-clock-qubits", "8"])
            written = sorted(p.name for p in Path(tmp).glob("*.png"))
        self.assertIn("02-cfd-linear-system.png", written)
        self.assertIn("03-hhl-quantum-solve.png", written)
        self.assertIn("04-quantum-resources.png", written)


if __name__ == "__main__":
    unittest.main()

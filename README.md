<p align="left">
  <img src="docs/assets/rolls-royce-logo.png" width="72" alt="Rolls-Royce">
</p>

<h1 style="color:#10069F">Rolls-Royce Quantum CFD Toolkit</h1>

<p>
  <img src="https://img.shields.io/badge/Rolls--Royce-Quantum%20CFD-10069F?style=for-the-badge" alt="Rolls-Royce Quantum CFD">
  <img src="https://img.shields.io/badge/Licence-BSD--3--Clause-10069F?style=flat-square" alt="BSD 3-Clause">
  <img src="https://img.shields.io/badge/Python-3.12%2B-10069F?style=flat-square" alt="Python 3.12+">
</p>

CFD test matrices, solvers and Laplacian generators for quantum linear equation
solvers, accompanying the arXiv preprint *A Hybrid Quantum-Classical CFD
Methodology with Benchmark HHL Solutions*
([arXiv:2206.00419](https://arxiv.org/abs/2206.00419)).

---

## Run the demo in two minutes

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python demo/rr_demo.py
```

The demo runs the complete hybrid workflow and writes Rolls-Royce branded
figures to `demo/output/`:

| Stage | What it does | Figure |
| :-- | :-- | :-- |
| 1 | Builds and runs the 1D nozzle CFD solver (C, driven from Python) | `01-nozzle-cfd.png` |
| 2 | Loads a lid driven cavity pressure correction test matrix | `02-cfd-linear-system.png` |
| 3 | Solves it with an emulated HHL quantum linear solver | `03-hhl-quantum-solve.png` |
| 4 | Estimates the logical qubits needed as the mesh is refined | `04-quantum-resources.png` |

Useful options:

```bash
python demo/rr_demo.py --mesh 8x8            # smaller test system
python demo/rr_demo.py --max-clock-qubits 14 # finer phase estimation register
python demo/rr_demo.py --skip-nozzle         # no C compiler available
python demo/rr_demo.py --outdir /tmp/plots   # write the figures elsewhere
```

The same walkthrough is available as a branded notebook:

```bash
pip install jupyterlab
jupyter lab demo/Rolls-Royce-QC-CFD-Demo.ipynb
```

<p align="center">
  <img src="docs/assets/demo-hhl-quantum-solve.png" width="720" alt="Rolls-Royce branded HHL convergence plot">
</p>

## Repository contents

* **`1D-Nozzle/`** - a 1D nozzle CFD solver in C with a Python interface, used
  as the template for replacing the classical linear solver with a quantum one.
  See `1D-Nozzle/doc/nozzle-util.pdf`.
* **`2D-Cavity-Matrices/`** - pressure correction test matrices sampled from a
  SIMPLE lid driven cavity solver, in original and symmetrised form, plus a
  reader and plotting script. See `2D-Cavity-Matrices/README.md`.
* **`L-QLES/`** - a generator for 1D, 2D and 3D Laplacians, Poisson right hand
  sides and their classical solutions. See `L-QLES/README.md`.
* **`demo/`** - the presenter demo: `rr_demo.py`, the HHL emulator `hhl.py` and
  the branded notebook.
* **`rr_branding/`** - the Rolls-Royce Matplotlib theme, figure furniture and
  CLI banner shared by every tool in the repository.

## Running the individual tools

```bash
# 1D nozzle solver
cd 1D-Nozzle/src && make all && cd ..
./bin/nozzle -i input/input16.xml
python script/plot_soln.py nozzle_016_coco.sol
python script/plot_hist.py nozzle_016_coco.hst

# Cavity test matrices
cd 2D-Cavity-Matrices/data/orig
python ../../scripts/plot-mat.py -m cavity-pc-16x16-i10.mat \
                                 -b cavity-pc-16x16-i10.rhs \
                                 -x cavity-pc-16x16-i10.sol

# Laplacian generator
cd L-QLES
python l-qles.py -i input_files/input_2d_16x16_dddd.xml -e -m -s
```

Every plotting script honours `RR_PLOT_DIR`. Set it to save the branded figures
instead of opening interactive windows, which is what the demo does on a
headless machine:

```bash
RR_PLOT_DIR=/tmp/plots python script/plot_soln.py nozzle_016_coco.sol
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Visual identity

`rr_branding` applies the Rolls-Royce identity to every figure the tools
produce: Rolls-Royce blue `#10069F` series colours, white surfaces, near-black
`#111111` text, a header band with the double-R badge and a product footer.

```python
from rr_branding import RR_BLUE, RR_SERIES, brand_figure, install, show_or_save

install()                                   # apply the Rolls-Royce theme
fig, ax = plt.subplots()
ax.plot(x, y, color=RR_BLUE)
brand_figure(fig, "Heading", "Subheading")  # badge, header band and footer
show_or_save("my-figure", fig=fig)          # honours RR_PLOT_DIR
```

## Referencing this work

To reference the test matrices, solvers or Laplacians, please cite *A Hybrid
Quantum-Classical CFD Methodology with Benchmark HHL Solutions*
([arXiv:2206.00419](https://arxiv.org/abs/2206.00419)).

## Licence

Copyright Rolls-Royce plc. The code and supporting documentation are licensed
under the 3-Clause Modified BSD Licence
(https://opensource.org/licenses/BSD-3-Clause). The documents and data files are
licensed under the Creative Commons Attribution 4.0 International Public Licence
(http://creativecommons.org/licenses/by/4.0/). See the licence files in each
directory for full details.

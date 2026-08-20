#!/usr/bin/env python3

#################################################################################################
#                                                                                               #
# Rolls-Royce Quantum CFD Toolkit - end to end demonstration entry point.                       #
#                                                                                               #
# Copyright 2024 Rolls-Royce plc                                                                #
#                                                                                               #
# Redistribution and use in source and binary forms, with or without modification, are          #
# permitted provided that the following conditions are met:                                     #
#                                                                                               #
# 1. Redistributions of source code must retain the above copyright notice, this list of        #
#    conditions and the following disclaimer.                                                   #
# 2. Redistributions in binary form must reproduce the above copyright notice, this list of     #
#    conditions and the following disclaimer in the documentation and/or other materials        #
#    provided with the distribution.                                                            #
# 3. Neither the name of the copyright holder nor the names of its contributors may be used to  #
#    endorse or promote products derived from this software without specific prior written      #
#    permission.                                                                                #
#                                                                                               #
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS   #
# OR IMPLIED  WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF              #
# MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE    #
# COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,     #
# EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE #
# GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED    #
# AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING     #
# NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED  #
# OF THE POSSIBILITY OF SUCH DAMAGE.                                                            #
#                                                                                               #
#################################################################################################

"""Two minute, self contained demonstration of the qc-cfd hybrid workflow.

    python demo/rr_demo.py [--outdir demo/output] [--mesh 16x16] [--skip-nozzle]

The demo walks through the four stages of the hybrid quantum-classical CFD
methodology of arXiv:2206.00419 and writes Rolls-Royce branded figures:

    1. classical CFD  - 1D nozzle solver (C) driven from Python
    2. linear system  - lid driven cavity pressure correction test matrix
    3. quantum solve  - emulated HHL solution of the symmetrised system
    4. resource scale - Laplacian conditioning and logical qubit estimates
"""

import argparse
import contextlib
import importlib.util
import io
import subprocess
import sys
from pathlib import Path

import matplotlib

if not sys.stdout.isatty():
    matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "demo"))

import hhl  # noqa: E402
from rr_branding import RR_BLUE, RR_SERIES, banner, brand_figure, install, show_or_save  # noqa: E402

# Below four clock qubits the emulated phase estimation resolves nothing useful.
MIN_CLOCK_QUBITS = 4

CAVITY_DATA = REPO_ROOT / "2D-Cavity-Matrices" / "data"
NOZZLE_DIR = REPO_ROOT / "1D-Nozzle"


def load_cavity_reader():
    """Load the upstream 2D-Cavity-Matrices reader (its filename is not importable)."""
    path = REPO_ROOT / "2D-Cavity-Matrices" / "scripts" / "plot-mat.py"
    spec = importlib.util.spec_from_file_location("plot_mat", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stage_heading(number, text):
    print("\n\033[38;2;16;6;159m\u25a0\033[0m Stage %d/4  %s" % (number, text))


###########################################################
#   stage 1 - classical CFD                               #
###########################################################
def run_nozzle(outdir):
    """Build and run the 1D nozzle CFD solver, then plot the flow field."""
    binary = NOZZLE_DIR / "bin" / "nozzle"
    if not binary.is_file():
        print("building the 1D nozzle solver ...")
        try:
            build = subprocess.run(
                ["make", "all"], cwd=NOZZLE_DIR / "src", capture_output=True, text=True
            )
        except OSError as error:
            print("no C toolchain available, skipping stage 1: %s" % error)
            return None
        if build.returncode != 0:
            print("nozzle build failed, skipping stage 1:\n" + build.stderr)
            return None

    try:
        result = subprocess.run(
            [str(binary), "-i", "input/input16.xml"],
            cwd=NOZZLE_DIR,
            capture_output=True,
            text=True,
        )
    except OSError as error:
        print("nozzle solver could not be run, skipping stage 1: %s" % error)
        return None
    if result.returncode != 0:
        print("nozzle solver failed, skipping stage 1:\n" + result.stderr)
        return None

    solution = NOZZLE_DIR / "nozzle_016_coco.sol"
    if not solution.is_file():
        solution = NOZZLE_DIR / "output" / "nozzle_016_coco.sol"
    if not solution.is_file():
        print("no nozzle solution file found, skipping stage 1")
        return None
    data = np.genfromtxt(solution, delimiter=",", skip_header=1)

    x, area, velocity, pressure, mach = data[:, 1], data[:, 2], data[:, 4], data[:, 5], data[:, 7]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    axes[0].plot(x, area, color=RR_SERIES[0], label="Area")
    axes[0].plot(x, pressure, color=RR_SERIES[1], label="Static pressure")
    axes[0].set_title("Nozzle geometry and pressure")
    axes[0].set_xlabel("Axial coordinate")
    axes[0].legend()

    axes[1].plot(x, mach, color=RR_SERIES[0], label="Mach number")
    axes[1].plot(x, velocity, color=RR_SERIES[2], linestyle="dashed", label="Velocity")
    axes[1].axhline(1.0, color="#6E6E73", linewidth=1, linestyle="dotted")
    axes[1].set_title("Transonic flow solution")
    axes[1].set_xlabel("Axial coordinate")
    axes[1].legend()

    brand_figure(
        fig,
        "Classical CFD baseline",
        "1D converging-diverging nozzle, compressible coupled solver, 16 cells",
    )
    show_or_save("01-nozzle-cfd", fig=fig, outdir=outdir)
    print("nozzle solved: peak Mach number %.3f" % mach.max())
    return {"mach_max": float(mach.max()), "cells": int(data.shape[0])}


###########################################################
#   stage 2 - CFD linear system                           #
###########################################################
def load_system(mesh, iteration=10):
    """Load the symmetrised cavity pressure correction system for a mesh."""
    reader = load_cavity_reader()
    stem = "sym_cavity-pc-%s-i%d" % (mesh, iteration)
    directory = CAVITY_DATA / "symm"

    with contextlib.redirect_stdout(io.StringIO()):
        matrix = reader.read_mat(str(directory / (stem + ".mat")))
        _, rhs = reader.read_vec(str(directory / (stem + ".rhs")))
        _, solution = reader.read_vec(str(directory / (stem + ".sol")))
    print("loaded %s system: %d x %d, %d non-zeros"
          % (mesh, matrix.shape[0], matrix.shape[1], matrix.nnz))
    return matrix, rhs, solution


def plot_system(matrix, rhs, solution, mesh, outdir):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    axes[0].spy(matrix, markersize=2, color=RR_BLUE)
    axes[0].xaxis.set_ticks_position("bottom")
    axes[0].set_title("Sparsity pattern")
    axes[0].set_xlabel("Column index")
    axes[0].set_ylabel("Row index")
    axes[0].grid(False)

    axes[1].plot(rhs, color=RR_SERIES[0], label="Right hand side, b")
    axes[1].plot(solution, color=RR_SERIES[1], linestyle="dashed", label="Solution, x")
    axes[1].set_title("System vectors")
    axes[1].set_xlabel("Index")
    axes[1].set_ylabel("Normalised pressure")
    axes[1].legend()

    brand_figure(
        fig,
        "CFD linear system",
        "Lid driven cavity pressure correction, %s matrix, symmetrised" % mesh,
    )
    show_or_save("02-cfd-linear-system", fig=fig, outdir=outdir)


###########################################################
#   stage 3 - emulated quantum solve                      #
###########################################################
def quantum_solve(matrix, rhs, mesh, outdir, clock_range):
    dense = matrix.toarray()
    exact = np.linalg.solve(dense, rhs)
    condition = float(np.linalg.cond(dense))

    results = [hhl.solve(dense, rhs, nclock=n, x_exact=exact) for n in clock_range]
    best = results[-1]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    axes[0].plot(exact, color="#111111", linewidth=2.4, label="Classical solve")
    for result, colour in zip(results[::2], RR_SERIES):
        axes[0].plot(
            result.x,
            linestyle="dashed",
            color=colour,
            label="HHL, %d clock qubits" % result.nclock,
        )
    axes[0].set_title("Pressure correction solution")
    axes[0].set_xlabel("Index")
    axes[0].set_ylabel("Normalised pressure")
    axes[0].legend()

    axes[1].semilogy(
        [r.nclock for r in results],
        [max(r.rel_error, 1e-16) for r in results],
        marker="o",
        color=RR_BLUE,
        label="Relative error",
    )
    axes[1].semilogy(
        [r.nclock for r in results],
        [max(1.0 - r.fidelity, 1e-16) for r in results],
        marker="s",
        color=RR_SERIES[1],
        label="1 - fidelity",
    )
    axes[1].set_title("Convergence with QPE resolution")
    axes[1].set_xlabel("Clock qubits in the phase estimation register")
    axes[1].legend()

    brand_figure(
        fig,
        "Emulated HHL quantum solve",
        "%s system, condition number %.1e" % (mesh, condition),
    )
    show_or_save("03-hhl-quantum-solve", fig=fig, outdir=outdir)

    print(
        "HHL emulation with %d clock qubits: fidelity %.6f, relative error %.3e"
        % (best.nclock, best.fidelity, best.rel_error)
    )
    return {"condition": condition, "results": results}


###########################################################
#   stage 4 - quantum resource estimates                  #
###########################################################
def resource_estimates(outdir, meshes=("4x4", "8x8", "16x16", "32x32")):
    reader = load_cavity_reader()
    dimensions, conditions, qubits = [], [], []

    for mesh in meshes:
        path = CAVITY_DATA / "orig" / ("cavity-pc-%s-i10.mat" % mesh)
        with contextlib.redirect_stdout(io.StringIO()):
            matrix = reader.read_mat(str(path)).toarray()
        condition = float(np.linalg.cond(matrix))
        dimensions.append(matrix.shape[0])
        conditions.append(condition)
        qubits.append(hhl.qubit_estimate(matrix.shape[0], condition))

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    axes[0].loglog(dimensions, conditions, marker="o", color=RR_BLUE)
    axes[0].set_title("Conditioning of the CFD matrices")
    axes[0].set_xlabel("Matrix dimension, N")
    axes[0].set_ylabel("Condition number")

    axes[1].bar([str(d) for d in dimensions], qubits, color=RR_BLUE, width=0.55)
    axes[1].set_title("Logical qubit estimate for HHL")
    axes[1].set_xlabel("Matrix dimension, N")
    axes[1].set_ylabel("Logical qubits")
    for index, value in enumerate(qubits):
        axes[1].text(index, value + 0.6, str(value), ha="center", color=RR_BLUE)

    brand_figure(
        fig,
        "Quantum resource outlook",
        "Pressure correction matrices sampled after 10 SIMPLE iterations",
    )
    show_or_save("04-quantum-resources", fig=fig, outdir=outdir)
    return dict(zip(dimensions, qubits))


###########################################################
#   main routine                                          #
###########################################################
def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Rolls-Royce Quantum CFD Toolkit demonstration"
    )
    parser.add_argument("--outdir", default=str(REPO_ROOT / "demo" / "output"),
                        help="directory for the branded figures")
    parser.add_argument("--mesh", default="16x16",
                        help="cavity pressure correction matrix to solve")
    parser.add_argument("--max-clock-qubits", type=int, default=12,
                        help="largest QPE clock register used by the emulator, at least 4")
    parser.add_argument("--skip-nozzle", action="store_true",
                        help="skip the C nozzle solver stage")
    args = parser.parse_args(argv)
    if args.max_clock_qubits < MIN_CLOCK_QUBITS:
        parser.error("--max-clock-qubits must be at least %d" % MIN_CLOCK_QUBITS)

    install()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    print(banner("Quantum CFD Toolkit",
                 "Hybrid quantum-classical CFD, arXiv:2206.00419"))

    if args.skip_nozzle:
        print("\nstage 1 skipped on request")
    else:
        stage_heading(1, "Classical CFD baseline - 1D nozzle solver")
        run_nozzle(outdir)

    stage_heading(2, "CFD linear system - lid driven cavity")
    matrix, rhs, solution = load_system(args.mesh)
    plot_system(matrix, rhs, solution, args.mesh, outdir)

    stage_heading(3, "Emulated HHL quantum linear solve")
    clock_range = list(range(MIN_CLOCK_QUBITS, args.max_clock_qubits + 1, 2))
    summary = quantum_solve(matrix, rhs, args.mesh, outdir, clock_range)

    stage_heading(4, "Quantum resource estimates")
    resource_estimates(outdir)

    print(banner("Demonstration complete",
                 "Branded figures written to " + str(outdir)))
    return summary


if __name__ == "__main__":
    main()

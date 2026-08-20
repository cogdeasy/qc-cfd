#################################################################################################
#                                                                                               #
# Emulator for the HHL quantum linear equation solver used in the Rolls-Royce qc-cfd demo.      #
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

"""Statevector emulation of the HHL algorithm for Hermitian CFD systems.

The emulator reproduces the dominant error source of a real HHL run - the
finite resolution of the quantum phase estimation (QPE) register - without
requiring a quantum SDK. Eigenphases are quantised onto the ``2**nclock``
grid that a QPE register can represent, the eigenvalue inversion is applied
to the quantised phases, and the resulting state is renormalised exactly as
post-selection on the ancilla qubit would do.
"""

from dataclasses import dataclass

import numpy as np


@dataclass
class HHLResult:
    """Outcome of a single emulated HHL solve."""

    nclock: int
    x: np.ndarray  # emulated solution, scaled onto the classical solution
    x_state: np.ndarray  # normalised quantum state amplitudes
    fidelity: float  # |<x_hhl|x_exact>|
    rel_error: float  # ||x_hhl - x_exact|| / ||x_exact|| after scaling
    success_probability: float  # ancilla post-selection probability
    evolution_time: float


def hermitian_embedding(A):
    """Return the Hermitian dilation [[0, A], [A^dagger, 0]] of a real matrix."""
    A = np.asarray(A, dtype=float)
    nr, nc = A.shape
    H = np.zeros((nr + nc, nr + nc), dtype=float)
    H[:nr, nr:] = A
    H[nr:, :nr] = A.T
    return H


def embed_rhs(b, nrow):
    """Embed the right-hand side into the dilated system as (b, 0)."""
    b = np.asarray(b, dtype=float).ravel()
    rhs = np.zeros(nrow + b.size, dtype=float)
    rhs[: b.size] = b
    return rhs


def solve(A, b, nclock, x_exact=None):
    """Emulate an HHL solve of ``A x = b`` with ``nclock`` QPE clock qubits.

    ``A`` must be Hermitian; use :func:`hermitian_embedding` first if it is not.
    """
    A = np.asarray(A, dtype=float)
    b = np.asarray(b, dtype=float).ravel()

    if x_exact is None:
        x_exact = np.linalg.solve(A, b)

    eigenvalues, eigenvectors = np.linalg.eigh(A)
    amplitudes = eigenvectors.T @ (b / np.linalg.norm(b))

    # QPE encodes lambda * t / (2 pi) in the clock register; choose t so that
    # the largest eigenphase just fits inside the representable range.
    levels = 2**nclock
    lam_max = np.max(np.abs(eigenvalues))
    evolution_time = 2.0 * np.pi * (1.0 - 1.0 / levels) / lam_max

    phases = eigenvalues * evolution_time / (2.0 * np.pi)
    quantised = np.round(phases * levels) / levels
    lam_hat = quantised * 2.0 * np.pi / evolution_time

    invertible = lam_hat != 0.0
    inverted = np.zeros_like(amplitudes)
    inverted[invertible] = amplitudes[invertible] / lam_hat[invertible]

    scale = np.min(np.abs(lam_hat[invertible])) if invertible.any() else 0.0
    success_probability = float(np.sum(np.abs(scale * inverted) ** 2))

    state = eigenvectors @ inverted
    norm = np.linalg.norm(state)
    x_state = state / norm if norm > 0 else state

    # A quantum computer returns the state only; the classical scale factor is
    # recovered from a single known component of the CFD system (or, as here,
    # by matching the norm of the reference solution).
    x = x_state * np.linalg.norm(x_exact) * np.sign(np.dot(x_state, x_exact) or 1.0)

    exact_state = x_exact / np.linalg.norm(x_exact)
    fidelity = float(abs(np.dot(x_state, exact_state)))
    rel_error = float(np.linalg.norm(x - x_exact) / np.linalg.norm(x_exact))

    return HHLResult(
        nclock=nclock,
        x=x,
        x_state=x_state,
        fidelity=fidelity,
        rel_error=rel_error,
        success_probability=success_probability,
        evolution_time=float(evolution_time),
    )


def qubit_estimate(dimension, condition_number, precision=0.1):
    """Logical qubit estimate for an HHL solve, as used in the qc-cfd paper.

    ``ceil(log2(N))`` state qubits, a clock register able to resolve the
    smallest eigenvalue to the requested precision, and one ancilla.
    """
    state_qubits = int(np.ceil(np.log2(dimension)))
    clock_qubits = int(np.ceil(np.log2(condition_number / precision)))
    return state_qubits + clock_qubits + 1

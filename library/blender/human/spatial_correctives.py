"""Pose-sampled, bounded-rank correctives for 3-D linear blend skinning.

No Blender dependency in the numerical kernel. Coordinates and matrices
are in armature space. No changes to bones, trace or importer.
"""
import numpy as np


def corrected_offsets(vertices, centers, weights, transforms, max_offset=.45,
                      min_singular=.12, compression=None):
    """Preserve ring sections with the nearest proper rotation to LBS.

    The weighted center follows the ordinary affine blend. Rotate the
    radial offset instead of letting the blend flatten it. An optional
    world/armature-Z compression factor models the seated upper thigh.
    Solve back into bind space with a bounded pseudoinverse. This is
    deliberately a regularized approximation near a fully folded joint.
    Returns bind-space offsets and maximum target miss in posed space.
    """
    vertices, centers, weights, transforms = map(
        lambda v: np.asarray(v, dtype=float),
        (vertices, centers, weights, transforms))
    if not np.allclose(weights.sum(axis=1), 1) or np.any(weights < 0):
        raise ValueError("Expected normalized nonnegative weights")
    unique, ids = np.unique(weights, axis=0, return_inverse=True)
    linear = np.einsum("nb,bij->nij", unique, transforms[:, :3, :3])
    u, s, vt = np.linalg.svd(linear)
    proper = np.ones_like(s)
    proper[:, -1] = np.linalg.det(u @ vt)
    rotation = (u * proper[:, None, :]) @ vt
    inverse = (vt.transpose(0, 2, 1) *
               (1 / np.maximum(s, min_singular))[:, None, :]) @ u.transpose(0, 2, 1)
    radial = vertices - centers
    ordinary = np.einsum("nij,nj->ni", linear[ids], radial)
    wanted = np.einsum("nij,nj->ni", rotation[ids], radial)
    if compression is not None:
        wanted[:, 2] *= compression
    diff = wanted - ordinary
    delta = np.einsum("nij,nj->ni", inverse[ids], diff)
    norm = np.linalg.norm(delta, axis=1)
    delta *= np.minimum(1., max_offset / np.maximum(norm, 1e-12))[:, None]
    miss = np.einsum("nij,nj->ni", linear[ids], delta) - diff
    return delta, float(np.linalg.norm(miss, axis=1).max())


def compact_basis(samples, rank=16, tolerance=.002):
    """Greedy orthonormal basis of bind-space offset samples.

    Choose the frame with the largest remaining squared residual; ties
    use the first frame. Store at most rank keys with signed coefficients.
    Stop when the maximum per-vertex residual is below tolerance.
    Unlike a Cartesian pose grid, storage is bounded independently of
    the number of trace frames. This is a clip-specific bake, not a live
    corrective driver for arbitrary edits to a saved rig.
    """
    values = np.asarray(samples, dtype=np.float64)
    if values.ndim != 3 or values.shape[-1] != 3 or not len(values):
        raise ValueError("Expected nonempty frame x vertex x xyz samples")
    if rank < 0 or tolerance < 0 or not np.isfinite(values).all():
        raise ValueError("Invalid corrective samples or limits")
    shape = values.shape
    residual = values.reshape(len(values), -1).copy()
    basis, coefficients = [], []
    for _ in range(rank):
        if np.linalg.norm(residual.reshape(shape), axis=2).max() <= tolerance:
            break
        index = int(np.argmax(np.einsum("ij,ij->i", residual, residual)))
        v = residual[index].copy()
        # Reorthogonalize once for stability near the rank limit.
        for b in basis:
            v -= np.dot(v, b) * b
        length = np.linalg.norm(v)
        if length < 1e-12:
            break
        v /= length
        c = residual @ v
        residual -= c[:, None] * v
        basis.append(v)
        coefficients.append(c)
    error = float(np.linalg.norm(residual.reshape(shape), axis=2).max())
    # Scale each key so its largest absolute coefficient is one.
    keys, weights = [], []
    for b, c in zip(basis, coefficients):
        scale = np.max(np.abs(c))
        keys.append((b * scale).reshape(shape[1:]))
        weights.append(c / scale)
    return keys, weights, error

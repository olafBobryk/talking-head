from pathlib import Path
import numpy as np
A, B, C = 0.17883277, 0.28466892, 0.55991073
M2020_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
KRKB = {"bt709": (0.2126, 0.0722), "bt2020nc": (0.2627, 0.0593), "bt2020c": (0.2627, 0.0593),
        "smpte170m": (0.299, 0.114), "bt470bg": (0.299, 0.114), "fcc": (0.30, 0.11)}
HLG, PQ = "arib-std-b67", "smpte2084"
CACHE = Path.home() / ".cache" / "talking-head" / "hlg-gamut709.cube"


def hlg_inv(v):
    return np.where(v <= 0.5, v * v / 3.0, (np.exp((v - C) / A) + B) / 12.0)


def hlg_oetf(e):
    e = np.clip(e, 0, None)
    return np.where(e <= 1 / 12, np.sqrt(3 * e), A * np.log(np.maximum(12 * e - B, 1e-12)) + C)


def hlg_gamut709(rgb):
    """Non-linear HLG R'G'B' in BT.2020 -> non-linear HLG R'G'B' in BT.709 (the tested gamut-only method)."""
    return np.clip(hlg_oetf(hlg_inv(rgb) @ M2020_709.T), 0, 1)


def write_cube(path, n=65):
    g = np.linspace(0, 1, n)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")  # .cube order: R fastest
    out = hlg_gamut709(np.stack([r, gg, b], -1).reshape(-1, 3))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        f.write(f'TITLE "HLG2020 gamut to 709, HLG curve kept"\nLUT_3D_SIZE {n}\n')
        np.savetxt(f, out, fmt="%.6f")
    return path




"""GPR B-scan clarity pipeline, following the paper (栗木功 2026, 现代隧道技术)
eq. (4) trace-mean removal, eq. (5) mean-trace / background removal, plus
bandpass filtering and adaptive-threshold wavelet denoising.

Required chain (user specification):
    trace-mean removal  ->  subtract mean trace  ->  bandpass  ->  wavelet denoise
The "subtract mean trace" step is the one missing from the published outputs.

Sources (read-only):
    horizontal 21 lines : C:/gprmax_latest/results/line_NNN_components.npz
    vertical   30 lines : GPRMAX-result-main/simulation/results/竖向测线/radar_profiles/line_NN_components.npz
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pywt
from PIL import Image
from scipy.ndimage import uniform_filter
from scipy.signal import butter, sosfiltfilt

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
HORIZONTAL = Path("C:/gprmax_latest/results")
VERTICAL = ROOT / "GPRMAX-result-main/simulation/results/竖向测线/radar_profiles"
OUT = ROOT / "clear_output"

# 10 mm 3-D CFL time step reconstructed from the gprMax run log (processing_manifest.json)
DT_S = 1.9258332015464704e-11
FS_HZ = 1.0 / DT_S
BAND = (0.25e9, 2.60e9)
SOS = butter(4, list(BAND), btype="bandpass", fs=FS_HZ, output="sos")
WAVELET = "db4"
WAVELET_LEVEL = 3
WAVELET_STRENGTH = 3.0   # mild shrinkage; no visible loss of hyperbolic arcs
CLIP_PERCENTILE = 99.5


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage1_trace_mean(x: np.ndarray) -> np.ndarray:
    """Eq. (4) 去直流 / 逐道去均: each trace loses its own time mean."""
    return x - x.mean(axis=1, keepdims=True)


def stage2_mean_trace(x: np.ndarray) -> np.ndarray:
    """Eq. (5) 背景去除 / 减去平均道: remove the average trace over the line.

    This suppresses the direct wave and horizontal reflectors that are common
    to every trace, and is the step missing from the published grayscale figures.
    """
    return x - x.mean(axis=0, keepdims=True)


def stage3_bandpass(x: np.ndarray) -> np.ndarray:
    """4th-order zero-phase Butterworth 0.25-2.60 GHz along the time axis."""
    return sosfiltfilt(SOS, x, axis=1)


def stage4_wavelet(x: np.ndarray) -> np.ndarray:
    """Adaptive-threshold wavelet denoising.

    The paper compares adaptive / soft / hard thresholds and finds the adaptive
    one best: the threshold is derived from the grey-level variation around each
    pixel. Here a 2-D wavelet is used, with a Bayes-type local threshold
        thr(i,j) = sigma^2 / sqrt(max(local_energy(i,j) - sigma^2, eps))
    where local_energy is a 3x3 neighbourhood mean of squared coefficients and
    sigma is the MAD noise estimate of the finest diagonal subband.
    """
    coeffs = pywt.wavedec2(x, WAVELET, level=WAVELET_LEVEL, mode="periodization")
    out = [coeffs[0]]
    for level in coeffs[1:]:
        new_level = []
        for c in level:
            sigma = float(np.median(np.abs(c)) / 0.6745) or 1e-12
            local = uniform_filter(c * c, size=3, mode="reflect")
            local_sig = np.sqrt(np.maximum(local - sigma ** 2, 1e-12))
            thr = WAVELET_STRENGTH * sigma ** 2 / local_sig
            new_level.append(np.sign(c) * np.maximum(np.abs(c) - thr, 0.0))
        out.append(tuple(new_level))
    rec = pywt.waverec2(out, WAVELET, mode="periodization")
    return rec[:x.shape[0], :x.shape[1]]


def process_component(x: np.ndarray, with_stages: bool = False):
    """Apply the four stages to one signed component; return final or all stages."""
    a = stage1_trace_mean(x)
    b = stage2_mean_trace(a)
    c = stage3_bandpass(b)
    d = stage4_wavelet(c)
    return (x, a, b, c, d) if with_stages else d


def load_group(group: str):
    """Yield (name, path, Ex, Ey, Ez, time_ns, distance_m) for every line."""
    if group == "horizontal":
        for n in range(1, 22):
            p = HORIZONTAL / f"line_{n:03d}_components.npz"
            yield f"line_{n:03d}", p
    else:
        for n in range(1, 31):
            p = VERTICAL / f"line_{n:02d}_components.npz"
            yield f"line_{n:02d}", p


def arrays(path: Path, odd: bool = False):
    with np.load(path) as z:
        comps = {k: np.asarray(z[k], dtype=np.float64) for k in ("Ex", "Ey", "Ez")}
        t = np.asarray(z["time_ns"], dtype=np.float64)
        dist = np.asarray(z["scan_distance_m"], dtype=np.float64)
    if odd:
        # 301 traces (1, 3, ..., 601): realized 50 mm Tx/Rx offset, 10 mm interval.
        # This is the published acquisition geometry and removes alternating
        # vertical bands caused by mixing realized offsets.
        comps = {k: v[0::2] for k, v in comps.items()}
        dist = dist[0::2]
    return comps, t, dist


def signed_to_gray(x: np.ndarray, clip: float) -> np.ndarray:
    """Zero -> mid grey, positive -> black, negative -> white (paper style)."""
    v = np.clip(x / clip, -1.0, 1.0)
    return np.uint8(np.clip(127.5 * (1.0 - v), 0, 255))


def magnitude_to_gray(x: np.ndarray, clip: float) -> np.ndarray:
    """Zero -> white, strong -> black (measured GPR2 white-to-black palette)."""
    v = np.clip(x / clip, 0.0, 1.0)
    return np.uint8(np.clip(255.0 * (1.0 - v), 0, 255))


def save_png(arr_u8: np.ndarray, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr_u8, mode="L").save(path, optimize=True)


def test_one(group: str, index: int):
    """Render a 5-stage diagnostic comparison for one line, no batch output."""
    name, path = list(load_group(group))[index]
    comps, t, dist = arrays(path, odd=(group == "horizontal"))
    stages = process_component(comps["Ex"], with_stages=True)
    labels = ["(a) original", "(b) trace-mean removed", "(c) minus mean trace",
              "(d) bandpass 0.25-2.60 GHz", "(e) adaptive wavelet denoise"]
    clip = float(np.percentile(np.abs(stages[-1]), CLIP_PERCENTILE))
    fig, axes = plt.subplots(5, 1, figsize=(10, 11), dpi=140)
    for ax, s, lab in zip(axes, stages, labels):
        ax.imshow(s.T, cmap="gray", aspect="auto", vmin=-clip, vmax=clip,
                  extent=[dist[0], dist[-1], t[-1], t[0]], interpolation="nearest")
        ax.set_title(f"{name}  {lab}", fontsize=10, loc="left")
        ax.set_ylabel("time (ns)", fontsize=8)
    axes[-1].set_xlabel("distance (m)", fontsize=9)
    fig.tight_layout()
    d = OUT / "test"
    d.mkdir(parents=True, exist_ok=True)
    fig.savefig(d / f"{group}_{name}_stages.png", dpi=140)
    plt.close(fig)
    save_png(signed_to_gray(stages[-1], clip), d / f"{group}_{name}_clear_Ex.png")
    # full three-component result for the same line
    clear = {k: process_component(v) for k, v in comps.items()}
    mag = np.sqrt(sum(v ** 2 for v in clear.values()))
    save_png(magnitude_to_gray(mag, float(np.percentile(mag, CLIP_PERCENTILE))),
             d / f"{group}_{name}_clear_magnitude.png")
    print(f"[test] {group} {name}: clip={clip:.4g}, wrote 3 files to {d}")
    for k, s in zip(labels, stages):
        print(f"   {k:34s} std={s.std():9.4g}  mean={s.mean():10.4g}  max|.|={np.abs(s).max():9.4g}")


def run_batch(group: str):
    items = list(load_group(group))
    d = OUT / group
    results = []
    for name, path in items:
        comps, t, dist = arrays(path, odd=(group == "horizontal"))
        clear = {k: process_component(v) for k, v in comps.items()}
        ex, mag = clear["Ex"], np.sqrt(sum(v ** 2 for v in clear.values()))
        results.append(dict(name=name, ex=ex, mag=mag, t=t, dist=dist,
                            source=str(path), sha256=sha256(path)))
    clip_ex = float(np.percentile(np.concatenate([np.abs(r["ex"]).ravel() for r in results]),
                                  CLIP_PERCENTILE))
    clip_mag = float(np.percentile(np.concatenate([r["mag"].ravel() for r in results]),
                                   CLIP_PERCENTILE))
    for r in results:
        save_png(signed_to_gray(r["ex"], clip_ex), d / f"{r['name']}_clear_Ex.png")
        save_png(magnitude_to_gray(r["mag"], clip_mag), d / f"{r['name']}_clear_magnitude.png")
    # index / contact sheet, 3 columns
    cols, rows = 3, int(np.ceil(len(results) / 3))
    fig, axes = plt.subplots(rows, cols, figsize=(12, 2.1 * rows), dpi=130)
    axes = np.atleast_1d(axes).ravel()
    for ax, r in zip(axes, results):
        ax.imshow(r["ex"].T, cmap="gray", aspect="auto", vmin=-clip_ex, vmax=clip_ex,
                  extent=[r["dist"][0], r["dist"][-1], r["t"][-1], r["t"][0]],
                  interpolation="nearest")
        ax.set_title(r["name"], fontsize=8)
        ax.set_xticks([]); ax.set_yticks([])
    for ax in axes[len(results):]:
        ax.axis("off")
    fig.suptitle(f"{group}: {len(results)} cleared lines (shared scale)", fontsize=12)
    fig.tight_layout()
    fig.savefig(d / f"overview_{group}.png", dpi=130)
    plt.close(fig)
    manifest = dict(group=group, lines=len(results), chain=[
        "trace-mean removal (eq.4)", "subtract mean trace (eq.5)",
        "zero-phase Butterworth 0.25-2.60 GHz order 4", "adaptive-threshold wavelet denoise"],
        dt_s=DT_S, fs_hz=FS_HZ, band_hz=list(BAND), wavelet=WAVELET,
        wavelet_level=WAVELET_LEVEL, wavelet_strength=WAVELET_STRENGTH,
        trace_selection=("odd traces 1..601 -> 301 common-offset traces" if group == "horizontal"
                         else "all 401 original traces"),
        clip_percentile=CLIP_PERCENTILE,
        clip_Ex=clip_ex, clip_magnitude=clip_mag,
        signed_display="zero mid-gray, positive black, negative white",
        magnitude_display="zero white, strong black",
        sources=[dict(name=r["name"], path=r["source"], sha256=r["sha256"]) for r in results])
    (d / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[{group}] {len(results)} lines -> {d} | clip_Ex={clip_ex:.4g} clip_mag={clip_mag:.4g}")
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="single-line diagnostic for each group")
    ap.add_argument("--all", action="store_true", help="run all 21 + 30 lines")
    ap.add_argument("--group", choices=["horizontal", "vertical"])
    args = ap.parse_args()
    if args.test:
        test_one("horizontal", 0)
        test_one("vertical", 0)
    if args.all or args.group:
        groups = [args.group] if args.group else ["horizontal", "vertical"]
        for g in groups:
            run_batch(g)

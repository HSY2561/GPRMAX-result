"""Build depth-gated C-scans from completed vertical-line NPZ radar profiles.

Each vertical survey line is an X location and each trace runs along Y. The
C-scan therefore has X as horizontal coordinate and Y as vertical coordinate.
Depth is estimated from two-way time using v=c/sqrt(eps_r), with eps_r=6 for
concrete. The script is resumable: it includes all currently completed lines
and can be rerun after the remaining forward simulations finish.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import cm, colors

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "simulation" / "results" / "竖向测线" / "radar_profiles"
OUT = ROOT / "simulation" / "results" / "竖向测线" / "c_scan"
C0 = 299792458.0
EPS_R = 6.0
GATE_WIDTH_NS = 0.40
DEPTHS_M = np.array([0.10, 0.20, 0.30, 0.40], dtype=np.float32)


def line_no(path: Path) -> int:
    return int(path.stem.split("_")[1])


def center_time_ns(depth_m: float) -> float:
    return 2.0 * depth_m * np.sqrt(EPS_R) / C0 * 1e9


def main() -> None:
    paths = sorted(SRC.glob("line_*_components.npz"), key=line_no)
    if not paths:
        raise SystemExit("no vertical-line component NPZ files found")
    first = np.load(paths[0])
    t = np.asarray(first["time_ns"], dtype=np.float64)
    y = np.asarray(first["scan_distance_m"], dtype=np.float32)
    ntr = int(first["Esynthetic"].shape[0])
    x_all = 1.25 + 0.05 * (np.array([line_no(p) for p in paths], dtype=np.float32) - 1.0)
    amp = []
    for p in paths:
        z = np.load(p)
        if "Esynthetic" in z:
            a = np.asarray(z["Esynthetic"], dtype=np.float64)
        else:
            a = np.sqrt(np.asarray(z["Ex"])**2 + np.asarray(z["Ey"])**2 + np.asarray(z["Ez"])**2)
        if a.shape[0] != ntr or a.shape[1] != len(t):
            raise ValueError(f"shape mismatch in {p.name}: {a.shape}")
        amp.append(a)
    amp = np.stack(amp, axis=0)  # line, Y trace, time

    scans = []
    gate_ranges = []
    for depth in DEPTHS_M:
        tc = center_time_ns(float(depth))
        mask = np.abs(t - tc) <= GATE_WIDTH_NS / 2.0
        if not np.any(mask):
            raise ValueError(f"depth gate outside time window: {depth} m -> {tc:.3f} ns")
        gate_ranges.append([float(t[mask][0]), float(t[mask][-1])])
        scans.append(np.sqrt(np.mean(amp[:, :, mask] ** 2, axis=2)).astype(np.float32))
    scans = np.stack(scans, axis=0)

    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        OUT / "vertical_cscan_depth_gated.npz",
        cscan=scans,
        depths_m=DEPTHS_M,
        gate_center_ns=np.array([center_time_ns(float(d)) for d in DEPTHS_M], dtype=np.float32),
        gate_ranges_ns=np.asarray(gate_ranges, dtype=np.float32),
        line_numbers=np.array([line_no(p) for p in paths], dtype=np.int32),
        x_local_m=x_all,
        y_local_m=y,
        eps_r=np.float32(EPS_R),
        gate_width_ns=np.float32(GATE_WIDTH_NS),
    )

    v = float(np.percentile(scans, 99.5)) or 1.0
    fig, axes = plt.subplots(2, 2, figsize=(12, 9), dpi=180, constrained_layout=True)
    for ax, image, depth, tc, gr in zip(axes.flat, scans, DEPTHS_M, [center_time_ns(float(d)) for d in DEPTHS_M], gate_ranges):
        ax.imshow(image.T, origin="lower", extent=[float(x_all.min()), float(x_all.max()), float(y.min()), float(y.max())], aspect="equal", cmap="inferno", vmin=0, vmax=v)
        ax.set_title(f"Depth {depth:.2f} m | gate {gr[0]:.2f}–{gr[1]:.2f} ns")
        ax.set_xlabel("X position (m)")
        ax.set_ylabel("Y scan distance (m)")
    fig.suptitle(f"Vertical-line C-scan | {len(paths)}/{30} lines completed | εr={EPS_R:g}")
    fig.savefig(OUT / "vertical_cscan_depth_gated.jpg", pil_kwargs={"quality": 95})
    fig.savefig(OUT / "vertical_cscan_depth_gated.png")
    plt.close(fig)

    # A single-depth panel at 0.30 m for quick inspection and paper use.
    i = int(np.argmin(np.abs(DEPTHS_M - 0.30)))
    fig, ax = plt.subplots(figsize=(7.2, 5.2), dpi=200)
    ax.imshow(scans[i].T, origin="lower", extent=[float(x_all.min()), float(x_all.max()), float(y.min()), float(y.max())], aspect="equal", cmap="inferno", vmin=0, vmax=v)
    ax.set_xlabel("X position (m)")
    ax.set_ylabel("Y scan distance (m)")
    ax.set_title(f"C-scan at estimated depth {DEPTHS_M[i]:.2f} m")
    fig.tight_layout()
    fig.savefig(OUT / "vertical_cscan_depth_0p30m.jpg", pil_kwargs={"quality": 95})
    plt.close(fig)

    # Paper-style 3-D stack of depth slices, analogous to a volumetric C-scan.
    # The Z axis is depth from the A surface; the plane colors use one common
    # robust scale so slices can be compared directly.
    X, Y = np.meshgrid(x_all, y, indexing="xy")
    fig = plt.figure(figsize=(10, 7.5), dpi=180)
    ax = fig.add_subplot(111, projection="3d")
    norm = colors.Normalize(vmin=0.0, vmax=v)
    for depth, image in zip(DEPTHS_M, scans):
        Z = np.full_like(X, float(depth), dtype=float)
        ax.plot_surface(X, Y, Z, facecolors=cm.inferno(norm(image.T)),
                        rstride=1, cstride=2, linewidth=0, antialiased=False,
                        shade=False, alpha=0.92)
    ax.set_xlabel("X position (m)", labelpad=8)
    ax.set_ylabel("Y scan distance (m)", labelpad=8)
    ax.set_zlabel("Depth from A surface (m)", labelpad=8)
    ax.set_zlim(0.0, float(DEPTHS_M.max()) + 0.05)
    ax.invert_zaxis()
    ax.set_box_aspect((float(np.ptp(x_all)) or 1.0, float(np.ptp(y)) or 1.0, 0.65))
    ax.view_init(elev=25, azim=-62)
    sm = cm.ScalarMappable(norm=norm, cmap="inferno")
    sm.set_array(scans)
    fig.colorbar(sm, ax=ax, shrink=0.58, pad=0.10, label="Gate RMS amplitude")
    ax.set_title(f"Vertical-line C-scan depth stack | {len(paths)}/{30} lines completed")
    fig.tight_layout()
    fig.savefig(OUT / "vertical_cscan_3d_stack.jpg", pil_kwargs={"quality": 95})
    fig.savefig(OUT / "vertical_cscan_3d_stack.png")
    plt.close(fig)

    manifest = {
        "completed_line_count": len(paths),
        "completed_line_numbers": [line_no(p) for p in paths],
        "expected_line_count": 30,
        "cscan_shape": list(scans.shape),
        "depth_gates_m": [float(x) for x in DEPTHS_M],
        "gate_center_ns": [center_time_ns(float(x)) for x in DEPTHS_M],
        "gate_ranges_ns": gate_ranges,
        "gate_width_ns": GATE_WIDTH_NS,
        "relative_permittivity_assumed": EPS_R,
        "depth_relation": "depth = c*t/(2*sqrt(eps_r)); t is two-way time",
        "x_start_local_m": float(x_all.min()),
        "x_end_local_m": float(x_all.max()),
        "y_start_local_m": float(y.min()),
        "y_end_local_m": float(y.max()),
        "status": "partial; rerun after all 30 forward lines are completed" if len(paths) < 30 else "complete",
    }
    (OUT / "cscan_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

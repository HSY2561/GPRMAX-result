"""Generate 21 length-depth profiles from the complete global 10 mm scan.

Each JPG contains a model-truth x-z section (left) and the corresponding Ex
radargram converted from two-way time to equivalent depth (right).  The local
ParaView/SolidWorks model metadata supplies the projected steel and EPS/foam
locations, so the expected defect positions can be compared directly with the
simulated reflections.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle, Patch
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "simulation" / "results" / "global_10mm_fixed520"
PROCESSED = SRC / "processed"
OUT = ROOT / "simulation" / "results" / "global_21line_depth_profiles"
MODEL = Path(r"C:\Users\user\Desktop\东至南模型")
EPS_JSON = MODEL / "foam_defects_metadata.json"
PLATE_JSON = MODEL / "foam_plates_metadata.json"

# Coordinates in the ParaView model are local to the concrete body; the HDF5
# geometry is inserted at (0.1, 0.1, 0.1) m by the gprMax input files.
ORIGIN_X, ORIGIN_Y, ORIGIN_Z = 0.1, 0.1, 0.1
TOP_Z = 0.5
SLAB_DEPTH = 0.4
EPS_R_CONCRETE = 6.0
C_M_PER_NS = 0.299792458
DEPTH_MAX_M = C_M_PER_NS * 10.0 / (2.0 * np.sqrt(EPS_R_CONCRETE))


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def defect_items() -> list[dict]:
    out: list[dict] = []
    for d in load_json(EPS_JSON)["defects"]:
        r = float(d.get("size_m", d.get("diameter_m", 0.0))) / 2.0
        out.append({
            "kind": "cube" if d["shape"] == "cube" else "sphere",
            "label": f"cell {d['cell']} {d['shape']}",
            "x": float(d["center_m"][0]) + ORIGIN_X,
            "y": float(d["center_m"][1]) + ORIGIN_Y,
            "depth": SLAB_DEPTH - float(d["center_m"][2]),
            "rx": r, "ry": r, "rz": r,
            "size": float(d.get("size_m", d.get("diameter_m", 0.0))),
        })
    for p in load_json(PLATE_JSON)["plates"]:
        out.append({
            "kind": "plate",
            "label": p["file"].replace("foam_plate_", "plate "),
            "x": float(p["center_m"][0]) + ORIGIN_X,
            "y": float(p["center_m"][1]) + ORIGIN_Y,
            "depth": SLAB_DEPTH - float(p["center_m"][2]),
            "rx": float(p["length_m"]) / 2.0,
            "ry": float(p["width_m"]) / 2.0,
            "rz": float(p["thickness_m"]) / 2.0,
            "size": float(p["length_m"]),
        })
    return out


def projected(items: list[dict], line_y: float) -> list[dict]:
    """Select and annotate model objects intersected by an x-z line section."""
    selected: list[dict] = []
    for item in items:
        dy = line_y - item["y"]
        if abs(dy) > item["ry"] + 1e-9:
            continue
        q = dict(item)
        q["scan_x"] = 3.1 - item["x"]
        if item["kind"] == "sphere":
            scale = float(np.sqrt(max(0.0, 1.0 - (dy / item["ry"]) ** 2))) if item["ry"] else 0.0
            q["rx_eff"] = item["rx"] * scale
            q["rz_eff"] = item["rz"] * scale
        else:
            q["rx_eff"] = item["rx"]
            q["rz_eff"] = item["rz"]
        selected.append(q)
    return selected


def steel_depths(line_y: float) -> list[float]:
    """Return steel-layer depths visible in an x-z section at this line."""
    # Longitudinal bars run along Y and are visible on every line; transverse
    # bars run along X and are only visible when the line crosses their centre.
    depths = [0.4 - 0.36, 0.4 - 0.06, 0.4 - 0.38, 0.4 - 0.04]
    transverse = [0.25, 0.75, 1.25, 1.75]
    if not any(abs((line_y - ORIGIN_Y) - y) <= 0.01 for y in transverse):
        # Keep the longitudinal-bar depths; omit transverse bars at other Y.
        return depths[:2]
    return depths


def draw_truth(ax, line_y: float, items: list[dict]) -> None:
    ax.set_facecolor("#d9ecff")
    ax.add_patch(Rectangle((0, 0), 3.0, SLAB_DEPTH, facecolor="#f6a27d", edgecolor="#262626", lw=1.2))
    ax.add_patch(Rectangle((0, SLAB_DEPTH), 3.0, DEPTH_MAX_M - SLAB_DEPTH,
                           facecolor="#d9ecff", edgecolor="none", alpha=0.9))
    # Longitudinal reinforcement shown as narrow vertical rods in the section.
    for x in [0.25, 0.75, 1.25, 1.75, 2.25, 2.75]:
        for d in (0.04, 0.34):
            ax.add_patch(Rectangle((x - 0.01, d - 0.01), 0.02, 0.02,
                                   facecolor="#48566b", edgecolor="#202a36", lw=0.4))
    # Transverse bars intersect the section only on their own Y centre lines.
    if any(abs((line_y - ORIGIN_Y) - y) <= 0.01 for y in [0.25, 0.75, 1.25, 1.75]):
        for d in (0.02, 0.04, 0.36, 0.34):
            ax.add_patch(Rectangle((0, d - 0.008), 3.0, 0.016,
                                   facecolor="#596b80", edgecolor="none", alpha=0.9))
    for q in projected(items, line_y):
        if q["kind"] == "sphere":
            ax.add_patch(Ellipse((q["x"], q["depth"]), 2 * q["rx_eff"], 2 * q["rz_eff"],
                                 facecolor="#b20f2e", edgecolor="#6d0016", lw=1.0, alpha=0.9))
        else:
            ax.add_patch(Rectangle((q["x"] - q["rx_eff"], q["depth"] - q["rz_eff"]),
                                   2 * q["rx_eff"], 2 * q["rz_eff"],
                                   facecolor="#b20f2e", edgecolor="#6d0016", lw=1.0, alpha=0.9))
    ax.text(1.5, 0.012, "A surface", ha="center", va="bottom", fontsize=9, weight="bold")
    ax.text(1.5, SLAB_DEPTH - 0.012, "B surface", ha="center", va="top", fontsize=9, weight="bold")
    ax.text(1.5, 0.22, "concrete slab", ha="center", va="center", fontsize=10, color="#612716")
    ax.text(1.5, 0.52, "outside slab", ha="center", va="center", fontsize=9, color="#245b84")
    ax.set_xlim(0, 3.0)
    ax.set_ylim(DEPTH_MAX_M, 0)
    ax.set_xlabel("Length along line (m; right-to-left)")
    ax.set_ylabel("Depth from A surface (m)")
    ax.set_title("Model section / ParaView geometry")
    ax.grid(axis="x", color="white", alpha=0.35, lw=0.6)


def draw_radar(ax, data: np.ndarray, time_ns: np.ndarray, line_y: float, items: list[dict], vmax: float) -> None:
    depth = C_M_PER_NS * time_ns / (2.0 * np.sqrt(EPS_R_CONCRETE))
    # Mild depth gain makes the lower steel and deeper foam visible without
    # changing the sign or spatial sampling of the original Ex field.
    gain = 1.0 + 1.2 * np.power(np.clip(depth / DEPTH_MAX_M, 0.0, 1.0), 1.5)
    display = data * gain[None, :]
    ax.imshow(display.T, aspect="auto", cmap="seismic", vmin=-vmax, vmax=vmax,
              extent=[0.0, 3.0, float(depth[-1]), float(depth[0])], origin="upper",
              interpolation="nearest")
    ax.axhline(SLAB_DEPTH, color="#2b638f", lw=1.1, ls="--", alpha=0.9)
    for d in steel_depths(line_y):
        ax.axhline(d, color="#3d3d3d", lw=0.7, ls=":", alpha=0.7)
    for q in projected(items, line_y):
        # Transparent expected-location overlay on the radargram.
        if q["kind"] == "sphere":
            ax.add_patch(Ellipse((q["scan_x"], q["depth"]), 2 * q["rx_eff"], 2 * q["rz_eff"],
                                 facecolor="none", edgecolor="#ffdd00", lw=1.2, ls="--"))
        else:
            ax.add_patch(Rectangle((q["scan_x"] - q["rx_eff"], q["depth"] - q["rz_eff"]),
                                   2 * q["rx_eff"], 2 * q["rz_eff"],
                                   facecolor="none", edgecolor="#ffdd00", lw=1.2, ls="--"))
    ax.set_xlim(0, 3.0)
    ax.set_ylim(DEPTH_MAX_M, 0)
    ax.set_xlabel("Scan distance (m; right-to-left)")
    ax.set_ylabel("Equivalent depth (m; εr=6)")
    ax.set_title("gprMax Ex radargram with model projection")
    ax.grid(axis="x", color="white", alpha=0.15, lw=0.5)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    items = defect_items()
    arrays: dict[int, tuple[np.ndarray, np.ndarray, float]] = {}
    all_display = []
    for i in range(1, 22):
        processed_path = PROCESSED / f"line_{i:03d}" / "final_Ex.npz"
        z = np.load(processed_path if processed_path.exists() else SRC / f"line_{i:03d}_Ex.npz")
        data = np.asarray(z["Ex"], dtype=np.float32)
        t = np.asarray(z["time_ns"], dtype=np.float32)
        depth = C_M_PER_NS * t / (2.0 * np.sqrt(EPS_R_CONCRETE))
        gain = 1.0 + 1.2 * np.power(np.clip(depth / DEPTH_MAX_M, 0.0, 1.0), 1.5)
        all_display.append(data * gain[None, :])
        arrays[i] = (data, t, float(z["y_m"]))
    vmax = float(np.percentile(np.abs(np.concatenate([a.ravel() for a in all_display])), 99.5)) or 1.0
    line_records = []
    for i in range(1, 22):
        data, time_ns, line_y = arrays[i]
        fig, (ax_truth, ax_radar) = plt.subplots(1, 2, figsize=(15, 7), dpi=160, constrained_layout=True)
        draw_truth(ax_truth, line_y, items)
        draw_radar(ax_radar, data, time_ns, line_y, items, vmax)
        fig.suptitle(f"Dongzhi-Nan line {i:03d} | y = {line_y:.3f} m | 3.0 m × 0.4 m slab",
                     fontsize=14, weight="bold")
        fig.text(0.5, 0.01, "Red filled shapes: model EPS/foam; yellow outlines: projected expected location; dashed line: slab bottom",
                 ha="center", va="bottom", fontsize=9)
        path = OUT / f"line_{i:03d}_depth_profile.jpg"
        fig.savefig(path, pil_kwargs={"quality": 95})
        plt.close(fig)
        selected = projected(items, line_y)
        line_records.append({
            "line_no": i, "y_m": line_y, "scan_length_m": 3.0,
            "trace_spacing_m": 0.01, "time_window_ns": float(time_ns[-1]),
            "equivalent_depth_max_m": float(C_M_PER_NS * time_ns[-1] / (2.0 * np.sqrt(EPS_R_CONCRETE))),
            "projected_model_objects": [
                {"label": q["label"], "scan_distance_m": q["scan_x"], "depth_m": q["depth"], "kind": q["kind"]}
                for q in selected
            ],
        })
    # Plan-view line index map, using the same local model coordinates.
    fig, ax = plt.subplots(figsize=(11, 7), dpi=160)
    ax.add_patch(Rectangle((0, 0), 3, 2, facecolor="#f6a27d", edgecolor="#333333", lw=1.2))
    for i in range(1, 22):
        y = 0.1 + (i - 1) * 0.1
        ax.axhline(y - 0.1, color="#245b84", lw=0.8, alpha=0.65)
        ax.text(3.02, y - 0.1, f"L{i:02d}", va="center", fontsize=8)
    for q in items:
        ax.scatter(q["x"], q["y"] - ORIGIN_Y, s=18, c="#b20f2e", edgecolors="#6d0016", zorder=3)
    ax.set_xlim(0, 3.25); ax.set_ylim(0, 2.1)
    ax.set_xlabel("X length (m)"); ax.set_ylabel("Y width / line position (m)")
    ax.set_title("21 survey lines used for depth profiles")
    fig.tight_layout(); fig.savefig(OUT / "line_index_overview.jpg", pil_kwargs={"quality": 95}); plt.close(fig)
    manifest = {
        "name": "Dongzhi-Nan 21-line length-depth profiles",
        "source_results": "simulation/results/global_10mm_fixed520/processed/final_Ex.npz",
        "model_reference": str(MODEL),
        "line_count": 21, "scan_length_m": 3.0, "line_spacing_m": 0.1,
        "trace_spacing_m": 0.01, "scan_direction": "right-to-left, bottom-to-top in A-face view",
        "time_to_depth": "depth = c*t/(2*sqrt(epsilon_r)); c=0.299792458 m/ns; epsilon_r=6",
        "slab_thickness_m": 0.4, "equivalent_depth_max_m": DEPTH_MAX_M,
        "display_gain": "1 + 1.2*(depth/depth_max)^1.5 (for visibility only; applied after existing final Ex processing)",
        "signal_processing": "processed final_Ex: existing Dewow 1.5 ns, Butterworth 0.25–2.60 GHz, median background removal, time gain",
        "color": "signed Ex, seismic, common 99.5 percentile scale",
        "figures": "each line JPG has a model-truth section and a gprMax radargram",
        "lines": line_records,
    }
    (OUT / "profiles_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "README.md").write_text(
        "# Dongzhi-Nan 21-line depth profiles\n\n"
        "Each `line_###_depth_profile.jpg` contains the ParaView/SolidWorks model-truth x-z section on the left and the corresponding gprMax Ex radargram on the right.\n\n"
        "The vertical radar axis is equivalent depth from the A surface using `d=c*t/(2*sqrt(6))`; the concrete slab bottom is marked at 0.4 m. Red filled objects are projected EPS/foam geometry, yellow outlines show the same expected locations on the radargram.\n\n"
        "The images use the complete 21-line `global_10mm_fixed520` run (3 m line length, 0.10 m line spacing, 0.01 m trace spacing). The mild depth gain is for display only and is recorded in `profiles_manifest.json`.\n",
        encoding="utf-8")
    print(json.dumps({"output": str(OUT), "figures": 21, "vmax": vmax, "depth_max_m": DEPTH_MAX_M}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

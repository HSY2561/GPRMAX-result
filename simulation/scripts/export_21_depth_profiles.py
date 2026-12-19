"""Export accurate 3 m x 0.4 m profiles for all 21 survey lines.

The model section uses the latest desktop PVSM metadata, including the base
double-layer mesh, all 12 added Y-bars (A1-A6/B1-B6), and the two A-face edge
bars. Both panels use equal x/z data scaling and are clipped to the physical
0.4 m slab depth so circular bar/void sections remain circular.
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Patch, Rectangle
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "simulation" / "results" / "global_10mm_fixed520" / "processed"
OUT = ROOT / "simulation" / "results" / "21_line_depth_profiles"
DESKTOP_MODEL = Path(r"C:\Users\user\Desktop\东至南模型")
REPO_MODEL = ROOT / "model" / "paraview"
MODEL = DESKTOP_MODEL if (DESKTOP_MODEL / "东至南模型.pvsm").exists() else REPO_MODEL

N_LINES = 21
LINE_Y0 = 0.1  # physical gprMax coordinate
LINE_DY = 0.1
ORIGIN_X, ORIGIN_Y, ORIGIN_Z = 0.1, 0.1, 0.1
SLAB_L, SLAB_W, SLAB_T = 3.0, 2.0, 0.4
EPS_CONCRETE = 6.0
C0_M_PER_NS = 0.299792458
DEPTH_MAX = SLAB_T
TIME_CUT_NS = 2.0 * np.sqrt(EPS_CONCRETE) * SLAB_T / C0_M_PER_NS


def read_json(name: str) -> dict:
    path = MODEL / name
    if not path.exists():
        path = REPO_MODEL / name
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_bars() -> list[dict]:
    meta = read_json("model_metadata.json")
    bars: list[dict] = []
    for layer_name, layer_key, color in (("A base", "face_A", "#7b3f20"), ("B base", "face_B", "#7b3f20")):
        layer = meta["reinforcement"][layer_key]
        for idx, y in enumerate(layer["X_direction"]["y_centres_m"], 1):
            bars.append({"group": "base", "kind": "X", "label": f"{layer_name} X{idx}",
                         "y": float(y), "z": float(layer["X_direction"]["z_m"]),
                         "diameter": float(meta["reinforcement"]["diameter_m"]), "color": color})
        for idx, x in enumerate(layer["Y_direction"]["x_centres_m"], 1):
            bars.append({"group": "base", "kind": "Y", "label": f"{layer_name} Y{idx}",
                         "x": float(x), "y_min": 0.04, "y_max": 1.96,
                         "z": float(layer["Y_direction"]["z_m"]),
                         "diameter": float(meta["reinforcement"]["diameter_m"]), "color": color})
    add = read_json("additional_rebars_metadata.json")
    for b in add["bars"]:
        bars.append({"group": "added", "kind": "Y", "label": b["id"], "x": float(b["x_m"]),
                     "y_min": float(b["y_min_m"]), "y_max": float(b["y_max_m"]),
                     "z": float(b["z_center_m"]), "diameter": float(b["diameter_m"]),
                     "color": "#b01868" if b["layer"].startswith("A") else "#5f4b9a"})
    edge = read_json("edge_rebars_metadata.json")
    for b in edge["bars"]:
        bars.append({"group": "edge", "kind": "Y", "label": b["id"], "x": float(b["x_m"]),
                     "y_min": float(b["y_min_m"]), "y_max": float(b["y_max_m"]),
                     "z": float(b["z_center_m"]), "diameter": float(b["diameter_m"]),
                     "color": "#e08b22"})
    return bars


def load_defects() -> tuple[list[dict], list[dict]]:
    dmeta = read_json("foam_defects_metadata.json")
    pmeta = read_json("foam_plates_metadata.json")
    defects = []
    for d in dmeta["defects"]:
        radius = float(d.get("size_m", d.get("diameter_m"))) / 2.0
        defects.append({"label": f"F{d['cell']}", "kind": d["shape"],
                        "x": float(d["center_m"][0]), "y": float(d["center_m"][1]),
                        "z": float(d["center_m"][2]), "size": 2.0 * radius})
    plates = []
    for p in pmeta["plates"]:
        plates.append({"label": "Plate A" if "A" in p["layer"] else "Plate B",
                       "x": float(p["center_m"][0]), "y": float(p["center_m"][1]),
                       "z": float(p["center_m"][2]), "length": float(p["length_m"]),
                       "width": float(p["width_m"]), "thickness": float(p["thickness_m"])})
    return defects, plates


def local_y(line_y: float) -> float:
    return line_y - ORIGIN_Y


def draw_model_section(ax, line_y: float, bars: list[dict], defects: list[dict], plates: list[dict]) -> list[str]:
    yl = local_y(line_y)
    ax.set_xlim(0.0, SLAB_L)
    ax.set_ylim(SLAB_T, 0.0)
    ax.set_aspect("equal", adjustable="box")
    ax.add_patch(Rectangle((0, 0), SLAB_L, SLAB_T, facecolor="#f3c6a6", edgecolor="#242424", lw=1.2, zorder=0))
    visible: list[str] = []
    for b in bars:
        if b["kind"] == "Y":
            if not (b["y_min"] - b["diameter"] / 2 <= yl <= b["y_max"] + b["diameter"] / 2):
                continue
            d = SLAB_T - b["z"]
            r = b["diameter"] / 2.0
            ax.add_patch(Ellipse((b["x"], d), b["diameter"], b["diameter"],
                                 facecolor=b["color"], edgecolor="#3d2114", lw=0.4, zorder=4))
            visible.append(b["label"])
        else:
            if abs(yl - b["y"]) > b["diameter"] / 2.0:
                continue
            d = SLAB_T - b["z"]
            ax.add_patch(Rectangle((0.04, d - b["diameter"] / 2), 2.92, b["diameter"],
                                   facecolor=b["color"], edgecolor="#3d2114", lw=0.4, zorder=3))
            visible.append(b["label"])
    for d in defects:
        size = d["size"]
        dy = yl - d["y"]
        radius = size / 2.0
        if abs(dy) > radius:
            continue
        depth = SLAB_T - d["z"]
        if d["kind"] == "sphere":
            rr = float(np.sqrt(max(radius * radius - dy * dy, 0.0)))
            ax.add_patch(Ellipse((d["x"], depth), 2 * rr, 2 * rr,
                                 facecolor="#c51f45", edgecolor="#72152a", lw=0.7, zorder=7))
        else:
            ax.add_patch(Rectangle((d["x"] - radius, depth - radius), size, size,
                                   facecolor="#b10f35", edgecolor="#72152a", lw=0.7, zorder=7))
        ax.text(d["x"], depth, d["label"], color="white", fontsize=5.5, ha="center", va="center", zorder=8)
        visible.append(d["label"])
    for p in plates:
        if abs(yl - p["y"]) > p["width"] / 2.0:
            continue
        depth = SLAB_T - p["z"]
        ax.add_patch(Rectangle((p["x"] - p["length"] / 2, depth - p["thickness"] / 2),
                               p["length"], p["thickness"], facecolor="#d97706",
                               edgecolor="#7c3f00", lw=0.8, zorder=6))
        visible.append(p["label"])
    ax.set_xlabel("Length along line X (m; right-to-left)", fontsize=8)
    ax.set_ylabel("Depth from A surface (m)", fontsize=8)
    ax.set_xticks(np.arange(0, 3.01, 0.5))
    ax.set_yticks(np.arange(0, 0.401, 0.1))
    ax.grid(alpha=0.18, lw=0.5)
    ax.set_title(f"Latest PVSM X–Z section | Y={line_y:.2f} m", fontsize=10)
    return sorted(set(visible))


def draw_radar(ax, data: np.ndarray, t_ns: np.ndarray, vmax: float, line_y: float) -> None:
    depth = C0_M_PER_NS * t_ns / (2.0 * np.sqrt(EPS_CONCRETE))
    mask = depth <= DEPTH_MAX + 1e-9
    ax.imshow(data[:, mask].T, aspect="equal", cmap="seismic", vmin=-vmax, vmax=vmax,
              extent=[0.0, 3.0, DEPTH_MAX, 0.0], origin="upper", interpolation="nearest")
    ax.axhline(SLAB_T, color="#323232", ls="--", lw=0.8)
    ax.set_xlim(0, 3); ax.set_ylim(DEPTH_MAX, 0)
    ax.set_xlabel("Length along line X (m; right-to-left)", fontsize=8)
    ax.set_ylabel("Depth from A surface (m; εr=6)", fontsize=8)
    ax.set_xticks(np.arange(0, 3.01, 0.5)); ax.set_yticks(np.arange(0, 0.401, 0.1))
    ax.grid(alpha=0.12, lw=0.5)
    ax.set_title(f"Processed gprMax Ex | Y={line_y:.2f} m", fontsize=10)


def main() -> None:
    bars = load_bars()
    defects, plates = load_defects()
    # The user explicitly asked to replace the existing profile result set.
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    arrays = {}
    all_values = []
    for i in range(1, N_LINES + 1):
        z = np.load(PROCESSED / f"line_{i:03d}" / "final_Ex.npz")
        data = np.asarray(z["Ex"], dtype=np.float32)
        t_ns = np.asarray(z["time_ns"], dtype=np.float32)
        arrays[i] = (data, t_ns, float(z["y_m"]))
        depth = C0_M_PER_NS * t_ns / (2.0 * np.sqrt(EPS_CONCRETE))
        all_values.append(data[:, depth <= DEPTH_MAX].ravel())
    vmax = float(np.percentile(np.abs(np.concatenate(all_values)), 99.5)) or 1.0
    rows = []
    for i in range(1, N_LINES + 1):
        data, t_ns, line_y = arrays[i]
        fig = plt.figure(figsize=(18, 3.2), dpi=180)
        gs = fig.add_gridspec(1, 2, width_ratios=(1, 1), wspace=0.18)
        ax_radar = fig.add_subplot(gs[0, 0]); draw_radar(ax_radar, data, t_ns, vmax, line_y)
        ax_model = fig.add_subplot(gs[0, 1]); visible = draw_model_section(ax_model, line_y, bars, defects, plates)
        handles = [Patch(facecolor="#7b3f20", label="Base steel mesh"),
                   Patch(facecolor="#b01868", label="Added A bars (6)"),
                   Patch(facecolor="#5f4b9a", label="Added B bars (6)"),
                   Patch(facecolor="#e08b22", label="A-face edge bars"),
                   Patch(facecolor="#c51f45", label="EPS / void"),
                   Patch(facecolor="#d97706", label="Foam plate")]
        fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.90),
                   ncol=6, fontsize=6.5, frameon=False)
        fig.suptitle(f"Dongzhi-Nan line {i:02d} | 3.0 m × 0.4 m true aspect | Y={line_y:.2f} m", fontsize=12, y=0.98)
        fig.text(0.5, 0.005, "All panels clipped to physical slab depth 0–0.4 m; model circles use equal x/z scaling.",
                 ha="center", fontsize=7)
        fig.subplots_adjust(top=0.75, bottom=0.20, left=0.04, right=0.98, wspace=0.18)
        fig.savefig(OUT / f"line_{i:02d}_depth_profile.jpg", bbox_inches="tight", pil_kwargs={"quality": 95})
        plt.close(fig)
        # Separate images retain the same physical 3:0.4 aspect.
        fig, ax = plt.subplots(figsize=(15, 2.3), dpi=180)
        draw_radar(ax, data, t_ns, vmax, line_y); fig.tight_layout()
        fig.savefig(OUT / f"line_{i:02d}_radar_depth.jpg", bbox_inches="tight", pil_kwargs={"quality": 95}); plt.close(fig)
        fig, ax = plt.subplots(figsize=(15, 2.3), dpi=180)
        draw_model_section(ax, line_y, bars, defects, plates); fig.tight_layout()
        fig.savefig(OUT / f"line_{i:02d}_geometry_section.jpg", bbox_inches="tight", pil_kwargs={"quality": 95}); plt.close(fig)
        rows.append({"line_no": i, "y_m": line_y, "visible_model_objects": visible,
                     "combined": f"line_{i:02d}_depth_profile.jpg",
                     "radar": f"line_{i:02d}_radar_depth.jpg",
                     "geometry": f"line_{i:02d}_geometry_section.jpg"})
    overview = {
        "name": "Dongzhi-Nan 21-line true-aspect depth profiles v2",
        "source_pvsm": str((MODEL / "东至南模型.pvsm").resolve()),
        "source_pvsm_sha256": sha256(MODEL / "东至南模型.pvsm"),
        "line_count": N_LINES, "line_spacing_m": LINE_DY, "scan_length_m": SLAB_L,
        "kept_depth_range_m": [0.0, SLAB_T], "slab_dimensions_m": [SLAB_L, SLAB_W, SLAB_T],
        "line_y_positions_m": [round(LINE_Y0 + i * LINE_DY, 3) for i in range(N_LINES)],
        "scan_direction": "right-to-left; lines bottom-to-top",
        "depth_conversion": "d=c*t/(2*sqrt(epsilon_r)), epsilon_r=6; time cropped at 6.533 ns",
        "processing_source": "global_10mm_fixed520/processed/final_Ex.npz",
        "steel_inventory": {"base_X_bars": 8, "base_Y_bars": 12, "added_Y_bars": 12, "A_edge_bars": 2, "total_objects": len(bars)},
        "model_coordinate_origin_m": [ORIGIN_X, ORIGIN_Y, ORIGIN_Z],
        "true_aspect": "all axes use equal data scaling; model and radar extent is 3.0 m x 0.4 m",
        "lines": rows,
    }
    (OUT / "profiles_manifest.json").write_text(json.dumps(overview, ensure_ascii=False, indent=2), encoding="utf-8")
    with (OUT / "line_index.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["line_no", "y_m", "combined", "radar", "geometry", "visible_model_objects"])
        for r in rows: w.writerow([r["line_no"], r["y_m"], r["combined"], r["radar"], r["geometry"], ";".join(r["visible_model_objects"])])
    (OUT / "README.md").write_text(
        "# 21 条测线真实比例剖面图 v2\n\n"
        "每条合成图左侧为已处理的 gprMax Ex 深度雷达图，右侧为最新桌面 PVSM 模型在对应 Y 位置的 X–Z 剖面。所有图只保留 0–0.4 m 板厚，横向 0–3 m；坐标采用 equal data scaling，因此圆形截面不会被拉成椭圆。\n\n"
        "模型剖面包含基础双层双向钢筋、A/B 面新增 12 根 Y 向钢筋、A 面两根边缘钢筋、泡沫缺陷和三块泡沫板。\n\n"
        "雷达深度使用 εr=6 的双程时间换算，10 ns 数据裁剪到混凝土板物理深度 0.4 m（约 6.533 ns）。详细坐标、对象清单和 PVSM 哈希见 `profiles_manifest.json`。\n",
        encoding="utf-8")
    print(json.dumps({"output": str(OUT), "lines": N_LINES, "bars": len(bars), "vmax": vmax}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

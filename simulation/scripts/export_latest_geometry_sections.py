"""Export 21 complete X-Z geometry sections from the latest desktop model.

This is geometry-only: it uses the newest PVSM companion metadata, including
the updated 0.45 m slab thickness, base mesh, 12 added bars, edge bars, EPS
objects and foam plates. Every section is plotted with equal data scaling so
the actual 3 m x 0.45 m aspect is preserved.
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
MODEL = Path(r"C:\Users\user\Desktop\东至南模型")
REPO_MODEL = ROOT / "model" / "paraview"
OUT = ROOT / "simulation" / "results" / "latest_model_21_geometry_sections"
N_LINES = 21
LINE_Y0 = 0.1
LINE_DY = 0.1
ORIGIN_Y = 0.1
SLAB_L = 3.0


def read_json(name: str) -> dict:
    path = MODEL / name
    if not path.exists():
        path = REPO_MODEL / name
    return json.loads(path.read_text(encoding="utf-8"))


def load_inventory() -> tuple[list[dict], list[dict], list[dict], float, float]:
    meta = read_json("model_metadata.json")
    slab = meta["slab_m"]
    z_min = float(slab.get("z_min", 0.0))
    z_max = float(slab.get("z_max", slab.get("thickness_Z", 0.4)))
    thickness = z_max - z_min
    bars: list[dict] = []
    for layer_name, layer_key in (("A base", "face_A"), ("B base", "face_B")):
        layer = meta["reinforcement"][layer_key]
        for idx, y in enumerate(layer["X_direction"]["y_centres_m"], 1):
            bars.append({"group": "base", "kind": "X", "label": f"{layer_name} X{idx}",
                         "y": float(y), "z": float(layer["X_direction"]["z_m"]),
                         "diameter": float(meta["reinforcement"]["diameter_m"]), "color": "#7b3f20"})
        for idx, x in enumerate(layer["Y_direction"]["x_centres_m"], 1):
            bars.append({"group": "base", "kind": "Y", "label": f"{layer_name} Y{idx}",
                         "x": float(x), "y_min": 0.04, "y_max": 1.96,
                         "z": float(layer["Y_direction"]["z_m"]),
                         "diameter": float(meta["reinforcement"]["diameter_m"]), "color": "#7b3f20"})
    for b in read_json("additional_rebars_metadata.json")["bars"]:
        bars.append({"group": "added", "kind": "Y", "label": b["id"], "x": float(b["x_m"]),
                     "y_min": float(b["y_min_m"]), "y_max": float(b["y_max_m"]),
                     "z": float(b["z_center_m"]), "diameter": float(b["diameter_m"]),
                     "color": "#b01868" if b["layer"].startswith("A") else "#5f4b9a"})
    for b in read_json("edge_rebars_metadata.json")["bars"]:
        bars.append({"group": "edge", "kind": "Y", "label": b["id"], "x": float(b["x_m"]),
                     "y_min": float(b["y_min_m"]), "y_max": float(b["y_max_m"]),
                     "z": float(b["z_center_m"]), "diameter": float(b["diameter_m"]),
                     "color": "#e08b22"})
    defects = []
    for d in read_json("foam_defects_metadata.json")["defects"]:
        defects.append({"label": f"F{d['cell']}", "kind": d["shape"],
                        "x": float(d["center_m"][0]), "y": float(d["center_m"][1]),
                        "z": float(d["center_m"][2]),
                        "size": float(d.get("size_m", d.get("diameter_m")))})
    plates = []
    for p in read_json("foam_plates_metadata.json")["plates"]:
        plates.append({"label": "Plate A" if "A" in p["layer"] else "Plate B",
                       "x": float(p["center_m"][0]), "y": float(p["center_m"][1]),
                       "z": float(p["center_m"][2]), "length": float(p["length_m"]),
                       "width": float(p["width_m"]), "thickness": float(p["thickness_m"])})
    return bars, defects, plates, z_min, z_max


def draw_section(ax, line_y: float, bars: list[dict], defects: list[dict], plates: list[dict], z_min: float, z_max: float) -> list[str]:
    yl = line_y - ORIGIN_Y
    thickness = z_max - z_min
    ax.set_xlim(0, SLAB_L); ax.set_ylim(thickness, 0); ax.set_aspect("equal", adjustable="box")
    ax.add_patch(Rectangle((0, 0), SLAB_L, thickness, facecolor="#f3c6a6", edgecolor="#222", lw=1.2))
    visible=[]
    for b in bars:
        if b["kind"] == "Y":
            if not (b["y_min"] - b["diameter"]/2 <= yl <= b["y_max"] + b["diameter"]/2): continue
            depth = z_max - b["z"]
            ax.add_patch(Ellipse((b["x"], depth), b["diameter"], b["diameter"],
                                 facecolor=b["color"], edgecolor="#35180e", lw=.4, zorder=4))
        else:
            if abs(yl - b["y"]) > b["diameter"]/2: continue
            depth = z_max - b["z"]
            ax.add_patch(Rectangle((0.04, depth-b["diameter"]/2), 2.92, b["diameter"],
                                   facecolor=b["color"], edgecolor="#35180e", lw=.4, zorder=3))
        visible.append(b["label"])
    for d in defects:
        r=d["size"]/2; dy=yl-d["y"]
        if abs(dy)>r: continue
        depth=z_max-d["z"]
        if d["kind"]=="sphere":
            rr=float(np.sqrt(max(r*r-dy*dy,0.0)))
            ax.add_patch(Ellipse((d["x"],depth),2*rr,2*rr,facecolor="#c51f45",edgecolor="#72152a",lw=.7,zorder=7))
        else:
            ax.add_patch(Rectangle((d["x"]-r,depth-r),d["size"],d["size"],facecolor="#b10f35",edgecolor="#72152a",lw=.7,zorder=7))
        ax.text(d["x"],depth,d["label"],color="white",fontsize=5.5,ha="center",va="center",zorder=8)
        visible.append(d["label"])
    for p in plates:
        if abs(yl-p["y"])>p["width"]/2: continue
        depth=z_max-p["z"]
        ax.add_patch(Rectangle((p["x"]-p["length"]/2,depth-p["thickness"]/2),p["length"],p["thickness"],facecolor="#d97706",edgecolor="#7c3f00",lw=.8,zorder=6))
        visible.append(p["label"])
    ax.set_xlabel("Length X (m; right-to-left)",fontsize=8); ax.set_ylabel("Depth from A surface (m)",fontsize=8)
    ax.set_xticks(np.arange(0,3.01,.5)); ax.set_yticks(np.arange(0,thickness+.001,.05)); ax.grid(alpha=.18,lw=.4)
    return sorted(set(visible))


def main() -> None:
    bars, defects, plates, z_min, z_max = load_inventory()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir(parents=True,exist_ok=True)
    rows=[]
    for i in range(1,N_LINES+1):
        y=LINE_Y0+(i-1)*LINE_DY
        fig,ax=plt.subplots(figsize=(15,2.6),dpi=180)
        visible=draw_section(ax,y,bars,defects,plates,z_min,z_max)
        handles=[Patch(facecolor="#7b3f20",label="Base mesh"),Patch(facecolor="#b01868",label="Added A (6)"),Patch(facecolor="#5f4b9a",label="Added B (6)"),Patch(facecolor="#e08b22",label="Edge bars"),Patch(facecolor="#c51f45",label="EPS/void"),Patch(facecolor="#d97706",label="Foam plate")]
        fig.legend(handles=handles,loc="upper center",bbox_to_anchor=(.5,.90),ncol=6,fontsize=6,frameon=False)
        fig.suptitle(f"Dongzhi-Nan line {i:02d} | Latest model | 3.0 m × {z_max-z_min:.2f} m | Y={y:.2f} m",fontsize=12,y=.98)
        fig.subplots_adjust(top=.73,bottom=.22,left=.05,right=.98)
        name=f"line_{i:02d}_geometry_section_latest.jpg"; fig.savefig(OUT/name,bbox_inches="tight",pil_kwargs={"quality":95}); plt.close(fig)
        rows.append({"line_no":i,"y_m":y,"file":name,"visible_model_objects":visible})
    pvsm=MODEL/"东至南模型.pvsm"
    manifest={"name":"Latest desktop PVSM 21 geometry sections","source_pvsm":str(pvsm.resolve()),"source_pvsm_sha256":hashlib.sha256(pvsm.read_bytes()).hexdigest(),"line_count":21,"line_spacing_m":.1,"scan_length_m":3.0,"slab_dimensions_m":[3.0,2.0,z_max-z_min],"slab_z_range_m":[z_min,z_max],"model_origin_y_m":.1,"steel_inventory":{"base_X":8,"base_Y":12,"added_Y":12,"edge_A":2,"total_objects":len(bars)},"lines":rows}
    (OUT/"geometry_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"README.md").write_text("Latest desktop PVSM geometry sections. All panels use equal data scaling and show the full updated slab thickness, base steel, 12 added bars, edge bars, EPS defects and foam plates.\n",encoding="utf-8")
    print(json.dumps({"output":str(OUT),"lines":21,"bars":len(bars),"slab_thickness_m":z_max-z_min},ensure_ascii=False))

if __name__ == "__main__": main()

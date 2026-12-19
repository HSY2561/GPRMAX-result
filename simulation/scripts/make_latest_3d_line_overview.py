"""Create a 3-D overview of the latest model and all 21 Y-normal slices."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODEL = Path(r"C:\Users\user\Desktop\东至南模型")
OUT = ROOT / "simulation" / "results" / "latest_model_3d_overview"


def read_json(name: str) -> dict:
    return json.loads((MODEL / name).read_text(encoding="utf-8"))


def box_faces(x0, x1, y0, y1, d0, d1):
    return [
        [(x0,y0,d0),(x1,y0,d0),(x1,y1,d0),(x0,y1,d0)],
        [(x0,y0,d1),(x1,y0,d1),(x1,y1,d1),(x0,y1,d1)],
        [(x0,y0,d0),(x1,y0,d0),(x1,y0,d1),(x0,y0,d1)],
        [(x0,y1,d0),(x1,y1,d0),(x1,y1,d1),(x0,y1,d1)],
        [(x0,y0,d0),(x0,y1,d0),(x0,y1,d1),(x0,y0,d1)],
        [(x1,y0,d0),(x1,y1,d0),(x1,y1,d1),(x1,y0,d1)],
    ]


def main() -> None:
    meta = read_json("model_metadata.json")
    zmin = float(meta["slab_m"].get("z_min", -0.025)); zmax = float(meta["slab_m"].get("z_max", 0.425))
    thick = zmax-zmin
    depth = lambda z: zmax-float(z)
    add = read_json("additional_rebars_metadata.json")["bars"]
    edge = read_json("edge_rebars_metadata.json")["bars"]
    defects = read_json("foam_defects_metadata.json")["defects"]
    plates = read_json("foam_plates_metadata.json")["plates"]
    OUT.mkdir(parents=True,exist_ok=True)
    fig = plt.figure(figsize=(16,10), dpi=180)
    ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Poly3DCollection(box_faces(0,3,0,2,0,thick), facecolors="#f2b38e", edgecolors="#555", linewidths=.6, alpha=.10))
    # Base X and Y grids.
    base = meta["reinforcement"]
    for layer, key, color in (("A", "face_A", "#7b3f20"),("B", "face_B", "#7b3f20")):
        l=base[key]
        for y in l["X_direction"]["y_centres_m"]:
            ax.plot([.04,2.96],[y,y],[depth(l["X_direction"]["z_m"])]*2,color=color,lw=1.8,alpha=.85)
        for x in l["Y_direction"]["x_centres_m"]:
            ax.plot([x,x],[.04,1.96],[depth(l["Y_direction"]["z_m"])]*2,color=color,lw=1.8,alpha=.85)
    # Added/edge Y bars.
    for b in add:
        col="#b01868" if b["layer"].startswith("A") else "#5f4b9a"
        ax.plot([b["x_m"],b["x_m"]],[b["y_min_m"],b["y_max_m"]],[depth(b["z_center_m"])]*2,color=col,lw=2.0)
    for b in edge:
        ax.plot([b["x_m"],b["x_m"]],[b["y_min_m"],b["y_max_m"]],[depth(b["z_center_m"])]*2,color="#e08b22",lw=2.2)
    # EPS/foam centers and plates.
    for d in defects:
        size=float(d.get("size_m",d.get("diameter_m")))
        ax.scatter(float(d["center_m"][0]),float(d["center_m"][1]),depth(d["center_m"][2]),s=500*size,color="#c51f45",edgecolor="#6e0b21",alpha=.85,depthshade=True)
    for p in plates:
        x,y,z=map(float,p["center_m"]); L,W,T=float(p["length_m"]),float(p["width_m"]),float(p["thickness_m"])
        # Draw plate centerline and two long edges in 3D.
        d=depth(z)
        for yy in (y-W/2,y+W/2): ax.plot([x-L/2,x+L/2],[yy,yy],[d,d],color="#d97706",lw=3.0)
    # 21 Y-normal slice planes, labelled at their front edge.
    ys=[0.1+i*0.1 for i in range(21)]
    for i, y_phys in enumerate(ys,1):
        y=y_phys-0.1
        col="#277da1" if i%2 else "#f4a261"
        ax.plot([0,3],[y,y],[0,0],color=col,lw=.8,alpha=.75)
        ax.plot([0,3],[y,y],[thick,thick],color=col,lw=.8,alpha=.75)
        ax.plot([0,0],[y,y],[0,thick],color=col,lw=.8,alpha=.75)
        ax.text(3.03,y,0.0,f"L{i:02d}",fontsize=7,color=col)
    ax.set_xlim(0,3.15); ax.set_ylim(0,2.05); ax.set_zlim(thick,0)
    ax.set_xlabel("X length (m; right-to-left)"); ax.set_ylabel("Y width / line position (m)"); ax.set_zlabel("Depth from A surface (m)")
    ax.set_box_aspect((3,2,thick)); ax.view_init(elev=24, azim=-62)
    ax.set_title("Latest Dongzhi-Nan model | 21 Y-normal survey slices\nL01–L21: Y=0.10–2.10 m; slab 3.0×2.0×0.45 m",pad=18)
    fig.tight_layout()
    fig.savefig(OUT/"latest_model_3d_21_slices.png",bbox_inches="tight")
    manifest={"file":"latest_model_3d_21_slices.png","slab_dimensions_m":[3,2,thick],"slice_count":21,"slice_y_physical_m":ys,"slice_plane":"Y-normal X-Z planes; local model y=y_physical-0.1","steel_objects":{"base_X":8,"base_Y":12,"added_Y":12,"edge_A":2},"source_model":str((MODEL/"东至南模型.pvsm").resolve())}
    (OUT/"overview_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(manifest,ensure_ascii=False))

if __name__ == "__main__": main()

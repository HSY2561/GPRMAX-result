"""Create a 3-D latest-model overview with 30 vertical Y-direction lines."""
from __future__ import annotations
import json
from pathlib import Path
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
MODEL=Path(r"C:\Users\user\Desktop\东至南模型")
OUT=ROOT/"simulation"/"results"/"竖向测线"
X0=1.25; STEP=.05; N=30

def read(name): return json.loads((MODEL/name).read_text(encoding='utf-8'))
def faces(x0,x1,y0,y1,z0,z1):
 return [[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)],[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],[(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)],[(x0,y0,z0),(x0,y1,z0),(x0,y1,z1),(x0,y0,z1)],[(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)]]

def main():
 meta=read('model_metadata.json'); zmin=float(meta['slab_m'].get('z_min',-.025)); zmax=float(meta['slab_m'].get('z_max',.425)); thick=zmax-zmin; dep=lambda z:zmax-float(z)
 add=read('additional_rebars_metadata.json')['bars']; edge=read('edge_rebars_metadata.json')['bars']; defects=read('foam_defects_metadata.json')['defects']; plates=read('foam_plates_metadata.json')['plates']
 OUT.mkdir(parents=True,exist_ok=True); fig=plt.figure(figsize=(16,10),dpi=180); ax=fig.add_subplot(111,projection='3d')
 ax.add_collection3d(Poly3DCollection(faces(0,3,0,2,0,thick),facecolors='#f2b38e',edgecolors='#555',linewidths=.6,alpha=.12))
 base=meta['reinforcement']
 for key in ('face_A','face_B'):
  l=base[key]
  for y in l['X_direction']['y_centres_m']: ax.plot([.04,2.96],[y,y],[dep(l['X_direction']['z_m'])]*2,color='#7b3f20',lw=1.6,alpha=.8)
  for x in l['Y_direction']['x_centres_m']: ax.plot([x,x],[.04,1.96],[dep(l['Y_direction']['z_m'])]*2,color='#7b3f20',lw=1.6,alpha=.8)
 for b in add: ax.plot([b['x_m']]*2,[b['y_min_m'],b['y_max_m']],[dep(b['z_center_m'])]*2,color='#b01868' if b['layer'].startswith('A') else '#5f4b9a',lw=2)
 for b in edge: ax.plot([b['x_m']]*2,[b['y_min_m'],b['y_max_m']],[dep(b['z_center_m'])]*2,color='#e08b22',lw=2)
 for d in defects: ax.scatter(float(d['center_m'][0]),float(d['center_m'][1]),dep(d['center_m'][2]),s=400*float(d.get('size_m',d.get('diameter_m'))),color='#c51f45',edgecolor='#6e0b21',alpha=.82)
 for p in plates:
  x,y,z=map(float,p['center_m']); L,W=float(p['length_m']),float(p['width_m']); d=dep(z)
  for yy in (y-W/2,y+W/2): ax.plot([x-L/2,x+L/2],[yy,yy],[d,d],color='#d97706',lw=3)
 xs=[X0+i*STEP for i in range(N)]
 for i,x in enumerate(xs,1):
  col='#277da1' if i%2 else '#f4a261'; ax.plot([x,x],[0,2],[0,0],color=col,lw=1.0,alpha=.7); ax.plot([x,x],[0,2],[thick,thick],color=col,lw=1.0,alpha=.7); ax.plot([x,x],[0,0],[0,thick],color=col,lw=.8,alpha=.6); ax.text(x,2.02,0,f'V{i:02d}',fontsize=7,color=col)
 ax.set_xlim(0,3.05); ax.set_ylim(0,2.1); ax.set_zlim(thick,0); ax.set_xlabel('X length (m)'); ax.set_ylabel('Y width / line direction (m)'); ax.set_zlabel('Depth from A surface (m)'); ax.set_box_aspect((3,2,thick)); ax.view_init(elev=25,azim=-62); ax.set_title('Latest model | 30 vertical Y-direction survey lines\nV01–V30: X=1.25–2.70 m, spacing=0.05 m, line length=2.0 m',pad=18); fig.tight_layout(); fig.savefig(OUT/'overview_3d_vertical_lines.png',bbox_inches='tight')
 manifest={'file':'overview_3d_vertical_lines.png','slab_dimensions_m':[3,2,thick],'line_count':N,'line_x_local_m':xs,'line_x_physical_gprmax_m':[x+.1 for x in xs],'line_length_m':2.0,'spacing_m':.05,'direction':'Y','source_model':str((MODEL/'东至南模型.pvsm').resolve())}; (OUT/'overview_3d_vertical_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(manifest,ensure_ascii=False))
if __name__=='__main__': main()

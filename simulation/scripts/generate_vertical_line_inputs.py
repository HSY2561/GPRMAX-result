from __future__ import annotations
import json, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'simulation'/'raster_scan'/'vertical_lines'
N=30; X0=1.25; DX=0.05; NY=401
TEMPLATE = """#title: Dongzhi-Nan vertical line {line_no:02d} | latest model | Y direction
#domain: 3.300 2.300 0.700
#dx_dy_dz: 0.010 0.010 0.010
#time_window: 10e-9
#waveform: ricker 1 2.5e9 radar_pulse
#material: 2.5 0.01 1 0 antenna_housing
#python:
line_x = {x_phys:.3f}
y_tx = 0.100 + (current_model_run - 1) * 0.005
y_rx = y_tx + 0.046
print(f"#hertzian_dipole: x {{line_x:.3f}} {{y_tx:.3f}} 0.580 radar_pulse")
print(f"#rx: {{line_x:.3f}} {{y_rx:.3f}} 0.580")
hx1 = max(0.050, line_x - 0.050)
hx2 = min(3.150, line_x + 0.050)
hy1 = max(0.050, y_tx - 0.050)
hy2 = min(2.150, y_tx + 0.050)
print("#geometry_objects_read: 0.100 0.100 0.100 simulation/geometry_latest_10mm/geometry.h5 materials y")
print(f"#box: {{hx1:.3f}} {{hy1:.3f}} 0.550 {{hx2:.3f}} {{hy2:.3f}} 0.560 antenna_housing n")
#end_python:
"""
def main():
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    rows=[]
    for i in range(N):
        x_local=X0+i*DX; x_phys=x_local+0.1; d=OUT/f'line_{i+1:02d}'; d.mkdir()
        (d/'input.in').write_text(TEMPLATE.format(line_no=i+1,x_phys=x_phys),encoding='ascii')
        rows.append({'line_no':i+1,'x_local_m':x_local,'x_physical_m':x_phys,'y_start_m':.1,'y_end_m':2.1,'length_m':2.0,'trace_spacing_m':.005,'traces':NY,'input':str((d/'input.in').relative_to(ROOT))})
    m={'name':'30 vertical Y-direction gprMax scans','line_count':N,'line_spacing_m':DX,'line_length_m':2.0,'trace_spacing_m':.005,'traces_per_line':NY,'x_start_local_m':X0,'x_last_local_m':X0+(N-1)*DX,'right_boundary_local_m':2.75,'scan_direction':'bottom-to-top along Y','tx_rx_spacing_nominal_m':.046,'tx_z_m':.58,'housing_m':[.1,.1,.01],'geometry':'simulation/geometry_latest_10mm/geometry.h5','lines':rows}
    (OUT/'raster_manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'README.md').write_text('30条竖向测线输入模板。每条沿Y方向2m，X位置从1.25m起每50mm一条；gprMax物理坐标加(0.1,0.1,0.1)插入偏移。\n',encoding='utf-8')
    print(json.dumps(m,ensure_ascii=False,indent=2))
if __name__=='__main__': main()

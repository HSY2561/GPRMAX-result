from __future__ import annotations
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
raster=ROOT/"simulation"/"raster_scan"/"vertical_lines"
for f in raster.glob("line_*/*.h5"):
    f.unlink(missing_ok=True)
script=ROOT/"simulation"/"scripts"/"run_vertical_lines.ps1"
flags=getattr(subprocess,"CREATE_NEW_PROCESS_GROUP",0)|getattr(subprocess,"DETACHED_PROCESS",0)
proc=subprocess.Popen(["pwsh","-NoProfile","-ExecutionPolicy","Bypass","-File",str(script)],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=flags,close_fds=True)
print(proc.pid)

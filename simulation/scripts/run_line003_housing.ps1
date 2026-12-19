$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$python = 'C:\env\gprmax_v4\Scripts\python.exe'
$input = 'simulation\raster_scan\line003_5mm_housing\input.in'
$log = Join-Path $repo 'simulation\raster_scan\line003_5mm_housing\run.log'
$resultDir = Join-Path $repo 'simulation\results\line003_5mm_housing'
$collectLog = Join-Path $resultDir 'collect.log'
$null = New-Item -ItemType Directory -Force -Path $resultDir
$cmd = "simulation\run_gpu.cmd $input -n 601 -gpu 0 --allow-underresolved"
cmd /d /c $cmd *> $log
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $python (Join-Path $repo 'simulation\scripts\collect_line003_5mm_housing.py') *> $collectLog
exit $LASTEXITCODE

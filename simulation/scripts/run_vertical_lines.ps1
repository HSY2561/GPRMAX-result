$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$raster = Join-Path $repo 'simulation\raster_scan\vertical_lines'
$log = Join-Path $raster 'runner.log'
foreach ($line in 1..30) {
  $name = ('line_{0:D2}' -f $line)
  $lineLog = Join-Path $raster "$name\run.log"
  cmd /d /c "simulation\run_gpu.cmd simulation\raster_scan\vertical_lines\$name\input.in -n 401 -gpu 0 --allow-underresolved" *> $lineLog
  if ($LASTEXITCODE -ne 0) { Add-Content $log "FAILED $name exit=$LASTEXITCODE"; exit $LASTEXITCODE }
  Add-Content $log "COMPLETED $name"
}

# The real run, on the user's PC with Docker Desktop:
#   1. build the netdrift image and the lab image;
#   2. run the lab (an SSH "device" in a container; netdrift collects its config over SSH and checks it);
#   3. run the measurement (labelled samples + trap + drift self-test) and write docs/results.
# The lab touches nothing but its own container.
# Usage: .\tools\run_real.ps1 [-Out docs/results]
param(
    [string]$Out = "docs/results",
    [string]$LabRuns = "lab-runs"
)
$ErrorActionPreference = "Continue"

$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
Set-Location $root
New-Item -ItemType Directory -Force -Path $Out, $LabRuns | Out-Null

Write-Host "== images =="
docker build -t netdrift .
if ($LASTEXITCODE -ne 0) { Write-Host "docker build (netdrift) failed"; exit 1 }
docker build -t netdrift-lab -f lab/Dockerfile .
if ($LASTEXITCODE -ne 0) { Write-Host "docker build (lab) failed"; exit 1 }

Write-Host "== lab run (SSH device in a container: collect its config over SSH, then check it) =="
if (Test-Path "$LabRuns\run1") { Remove-Item -Recurse -Force "$LabRuns\run1" }
docker run --rm -e RUN=run1 -v "${root}\${LabRuns}:/out" netdrift-lab 2>&1 | Out-Host
if (-not (Test-Path "$LabRuns\run1\findings.json")) { Write-Host "the lab run did not complete"; exit 1 }

Write-Host "== measure (labelled samples + trap + drift self-test) =="
$outAbs = (Resolve-Path -LiteralPath $Out).Path
docker run --rm -v "${root}\bench:/bench:ro" -v "${outAbs}:/out" netdrift `
    measure --samples /bench/samples --trap /bench/trap --out /out 2>&1 | Out-Host
if ($LASTEXITCODE -ne 0) { Write-Host "measure failed"; exit 1 }

$cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1).Name
$ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
[IO.File]::WriteAllText(
    (Join-Path $outAbs "machine.txt"),
    "$cpu, $ram GB RAM, $((Get-CimInstance Win32_OperatingSystem).Caption), Docker $((docker version --format '{{.Server.Version}}' 2>$null))`n"
)

$zip = "results.zip"
if (Test-Path $zip) { Remove-Item -Force $zip }
Compress-Archive -Path (Join-Path $Out "*") -DestinationPath $zip
Write-Host "done: $Out (and $zip)"

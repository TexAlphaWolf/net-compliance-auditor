# End to end for the netdrift image, from PowerShell: version, rule count, a finding, the exit codes.
# Needs Docker Desktop. Usage: .\tools\docker_e2e.ps1 [-Image netdrift]
param([string]$Image = "netdrift")
$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
$bench = Join-Path $root "bench"
$secure = @("--rm", "--read-only", "--tmpfs", "/tmp", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--network", "none")

function Invoke-Docker([string[]]$DockerArgs) {
    $old = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $out = docker @DockerArgs 2>&1 | Out-String
    $code = $LASTEXITCODE
    $ErrorActionPreference = $old
    [pscustomobject]@{ Code = $code; Out = $out }
}
function Tool([int[]]$Allowed, [string[]]$ToolArgs) {
    $r = Invoke-Docker (@("run") + $secure + @("-v", "${bench}:/bench:ro", $Image) + $ToolArgs)
    if ($Allowed -notcontains $r.Code) { throw "netdrift $ToolArgs exited $($r.Code): $($r.Out)" }
    $r.Out
}

if ((Invoke-Docker @("run", "--rm", $Image, "--version")).Out.Trim() -ne "netdrift 1.0.0") { throw "bad version" }
$rules = (Tool @(0) @("policy")).Trim() -split "`r?`n"
if ($rules[0] -ne "17 rules") { throw "expected 17 rules, got $($rules[0])" }
if ((Tool @(1) @("check", "/bench/samples/core-sw01.conf", "--fail-on", "critical")) -notmatch "NDC001") { throw "NDC001 not found" }
Tool @(0) @("check", "/bench/samples/core-sw02.conf", "--fail-on", "info") | Out-Null
Tool @(2) @("check", "/bench/missing.conf") | Out-Null
Write-Host "docker e2e ok"
exit 0  # the last native docker call returns 2 by design (missing-path test); make success explicit

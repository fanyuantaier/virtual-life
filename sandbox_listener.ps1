# Virtual Life sandbox listener: polls sandbox_cmd.json, executes, writes sandbox_result.json
$ErrorActionPreference = 'SilentlyContinue'
$base = "C:\Users\WDAGUtilityAccount\Desktop\virtual-life"
if (-not (Test-Path $base)) {
    # fallback: search desktop for the mapped folder
    $cand = Get-ChildItem "C:\Users\WDAGUtilityAccount\Desktop" -Directory | Select-Object -First 1
    if ($cand) { $base = $cand.FullName }
}
$cmdFile = Join-Path $base "sandbox_cmd.json"
$resFile = Join-Path $base "sandbox_result.json"
$logFile = Join-Path $base "logs\sandbox_listener.log"
New-Item -ItemType Directory -Force -Path (Split-Path $logFile) | Out-Null
"listener started at $(Get-Date -Format 'HH:mm:ss'), base=$base" | Out-File $logFile -Append -Encoding utf8
$lastTs = 0
while ($true) {
    if (Test-Path $cmdFile) {
        try {
            $cmd = Get-Content $cmdFile -Raw -Encoding utf8 | ConvertFrom-Json
            $ts = [double]$cmd.timestamp
            if ($ts -gt $lastTs) {
                $lastTs = $ts
                $c = [string]$cmd.command
                "RUN [$c]" | Out-File $logFile -Append -Encoding utf8
                $out = cmd /c $c 2>&1 | Out-String
                $rc = $LASTEXITCODE
                $res = @{ cmd_ts = $ts; stdout = $out.Trim(); stderr = ""; rc = $rc } | ConvertTo-Json -Compress
                $res | Out-File $resFile -Encoding utf8
                "DONE rc=$rc" | Out-File $logFile -Append -Encoding utf8
            }
        } catch {}
    }
    Start-Sleep -Milliseconds 700
}

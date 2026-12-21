# Windows PowerShell 5.1 and PowerShell 7. Only binds addresses explicitly chosen.
[CmdletBinding()]
param(
    [ValidateSet('check','up','status','sample','logs','down')][string]$Action='check',
    [ValidateSet('srs','zlm')][string]$Engine='srs',
    [string]$BindIP='127.0.0.1',
    [ValidateRange(5,86400)][int]$Seconds=1800,
    [string]$OriginImage=''
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '../..'))
$dir='runs/R01'
$state="$dir/current.json"
$base=@('compose','-f','infra/r01/compose.yaml')
function Invoke-LabDocker {
    & docker @base @args
    if ($LASTEXITCODE -ne 0) { throw "Docker failed: $args" }
}
function Read-LabInfo {
    Invoke-RestMethod -Uri ("http://{0}:8088/api/lab" -f $env:LAB_IP) -TimeoutSec 5
}
function Show-LabEndpoints {
    Write-Host ("OBS server : rtmp://{0}:1935/live" -f $env:LAB_IP)
    Write-Host 'Stream name: r01 (lab only, no authentication)'
    Write-Host ("Watch      : http://{0}:8088/" -f $env:LAB_IP)
    Write-Host ("OBS clock  : http://{0}:8088/clock.html" -f $env:LAB_IP)
    Write-Host "Report path: $dir/$env:RUN_ID"
}
if ($Action -eq 'check') {
    if ($env:OS -eq 'Windows_NT') {
        Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.AddressState -eq 'Preferred' } |
            Format-Table InterfaceAlias,IPAddress,PrefixLength
        Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 1935,8088 } |
            Format-Table LocalAddress,LocalPort,OwningProcess
    }
    & docker compose version
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose v2 required' }
    & docker info --format '{{.OSType}}'
    if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop first' }
    return
}
if ($Action -eq 'up') {
    if (Test-Path $state) { throw 'Run down first to close the previous experiment.' }
    if ($BindIP -ne '127.0.0.1') {
        if ($BindIP -notmatch '^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)' -or
            ([ipaddress]$BindIP).AddressFamily -ne 'InterNetwork' -or
            ([ipaddress]$BindIP).ToString() -ne $BindIP) { throw 'Use a private IPv4 on this PC' }
        if ($env:OS -eq 'Windows_NT') {
            $adapter=Get-NetIPAddress -IPAddress $BindIP -AddressFamily IPv4
            if (-not $adapter) { throw 'Address not assigned to this PC' }
            $profile=Get-NetConnectionProfile -InterfaceIndex $adapter.InterfaceIndex
            if ($profile.NetworkCategory -notin 'Private','DomainAuthenticated') {
                throw 'Use a trusted private network or loopback'
            }
        }
    }
    if (!$OriginImage) {
        $OriginImage=if ($Engine -eq 'srs') { 'ossrs/srs:6' } else { 'zlmediakit/zlmediakit:master' }
    }
    $run=(Get-Date -Format 'yyyyMMdd-HHmmss-fff')+'-'+$Engine
    New-Item -ItemType Directory -Path "$dir/$run" -Force | Out-Null
    $cfg=[ordered]@{run=$run; engine=$Engine; address=$BindIP; image=$OriginImage}
    $cfg | ConvertTo-Json | Set-Content $state -Encoding UTF8
    Copy-Item $state "$dir/$run/config.json"
} else {
    if (!(Test-Path $state)) { throw 'No active lab. Run up first.' }
    $cfg=Get-Content $state -Raw | ConvertFrom-Json
}
$env:LAB_IP=$cfg.address
$env:ENGINE=$cfg.engine
$env:RUN_ID=$cfg.run
$env:ORIGIN_IMAGE=$cfg.image
$out="$dir/$env:RUN_ID"
if ($env:ENGINE -eq 'srs') { $base+=@('-f','infra/r01/srs.yaml') }
switch ($Action) {
    'up' {
        Invoke-LabDocker config -q
        Invoke-LabDocker up -d --build
        & docker image inspect $env:ORIGIN_IMAGE --format '{{json .RepoDigests}}' | Set-Content "$out/origin-digests.json"
        Invoke-LabDocker images | Out-File "$out/images.txt" -Encoding utf8
        for ($i=0;$i -lt 30;$i++) {
            try { if ((Read-LabInfo).run -eq $env:RUN_ID) { Show-LabEndpoints; return } }
            catch { Start-Sleep -Seconds 1 }
        }
        throw 'Gateway not ready. Check logs, then run down.'
    }
    'status' { Invoke-LabDocker ps; Show-LabEndpoints; Read-LabInfo | Format-List }
    'logs' { Invoke-LabDocker logs --tail 60 }
    'down' {
        Invoke-LabDocker down
        Remove-Item -LiteralPath $state
    }
    'sample' {
        $first=Read-LabInfo
        $start=[DateTime]::UtcNow
        $file="$out/samples-"+$start.ToString('HHmmssfff')+'.csv'
        $ids=@(Invoke-LabDocker ps -q)
        if ($ids.Count -ne 2) { throw 'Expected origin and watch containers' }
        do {
            $m=Read-LabInfo
            if ($m.boot -ne $first.boot) { throw 'Watch restarted; sample invalid' }
            $elapsed=([DateTime]::UtcNow-$start).TotalSeconds
            $stats=& docker stats --no-stream --format '{{.Name}} {{.CPUPerc}} {{.MemUsage}}' @ids
            if ($LASTEXITCODE -ne 0) { throw 'docker stats failed' }
            [pscustomobject]@{utc=$start.AddSeconds($elapsed).ToString('o'); seconds=[math]::Round($elapsed,2);
                engine=$m.engine; state=$m.state; bytes=$m.bytes-$first.bytes; mbps=$m.mbps;
                containers=($stats -join ' | ')} | Export-Csv -Path $file -NoTypeInformation -Append -Encoding UTF8
            if ($elapsed -ge $Seconds) { break }
            Start-Sleep -Seconds ([math]::Min(5,[math]::Ceiling($Seconds-$elapsed)))
        } while ($true)
        Write-Host "Saved $file"
        Write-Host ('Gateway payload: {0:N4} GB in {1:N1}s, avg {2:N3} Mbps' -f (($m.bytes-$first.bytes)/1e9),$elapsed,(8*($m.bytes-$first.bytes)/1e6/$elapsed))
    }
}

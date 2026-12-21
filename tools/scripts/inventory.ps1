$ErrorActionPreference = 'Continue'
$PSVersionTable.PSVersion.ToString()
foreach ($tool in 'java','javac','mvn','git','node','npm','cmake','cl','python','docker','ffmpeg','flutter','nvidia-smi') {
    if (!(Get-Command $tool -ErrorAction SilentlyContinue)) {
        Write-Output "$tool NOT_FOUND"
    } elseif ($tool -eq 'nvidia-smi') {
        & $tool --query-gpu=name,driver_version --format=csv
    } elseif ($tool -eq 'ffmpeg') {
        & $tool -version | Select-Object -First 1
    } elseif ($tool -eq 'cl') {
        & $tool 2>&1 | Select-Object -First 1
    } else {
        & $tool --version 2>&1 | Select-Object -First 1
    }
}

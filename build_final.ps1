$ErrorActionPreference = 'Stop'

$projectRoot = $PSScriptRoot
$backendDirectory = Join-Path $projectRoot 'backend'
$python = Join-Path $backendDirectory 'venv312\Scripts\python.exe'
$backendExecutable = Join-Path $backendDirectory 'dist\wps-backend.exe'
$backendPort = 8101
$previousNodeOptions = $env:NODE_OPTIONS
$env:NODE_OPTIONS = if ($env:NODE_OPTIONS) {
    "$($env:NODE_OPTIONS) --max-old-space-size=4096"
} else {
    "--max-old-space-size=4096"
}

function Test-BackendPortAvailable {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $backendPort)
    try {
        $listener.Start()
        return $true
    }
    catch [System.Net.Sockets.SocketException] {
        return $false
    }
    finally {
        $listener.Stop()
    }
}

function Wait-ForBackendPortAvailable {
    param([int]$TimeoutSeconds = 5)

    $deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
    while ([DateTime]::UtcNow -lt $deadline) {
        if (Test-BackendPortAvailable) {
            return
        }
        Start-Sleep -Milliseconds 200
    }

    throw "Port $backendPort is still in use on 127.0.0.1 after waiting $TimeoutSeconds seconds. Close the process using it and retry."
}

function Stop-ProcessTree {
    param([int]$RootProcessId)

    $processes = @(Get-CimInstance Win32_Process)
    $processIds = [System.Collections.Generic.List[int]]::new()
    $processIds.Add($RootProcessId)

    $foundChild = $true
    while ($foundChild) {
        $foundChild = $false
        foreach ($process in $processes) {
            if ($processIds.Contains([int]$process.ParentProcessId) -and
                -not $processIds.Contains([int]$process.ProcessId)) {
                $processIds.Add([int]$process.ProcessId)
                $foundChild = $true
            }
        }
    }

    for ($index = $processIds.Count - 1; $index -ge 0; $index--) {
        Stop-Process -Id $processIds[$index] -Force -ErrorAction SilentlyContinue
    }
}

function Stop-StaleBackendProcesses {
    $staleProcesses = @(Get-CimInstance Win32_Process -Filter "Name = 'fastapi-backend.exe' OR Name = 'litiga.exe' OR Name = 'wps-backend.exe'")
    foreach ($process in $staleProcesses) {
        Write-Host "Stopping stale backend process $($process.Name) (PID $($process.ProcessId))..."
        Stop-ProcessTree -RootProcessId ([int]$process.ProcessId)
    }
}

function Invoke-BackendSmokeTest {
    Wait-ForBackendPortAvailable -TimeoutSeconds 5

    if (-not (Test-Path $backendExecutable)) {
        throw "Backend smoke test executable not found: $backendExecutable"
    }

    $smokeDataDirectory = Join-Path ([System.IO.Path]::GetTempPath()) ("wps-backend-smoke-" + [Guid]::NewGuid().ToString('N'))
    $stdoutPath = Join-Path $smokeDataDirectory 'stdout.log'
    $stderrPath = Join-Path $smokeDataDirectory 'stderr.log'
    New-Item -ItemType Directory -Path $smokeDataDirectory | Out-Null

    $previousDataDirectory = $env:WPS_DATA_DIR
    $previousPort = $env:PORT
    $backendProcess = $null
    try {
        $env:WPS_DATA_DIR = $smokeDataDirectory
        $env:PORT = [string]$backendPort
        $backendProcess = Start-Process -FilePath $backendExecutable `
            -WorkingDirectory $smokeDataDirectory `
            -PassThru `
            -RedirectStandardOutput $stdoutPath `
            -RedirectStandardError $stderrPath

        $deadline = [DateTime]::UtcNow.AddSeconds(30)
        $ready = $false
        while ([DateTime]::UtcNow -lt $deadline) {
            if ($backendProcess.HasExited) {
                $errorOutput = if (Test-Path $stderrPath) { Get-Content -Raw $stderrPath } else { '' }
                throw "Backend exited before becoming ready (exit code $($backendProcess.ExitCode)). $errorOutput"
            }
            if ((Test-Path $stderrPath) -and (Select-String -Path $stderrPath -Pattern '10048|address already in use|EADDRINUSE' -Quiet)) {
                throw "Backend could not bind port $backendPort because it is already in use."
            }

            try {
                $response = Invoke-WebRequest -Uri "http://127.0.0.1:$backendPort/" -UseBasicParsing -TimeoutSec 1
                if ($response.StatusCode -eq 200) {
                    $ready = $true
                    break
                }
            }
            catch {
                Start-Sleep -Milliseconds 250
            }
        }

        if (-not $ready) {
            throw "Backend smoke test timed out after 30 seconds. Logs: $stdoutPath and $stderrPath"
        }
        Write-Host 'Backend startup smoke test passed.'
    }
    finally {
        if ($backendProcess) {
            Stop-ProcessTree -RootProcessId $backendProcess.Id
            if (-not $backendProcess.HasExited) {
                $backendProcess.WaitForExit()
            }
        }
        $env:WPS_DATA_DIR = $previousDataDirectory
        $env:PORT = $previousPort
        Remove-Item -LiteralPath $smokeDataDirectory -Recurse -Force -ErrorAction SilentlyContinue
    }
}

if (-not (Test-Path $python)) {
    throw "Backend Python environment not found at $python. Create backend\venv312 and install backend\requirements.txt first."
}

Push-Location $projectRoot
try {
    if (-not (Test-Path (Join-Path $projectRoot 'node_modules\electron\package.json'))) {
        Write-Host 'Installing locked frontend dependencies...'
        npm ci
        if ($LASTEXITCODE -ne 0) { throw 'npm ci failed.' }
    }
    else {
        Write-Host 'Using the installed frontend dependencies.'
    }

    Write-Host 'Installing backend build/runtime dependencies...'
    & $python -m pip install -r (Join-Path $backendDirectory 'requirements.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed.' }

    Write-Host 'Building the standalone Windows backend...'
    Push-Location $backendDirectory
    try {
        Stop-StaleBackendProcesses
        Wait-ForBackendPortAvailable -TimeoutSeconds 5
        $workDirectory = Join-Path $env:TEMP 'wps-performance-tracker-pyinstaller'
        & $python -m PyInstaller --noconfirm --distpath (Join-Path $backendDirectory 'dist') --workpath $workDirectory 'wps-backend.spec'
        if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }
    }
    finally {
        $env:NODE_OPTIONS = $previousNodeOptions
        Pop-Location
    }

    Write-Host 'Running backend port and startup smoke tests...'
    Invoke-BackendSmokeTest

    Write-Host 'Building the offline desktop frontend...'
    npm run build -- --mode desktop
    if ($LASTEXITCODE -ne 0) { throw 'Desktop frontend build failed.' }

    Write-Host 'Packaging the Windows NSIS installer...'
    npm run electron:dist -- --win nsis
    if ($LASTEXITCODE -ne 0) { throw 'Electron installer packaging failed.' }

    $installer = Get-ChildItem (Join-Path $projectRoot 'release') -Filter '*Setup*.exe' -File |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    if (-not $installer) {
        throw 'Packaging completed without producing the expected NSIS setup executable.'
    }

    Write-Host "Installer created: $($installer.FullName)"
}
finally {
    Pop-Location
}

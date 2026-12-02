$ErrorActionPreference = 'Stop'

$projectRoot = $PSScriptRoot
$backendDirectory = Join-Path $projectRoot 'backend'
$python = Join-Path $backendDirectory 'venv312\Scripts\python.exe'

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
        $workDirectory = Join-Path $env:TEMP 'wps-performance-tracker-pyinstaller'
        & $python -m PyInstaller --noconfirm --distpath (Join-Path $backendDirectory 'dist') --workpath $workDirectory 'wps-backend.spec'
        if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }
    }
    finally {
        Pop-Location
    }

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

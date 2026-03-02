# PowerShell script to deploy Misbil Bot to Raspberry Pi via SSH
# Usage: .\scripts\deploy_to_pi.ps1

param(
    [Parameter(Mandatory=$true)]
    [string]$PiHost = "raspberrypi.local",
    
    [Parameter(Mandatory=$true)]
    [string]$PiUser = "pi",
    
    [string]$PiPath = "/home/pi/misbil-bot"
)

Write-Host "Deploying Misbil Bot to Raspberry Pi..." -ForegroundColor Green
Write-Host "Target: $PiUser@$PiHost:$PiPath" -ForegroundColor Yellow

# Files/directories to exclude
$exclude = @(
    "__pycache__",
    "*.pyc",
    ".git",
    "venv",
    "logs",
    "models",
    "config/config.yaml"
)

# Build SCP command
$scpArgs = @()
foreach ($pattern in $exclude) {
    $scpArgs += "--exclude=$pattern"
}

# Transfer files using SCP
Write-Host "`nTransferring files..." -ForegroundColor Cyan

# Create directory on Pi
ssh "$PiUser@$PiHost" "mkdir -p $PiPath"

# Copy files (using rsync if available, otherwise scp)
$rsyncAvailable = $false
try {
    $null = Get-Command rsync -ErrorAction Stop
    $rsyncAvailable = $true
} catch {
    $rsyncAvailable = $false
}

if ($rsyncAvailable) {
    Write-Host "Using rsync (faster)..." -ForegroundColor Green
    rsync -avz --exclude='__pycache__' --exclude='*.pyc' --exclude='.git' --exclude='venv' --exclude='logs' --exclude='models' --exclude='config/config.yaml' ./ "$PiUser@$PiHost:$PiPath/"
} else {
    Write-Host "Using scp (slower)..." -ForegroundColor Yellow
    scp -r -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null `
        --exclude='__pycache__' --exclude='*.pyc' --exclude='.git' --exclude='venv' `
        --exclude='logs' --exclude='models' --exclude='config/config.yaml' `
        . "$PiUser@$PiHost:$PiPath/"
}

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n✓ Files transferred successfully!" -ForegroundColor Green
    Write-Host "`nNext steps on Raspberry Pi:" -ForegroundColor Yellow
    Write-Host "  ssh $PiUser@$PiHost" -ForegroundColor Cyan
    Write-Host "  cd $PiPath" -ForegroundColor Cyan
    Write-Host "  ./scripts/setup_on_pi.sh" -ForegroundColor Cyan
} else {
    Write-Host "`n✗ Transfer failed. Check SSH connection." -ForegroundColor Red
    exit 1
}


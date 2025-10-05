# fix_bcrypt_issue.ps1  —— 适配 PowerShell
param(
    [string]$VenvPath = ".\.venv312",
    [string]$BcryptVersion = "4.1.3",
    [string]$PasslibVersion = "1.7.4"
)
$ErrorActionPreference = "Stop"

function Get-PipPath {
    $p = Join-Path $VenvPath "Scripts\pip.exe"
    if (Test-Path $p) { return $p } else { return "pip" }
}
function Get-PythonPath {
    $p = Join-Path $VenvPath "Scripts\python.exe"
    if (Test-Path $p) { return $p } else { return "python" }
}

try {
    $pip = Get-PipPath
    $python = Get-PythonPath
    Write-Host "pip => $pip"
    Write-Host "python => $python"

    & $pip install -U "pip<25" setuptools wheel
    & $pip uninstall -y bcrypt | Out-Null
    & $pip uninstall -y passlib | Out-Null
    & $pip install "bcrypt==$BcryptVersion" "passlib[bcrypt]==$PasslibVersion"

    $pyCode = @"
import sys
print("Python:", sys.version)
import bcrypt
print("bcrypt ok:", bcrypt.__version__)
import passlib.hash as _h
print("passlib ok")
print("ALL GOOD")
"@

    & $python -c $pyCode
    Write-Host "✅ bcrypt 修复完成" -ForegroundColor Green
}
catch {
    Write-Host "❌ 修复失败：$($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

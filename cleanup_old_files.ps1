# 清理旧文件脚本
$ErrorActionPreference = "SilentlyContinue"

Write-Host "`n准备清理旧文件..." -ForegroundColor Yellow

# 创建备份目录
$backup = "old_files_backup_$(Get-Date -Format 'yyyyMMddHHmmss')"
New-Item -ItemType Directory -Path $backup -Force | Out-Null
Write-Host "创建备份目录: $backup`n" -ForegroundColor Cyan

# 要删除的文件
$files = @(
    "services/worker/task.py",
    "celerybeat-schedule.bak",
    "celerybeat-schedule.dat",
    "celerybeat-schedule.dir",
    "package-lock.json",
    "requirements/api.bak.txt",
    "requirements/common.bak.txt",
    "requirements/worker.bak.txt"
)

# 删除文件
foreach ($file in $files) {
    if (Test-Path $file) {
        $name = Split-Path $file -Leaf
        Copy-Item $file (Join-Path $backup $name) -EA SilentlyContinue
        Remove-Item $file -Force
        Write-Host "✓ 删除: $file" -ForegroundColor Green
    }
}

# 删除pics目录
if (Test-Path "pics") {
    Copy-Item "pics" (Join-Path $backup "pics") -Recurse -EA SilentlyContinue
    Remove-Item "pics" -Recurse -Force
    Write-Host "✓ 删除: pics/" -ForegroundColor Green
}

Write-Host "`nCleanup completed! Backup located at: $backup" -ForegroundColor Green
Write-Host "Please verify that the system is still running normally" -ForegroundColor Yellow

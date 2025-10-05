# fix_auth_quick.ps1 - Quick auth sanity check for your API (PowerShell-safe)
param(
  [string]$BaseUrl   = "http://localhost:8000",
  [string]$Email     = $("test{0}@example.com" -f (Get-Random -Minimum 10000 -Maximum 99999)),
  [string]$Password  = "Test123456"
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Invoke-JsonPost {
  param(
    [Parameter(Mandatory=$true)][string]$Url,
    [Parameter(Mandatory=$true)][hashtable]$Body
  )
  $json = $Body | ConvertTo-Json
  return Invoke-RestMethod -Uri $Url -Method Post -Body $json -ContentType "application/json"
}

Write-Host "== Step 1: Health check ==" -ForegroundColor Cyan
try {
  $health = Invoke-RestMethod -Uri ($BaseUrl + "/health") -Method Get -TimeoutSec 10
  Write-Host ("Health: " + ($health | ConvertTo-Json -Compress)) -ForegroundColor Green
} catch {
  Write-Host ("Health check failed: " + $_.Exception.Message) -ForegroundColor Red
  exit 1
}

Write-Host "== Step 2: Register (idempotent) ==" -ForegroundColor Cyan
$registerUrl = $BaseUrl + "/api/v1/auth/register"
try {
  $reg = Invoke-JsonPost -Url $registerUrl -Body @{ email = $Email; password = $Password }
  Write-Host ("Registered user: " + $Email) -ForegroundColor Green
} catch {
  Write-Host ("Register failed (maybe already exists): " + $_.Exception.Message) -ForegroundColor Yellow
}

Write-Host "== Step 3: Login ==" -ForegroundColor Cyan
$loginUrl = $BaseUrl + "/api/v1/auth/login"
try {
  $login = Invoke-JsonPost -Url $loginUrl -Body @{ email = $Email; password = $Password }
  $access  = $login.access_token
  $refresh = $login.refresh_token

  if (-not $access) { throw "No access_token returned" }
  if (-not $refresh) { throw "No refresh_token returned" }

  Write-Host ("Login ok, access token length: " + $access.Length) -ForegroundColor Green

  $tokens = [pscustomobject]@{
    email         = $Email
    access_token  = $access
    refresh_token = $refresh
    ts            = (Get-Date).ToString("s")
  }
  $outPath = Join-Path (Get-Location) "tokens.json"
  $tokens | ConvertTo-Json | Set-Content -Encoding UTF8 $outPath
  Write-Host ("Tokens saved to: " + $outPath) -ForegroundColor Green
} catch {
  Write-Host ("Login failed: " + $_.Exception.Message) -ForegroundColor Red
  exit 2
}

Write-Host "== All checks passed ==" -ForegroundColor Green
exit 0

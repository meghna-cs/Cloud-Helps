param(
    [Parameter(Mandatory=$true,Position=0)]
    [ValidateSet('BlanketRunLambdaLimit','BlanketRunDeploy')]
    [string]$Policy,
    [string]$AccountId,
    [switch]$CheckOnly
)
$ErrorActionPreference = 'Stop'
if (!$AccountId) { $AccountId = Read-Host 'Enter your 12-digit AWS account ID' }
$AccountId = $AccountId -replace '[\s-]', ''
if ($AccountId -notmatch '^[0-9]{12}$') { throw 'Expected 12 digits. Clipboard unchanged.' }
$json = (Get-Content -LiteralPath "$PSScriptRoot\$Policy.json" -Raw).Replace('${aws:PrincipalAccount}', $AccountId)
$parsed = $json | ConvertFrom-Json
if (!$parsed.Statement -or !$json.Contains($AccountId) -or $json.Contains('${')) { throw 'Incomplete policy. Clipboard unchanged.' }
if ($CheckOnly) { Write-Output "$Policy JSON checked"; return }
Set-Clipboard -Value $json
Write-Output "$Policy copied"

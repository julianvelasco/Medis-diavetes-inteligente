$ErrorActionPreference = 'Continue'
$OutputFile = "$env:TEMP\e2e_test_output.txt"

cd "C:\Users\fermi\Videos\medi\frontend"

try {
    $Process = Start-Process -FilePath "npx" -ArgumentList "playwright", "test", "--reporter=line" -NoNewWindow -PassThru -RedirectStandardOutput $OutputFile -Wait -WindowStyle Hidden
    $Content = Get-Content $OutputFile -ErrorAction SilentlyContinue
    if ($Content) {
        Write-Output $Content
    } else {
        Write-Output "No output captured"
    }
} catch {
    Write-Output "Error: $_"
}

if (Test-Path $OutputFile) {
    Write-Output "---LAST 30 LINES---"
    Get-Content $OutputFile | Select-Object -Last 30
}
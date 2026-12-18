# Build deployment zip for the rotation Lambda (run on Windows PowerShell)
# Output: dist/rotation_lambda.zip
# Target runtime: AWS Lambda Python 3.12 (Amazon Linux 2023, x86_64)

$ErrorActionPreference = 'Stop'

$root = $PSScriptRoot
$packageDir = Join-Path $root 'build'
$distDir = Join-Path $root 'dist'
$zipPath = Join-Path $distDir 'rotation_lambda.zip'

if (Test-Path $packageDir) {
    # pip marks some files read-only; clear attributes before deleting
    Get-ChildItem $packageDir -Recurse -Force | ForEach-Object { $_.Attributes = 'Normal' }
    Remove-Item $packageDir -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $packageDir, $distDir | Out-Null

# 1. Pure-Python dependency (PyMySQL)
python -m pip install --no-compile --target $packageDir -r (Join-Path $root 'requirements.txt')

# 2. Optional: cryptography (Linux wheel) for MySQL 8 caching_sha2_password.
#    Not needed when the RDS user uses mysql_native_password, but harmless to include.
try {
    python -m pip install --no-compile --target $packageDir `
        --platform manylinux_2_28_x86_64 --platform manylinux2014_x86_64 --platform manylinux_2_17_x86_64 `
        --python-version 3.12 --implementation cp `
        --only-binary=:all: cryptography
} catch {
    Write-Warning 'Could not download the Linux cryptography wheel. If RDS uses caching_sha2_password, see README.md troubleshooting.'
}

# 3. Lambda handler code
Copy-Item (Join-Path $root 'lambda_function.py') (Join-Path $packageDir 'lambda_function.py')

# 4. Zip the package
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
Compress-Archive -Path (Join-Path $packageDir '*') -DestinationPath $zipPath -Force

Write-Host "Built: $zipPath"

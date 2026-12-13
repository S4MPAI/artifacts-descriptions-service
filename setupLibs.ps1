$ErrorActionPreference = "Stop"

python --version
if ($LASTEXITCODE -ne 0) { throw "Python не найден в PATH" }

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
. .\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip setuptools wheel

if (-not (Test-Path "libs")) {
    New-Item -ItemType Directory -Path "libs" | Out-Null
}

if (-not (Test-Path "libs\LLaVA-NeXT")) {
    Push-Location libs
    git clone https://github.com/LLaVA-VL/LLaVA-NeXT
    Pop-Location
}

$os = $env:OS
if ($os -eq "Windows_NT") {
    $env:DS_BUILD_OPS = "0"
    $env:DS_BUILD_AIO = "0"

    pip install deepspeed==0.14.5 --no-build-isolation

    $tomlPath = "libs\LLaVA-NeXT\pyproject.toml"
    if (Test-Path $tomlPath) {
        $content = Get-Content $tomlPath -Raw
        $content = $content -replace '"deepspeed==0.14.4"', '"deepspeed>=0.14.5"'
        $content | Set-Content $tomlPath -NoNewline
    }

    Remove-Item Env:\DS_BUILD_OPS -ErrorAction SilentlyContinue
    Remove-Item Env:\DS_BUILD_AIO -ErrorAction SilentlyContinue
}

Push-Location libs\LLaVA-NeXT
try {
    pip install -e ".[train]"
} finally {
    Pop-location
}

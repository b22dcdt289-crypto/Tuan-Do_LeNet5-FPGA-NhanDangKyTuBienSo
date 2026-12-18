param([string]$Topic = "all")
$ErrorActionPreference = "Stop"
$scriptFile = Join-Path $PSScriptRoot "scripts/open_$Topic.tcl"
if (-not (Test-Path -LiteralPath $scriptFile -PathType Leaf)) {
    throw "Waveform topic not found: $Topic"
}

$vivado = if ($env:VIVADO_BIN) {
    Join-Path $env:VIVADO_BIN "vivado.bat"
} else {
    (Get-Command vivado.bat -CommandType Application -ErrorAction SilentlyContinue).Source
}
if (-not $vivado) {
    $vivado = "D:/DXilinxVivado2019.1/Vivado/2019.1/bin/vivado.bat"
}
if (-not (Test-Path -LiteralPath $vivado -PathType Leaf)) {
    throw "Vivado not found. Set VIVADO_BIN to the Vivado bin directory."
}

& $vivado -mode gui -source $scriptFile.Replace("\", "/")
exit $LASTEXITCODE

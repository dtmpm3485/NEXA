# NEXA installer for Windows
$ErrorActionPreference = "Stop"
$repo = if ($env:NEXA_REPO) { $env:NEXA_REPO } else { "dtmpm3485/NEXA" }
$base = if ($env:NEXA_BASE_URL) { $env:NEXA_BASE_URL } else { "https://github.com/$repo/releases/latest/download" }
$base = $base.TrimEnd("/")
$dest = if ($env:NEXA_HOME) { $env:NEXA_HOME } else { Join-Path $HOME ".nexa" }
$tmp = Join-Path $env:TEMP ("nexa-" + [guid]::NewGuid())
New-Item -ItemType Directory -Force $tmp | Out-Null
try {
    Write-Host "NEXA (windows-x64) をダウンロード中..."
    Invoke-WebRequest "$base/nexa-windows-x64.zip" -OutFile (Join-Path $tmp "nexa.zip")
    Expand-Archive (Join-Path $tmp "nexa.zip") -DestinationPath (Join-Path $tmp "unpacked") -Force
    if (Test-Path (Join-Path $dest "NEXA")) { Remove-Item -Recurse -Force (Join-Path $dest "NEXA") }
    New-Item -ItemType Directory -Force $dest | Out-Null
    Copy-Item -Recurse (Join-Path $tmp "unpacked\NEXA") (Join-Path $dest "NEXA")
    $bin = Join-Path $dest "NEXA"
    $path = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($path -notlike "*$bin*") {
        [Environment]::SetEnvironmentVariable("Path", "$path;$bin", "User")
        Write-Host "PATH に $bin を追加しました（新しいターミナルから有効）"
    }
    Write-Host "インストール完了: $bin\nexa.exe"
} finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}

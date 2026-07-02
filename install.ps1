# Install both skills into the Claude Code user skills directory.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$dest = if ($env:CLAUDE_SKILLS_DIR) { $env:CLAUDE_SKILLS_DIR } else { Join-Path $HOME ".claude\skills" }
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item -Recurse -Force "skills\web-content-fetch" $dest
Copy-Item -Recurse -Force "skills\backend-snapshot" $dest
Write-Host "Installed web-content-fetch and backend-snapshot to $dest"

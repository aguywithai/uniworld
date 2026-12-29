#!/usr/bin/env bash
# Fail unless every package has the same version, and the release tag (if given) matches it.
set -euo pipefail
cd "$(dirname "$0")/../.."
first() { sed -nE "s/$1/\1/p" "$2" | head -1; }
core=$(first '^version = "(.*)".*' Cargo.toml)
python=$(first '^version = "(.*)".*' pyproject.toml)
vscode=$(first '^  "version": "(.*)",.*' extensions/vscode/package.json)
powershell=$(first "^ *ModuleVersion *= *'(.*)'.*" extensions/powershell/UniWorld.psd1)
tag=${1:-v$core}
echo "Rust $core, Python $python, VS Code $vscode, PowerShell $powershell, tag $tag"
[ "$core" = "$python" ] && [ "$core" = "$vscode" ] && [ "$core" = "$powershell" ] && [ "$tag" = "v$core" ]

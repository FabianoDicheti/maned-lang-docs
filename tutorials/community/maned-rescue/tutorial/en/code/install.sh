#!/usr/bin/env bash
set -euo pipefail

version=0.4.3
prefix="$HOME/.local/share/maned-rescue-tutorial/$version"
curl -fsSL https://fabianodicheti.github.io/maned/install.sh \
    | sh -s -- --version "$version" --prefix "$prefix"
"$prefix/bin/maned-run" --version
python3 --version

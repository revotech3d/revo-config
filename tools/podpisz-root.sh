#!/usr/bin/env bash
# Revotech: podpisuje części systemowe przed wydaniem (klucz ~/.ssh/revo_sign). Maszyny instalują je same.
set -euo pipefail
cd "$(dirname "$0")/.."
{ find tools/root -maxdepth 1 -type f ! -name 'MANIFEST*' | sort; echo nginx/revo-panel; } | xargs sha256sum > tools/root/MANIFEST
rm -f tools/root/MANIFEST.sig
ssh-keygen -Y sign -f "${REVO_SIGN_KEY:-$HOME/.ssh/revo_sign}" -n revo-root tools/root/MANIFEST >/dev/null 2>&1
echo "MANIFEST: $(wc -l < tools/root/MANIFEST) plików, podpis tools/root/MANIFEST.sig"

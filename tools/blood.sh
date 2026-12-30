#!/usr/bin/env bash
# Blood accepts the SDK as sibling packages in a temporary workspace.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
: "${MARROW_SDK:?set MARROW_SDK to the Marrow 0.3.26 SDK}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
{
    echo 'Workspace { members: ['
    for pkg in core/{abi_vtable,bcfg,math,pack,prim,wire} engine/theme game/{ai,combat,content,resource} sdk; do
        mkdir -p "$work/packages/$(dirname "$pkg")"
        cp -R "$MARROW_SDK/packages/$pkg" "$work/packages/$pkg"
        printf '    "packages/%s",\n' "$pkg"
    done
    echo '    "mod"'
    echo '] }'
} > "$work/workspace.blood"
mkdir "$work/mod"
cp -R "$repo"/mod/{*.blood,src,tests} "$work/mod/"
sed -i 's@"marrow.blood"@"mod/marrow.blood"@' "$work/mod/package.blood"
cd "$work"
blood check polymorph --db "$work/db"
blood lint polymorph --db "$work/db"
blood test polymorph --db "$work/db" "$@"

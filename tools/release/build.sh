#!/bin/bash
# Builds the files of a release: the game for Linux / Steam Deck and its pictures.
#
#     tools/release/build.sh GODOT GODOT_SOURCE
#
# GODOT: the official editor 4.7.2 with its export templates installed. An editor
# built without Vulkan leaves the choice of the renderer out of the package, the
# game would then start with another one.
# GODOT_SOURCE: folder with the LICENSE.txt and COPYRIGHT.txt of Godot.
set -euo pipefail
godot=$(realpath "$1"); source=$(realpath "$2")
cd "$(dirname "$0")/../.."

[[ $("$godot" --version) == *.official.* ]] || { echo "not an official Godot build" >&2; exit 1; }
version=$(sed -n 's/^config\/version="\(.*\)"$/\1/p' project.godot)
name=WOIWCHAK-v$version
out=build/release/$name
mkdir -p "$out/WOIWCHAK/steam-deck" "$out/WOIWCHAK/lizenzen"

"$godot" --headless --path . --import > "$out.log" 2>&1
"$godot" --headless --path . --export-release Linux "$out/WOIWCHAK/WOIWCHAK.x86_64" >> "$out.log" 2>&1
if grep -E "ERROR|WARNING" "$out.log"; then echo "see $out.log" >&2; exit 1; fi
chmod 755 "$out/WOIWCHAK/WOIWCHAK.x86_64"

cp art/steam_deck/{cover,header,hero,logo,icon}.png "$out/WOIWCHAK/steam-deck/"
sed "s/@VERSION@/$version/g" tools/release/LIESMICH.txt > "$out/WOIWCHAK/LIESMICH.txt"
cp tools/release/KARTE.txt "$out/WOIWCHAK/lizenzen/Weltkarte.txt"
cp "$source/LICENSE.txt" "$out/WOIWCHAK/lizenzen/Godot_LICENSE.txt"
cp "$source/COPYRIGHT.txt" "$out/WOIWCHAK/lizenzen/Godot_COPYRIGHT.txt"

pack="tar --sort=name --owner=0 --group=0 --numeric-owner --mtime=@$(git log -1 --format=%ct)"
$pack -C "$out" -c WOIWCHAK | gzip -6n > "$out-linux-x86_64.tar.gz"
python3 -I - "$out/WOIWCHAK" "$out-steam-deck-bilder.zip" <<'PY'
import sys, zipfile, pathlib
folder = pathlib.Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2], "w") as z:
    for f in sorted((folder / "steam-deck").iterdir()):
        z.write(f, f.name)
PY
(cd build/release && sha256sum "$name-linux-x86_64.tar.gz" "$name-steam-deck-bilder.zip" > SHA256SUMS.txt)
ls -l build/release/*.gz build/release/*.zip build/release/SHA256SUMS.txt

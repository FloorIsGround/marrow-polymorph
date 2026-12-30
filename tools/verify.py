#!/usr/bin/env python3
"""Validate a distribution built from the same clean sources a player can edit."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod"
NOTICES = ["LICENSE", "NOTICE", "LICENSE-UPSTREAM", "COPYING", "COPYING.LESSER.txt"]
SPRITES = Path("assets/polymorph/textures/gui/sprites")
FLAGS = ["--sandbox", "--allow-input-write"]


def ensure(condition, message):
    if not condition:
        raise SystemExit(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_inputs():
    for command, version in [("blood", "0.0.26"), ("marrow", "0.3.26")]:
        actual = subprocess.check_output([command, "--version"], text=True).split()
        ensure(actual[:2] == [command, version], f"Expected {command} {version}")
    for name in NOTICES:
        ensure((ROOT / name).read_bytes() == (MOD / name).read_bytes(), f"Mismatched notice {name}")
    files = {}
    for line in (ROOT / "tests/upstream.sha256").read_text().splitlines():
        expected, name = line.split()
        rel = SPRITES / name if name.endswith(".png") else Path(name)
        ensure(sha(MOD / rel) == expected, f"Unexpected changes to {rel}")
        files[rel] = expected
    assets = {path.relative_to(MOD) for path in (MOD / "assets").rglob("*") if path.is_file()}
    ensure(assets == {path for path in files if path.suffix == ".png"} and len(assets) == 6,
           "Only the six cleared PNGs may be included")
    code = [*MOD.glob("*.blood"), *(MOD / "src").rglob("*.blood")]
    calls = []
    for p in code:
        text = p.read_text()
        calls.extend(re.findall(r"marrow\.MenuWrite\.(\w+)", text))
        ensure("marrow.WorldWrite" not in text and "marrow.Net." not in text, f"Unexpected authority in {p.name}")
    ensure(calls == ["menu_place_recipe"], f"Review menu writes {calls}")
    ensure('license: "LGPL-3.0-or-later"' in (MOD / "marrow.blood").read_text(), "Review SPDX license")
    ensure('caps: []' in (MOD / "package.blood").read_text(), "Review package capabilities")
    ensure('deps: []' in (MOD / "marrow.blood").read_text(), "Review dependencies")
    return assets | {Path(name) for name in NOTICES} | {p.relative_to(MOD) for p in code}


def build(out):
    wanted = verify_inputs()
    out.mkdir(parents=True, exist_ok=False)
    stage, layers, unpacked = out / "stage", out / "layers", out / "unpacked"
    layers.mkdir()
    for rel in sorted(wanted):
        p = MOD / rel
        ensure(not p.is_symlink() and p.resolve().is_relative_to(MOD), f"Invalid path {rel}")
        (stage / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, stage / rel)

    def marrow(*args, data=False):
        cmd = ["marrow", *args]
        if data:
            return json.loads(subprocess.check_output([*cmd, "--json"], cwd=out))
        subprocess.run(cmd, cwd=out, check=True)

    marrow("check", stage, "--blood", "--strict-wiring", "--check-textures", "--check-animations", *FLAGS)
    shutil.copytree(MOD / "tests", stage / "tests")
    tested = marrow("test", stage, data=True)
    ensure(tested["ok"] and tested["passed"] == tested["picked"] > 0 and not tested["refused"]
           and not tested["skipped"], "Unit tests failed")
    shutil.rmtree(stage / "tests")
    result = marrow("pack", stage, "--no-shrink", "-o", layers, data=True)
    ensure(result["ok"] and sorted(v["kind"] for v in result["layers"]) == ["assets", "code"],
           "Unexpected layer set")
    seen = set()
    for layer in result["layers"]:
        path = layers / layer["file"]
        ensure(path.parent == layers and path.stat().st_size == layer["size"], "Unexpected layer file")
        limit, entries = (64, 4096) if layer["kind"] == "code" else (128, 65534)
        ensure(0 < layer["size"] <= limit * 1024 * 1024 and 0 < layer["entries"] <= entries,
               "Review package size")
        ensure(re.fullmatch("[0-9a-f]{64}", layer["blake3"]), "Invalid layer digest")
        expected = ("polymorph-0.1.0.marrow" if layer["kind"] == "code"
                    else f'polymorph-assets-{layer["blake3"][:8]}.zip')
        ensure(path.name == expected, "Unexpected layer name")
        layer["sha256"] = sha(path)
        if layer["kind"] == "code":
            info = marrow("inspect", path, "--content", data=True)
            manifest = info["manifest"]
            ensure(info["ok"] and info["blake3"] == layer["blake3"], "Code digest mismatch")
            ensure(manifest["id"] == "polymorph" and manifest["side"] == "Client"
                   and manifest["version"] == "0.1.0" and manifest["mc"] == ["26.4.1"], "Wrong manifest")
            ensure(set(re.findall(r"\.(\w+)", manifest["caps"])) == {"Input", "Hud", "MenuWrite", "WorldRead"},
                   "Review capabilities")
        with ZipFile(path) as archive:
            ensure(archive.testzip() is None and len(archive.namelist()) == layer["entries"],
                   "Invalid layer ZIP")
            for name in archive.namelist():
                p = Path(name)
                ensure(p in wanted and name == p.as_posix() and p not in seen, f"Unexpected member {name}")
                ensure((layer["kind"] == "assets") == (p.parts[0] == "assets"), f"Wrong layer {name}")
                seen.add(p)
                ensure(archive.read(name) == (MOD / p).read_bytes(), f"Changed bytes in {name}")
                archive.extract(name, unpacked)
    ensure(seen == wanted, f"Missing files {wanted - seen}")
    clot = out / "polymorph.clot"
    marrow("fuse", unpacked, "--mc", "26.4.1", "--compile", "--release", "--no-export-content",
           "--check-sides", *FLAGS, "-o", clot)
    native = marrow("inspect", clot, "--content", data=True)
    ensure(native["ok"] and native["digest_ok"] and native["mod_count"] == 1
           and native["mods"][0]["id"] == "polymorph" and native["mods"][0]["side"] == "client",
           "Bad compiled pack")
    ensure(native["mc"] == "26.4.1" and native["marrow_version"] == "0.3.26", "Use Marrow 0.3.26")
    ensure(not any(t["count"] for t in (native.get("content") or {}).get("tables", [])),
           "Selector must not add content definitions")
    # Additional disposable test input. Kept separate from both release layers.
    shutil.copytree(unpacked, out / "test-pack/polymorph")
    shutil.copytree(ROOT / "tests/probe", out / "test-pack/choice-proof")
    # A data-only server lets Fleet exercise the standalone client clot.
    server = out / "server-only"
    shutil.copytree(ROOT / "tests/server", server)
    shutil.copytree(ROOT / "tests/probe/data", server / "data", dirs_exist_ok=True)
    marrow("check", server, "--blood", "--strict-wiring", "--sandbox")
    marrow("check", out / "test-pack/choice-proof", "--blood", "--strict-wiring", *FLAGS)
    shutil.copytree(ROOT / "tests/smithing", out / "smithing")
    marrow("check", out / "smithing", "--blood", "--strict-wiring", *FLAGS)
    marrow("fuse", server, "--mc", "26.4.1", "--compile", "--release", "--no-export-content",
           "--check-sides", "--sandbox", "-o", out / "test-server.clot")
    marrow("fuse", out / "test-pack", "--mc", "26.4.1", "--compile", "--release", "--no-export-content",
           "--check-sides", *FLAGS, "-o", out / "test-pack.clot")
    # A deliberately unplaceable display tests actual server refusal. Use
    # the same fixture on both sides because this variant also declares a tag.
    refusal = out / "refusal-pack"
    shutil.copytree(unpacked, refusal / "polymorph")
    shutil.copytree(server, refusal / "choice-data")
    fixture = refusal / "choice-data/data/choiceproof"
    shape = fixture / "recipe/hole_b.json"
    recipe = json.loads(shape.read_text())
    recipe["pattern"] = ["FC", "XC"]
    recipe["key"]["X"] = "#choiceproof:empty_material"
    shape.write_text(json.dumps(recipe, indent=2) + "\n")
    tag = fixture / "tags/item/empty_material.json"
    tag.parent.mkdir(parents=True)
    tag.write_text('{"replace":false,"values":[]}\n')
    summary = dict(tests=tested["passed"], layers=result["layers"],
                   clot=native["blake3"], sdk=native["sdk_schema_hash"])
    report = json.dumps(summary, indent=2) + "\n"
    (out / "verified.json").write_text(report)
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="A new, dedicated output directory")
    build(parser.parse_args().output.resolve())

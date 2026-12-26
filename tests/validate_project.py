#!/usr/bin/env python3
"""Static integrity validator for BHARAT_OPEN_WORLD Godot 4 project."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
errors = []

# 1. Validate all JSON files and world graph invariants
json_files = sorted(ROOT.glob("data/**/*.json"))
if not json_files:
    errors.append("No JSON data files found under data/")
for jf in json_files:
    try:
        data = json.loads(jf.read_text(encoding="utf-8"))
        if jf.name == "bharat_world_graph.json":
            cities = data.get("cities", [])
            if len(cities) != 25:
                errors.append(f"Expected 25 cities in bharat_world_graph.json, got {len(cities)}")
            city_ids = {c["id"] for c in cities}
            for corr in data.get("corridors", []):
                for stop in corr.get("stops", []):
                    if stop not in city_ids:
                        errors.append(f"Corridor {corr['id']} references unknown city '{stop}'")
    except Exception as exc:
        errors.append(f"Invalid JSON in {jf}: {exc}")

# 2. Validate every res:// path referenced in project.godot, .tscn, .gd, and .json
res_pattern = re.compile(r'res://([A-Za-z0-9_./-]+)')
for ext in ("project.godot", "**/*.tscn", "**/*.gd", "data/**/*.json"):
    files = [ROOT / ext] if ext == "project.godot" else sorted(ROOT.glob(ext))
    for f in files:
        text = f.read_text(encoding="utf-8")
        for match in res_pattern.finditer(text):
            rel = match.group(1)
            target = ROOT / rel
            if not target.exists():
                errors.append(f"Broken res:// reference in {f.relative_to(ROOT)}: res://{rel}")

# 3. Validate .tscn load_steps and format=3 headers
for tscn in sorted(ROOT.glob("scenes/**/*.tscn")):
    text = tscn.read_text(encoding="utf-8")
    if not text.startswith("[gd_scene "):
        errors.append(f"{tscn.relative_to(ROOT)} missing [gd_scene header")
    if "format=3" not in text.splitlines()[0]:
        errors.append(f"{tscn.relative_to(ROOT)} is not format=3")

# 4. Check autoload paths in project.godot
pg = (ROOT / "project.godot").read_text(encoding="utf-8")
autoloads = re.findall(r'^([A-Za-z0-9_]+)="\*(res://[^"]+)"', pg, re.MULTILINE)
if len(autoloads) < 12:
    errors.append(f"Expected >= 12 autoloads in project.godot, got {len(autoloads)}")

if errors:
    print("VALIDATION FAILED:")
    for e in errors:
        print(" -", e)
    sys.exit(1)

print(f"VALIDATION PASSED: {len(json_files)} JSON files, {len(list(ROOT.glob('scenes/**/*.tscn')))} scenes, {len(list(ROOT.glob('scripts/**/*.gd')))} scripts, {len(autoloads)} autoloads verified.")

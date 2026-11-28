import json, sys
from wolf_spec import GROUPS, CUBES, pack, size
uv, _ = pack()
bones = []
for name, (parent, pivot, rot) in GROUPS.items():
    b = {"name": name, "pivot": [-pivot[0], pivot[1], pivot[2]]}
    if parent != "root": b["parent"] = parent
    if any(rot): b["rotation"] = [rot[0], -rot[1], -rot[2]]
    cubes = []
    for c in CUBES:
        if c["group"] != name: continue
        cube = {"origin": [-c["to"][0], c["frm"][1], c["frm"][2]], "size": list(size(c)), "uv": list(uv[c["name"]])}
        if any(c["rot"]): cube["pivot"] = [-c["origin"][0], c["origin"][1], c["origin"][2]]; cube["rotation"] = [c["rot"][0], -c["rot"][1], -c["rot"][2]]
        cubes.append(cube)
    if cubes: b["cubes"] = cubes
    bones.append(b)
geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
    "identifier": "geometry.corrupted_wolf", "texture_width": 64, "texture_height": 64,
    "visible_bounds_width": 4, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1, 0]}, "bones": bones}]}
json.dump(geo, open("blockout.geo.json", "w"), indent=1)
print(len(bones), "bones")

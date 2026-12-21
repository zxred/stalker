"""Inspect the imported Flax mesh buffers, texture headers and instance table without a GPU."""
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BAKE = ROOT / ".flax-stage/bake"
VIEWS = {"foyer": (659, 143, 429), "stalls": (-27, 159, 1477),
         "projection": (557, 489, 1152), "stage": (756, -17, 3503)}
SCANS = {"Prop_" + name for name in ("rock_07", "namaqualand_stones_01",
         "bark_debris_01", "can_rusted", "power_box_01")}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def table(name, delimiter=","):
    with (BAKE / name).open(encoding="utf-8-sig") as src:
        return list(csv.DictReader(src) if delimiter == "," else csv.reader(src, delimiter=delimiter))


def textures():
    sizes = Counter()
    formats = Counter()
    for entry in table("maps.csv"):
        key, fmt = entry["name"], entry["format"].split("_")[0]
        w, h, levels, faces = (int(entry[k]) for k in ("width", "height", "mips", "faces"))
        check(fmt in ("BC1", "BC5", "BC7"), key + " uncompressed")
        check(not key.endswith("_N") or fmt == "BC5", key + " not a BC5 normal")
        check(0 < max(w, h) <= 2048 and levels == max(w, h).bit_length(), key + " resolution or mips")
        if "Prop_" + key.rsplit("_", 1)[0] in SCANS:
            check(max(w, h) <= 1024, key + " scan textures must fit 1K")
        formats[fmt] += 1
        for _ in range(levels):
            sizes[fmt] += ((w+3)//4) * ((h+3)//4) * (8 if fmt == "BC1" else 16) * faces
            w, h = max(1, w//2), max(1, h//2)
    check(all(formats[k] for k in ("BC1", "BC5", "BC7")), "incomplete texture import")
    return formats, sum(sizes.values())


def audit():
    scene = json.loads((ROOT / "GameProject/Content/Scenes/Main.scene").read_text())["Data"]
    foliage = next(item for item in scene if "Foliage" in item)
    instances = table("instances.tsv", "\t")
    props = Counter(row[0] for row in instances)
    check(foliage["Instances"][0] == len(instances), "scene and bake instance counts differ")
    check(len(props) == len(foliage["Foliage"]), "missing instance type")
    # PrometheusScene groups in first-occurrence order. Match each group to the serialized model ID.
    ids = dict(line.split() for line in (BAKE / "ids.txt").read_text().splitlines())
    types = dict(zip(props, foliage["Foliage"], strict=True))
    for key, group in types.items():
        raw = bytes.fromhex(ids[key])
        guid = raw[:4] + raw[6:8] + raw[4:6] + raw[8:12][::-1] + raw[12:][::-1]
        check(group["Model"] == guid.hex() and group["CullDistance"] > 0, "instance settings " + key)

    formats, texture_bytes = textures()
    meshes, signatures = defaultdict(Counter), defaultdict(dict)
    mesh_bytes = 0
    for row in table("meshes.csv"):
        key, lod = row["model"], int(row["lod"])
        check(row["colors"] == row["vertices"] == row["uv"], key + " missing a mesh channel")
        meshes[key][lod] += int(row["triangles"])
        mesh_bytes += int(row["bytes"])
        signatures[key][lod] = tuple(float(row[k]) for k in ("screen", "min_screen", "radius_cm"))
    for key in props:
        counts = list(meshes[key].values())
        check(len(counts) >= 2 and all(a > b > 0 for a,b in zip(counts, counts[1:])), "bad LODs " + key)
        check(all(a[0] > b[0] for a,b in zip(list(signatures[key].values()), list(signatures[key].values())[1:])),
              "invalid screen thresholds " + key)

    # Reproduce Flax RenderTools' screen radius comparison for a 100-degree horizontal lens.
    # This is a geometry estimate, not an FPS prediction. Omit frustum, occlusion and extra passes.
    def estimate(eye, scale):
        by_lod, triangles = Counter(), 0
        for key, _, x,y,z, *rest in instances:
            group = types[key]
            distance = max(1, math.dist(eye, (float(x), float(y), float(z))))
            _, minimum, radius = signatures[key][0]
            radius *= max(map(float, rest[-3:]))
            fraction = (16/9) * radius / (math.tan(math.radians(50))*distance)
            cull = group["CullDistance"]
            far = cull * (scale if cull < 5000 else 1) + group["CullDistanceRandomRange"]
            if distance - radius > far or fraction < minimum:
                by_lod["culled"] += 1
                continue
            index = max((i for i, params in signatures[key].items() if params[0] >= fraction), default=0)
            by_lod["LOD"+str(index)] += 1
            triangles += meshes[key][index]
        return {"counts": by_lod, "instance_triangles": triangles}

    return {
        "textures_by_format": formats, "texture_bytes_including_mips": texture_bytes,
        "mesh_buffer_bytes_all_levels": mesh_bytes, "models": len(meshes),
        "collision_shapes": len(table("colliders.tsv", "\t")), "sound_triggers": len(table("contacts.tsv", "\t")),
        "instances": len(instances), "scans": sum(props[k] for k in SCANS),
        "types": len(props), "instances_without_shadow_pass": sum(props[k] for k,t in types.items() if not t["ShadowsMode"]),
        "all_instances_lod0_triangles": sum(props[k]*meshes[k][0] for k in props),
        "fixed_geometry_triangles": sum(m[0] for k,m in meshes.items() if k not in props),
        "estimated_instance_geometry": {name: {point: estimate(eye, scale) for point,eye in VIEWS.items()}
                                        for name,scale in (("low",.56),("medium",.79),("high",.94),("ultra",1.12))},
        "per_type": {k: {"count":props[k], "triangles":list(meshes[k].values())} for k in sorted(props)}
    }


if __name__ == "__main__":
    result = audit()
    (ROOT / "Docs/BUDGET.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("Scene checks passed,", result["types"], "LOD chains,", result["instances"], "instances,",
          round((result["texture_bytes_including_mips"]+result["mesh_buffer_bytes_all_levels"])/2**20, 2),
          "MiB of mesh and texture payload.")

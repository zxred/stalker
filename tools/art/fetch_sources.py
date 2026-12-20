"""Fetch the CC0 source maps and meshes used by the Prometheus authoring scripts."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen

STAGING = Path(__file__).resolve().parents[2] / ".flax-stage/art"
AGENT = "PrometheusScene/1.0 (github.com/zxred/stalker)"
SURFACES = {
    "floor": "damaged_concrete_floor_02",
    "plaster": "damaged_plaster",
    "blue": "blue_plaster_weathered",
    "brick": "red_brick_plaster_patch_02",
    "steel": "rusty_metal_04",
    "wood": "old_wooden_floor_02",
    "concrete": "concrete_layers_02",
    "moss": "worn_mossy_plasterwall",
    "ply": "plywood",
}
MODELS = ["rock_07", "namaqualand_stones_01", "bark_debris_01", "can_rusted", "power_box_01"]


def get(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=90) as response:
                return response.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def download(entry, path):
    if path.exists() and hashlib.md5(path.read_bytes()).hexdigest() == entry["md5"]:
        return
    data = get(entry["url"])
    if len(data) != entry["size"] or hashlib.md5(data).hexdigest() != entry["md5"]:
        raise ValueError(f"Poly Haven checksum mismatch for {path.name}")
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(data)


def fetch(name):
    folder = STAGING / name
    folder.mkdir(exist_ok=True, parents=True)
    metadata = folder / "files.json"
    if not metadata.exists():
        metadata.write_bytes(get("https://api.polyhaven.com/files/" + name))
    files = json.loads(metadata.read_text())
    if name == "birchwood":
        download(files["tonemapped"], folder / "panorama.jpg")
    elif name in MODELS:
        mesh = files["gltf"]["1k"]["gltf"]
        download(mesh, folder / (name + ".gltf"))
        for rel, child in mesh["include"].items():
            if Path(rel).is_absolute() or ".." in Path(rel).parts:
                raise ValueError(rel)
            download(child, folder / rel)
    else:
        size = "1k" if name in (SURFACES["ply"], SURFACES["steel"], SURFACES["moss"]) else "2k"
        for channel in ("Diffuse", "nor_dx", "arm"):
            channel_files = files[channel][size]
            ext = "jpg" if "jpg" in channel_files else "png"
            download(channel_files[ext], folder / (channel + "." + ext))
    return name


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(4) as executor:
        for name in executor.map(fetch, [*SURFACES.values(), *MODELS, "birchwood"]):
            print("Verified", name, flush=True)

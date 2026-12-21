"""Prepare PBR channels, small printed details and optical profiles for the Flax importer."""
from pathlib import Path
import math
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fetch_sources import STAGING, SURFACES, MODELS

BAKE = STAGING.parent / "bake"
MAPS = BAKE / "Textures"
MEDIA = BAKE / "Media"
SANS = Path("/usr/share/fonts/truetype/open-sans")
MONO = Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")


def image(path):
    return Image.open(path).convert("RGB")


def save(data, name):
    Image.fromarray(np.uint8(np.clip(data, 0, 255))).save(MAPS / (name + ".png"), compress_level=2)


def surfaces():
    exterior = image(STAGING / "birchwood/panorama.jpg").resize((2048, 1024), Image.Resampling.LANCZOS)
    exterior.save(MAPS / "birch_D.png")
    for key, name in SURFACES.items():
        folder = STAGING / name
        diffuse = np.asarray(image(next(folder.glob("Diffuse.*"))), dtype=np.float32)
        arm = np.asarray(image(next(folder.glob("arm.*"))), dtype=np.float32)
        diffuse *= 0.42 + 0.58 * (arm[:, :, :1] / 255.0)
        if key == "blue":
            # The cinema's blue emulsion is colder and denser than the source paint.
            diffuse *= (0.57, 0.91, 1.0)
        if key == "ply":
            diffuse *= (0.85, 0.62, 0.40)
        save(diffuse, key + "_D")
        image(next(folder.glob("nor_dx.*"))).save(MAPS / (key + "_N.png"), compress_level=2)
        save(arm[::2, ::2], key + "_ARM")
    for name in MODELS:
        folder = STAGING / name / "textures"
        image(next(folder.glob("*_diff_*"))).save(MAPS / (name + "_D.png"))
        normal = np.array(image(next(folder.glob("*_nor_gl_*"))))
        normal[:, :, 1] = 255 - normal[:, :, 1]
        save(normal, name + "_N")
        arm = image(next(folder.glob("*_arm_*"))).resize((512, 512), Image.Resampling.LANCZOS)
        arm.save(MAPS / (name + "_ARM.png"))


def lettering():
    # Physical lettering, not UI. Leave abrasion and old paint showing through.
    rng = np.random.default_rng(1986)
    numbers = Image.new("RGB", (1024, 512), (87, 54, 29))
    stamps = ImageDraw.Draw(numbers)
    for i, label in enumerate(["12", "8", "17", "24", "3", "21"]):
        x, y = round(1024 * (i % 3) / 3), 256 * (i // 3)
        stamps.text((x + 171, y + 120), label, font=ImageFont.truetype(str(SANS / "OpenSans-Bold.ttf"), 151),
                    fill=(236, 228, 202), anchor="mm")
    save(np.asarray(numbers) * rng.normal(.89, .14, (512, 1024, 1)), "numbers_D")
    labels = ["КАССА", "ВЫХОД", "КИНОЗАЛ", "АППАРАТНАЯ", "ПРОМЕТЕЙ", "ВХОД", "СЕАНСЫ", "220 В"]
    plate = Image.new("RGB", (1024, 1024))
    draw = ImageDraw.Draw(plate)
    for i, label in enumerate(labels):
        y = 128 * i
        bg = (30, 75, 79) if i not in (1, 7) else (133, 52, 34)
        draw.rectangle((0, y, 1024, y + 127), fill=bg)
        draw.rectangle((10, y + 7, 1013, y + 120), outline=(188, 184, 155), width=3)
        f = ImageFont.truetype(str(SANS / "OpenSans-Semibold.ttf"), 87)
        draw.text((512, y + 59), " ".join(label), font=f, fill=(226, 218, 183), anchor="mm")
        for x in (23, 1000):
            draw.ellipse((x - 6, y + 58, x + 6, y + 70), (49, 41, 32))
    worn = np.asarray(plate) * rng.normal(.91, .08, (1024, 1024, 1))
    wear = np.asarray(image(STAGING / SURFACES["steel"] / "Diffuse.jpg").resize((1024, 1024)))
    save(worn * .85 + wear * .15, "enamel_D")

    paper = Image.new("RGB", (1024, 1024), (177, 166, 137))
    d = ImageDraw.Draw(paper)
    for i, caption in enumerate(("БИЛЕТ", "ПРИПЯТЬ", "РАСПИСАНИЕ", "АФИША")):
        x, y = 512 * (i % 2), 512 * (i // 2)
        ink = (90, 44, 37) if i % 2 else (44, 57, 63)
        d.rectangle((x + 24, y + 18, x + 488, y + 492), outline=ink, width=3)
        d.text((x + 256, y + 62), caption, font=ImageFont.truetype(str(SANS / "OpenSans-Bold.ttf"), 52), fill=ink, anchor="mm")
        d.text((x + 255, y + 122), "ККЗ «ПРОМЕТЕЙ»", font=ImageFont.truetype(str(MONO), 27), fill=ink, anchor="mm")
        if i == 3:
            d.ellipse((x + 105, y + 192, x + 395, y + 451), fill=ink)
            d.polygon([(x + 60, y + 370), (x + 475, y + 220), (x + 384, y + 325)], fill=(210, 192, 155))
        else:
            for j in range(10):
                d.text((x + 42, y + 157 + 30*j), f"{j+9:02}:00   ЗАЛ  1       {i + 1} р.  20 коп.", font=ImageFont.truetype(str(MONO), 18), fill=ink)
    save(np.asarray(paper) * .79 + wear * .21, "notice_D")


def optics():
    # LM-63 type C: reflector core, a weak spill and two annular lens artifacts.
    angles = list(range(0, 181))
    candela = []
    for a in angles:
        v = (0.88 * math.exp(-(a / 8.0) ** 2) + .27 * math.exp(-(a / 19.0) ** 4)
             + .085 * math.exp(-((a - 17.4) / 1.2) ** 2)
             + .025 * math.exp(-((a - 22.0) / .95) ** 2))
        candela.append(round(1190 * v * (1 + .038 * math.sin(1.7 * a)), 2))
    rows = ["IESNA:LM-63-2002", "[TEST] PROMETHEUS LED", "TILT=NONE",
            f"1 850 1 {len(angles)} 1 1 2 0.04 0.04 0", "1 1 12"]
    for values in (angles, [0], candela):
        rows.extend(" ".join(map(str, values[k:k + 10])) for k in range(0, len(values), 10))
    # Flax's LM-63 reader expects DOS line endings even on Linux.
    (MEDIA / "Reflector.ies").write_bytes(("\r\n".join(rows) + "\r\n").encode("ascii"))
    shutil.copyfile(SANS / "OpenSans-Light.ttf", MEDIA / "Light.ttf")
    shutil.copyfile(SANS / "OpenSans-Semibold.ttf", MEDIA / "Semibold.ttf")


if __name__ == "__main__":
    MAPS.mkdir(exist_ok=True, parents=True)
    MEDIA.mkdir(exist_ok=True, parents=True)
    surfaces()
    lettering()
    optics()

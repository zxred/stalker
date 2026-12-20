"""Run with Blender 4.3.2 --background --factory-startup --python-exit-code 1 --python tools/art/cinema.py."""
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import Site
from props import house
from foyer import foyer
from auditorium import auditorium
from atmosphere import atmosphere


def debris(site):
    rng = random.Random(199104)
    for x, y in [(-8.6, -6.73), (-4, -5.23), (3.85, -6.9), (8.64, -2.72), (-12, 3.02), (4.11, 4.71)]:
        for i in range(21):
            key = rng.choice(["Rubble", "BrickFace", "rock_07", "namaqualand_stones_01", "bark_debris_01"])
            size = rng.uniform(.25,1.31)
            z = .043*size if key=="BrickFace" else .003
            site.put(key,(x+rng.gauss(0,.71),y+rng.gauss(0,.41),z),(0,0,rng.uniform(-180,180)),size,23)
        for k in range(2):
            site.put("Plank",(x+rng.uniform(-.6,.6),y+.24*k,.075+k*.079),(4,-4,rng.uniform(-171,171)),distance=28)
    for i in range(58):
        site.put("Notice"+str(i%4),(rng.uniform(-12,12),rng.uniform(-6.43,5.21),.004),(0,0,rng.uniform(-180,180)),distance=18)
    for i in range(13):
        site.put("can_rusted",(rng.uniform(-11.2,11.38),rng.uniform(-6.52,5.08),.004),(0,0,i*47),distance=15)


if __name__ == "__main__":
    site = Site()
    house(site)
    foyer(site)
    auditorium(site)
    debris(site)
    atmosphere(site)
    site.finish()

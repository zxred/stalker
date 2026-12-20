"""Geometry and transmission share this deterministic stained-glass pattern."""
from math import sin
import random

FRONT = -8.0
GLASS_W, GLASS_H = 22.0, 5.65
NX, NZ = 50, 13
SILL = .62
RUBY = (.86, .034, .012, 1)
AMBER = (1, .52, .022, 1)
JADE = (.028, .52, .27, 1)
CYAN = (.013, .37, .88, 1)
ICE = (.59, .79, .79, 1)


def glass_map():
    """Triangular mosaic and the exact missing cells, reused by the transmitted light map."""
    weather = random.Random(19860426)
    for i in range(NX):
        for j in range(NZ):
            x = GLASS_W*((i+.5)/NX-.5)
            h = SILL + GLASS_H*(j+.5)/NZ
            k = min(i, NX-i-1)
            palette = [CYAN, CYAN, ICE, AMBER, RUBY, RUBY, AMBER, JADE]
            if j < 3 or j > NZ-3:
                color = RUBY if (i+j*2) % 12 < 6 else JADE
            else:
                color = palette[int(k*.5 - j + 1.4*sin(j*.7)) % len(palette)]
            if 17 < i < 32 and abs(j-6) < 7-abs(24.5-i)*.51:
                color = AMBER if (i+j) % 4 else ICE
            damage = min(((x-a)/w)**2 + ((h-b)/v)**2 for a,b,w,v in (
                (-4.65, 2.92, 1.92, 1.35), (4.1, 1.44, 1.3, .92),
                (1.1, 2.77, 1.46, 1.87), (-8.1, 4.81, .78, .92)))
            vacant = (damage < weather.uniform(.52, 1.16) or weather.random() < .11)
            neighbour = weather.choice([CYAN, JADE, AMBER, RUBY, ICE])
            yield i, j, None if vacant else color, None if vacant or weather.random() < .27 else neighbour


GLASS_FIELDS = ((-7.98, -6.31, 1.43, .74), (-4.02, -5.87, 1.59, .87), (1.13, -6.48, 1.78, .82),
                (4.38, -5.86, 1.12, .68), (8.59, -6.31, 1.01, .57), (-8.94, 11.36, .84, .54),
                (8.98, 11.37, .88, .68), (5.8, 8.19, .72, .57))

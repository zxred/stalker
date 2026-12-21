"""Author material lookup maps in world metres. No view-dependent captures or scene rendering."""
from pathlib import Path
import struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from mosaic import GLASS_W, GLASS_H, SILL, NX, NZ, glass_map, GLASS_FIELDS

BAKE = Path(__file__).resolve().parents[2] / ".flax-stage/bake"
MAPS = BAKE / "Textures"
SEED = 19860426
WATER = ((-8.13, -2.95, 2.96, 1.16), (-6.62, -1.02, 1.75, 2.44), (-2.96, -.2, 1.65, 1.18),
         (.46, -3.32, 3.27, 1.95), (3.68, -.94, 2.84, 1.37), (5.76, 1.03, 1.61, 2.46),
         (-3.42, 3.29, 3.68, .69), (10.4, -1.74, 1.48, .74), (8.97, 3.6, 1.31, 1.44),
         (-10.72, .42, 1.77, .77), (-8.86, 8.37, 1.11, 1.27), (8.92, 7.24, .93, 1.09),
         (.04, 8.87, 1.44, .54), (-2.96, 12.51, 2.74, .91), (3.14, 11.74, 2.12, 1.03),
         (8.9, 13.79, 1.44, .67), (-2.41, 31.97, 3.67, .81), (1.31, 33.25, 3.92, 1.37),
         (6.34, 32.24, 2.36, .83), (-8.73, 32.93, 1.27, 1.44))


def noise(shape, freq, seed):
    rng = np.random.default_rng(seed)
    small = rng.standard_normal((freq * shape[0] // shape[1], freq)).astype('f')
    # The source tiles in both directions. Keep seams continuous on repeated detail maps.
    y, x = np.indices(shape, dtype='f')
    return ndimage.map_coordinates(small, (y * small.shape[0] / shape[0], x * freq / shape[1]),
                                   mode="grid-wrap", order=2)


def png(name, rgb):
    data = np.uint8(np.clip(rgb * 255, 0, 255))
    Image.fromarray(data).save(MAPS / (name + ".png"), compress_level=3)


def floor_state():
    # r = water and roughness, g = humidity, b = window visibility. UV axes are world X/Z.
    shape = 2048, 1024
    z, x = np.indices(shape, dtype='f')
    x = (x + .5) / shape[1] * 32 - 16
    z = (z + .5) / shape[0] * 52 - 8
    ripple = sum(noise(shape, f, SEED + f) * a for f, a in
                 ((12,.13), (37,.115), (89,.068), (190,.051), (496,.031)))
    channels = []
    for areas in (WATER, GLASS_FIELDS):
        bank = np.full(shape, -2, dtype='f')
        for cx, cz, width, depth in areas:
            local = 1 - ((x - cx) / width)**2 - ((z - cz) / depth)**2
            np.maximum(bank, local, out=bank)
        channels.append(bank + ripple * 2.12)
    wet, chips = channels
    moisture = np.clip(.64 + .14 * wet + ripple * .66, 0, 1)
    pool = np.clip(.5 + wet * 3.1, 0, 1)
    glass = np.clip(.5 + chips * 1.9, 0, 1)
    # Back-project each column along the sun onto the concrete. The directional
    # light handles its own shadows. This mask clips only the faint coloured spill.
    canopy = noise(shape, 9, SEED+6)*.31 + noise(shape,31,SEED+2)*.13 + ripple*.36
    visibility = np.clip(.46+canopy,.05,1)
    for column_x in (-10.9,-4.55,2.15,9.42):
        for column_z in (-3.82,2.81):
            depth = z-column_z
            edge = np.abs(x-column_x-.34*depth)-.62
            shade = np.clip(.5-edge*6,0,1)*np.clip(.5+depth,0,1)
            visibility *= 1-shade
    png("Patina", np.stack((pool, moisture, visibility), axis=-1))
    # Coalesce neighbouring 20 cm squares into trigger strips. They never obstruct movement.
    # Clip these to flat floors to avoid putting sloped seating or the upstairs booth in a puddle.
    grid = []
    for z0 in np.arange(-7.6, 35, .2):
        if 14.8 < z0 < 31.0:
            continue
        band = []
        for x0 in np.arange(-13.8, 13.81, .2):
            ix, iz = int((x0+16)*32), int((z0+8)*shape[0]/52)
            kind = "Glass" if glass[iz, ix] > .58 else "Water" if pool[iz, ix] > .55 else None
            if band and band[-1][0] == kind:
                band[-1][2] = x0+.1
            else:
                band.append([kind, x0-.1, x0+.1])
        for kind, a, b in band:
            if kind:
                height = -2.72 if z0 >= 31 else 0
                grid.append((kind, (a+b)/2, z0, height+.0045, b-a, .201))
    with (BAKE / "contacts.tsv").open('w') as stream:
        for kind, *coords in grid:
            stream.write(kind + "\t" + "\t".join(f"{n:.5f}" for n in coords) + "\n")
    print("Surface triggers", len(grid))


def transmission():
    # This is the same triangle ordering and missing-cell pattern used in the actual glass mesh.
    size = 2048, 512
    pane = Image.new("RGB", size)
    draw = ImageDraw.Draw(pane)
    for i, j, a, b in glass_map():
        x, y = i * size[0] / NX, (NZ-1-j) * size[1] / NZ
        w, h = size[0] / NX, size[1] / NZ
        g = 1.2
        corners = [(x+g,y+h-g),(x+w-g,y+h-g),(x+w-g,y+g),(x+g,y+g)]
        if (i//5+j//4) % 2:
            corners = corners[1:]+corners[:1]
        for indices, tint in (([0,2,1],a), ([0,3,2],b)):
            dye = tuple(int(212*c) for c in tint[:3]) if tint else (255,238,189)
            draw.polygon([corners[k] for k in indices], fill=dye)
        if a or b:
            draw.line([corners[0],corners[2]], fill=(2,2,1), width=3)
    pane = pane.filter(ImageFilter.GaussianBlur(radius=2.1))
    pane.save(MAPS / "Transmission.png")
    return np.asarray(pane, dtype='f')/255


def pore_normal():
    shape = 1024,1024
    relief = sum(noise(shape, freq, 441+freq)*amp for freq,amp in
                 ((33,.52),(86,.28),(182,.23),(425,.125),(791,.055)))
    dx = (np.roll(relief, 1, axis=1)-np.roll(relief,-1,axis=1))*.77
    dy = (np.roll(relief,-1,axis=0)-np.roll(relief, 1,axis=0))*.77
    n = np.stack((dx,dy,np.ones(shape,dtype='f')),axis=-1)
    png("Pores_N", .5+.5*n/np.linalg.norm(n,axis=-1,keepdims=True))


def probe(name, window, auditorium=False):
    """Six directional lookup faces for static local reflections when geometry is off screen."""
    size = 256
    y, x = (np.indices((size,size), dtype='f')+.5) * 2 / size - 1
    k = np.ones_like(y)
    # DDS cubemap, left-handed +X -X +Y -Y +Z -Z. Store linear RGBA, then compress on import.
    axes = [(k,-y,-x),(-k,-y,x),(x,k,y),(x,-k,-y),(x,-y,k),(-x,-y,-k)]
    data = bytearray(b'DDS ')
    data += struct.pack('<31I',124,0x100f,size,size,size*4,0,1,*([0]*11),
                        32,0x41,0,32,255,65280,16711680,4278190080,0x1008,0xfe00,0,0,0)
    for u,v,w in axes:
        sky = np.clip(.35+v*.54, .12,1)
        rgb = sky[...,None] * np.array([.026,.038,.051])
        if auditorium:
            rgb *= .2
            screen = (w>0)&(abs(u)<w*.74)&(v>-.04*w)&(v<.55*w)
            rgb[screen] = [.082,.097,.103]
            for side in (-1,1):
                port = (w<0)&(abs(u+side*.66*w)<-.081*w)&(abs(v+.11*w)<-.117*w)
                rgb[port] = [.54,.43,.28]
        else:
            d = (-7.15) / np.minimum(-.0001,w)
            a, b = u*d / GLASS_W + .5, (1.32 + v*d-SILL)/GLASS_H
            sel = (a>0)&(a<1)&(b>0)&(b<1)&(w<0)
            rgb[sel] = window[np.int32((1-b[sel])*(window.shape[0]-1)),np.int32(a[sel]*(window.shape[1]-1))]
        rgba = np.concatenate((rgb,np.ones_like(sky)[...,None]),axis=-1)
        data += np.uint8(np.clip(rgba*255,0,255)).tobytes()
    (MAPS / (name+".dds")).write_bytes(data)


if __name__ == "__main__":
    MAPS.mkdir(exist_ok=True,parents=True)
    colors = transmission()
    probe("FoyerProbe", colors)
    probe("StallsProbe", colors, True)
    pore_normal()
    floor_state()

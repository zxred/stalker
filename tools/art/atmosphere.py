"""Instanced debris fields, crossed light volumes and vertex-animated airborne particles."""
from math import sin, cos, tau, pi, sqrt
from random import Random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from geometry import rotation
from mosaic import FRONT, SILL, GLASS_FIELDS, GLASS_W, GLASS_H, NX, NZ, glass_map


def splinters(site):
    rng = Random(197202)
    for cx, cz, width, length in GLASS_FIELDS:
        for i in range(int(width * length * 78)):
            theta, r = rng.random()*tau, sqrt(rng.random())
            x = cx + width*r*cos(theta)
            z = cz + length*r*sin(theta)
            size = rng.uniform(.14, .88) if i % 9 else rng.uniform(.94,1.51)
            site.put("Glass"+str(rng.randrange(3)), (x,z,.0065+rng.random()*.006),
                     (rng.uniform(-4,4),rng.uniform(-3,3),theta*180/pi),size,12)


def mortar(site):
    """A low irregular bed of aggregate with the same surface used for contact tests."""
    core = site.batch("Prop_Mortar")
    for batch, rings, sides in ((core, 9, 41), (site.lod(core), 5, 23), (site.lod(core), 3, 12)):
        points = [Vector((0,0,.209))]
        faces = []
        colors = [.44]
        for ring in range(1, rings+1):
            t = ring/rings
            start = len(points)
            for i in range(sides):
                a = tau*i/sides
                radius = t*(1+.139*sin(3*a)+.11*sin(7*a+.25))
                h = .217*(1-t**1.34)**2 + .019*sin(11*a+ring)*sin(t*pi) - .009
                points.append(Vector((radius*.95*cos(a),radius*.61*sin(a),h)))
                colors.append(.47+.17*cos(5*a+ring*.92))
                k, j = start+i, start+(i+1)%sides
                if ring == 1:
                    faces.append((0,k,j))
                else:
                    faces.extend(((k-sides,k,j),(k-sides,j,j-sides)))
        batch.mesh(points, faces, "moss", [(v,v,v,1) for v in colors])
    return BVHTree.FromPolygons(core.points, core.faces, all_triangles=True)


def detritus(site):
    rng = Random(200707)
    aggregate = mortar(site)
    # Plaster comes off a wall in irregular layered sheets with fresh mortar along the break.
    for index in range(3):
        peel = site.batch("Prop_Spall"+str(index))
        ring = []
        for n in range(26):
            a = n * tau/26
            r = (.88+.14*sin(3*a+.65*index)+.16*cos(4*a)) * rng.uniform(.77, 1.17)
            ring.append(Vector((.327*r*cos(a),.18*r*sin(a),rng.uniform(0,.012))))
        rim = [v+Vector((rng.uniform(-.014,.014),rng.uniform(-.013,.013),rng.uniform(.021,.036))) for v in ring]
        mat = ("plaster","blue","moss")[index]
        for j,q in enumerate(ring):
            k = (j+1)%len(ring)
            peel.panel([(0,0,.048),rim[j],rim[k]],mat,.83)
            peel.panel([q,ring[k],rim[k],rim[j]],"concrete",rng.uniform(.6,.95))
            peel.panel([(0,0,.002),ring[k],q],"concrete",.67)
        for stride in (2, 4):
            chunk = site.lod(peel)
            ids = list(range(0,len(ring),stride))
            for j,k in zip(ids,ids[1:]+ids[:1]):
                chunk.panel([(0,0,.048),rim[j],rim[k]],mat,.83)
                chunk.panel([ring[j],ring[k],rim[k],rim[j]],"concrete",.71)
                chunk.panel([(0,0,.002),ring[k],ring[j]],"concrete",.67)
    # Separate piles leave the central aisle, stair treads and cash desk entrance navigable.
    clusters = [(-12.2, -3.1,0),(-10.52,2.1,0),(-5.03,1.93,0),(2.64,-3.66,0),
                (9.67,-4.26,0),(12.97,1.1,0),(10.47,3.54,0),(1.04,5.04,0),
                (-4.17,5.02,0),(-1.85,-6.61,0),(7.22,-6.57,0),(-7.74,-5.64,0),
                (-6.89,8.35,0),(-9.68,13.43,0),(8.2,13.88,0),(-2.39,11.31,0),
                (-9.95,32.33,-2.72),(9.83,33.88,-2.72),(-3.85,33.41,-2.72),
                (3.16,31.89,-2.72),(-6.07,36.29,-1.78),(6.9,37.4,-1.78),
                (4.38,11.49,3.36),(-5.39,12.21,3.36)]
    for cx,cz,h in clusters:
        site.put("Mortar",(cx,cz,h),distance=23)
        # A core of masonry, smaller pebbles, then progressively finer dust and scraps.
        for j in range(48):
            theta = rng.uniform(-pi,pi)
            radius = .14+1.66*rng.random()**1.65
            x, z = cx+radius*cos(theta),cz+.65*radius*sin(theta)
            if h == -2.72 and (z < 31.03 or z>34.97):
                continue
            if h == -1.78 and abs(x)>8.46:
                continue
            if x*x>13.7**2 or z < -7.52 or (h == 0 and cz <= 5.1 and z>5.52):
                continue
            size = rng.uniform(.41,1.12)*(1.12 - radius*.34)
            tilt = rng.uniform(.12,.67)
            kind = rng.choice(["Rubble","Rubble","Rubble","BrickFace","rock_07","Spall"+str(j%3)])
            if j % 11 == 0:
                kind = rng.choice(["namaqualand_stones_01","bark_debris_01","can_rusted"])
            if j < 5:
                kind = "rock_07"
            angle = rotation((rng.uniform(-14,14)*tilt,rng.uniform(-13,13)*tilt,rng.uniform(-180,180)))
            if radius > 1.5:
                site.rest(kind,(x,z,h),angle,size,19)
                continue
            lift = -1
            for vertex in site.batches["Prop_"+kind].points:
                v = angle @ vertex * size
                if .23 - v.z <= lift:
                    continue
                contact = aggregate.ray_cast((x-cx+v.x,z-cz+v.y,1),(0,0,-1),1)[0]
                lift = max(lift, (contact.z if contact else 0)-v.z)
            site.put(kind,(x,z,h+lift),angle,size,19)
        for i in range(5):
            site.put("Notice"+str(rng.randrange(4)),(cx+rng.uniform(-.87,.87),cz+rng.uniform(-.41,.41),h+.009+i*.002),
                     (rng.uniform(-3,3),0,rng.uniform(-175,175)),rng.uniform(.61,1.16),16)
    for j in range(16):
        for side in (-1,1):
            height = -(j+1)*.17
            for k in range(12):
                x = side*rng.uniform(8.99,10.48)
                y = 15.18 + j + rng.random()*.63
                key = rng.choice(["Rubble", "Rubble", "Spall1", "Spall0", "rock_07", "Notice2", "Notice1"])
                site.rest(key,(x,y,height+.002),(0,0,rng.uniform(-180,180)),rng.uniform(.26,.86),15)


def shafts(site):
    batch = site.batch("FX_Transmission")
    rng = Random(305)
    def shaft(start, end, width, thickness, tint, roll):
        origin, tip = Vector(start), Vector(end)
        axis = (tip-origin).normalized()
        cross = axis.cross(Vector((0,0,1))).normalized()
        upright = cross.cross(axis).normalized()
        for k in range(3):
            angle = roll + pi*k/3
            tangent = (cross*cos(angle)+upright*sin(angle))*width
            offset = upright * thickness * (k-1)
            near = origin + offset
            far = tip + offset*1.17
            batch.panel([near-tangent,near+tangent,far+tangent*1.2,far-tangent*1.2],
                        "shaft",tint,[(0,1),(1,1),(1,0),(0,0)])
    for i, j, a, b in glass_map():
        if j<1 or j>10:
            continue
        if a is None and b is None:
            if rng.random() > .31:
                continue
            color = (.99,.81,.52,1)
        elif rng.random() < .038:
            color = tuple(.63*v for v in (a or b)[:3])+(1,)
        else:
            continue
        x = GLASS_W*((i+.52)/NX-.5)
        height = SILL + GLASS_H*(j+.45)/NZ
        length = min(13.18, height/.37)
        # Cut beams short when they cross either row of concrete piers.
        for z in (-3.82,2.81):
            t = z-FRONT
            if any(abs(x+t*.34-u)<.59 for u in (-10.9,-4.55,2.15,9.42)):
                length = min(length,t-.41)
        shaft((x,FRONT+.076,height),(x+.34*length,FRONT+length,height-.37*length),
              rng.uniform(.10,.255),.068,color,rng.random()*pi)
    for x,h,w in [(-4.65,2.98,.93),(1.1,2.78,.81),(4.1,1.44,.41),(-8.1,4.81,.59)]:
        length = min(13.1,h/.37)
        shaft((x,-7.91,h),(x+.34*length,-8+length,h-.37*length),w,.16,(.81,.65,.45,1),.47)
    for x in (-8.91,8.91):
        shaft((x,10.34,2.45),(x+.75,16.91,-.32),.34,.04,(.29,.34,.45,1),.08)


def motes(site):
    # Quads carry the drift seed, optical strength and size. Animation runs in the vertex shader.
    rng = Random(7526)
    batch = site.batch("FX_Motes")
    def mote(x,y,z,bright):
        seed = rng.random()
        pigment = (seed,bright,rng.uniform(.19,.97),1)
        d = .006
        batch.panel([(x-d,y,z-d),(x+d,y,z-d),(x+d,y,z+d),(x-d,y,z+d)],
                    "airborne",pigment,[(0,0),(1,0),(1,1),(0,1)])
    for n in range(3600):
        x,z = rng.uniform(-10.92,10.92),rng.uniform(-7.7,5.72)
        h = rng.uniform(.24,6.11)
        lit = SILL < h + (z-FRONT)*.37 < SILL+GLASS_H and abs(x-(z-FRONT)*.34)<11
        mote(x,z,h,rng.uniform(.32,.93) if lit else .033)
    for n in range(4750):
        x,z = rng.uniform(-10.5,10.5),rng.uniform(10.49,39.65)
        base = -.17*max(0,min(16,int(z-14)))
        mote(x,z,base+rng.uniform(.27,5.91),.015)
    for n in range(1290):
        x,z = rng.uniform(-7.38,10.59),rng.uniform(6.39,14.01)
        base = 0 if z<10 else 3.36
        mote(x,z,base+rng.uniform(.24,2.89),.007)


def atmosphere(site):
    splinters(site)
    detritus(site)
    shafts(site)
    motes(site)

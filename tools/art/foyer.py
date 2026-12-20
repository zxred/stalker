"""The south facade, foyer, cash desks and circulation cores."""
import random
from math import sin, cos, pi, tau
import bpy
from mathutils import Vector
from geometry import OUT, rotation
from damage import wall

rng = random.Random(197029)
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


def facade(site):
    frame = site.batch("Facade_Leads")
    glass = site.batch("Facade_Glass")
    dw, dh = GLASS_W/NX, GLASS_H/NZ
    for i in range(NX+1):
        deep = i % 5 == 0
        frame.box((i*dw-11, FRONT, SILL+GLASS_H/2), (.092 if deep else .024,.22 if deep else .077, GLASS_H+.05),
                  "dark", .005, color=.82 if deep else .56, segments=1)
    for j in range(NZ+1):
        frame.box((0, FRONT, SILL+j*dh), (22,.13,.061 if j in (0,6,13) else .027),"dark",.004,segments=1)
    for i, j, a, b in glass_map():
        x, z = dw*i-11, SILL+dh*j
        p = [(x,FRONT,z), (x+dw,FRONT,z), (x+dw,FRONT,z+dh), (x,FRONT,z+dh)]
        if (i//5+j//4) % 2:
            p = p[1:]+p[:1]
        if a or b or rng.random() < .27:
            frame.tube(p[0],p[2],.013,"dark",6,.7)
        for indices, color in [([0,2,1],a), ([0,3,2],b)]:
            if color:
                glass.panel([p[idx] for idx in indices],"glass",color)
            elif rng.random() < .27:
                v,u,w = [Vector(p[idx]) for idx in indices]
                glass.panel([v, v.lerp(u, rng.uniform(.11,.38)), v.lerp(w, .79)],"glass",ICE)
    site.collider((0, FRONT, 3.27),(22,.15,6.6))
    site.solid(frame, (0, FRONT, .277), (22.24,.57,.554), "plaster", .023)
    frame.box((0,FRONT,.585),(22.24,.74,.072),"concrete",.019)
    site.solid(frame,(0,FRONT,6.54),(22.4,.74,.51),"concrete",.025)
    for side in (-1,1):
        wall(site,frame,(side*12.6, FRONT+.18, 3.34),3.18,6.68,"plaster",180,[(.05,-.3,.91,1.05)])
        for k in range(7):
            x = side*(11.38+.398*k)
            frame.box((x,FRONT+.238,2.95),(.375,.054,5.49),"concrete",.014,color=rng.uniform(.51,.91))
    for k in range(10):
        if k not in (2,6):
            site.put("Radiator",(-9.85+2.18*k,-7.42,.012), (0,0,rng.uniform(-2,2)), distance=24)
    frame.tube((-10.81,-7.54,.20),(10.84,-7.54,.20),.034)
    frame.tube((-10.81,-7.54,.46),(10.84,-7.54,.46),.023)

    # A distant tree line and nearer, parallax-correct birches between the viewer and the sky.
    yard = site.batch("Exterior")
    radius = 43
    for i in range(72):
        def coord(u,v):
            angle = (u-.5)*pi*1.35
            return radius*sin(angle), -6.5-radius*cos(angle), (v-.47)*83
        u,v = i/72,(i+1)/72
        yard.panel([coord(u,0), coord(v,0), coord(v,1),coord(u,1)], "birch",
                   uv=[(.18+.64*u,.37),(.18+.64*v,.37),(.18+.64*v,1),(.18+.64*u,1)])
    yard.box((0,-19,-.68),(70,23,.4),"moss",color=.65)
    for n in range(14):
        x,y = rng.uniform(-24,24),rng.uniform(-24,-11)
        h = rng.uniform(6,16)
        start = Vector((x,y,-.55))
        for k in range(6):
            tip = start+Vector((rng.uniform(-.35,.35),rng.uniform(-.25,.25),h/6))
            yard.tube(start,tip,.045+.025*(6-k),"plaster",10,.83,end=.043+.025*(5-k))
            if k > 0:
                for _ in range(2):
                    q = rng.uniform(0,tau)
                    end = start+Vector((2.3*cos(q),2.3*sin(q),rng.uniform(.5,2.7)))
                    yard.tube(start,end,.045,"dark",7,end=.017)
                    for j in range(4):
                        twig = end+Vector((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-.5,1.7)))
                        yard.tube(end,twig,.014,"dark",5,end=.002)
            start = tip


def sign(batch, x, y, z, width, row, reverse=False):
    height = width/8
    batch.box((x,y,z),(width+.04,.063,height+.035),"steel",.009)
    side = -1 if reverse else 1
    a,b = x - width*.5*side, x + width*.5*side
    y -= .033*side
    batch.art([(a,y,z-height/2),(b,y,z-height/2),(b,y,z+height/2),(a,y,z+height/2)],"enamel",row)


def letters(batch):
    font = bpy.data.curves.new("Copper channel lettering", "FONT")
    font.body = "П Р О М Е Т Е Й"
    font.align_x = "CENTER"
    font.size = .93
    font.extrude = .04
    font.bevel_depth = .007
    font.bevel_resolution = 2
    font.font = bpy.data.fonts.load("/usr/share/fonts/truetype/open-sans/OpenSans-Semibold.ttf")
    obj = bpy.data.objects.new("Marquee", font)
    bpy.context.collection.objects.link(obj)
    deps = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(deps))
    batch.mesh([(v.co.x, 5.785-v.co.z, 3.95+v.co.y) for v in mesh.vertices],
               [tuple(p.vertices) for p in mesh.polygons], "brass", .76)
    bpy.data.meshes.remove(mesh)
    bpy.data.objects.remove(obj, do_unlink=True)


def foyer(site):
    floor = site.batch("Shell_Foyer")
    site.solid(floor, (0,-1,-.15),(28.2,14.4,.30),"floor")
    site.solid(floor, (0,-1,6.94),(28.2,14.45,.42),"concrete")
    for x, angle in [(-14,90),(14,-90)]:
        wall(site,floor,(x,-.96,3.37),14.12,6.74,"plaster",angle,
             [(-3.96,-1.62,1.47,1.29),(1.54,.28,2.43,1.31),(4.38,-1.5,.87,1.17)])
    # Varying depth and interruptions in the old suspended tracks.
    services = site.batch("Foyer_Services")
    for i in range(8):
        x = i*4 - 14
        services.box((x,-1,6.43),(.36,14,.62),"concrete",.035,color=rng.uniform(.5,.8))
    for j in range(10):
        y = -7.34+j*1.44
        services.box((0,y,6.06),(27.95,.069,.061),"steel",.009,color=.66)
        for k in range(5):
            x = -13.1+k*5.2
            if rng.random()<.54:
                services.cable([(x+.47*i,y+.13*sin(i*.62),6.02-rng.uniform(.48,.52)*sin(i*pi/11))
                                for i in range(12)], .012)
    for y in (-7.16, -6.97, 4.29, 4.53):
        services.tube((-13.9,y,5.94),(13.9,y,5.94),.045)
    for j in range(3):
        for i in range(6):
            x,y = -11.9+i*4.74,-5.24+4.19*j
            if rng.random()<.15:
                continue
            drop = rng.random() < .2
            z = 5.77 if not drop else rng.uniform(4.44,5.03)
            angle = (rng.uniform(-8,8),rng.uniform(-7,7) if not drop else rng.uniform(21,72),rng.uniform(-4,4))
            site.put("Lamp",(x,y,z),angle,distance=29)
            for s in (-.41,.41):
                services.tube(Vector((x,y,z))+rotation(angle)@Vector((s,0,0)),(x+s,y,6.53),.009,"dark",6)
    for x in (-10.9,-4.55,2.15,9.42):
        for y in (-3.82, 2.81):
            pier = site.batch("Shell_Piers")
            wall(site,pier,(x,y-.45,3.04),.96,6.08,"plaster",0,
                 [(.08, rng.uniform(-2.01,1.39),.295,.757)],depth=.839)
            pier.box((x,y,5.93),(1.36,1.37,.47),"concrete",.056,color=.74)
            pier.box((x,y,.166),(1.055,1.059,.325),"concrete",.025,color=.64)
            for s in (-1,1):
                pier.box((x+s*.467,y,3.06),(.054,.946,5.62),"plaster",.018,color=.65)
                pier.tube((x+s*.431,y-.501,.34),(x+s*.431,y-.501,1.17),.009,"steel",7)
                for k in range(5):
                    pier.box((x+s*.223,y+.428, .805+k*1.027),(.438,.08,1.011),"plaster",.012,
                             color=rng.uniform(.59,.87))
    facade(site)
    cash_desks(site)
    upper_floor(site)


def cash_desks(site):
    b = site.batch("Shell_Boxes")
    site.solid(b,(0,8,-.138),(28,4.12,.276),"floor")
    site.solid(b,(0,8.21,3.17),(22.5,4.69,.32),"concrete")
    site.solid(b,(-12.72,8.11,3.18),(3.25,4.6,.37),"concrete")
    # Two passages into the auditorium, three glazed wickets and a narrow staff entrance.
    wall(site,b,(0,6,4.975),28,3.91,"moss",0,[(-6.31,-.34,1.01,1.09),(4.78,.57,1.22,.71)])
    wall(site,b,(-12.027,6,1.52),3.92,3.04,"plaster",0,[(-.39,.14,1.04,.71)])
    for a,c in [(-7.74,-4.07),(-2.25,-1.03),(1.03,2.25),(4.07,5.19),(6.37,7.74),(10.08,11.38),(13.6,14)]:
        wall(site,b,((a+c)/2,6,1.52),c-a,3.04,"plaster")
    site.solid(b,(0,6.14,.47),(8.2,.36,.94),"concrete",.019)
    site.solid(b,(0,6.14,2.673),(10.5,.36,.718),"plaster",.014)
    for i,x in enumerate((-3.155,0,3.155)):
        b.box((x,5.928,.994),(2.145,.72,.093),"wood",.015)
        for h in (1.092,2.294):
            b.box((x,5.977,h),(1.96,.144,.064),"steel",.008)
        for k in range(9):
            u = x-.875+k*.219
            low = 1.49 if 2 < k < 6 else 1.1
            if (i,k) in [(0,2),(0,3),(1,7)]:
                continue
            b.tube((u,5.95,low),(u+rng.uniform(-.047,.047),5.947,2.295),.013,"brass",8)
        b.tube((x-.383,5.95,1.49),(x+.383,5.95,1.49),.022,"brass")
        sign(b,x,5.911,2.553,1.56,0)
        site.put("Notice"+str(i),(x+.13,5.79,1.045),(0,0,32),distance=12)
        for leg in (-.52,.52):
            site.solid(b,(x+leg,7.49,.409),(.08,.70,.81),"wood",.007)
        site.solid(b,(x,7.49,.84),(1.44,.75,.084),"wood",.009,surface="Wood")
    letters(b)
    for x in (-8.914,8.914):
        side = 1 if x>0 else -1
        sign(b,x,5.927,3.246,2.05,2)
        for u in (-1,1):
            b.box((x+1.127*u,5.963,1.42),(.093,.18,2.85),"wood",.009)
        site.put("Door",(x+1.016*side,6.88,0),(0,0,90+5*side))
        wall(site,b,(x-side*1.275,8.15,1.5),3.65,3,"moss",90*side)
        wall(site,b,(x+side*1.21,8.15,1.5),3.64,3,"concrete",-90*side)
        site.put("Lamp",(x,8.13,2.83),(0,0,90))
    sign(b,12.41,5.94,3.23,2.0,3)
    sign(b,5.73,5.93,2.79,1.43,5)
    site.put("Door",(5.23,6.83,0),(0,0,83))
    for x in (-6.15,6.14):
        b.box((x,5.859,1.713),(1.53,.13,1.235),"wood",.017)
        for j in range(6):
            a,c = x-.665+(j%3)*.455,1.214+(j//3)*.53
            if j == 4 and x > 0:
                continue
            b.art([(a,5.789,c),(a+.397,5.789,c),(a+.397,5.789,c+.487),(a,5.789,c+.487)],"notice",j%4,2,2)
    for x in (-14,14):
        wall(site,b,(x,8.03,1.549),4.21,3.098,"concrete",90 if x<0 else -90)
    for s in (-1,1):
        b.tube((s*6.79,6.48,2.675),(s*6.79,9.96,2.675),.067)
    for y in (6.6,9.45):
        b.tube((-7.58,y,2.61),(7.56,y,2.61),.051)


def upper_floor(site):
    s = site.batch("Shell_Stair")
    # Top and bottom landings do not overlap the stepped walking surface.
    for i in range(20):
        h, y = (i+1)*.168, 6.684+i*.278
        site.solid(s,(12.48,y,h-.133),(2.236,.28,.266),"concrete",.01)
        s.box((12.48,y-.122,h+.002),(2.23,.019,.012),"steel",.003)
        if i%2==0:
            s.tube((11.475,y,h),(11.475,y,h+.965),.022)
    s.tube((11.475,6.53,1.029),(11.475,12.28,4.486),.037,"steel",18)
    wall(site,s,(11.193,9.149,3.48),6.12,6.96,"moss",90,[(.08,.06,1.2,.63)])
    wall(site,s,(13.805,11.9,3.55),4.05,7.1,"plaster",-90,[(.29,.34,.92,.78)])
    site.solid(s,(12.477,13.43,3.246),(2.59,2.68,.228),"concrete")
    site.solid(s,(12.58,10.35,6.907),(3.07,8.94,.229),"concrete")
    wall(site,s,(12.53,14.674,4.977),3.12,3.55,"brick")
    wall(site,s,(11.193,12.73,4.977),1.10,3.55,"concrete",90)
    site.solid(s,(11.14,13.98,6.28),(.33,1.58,.99),"concrete")
    b = site.batch("Shell_Booth")
    site.solid(b,(1.674,12.322,3.18),(18.872,4.89,.36),"floor")
    site.solid(b,(1.632,12.312,6.91),(18.975,4.914,.275),"concrete")
    wall(site,b,(0,9.935,1.622),15.47,3.26,"blue",180,[(2.8,-.28,1.24,.8)])
    wall(site,b,(1.599,10.09,4.996),19.09,3.37,"moss",180,[(-2.62,.26,1.07,.62)])
    wall(site,b,(-7.635,12.31,5),4.7,3.39,"blue",90,[(.44,.18,.61,1.15)])
    # Projector ports are genuinely open, aligned with the two lenses.
    wall(site,b,(1.78,14.31,3.791),18.62,.876,"concrete")
    wall(site,b,(1.78,14.31,5.88),18.62,1.825,"blue",0,[(3.76,-.07,1.24,.62)])
    for a,c in [(-7.53,-3.59),(-2.16,-.62),(.62,2.16),(3.59,11.026)]:
        wall(site,b,((a+c)/2,14.31,4.60),c-a,.772,"concrete")
    for x in (-2.88,2.88):
        site.put("Projector",(x,13.325,3.37),distance=52)
        site.collider((x,13.31,4.073),(.69,1.17,1.5))
        for j in range(3):
            b.ring((x-1.08,12.98,3.39+j*.048),(0,0,1),.247,.018,"steel",.76)
        points = [(x + .007*j + .57*sin(.127*j), 12.39+.592*cos(.169*j),3.372+.005*sin(j*.33))
                  for j in range(138)]
        for a,c in zip(points,points[1:]):
            b.panel([a,c,(c[0]+.022,c[1]+.026,c[2]+.002),(a[0]+.022,a[1]+.026,a[2]+.002)],"dark")
    for z in (3.66,4.92,5.027,6.46):
        b.tube((-7.46,10.19,z),(10.84,10.19,z),.046)
    for x in (-6.87, -5.76, 5.8, 6.76, 8.44):
        site.put("power_box_01",(x,10.47,4.782),(0,0,180),1,24)
        for j in range(3):
            b.tube((x+j*.054,10.261,4.595),(x+j*.054,10.26,3.425),.014)
    for i in range(4):
        b.box((8.1,13.459,3.672+i*.553),(3,.54,.046),"ply",.009,color=.6)
    site.collider((8.1,13.459,4.31),(3,.54,1.91))
    for x in (6.67,9.53):
        for y in (13.22,13.69):
            b.tube((x,y,3.35),(x,y,5.45),.026)
    # The long wall at the far end of the landing closes the exterior seam.
    site.solid(s, (10.66,12.23,1.61), (1.01,4.59,3.222), "moss")
    site.solid(s, (-12.0,10.05,1.66), (3.83,.41,3.32), "plaster")
    site.solid(s, (10.57,8.02,1.67), (1.04,3.97,3.34), "concrete")

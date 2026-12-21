"""Raked seating, proscenium, shredded film screen and dismantled acoustic baffles."""
from math import sin, cos, pi
from random import Random
from mathutils import Vector
from geometry import rotation
from damage import wall
from foyer import sign

rng = Random(197006)
BOTTOM = -2.72
STAGE = BOTTOM+.94


def actors(site):
    b = site.batch("Shell_Stalls")
    site.solid(b,(0,12.436,-.168),(22,5.13,.336),"floor")
    site.solid(b,(0,35.868,BOTTOM-.18),(22,9.79,.36),"floor")
    for row in range(16):
        h = -.17*(row+1)
        y = 15.5 + row
        site.solid(b,(0,y,h-.125),(22,1,.25),"floor")
        b.box((0,y+.474,h+.001),(21.89,.044,.009),"steel",.002,color=.36)
        for side in (-1,1):
            segment = []
            for n in range(11):
                x = side*(1.125+.618*n)
                # The leading rows were mostly stripped. Preserve breaks that can be walked through.
                hole = ((x-3.1)/2.8)**2 + ((y-25.3)/3.3)**2 < 1 or ((x+5)/2.4)**2 + ((y-19.2)/2.46)**2 < 1
                gap = hole or rng.random() < (.48 if row >= 12 else .128)
                if gap:
                    if rng.random() < .28:
                        b.box((x,y,h+.012),(.38,.112,.025),"steel",.004,color=.29)
                    if segment:
                        bench_collider(site,segment,y,h)
                        segment = []
                    continue
                broken = rng.random() < .16
                label = 4 if broken else (n+row*3) % 6
                yaw = rng.uniform(-5,5) if broken else rng.uniform(-1.3,1.3)
                site.put("Seat"+str(label),(x,y-.041,h),(rng.uniform(-4,3) if broken else 0,0,yaw),distance=43)
                segment.append(x)
            if segment:
                bench_collider(site,segment,y,h)
        for x in (-9.94,9.94):
            b.box((x,y+.47,h-.089),(.204,.074,.052),"porcelain",.013,color=.57)
    for i in range(13):
        x,y = rng.choice((-1,1))*rng.uniform(1.11,7.92), rng.uniform(31.5,33.51)
        site.rest("Seat"+str(i%6),(x,y,BOTTOM),(rng.uniform(-108,-72),rng.uniform(-12,12),rng.uniform(-178,178)),distance=31)

    for x,side in [(-11,1),(11,-1)]:
        # Thin side walls have their own culling boxes and SDF grids. The position of
        # the upper door must match the landing and the inside face of the booth.
        b = site.batch("Shell_West" if x < 0 else "Shell_East")
        for i in range(5):
            cy = 13.176+i*6.112
            h = 11.47
            paint = "blue" if i%2==0 else "plaster"
            if x > 0 and i == 0:
                wall(site,b,(x,cy,.32),6.118,6.08,paint,-90,
                     [(-1.36,-.45,1.21,1.79),(.91,-1.69,1.24,.84)])
                wall(site,b,(x,cy,7.2675),6.118,2.965,paint,-90)
                for a,c in ((cy-3.059,13.28),(14.31,cy+3.059)):
                    wall(site,b,(x,(a+c)/2,4.5725),c-a,2.425,paint,-90)
                b.box((x+.145,13.795,3.36),(.58,1.05,.024),"steel",.006)
            else:
                wall(site,b,(x,cy,3.015),6.118,h,paint,90*side,
                     [(-1.36,-1.47,1.21,1.9),(1.36,1.755,1.065,1.78),(-.071,-4.183,1.65,.989)])
            b.box((x+side*.142,cy-3.017,3.255),(.34,.494,11.02),"concrete",.019,color=.56)
            # Oxidized fixing strips and the empty recesses left by removed sconces.
            mount = cy-.7 if x>0 and i==0 else cy
            b.box((x+side*.125,mount,4.52),(.071,.418,.528),"dark",.018)
            b.ring((x+side*.169,mount,4.51),(1,0,0),.126,.018,"steel",.61,24)
            b.tube((x+side*.068,mount,4.8),(x+side*.068,mount,8.35),.015)
            b.box((x+side*.249,cy,6.821),(.491,6.132,.453),"concrete",.032,color=.57)
            for k in range(23):
                if rng.random() < .18:
                    continue
                y = cy - 2.96 + .267*k
                z = -.17*max(0,min(16, int(y-14)))
                b.box((x+side*.102,y,z+.806),(.079,.24,1.614),"ply",.012,
                      (rng.uniform(-1.67,1.67),0,0),rng.uniform(.24,.51))
    # Close the rear wall above the projector room, leaving the sight lines unobstructed.
    b = site.batch("Shell_Stalls")
    wall(site,b,(-9.387,10.177,4.937),3.29,3.924,"plaster",180)
    wall(site,b,(0,10.177,7.84),22,1.99,"concrete",180)
    wall(site,b,(0,40.695,3.023),22,11.52,"dark")
    site.solid(b,(0,25.36,8.942),(22.55,31.08,.318),"dark")
    for x in (-8.93,8.93):
        sign(b,x,10.337,2.833,1.52,1,reverse=True)
    for pos in [(-10.52,14.4,.02),(10.51,15.28,-.129),(-9.85,33.49,BOTTOM+.094)]:
        site.put("Radiator",pos,(0,0,90))


def bench_collider(site, xs, y, h):
    site.collider(((max(xs)+min(xs))*.5,y-.027,h+.364),(max(xs)-min(xs)+.535,.466,.72),"Wood")


def fallen_panel(site, seats, x, y, angle):
    """Lower the underside until it touches a tread, stage or surviving seat."""
    q = rotation(angle)
    normal = q @ Vector((0, 0, 1))
    inv = q.inverted()
    height = -100
    for i in range(13):
        for j in range(25):
            corner = q @ Vector((.588*(i/12-.5), 1.17*(j/24-.5), -.013))
            depth = y + corner.y
            floor = STAGE if depth > 35.14 else -.17*max(0,min(16,int(depth-14)))
            height = max(height, floor-corner.z)
    for key, centre, orient in seats:
        if abs(centre.x-x)>1.65 or abs(centre.y-y)>1.65:
            continue
        # A seat vertex v supports the panel when dot(n, v-origin) = -0.013.
        for vertex in site.batches[key].points:
            p = centre + orient @ vertex
            dx, dy = p.x-x, p.y-y
            rise = (.013 + normal.x*dx + normal.y*dy)/normal.z
            if p.z+rise > height:
                local = inv @ Vector((dx, dy, -rise))
                if abs(local.x) <= .294 and abs(local.y) <= .585:
                    height = p.z + rise
    site.put("Panel", (x,y,height), q, distance=38)


def ceiling(site):
    b = site.batch("Rigging")
    seats = [(key,Vector(pos),rotation(angles)) for key,pos,angles,_,_ in site.instances
             if key.startswith("Prop_Seat")]
    for j in range(8):
        y = 11.47+3.957*j
        for z in (8.57,7.726):
            b.box((0,y,z),(21.91,.132,.124),"steel",.014,color=.46)
        for i in range(22):
            p = 8.53 if i % 2==0 else 7.72
            b.tube((i-11,y,p),(i-10,y,16.25-p),.052,"steel",6,.61)
    for i in range(19):
        x = (i-9)*1.198
        b.box((x,25.334,7.499),(.049,30.54,.064),"steel",color=.42)
        for j in range(6):
            y = 12.02 + 4.86*j
            if rng.random() < .28:
                b.cable([(x+sin(k*.41)*.38,y+k*.388,7.59-1.42*sin(k*pi/13)) for k in range(14)],.015)
    for j in range(25):
        for i in range(36):
            x,y = (i-17.5)*.599, 10.77+j*1.193
            r = min(((x-a)/w)**2+((y-bb)/d)**2 for a,bb,w,d in [(-4.3,19.65,4.86,3.815),(3.4,26.26,5.8,4.76),(-2.87,34.13,3.14,2.26)])
            if r < rng.uniform(.44,1.065) or rng.random()<.092:
                if rng.random()<.21:
                    if abs(x) < .94 or abs(x)>7.91:
                        continue
                    tilt = rng.uniform(.28,1) if r<.52 else rng.uniform(.12,.83)
                    fallen_panel(site, seats, x,y,(rng.uniform(-21,22)*tilt,rng.uniform(-16,17)*tilt,rng.uniform(-72,72)))
                continue
            drop = r < 1.48 or rng.random()<.045
            rot = (rng.uniform(14,79)*rng.choice([-1,1]),rng.uniform(-38,38),rng.uniform(-17,17)) if drop else (rng.uniform(-.72,.72),rng.uniform(-.94,.94),0)
            z = rng.uniform(5.45,6.923) if drop else 7.43 + .061*sin(i*.65)*sin(j*.443)
            site.put("Panel",(x,y,z),rot,distance=53)
            if drop:
                for s in (-.43,.43):
                    tip = Vector((x,y,z))+rotation(rot)@Vector((.21,s,0))
                    b.tube((x+.21,y+s,8.67),tip,.009,"dark",6)
    for j in range(8):
        for x in (-7.15,-3.6,.01,3.61,7.15):
            if rng.random()<.65:
                site.put("Lamp",(x,12.1+j*3.47,7.312),(0,rng.uniform(-1,1),90),distance=38)


def stage(site):
    b = site.batch("Shell_Stage")
    site.solid(b,(0,37.85,STAGE-.575),(17.12,5.64,.718),"dark")
    site.solid(b,(0,35.061,STAGE-.503),(17.34,.192,.804),"wood",.011)
    for i in range(57):
        x = (i-28)*.302
        split = ((x+2.42)/1.228)**2
        w = .291
        ranges = [(35.01,40.52)]
        if split < 1:
            ranges = [(35.01,35.47+rng.random()*.55),(37.45+rng.uniform(.1,.77),40.52)]
        if 3.812 < x < 5.41:
            ranges = [(rng.uniform(35.22,36.03),40.52)]
        for a,c in ranges:
            b.box((x,(a+c)/2,STAGE-.044),(w,c-a,.088),"wood",.007,color=rng.uniform(.55,.95),
                  offset=(rng.random(),rng.random()))
            site.collider((x,(a+c)/2,STAGE-.068),(w,c-a,.136),"Wood")
        if len(ranges)>1:
            for j in range(4):
                t = x-.142+j*.071
                y = ranges[0][1]
                b.panel([(t,y,STAGE),(t+.07,y,STAGE),(t+.012,y+rng.uniform(.023,.274),STAGE-rng.uniform(.045,.157))],"ply",.51)
    for y in (35.21,35.89,36.69,37.51,38.52,39.46,40.26):
        b.box((0,y,STAGE-.134),(17.2,.121,.136),"ply",.02,color=.43)
    # A shallow collision volume in the broken bay keeps it possible to climb back out.
    site.collider((-2.42,36.91,STAGE-.30),(2.47,2.51,.173),"Wood")
    for side in (-1,1):
        for i in range(6):
            z = BOTTOM+(i+1)*.94/6
            site.solid(b,(side*7.637,33.47+.283*i,z-.142),(1.667,.289,.28),"wood",.008,surface="Wood")
        wall(site,b,(side*9.814,36.14,3.01),2.394,10.97,"plaster",0,
             [(.156,.26,.83,2.08),(-.18,3.71,.726,.697)])
        b.box((side*9.84,36.048,BOTTOM+1.23),(1.624,.19,2.46),"dark",.026)
        for k in range(3):
            site.put("Plank",(side*(9.42+k*.38),35.84,BOTTOM+.764),(83,rng.uniform(-26,22),0),distance=28)
        sign(b,side*9.814,35.821,.144,1.32,1)
    screen = site.batch("Proscenium")
    # Backing and exposed subframe behind the missing projection surface.
    screen.box((0,39.628,2.446),(16.66,.111,8.295),"dark",.027,color=.22)
    for x in range(-8,9,2):
        screen.tube((x,38.296,STAGE),(x,38.296,6.67),.038,"aluminium",12,.51)
    for z in (STAGE+.083,.12,3.77,6.366):
        screen.tube((-8.27,38.227,z),(8.27,38.227,z),.039,"aluminium",12,.63)
    for i in range(11):
        x = rng.uniform(-7.93,7.93)
        screen.cable([(x+.597*sin(k*.31),38.131-.15*cos(k*.73),6.54-k*.537) for k in range(16)],.014,"steel",.39)
    # Hanging cloth strips taper into ragged tears, with two gaping breaches.
    nx, nz = 184, 20
    vertices, uv, faces = [], [], []
    for i in range(nx+1):
        u = i/nx
        x = 15.78*(u-.5)
        tear = max(0,1-((x+2.897)/3.473)**2)**.61*5.45
        tear += max(0,1-((x-3.37)/2.95)**2)**.56*4.83
        if abs(x+5.41)<.138 or abs(x-1.05)<.163:
            tear *= .25
        tear = min(5.82, tear+rng.uniform(-.17,.18)+.194*sin(x*2.7))
        for j in range(nz+1):
            v = j/nz
            z = 6.309-v*(6.01-tear)
            y = 37.991 + .047*sin(x*5) + .088*v*sin(4*v+x) - v*v*(.1+.095*sin(x*2.3))
            vertices.append((x + v*.042*sin(x*2.35), y, z))
            uv.append((u*4,z/3.15))
            if i and j and not (i in (28,55,130,165) and j>6):
                a = i*(nz+1)+j
                faces.append((a-1,a-nz-2,a-nz-1,a))
    screen.mesh(vertices,faces,"screen",.91,[[uv[k] for k in f] for f in faces],True)
    screen.box((0,38.035,6.469),(16.192,.263,.236),"aluminium",.024,color=.56)
    for side in (-1,1):
        verts, faces = [], []
        for i in range(101):
            u = i/100
            for j in range(19):
                v = j/18
                x = side*(7.11+u*1.964+.312*sin(v*pi))
                y = 37.441+.17*cos(u*21*pi + .58*sin(v*4))
                z = 6.88-v*(8.27+.29*cos(u*9)+.09*sin(u*147))
                verts.append((x,y,z))
                if i and j:
                    t = i*19+j
                    faces.append((t,t-1,t-20,t-19))
        screen.mesh(verts,faces,"cloth",.7,smooth=True)
        site.collider((side*8.01,37.64,1.332),(1.869,.461,6.25))
    site.collider((0,38.16,2.58),(15.884,.123,7.52))
    for j in range(38):
        x,y = rng.uniform(-7.59,7.59),rng.uniform(35.31,37.52)
        if abs(x+2.5) > 1.39:
            site.put("Rubble",(x,y,STAGE+.002),(0,0,rng.uniform(-176,176)),rng.uniform(.25,.81),23)


def auditorium(site):
    actors(site)
    ceiling(site)
    stage(site)

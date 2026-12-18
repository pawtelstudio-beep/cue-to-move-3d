"""Build Star Switch in a fresh Blender background session. See the project README."""
import argparse
import csv
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Euler, Vector

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Run from the command line with --background --factory-startup and no input file.")

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", type=Path, required=True, help="empty folder for this take")
parser.add_argument("--frames", type=int, nargs="+")
parser.add_argument("--animate", action="store_true")
parser.add_argument("--optix", action="store_true", help="use a compatible NVIDIA GPU")
parser.add_argument("--samples", type=int, default=8)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
dest = args.out.resolve()
dest.mkdir(parents=True, exist_ok=True)
if any(dest.iterdir()):
    parser.error("Choose an empty directory to keep previous takes intact.")
if args.samples < 1 or any(f not in range(180) for f in args.frames or []):
    parser.error("Expected positive samples and frame numbers from 0 to 179.")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.render.engine = "CYCLES"
scene.cycles.samples = args.samples
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = True
scene.render.use_persistent_data = True
scene.render.resolution_x, scene.render.resolution_y = 1440, 810
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.fps = 30
scene.frame_start, scene.frame_end = 0, 179
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
if args.optix:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "OPTIX"
    if not any(d.use for d in prefs.devices):
        raise RuntimeError("No OptiX device. Omit --optix to use the CPU.")
    scene.cycles.device = "GPU"
    scene.cycles.denoiser = "OPTIX"

scene.world = bpy.data.worlds.new("Blue hour")
scene.world.color = (.13, .18, .28)
V = Vector


def mat(name, rgb, rough=.35, metal=0, glow=0):
    m = bpy.data.materials.new(name)
    if not m.use_nodes:
        m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    color = tuple((int(rgb[i:i+2],16)/255)**2.2 for i in (0,2,4)) + (1,)
    p.inputs["Base Color"].default_value = color
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if glow:
        p.inputs["Emission Color"].default_value = color
        p.inputs["Emission Strength"].default_value = glow
    return m


shell = mat("Porcelain", "ffebc4", .24)
mint = mat("Sea glass", "8addcc", .26, .16)
teal = mat("Enamel", "257779", .29, .22)
dark = mat("Graphite", "1a3444", .34, .35)
glass = mat("Screen", "0e2634", .31, .12)
brass = mat("Honey brass", "f9ae3e", .25, .48)
coral = mat("Persimmon", "f35634", .25)
eye = mat("Phosphor", "77ffe6", .22, glow=2.6)
gold = mat("Starlight", "ffd572", glow=1.6)
rose = mat("Blush", "ff8566", glow=.6)
wall = mat("Midnight", "193849")
wood = mat("Pearwood", "b8744c", .44)
sky = mat("Dusk", "284774", glow=.38)
blue = mat("Rooftops", "243956")
sage = mat("Leaves", "439273")



def xyz(mm):
    return V(mm) * .001


def empty(name, parent=None, loc=(0,0,0)):
    o = bpy.data.objects.new(name, None)
    scene.collection.objects.link(o)
    o.empty_display_size = .008
    o.parent = parent
    o.location = xyz(loc)
    return o


def finish(o, name, center, material, parent):
    o.name = name
    o.parent = parent
    o.location = xyz(center)
    o.data.materials.append(material)
    return o


def brick(name, center, dims, radius, material, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    for v in o.data.vertices:
        v.co = V([v.co[i]*dims[i]*.001 for i in range(3)])
    if radius:
        bevel = o.modifiers.new("Soft edge", "BEVEL")
        bevel.width = radius*.001
        bevel.segments = 6
        bevel.harden_normals = True
        o.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return finish(o, name, center, material, parent)


def blob(name, center, radii, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1)
    o = bpy.context.object
    o.scale = xyz(radii)
    for p in o.data.polygons:
        p.use_smooth = True
    return finish(o, name, center, material, parent)


def tube(name, points, r, material, parent=None):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = r*.001
    curve.bevel_resolution = 4
    curve.use_fill_caps = True
    path = curve.splines.new("POLY")
    path.points.add(len(points)-1)
    for q, pt in zip(path.points, points):
        q.co = (*xyz(pt), 1)
    o = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(o)
    return finish(o, name, (0,0,0), material, parent)


def lathe(name, profile, material, parent=None, center=(0,0,0)):
    verts, faces = [], []
    n = 64
    for j, (r, z) in enumerate(profile):
        for i in range(n):
            t = math.tau*i/n
            verts.append(xyz((r*math.cos(t), r*math.sin(t), z)))
            if j:
                a = (j-1)*n+i
                b = (j-1)*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    for p in mesh.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(o)
    return finish(o, name, center, material, parent)


def star(name, x, y, z, radius, material, parent=None):
    pts = [(0,1),(.24,.24),(.81,0),(.24,-.24),(0,-1),(-.24,-.24),(-.81,0),(-.24,.24)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([xyz((x+a*radius,y,z+b*radius)) for a,b in pts], [], [list(range(7,-1,-1))])
    o = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(o)
    o.modifiers.new("Enamel", "SOLIDIFY").thickness = .001
    return finish(o, name, (0,0,0), material, parent)


def aim(o, point):
    o.rotation_euler = (xyz(point)-o.location).to_track_quat("-Z","Y").to_euler()


def light(name, pos, color, watts, size, target):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.shape, data.size, data.color = watts, "DISK", size, color
    o = bpy.data.objects.new(name, data)
    scene.collection.objects.link(o)
    o.location = xyz(pos)
    aim(o, target)


camera = bpy.data.cameras.new("Locked camera")
cam = bpy.data.objects.new("Final view", camera)
scene.collection.objects.link(cam)
camera.type = "ORTHO"
camera.ortho_scale = .96
cam.location = xyz((510,-2300,805))
aim(cam, (479,0,191))
scene.camera = cam
light("Key", (-140,-430,790), (1,.74,.50), 13, .56, (315,0,170))
light("Window", (692,260,630), (.45,.74,1), 15, .41, (395,28,185))
light("Bounce", (929,-510,370), (.88,.92,1), 6, .58, (570,10,160))
light("Desk lamp", (80,80,265), (1,.46,.15), 1.1, .10, (95,12,10))

# A little workshop after hours. The view outside is a miniature set.
# A shallow curved rear edge leaves space for the seated character.
outline = [(-370,-660),(1330,-660),(1330,154)]
for x in range(960,-41,-10):
    offset = min(1,max(0,(abs(x-304)-82)/249))
    outline.append((x, -4+158*offset*offset*(3-2*offset)))
outline.append((-370,154))
mesh = bpy.data.meshes.new("Desk")
n = len(outline)
mesh.from_pydata([xyz((x,y,z)) for z in (-29,0) for x,y in outline], [],
                 [list(reversed(range(n))),list(range(n,n*2))] +
                 [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])
bench = bpy.data.objects.new("Desk",mesh)
scene.collection.objects.link(bench)
bench.data.materials.append(wood)
edge = bench.modifiers.new("Rounded edge","BEVEL")
edge.width,edge.segments = .003,5
bench.modifiers.new("Face normals","WEIGHTED_NORMAL")
brick("Wall", (150,412,273), (682,40,740), 6, wall)
for x in range(-60,460,56):
    brick("Wall bead", (x,390,273), (6,6,740), 2, teal)
brick("Outside", (800,548,280), (830,30,800), 0, sky)
brick("Window apron",(807,402,-78),(658,30,225),3,wall)
brick("Sill", (790,358,37), (650,117,25), 6, teal)
for x in [490,630]:
    brick("Frame", (x,389,305), (21,40,590), 5, dark)
blob("Moon", (852,502,264), (39,9,39), gold)
rng = random.Random(391)
for i in range(29):
    x,z = rng.randrange(508,970),rng.randrange(166,366)
    if math.hypot(x-852,z-264)>49:
        star("Star",x,509,z,rng.choice([1,2,3,5]),gold)
for x in range(507,1020,56):
    h = rng.randrange(86,160) if x < 640 else rng.randrange(67,94)
    brick("House",(x,479,h/2),(57,18,h),2,blue)
    for z in range(52,h-9,24):
        for dx in (-16,0,16):
            if rng.random()<.30:
                brick("Window",(x+dx,469,z),(6,3,9),1,gold)
lathe("Pot", [(1,0),(35,0),(45,60),(38,60),(33,48),(1,48)], coral, center=(877,348,49))
for i,(x,y,z) in enumerate([(848,336,154),(867,346,201),(935,368,201),(950,321,135),(887,304,170)]):
    start = V((877,348,100))
    end = V((x,y,z))
    tube("Stem",[start,end],3,sage)
    leaf = blob("Leaf", start.lerp(end,.76), (19,10,42), sage if i%2 else teal)
    leaf.rotation_euler = (end-start).to_track_quat("Z","Y").to_euler()
tube("Lamp stand",[(11,92,0),(4,92,206),(62,92,304),(62,92,280)],10,dark)
lathe("Lamp shade",[(60,0),(59,8),(36,52),(20,58),(1,58)],brass, center=(62,92,245))
blob("Bulb",(62,92,246),(39,39,19),gold)
for x,z,w,m in [(52,0,164,teal),(41,35,142,coral)]:
    brick("Pages",(x,-12,z+17),(w,127,28),5,shell)
    for dz in [3,31]:
        brick("Cover",(x,-12,z+dz),(w+6,133,6),2,m)
    brick("Spine",(x,-74,z+17),(w,11,30),5,m)
    for dx in [36,45]:
        brick("Foil",(x+dx,-80,z+17),(3,2,26),.8,brass)
tube("Pencil",[(85,-263,5),(248,-196,5)],5,brass)
tube("Eraser",[(85,-263,5),(99,-257,5)],5,coral)


# Mica's four-digit gripper has one opposing thumb. All distances below are mm.
body = empty("Mica")
upholstery = mat("Cinnamon upholstery","a65a3c",.62)
trim = mat("Chair frame","683c32",.4)
brick("Backrest",(304,264,60),(286,96,267),47,trim)
brick("Chair cushion",(304,243,62),(265,93,245),45,upholstery)
brick("Seat",(304,110,-75),(248,207,54),24,upholstery)
brick("Seat support",(304,125,-110),(220,171,24),11,trim)
for side in [-1,1]:
    for front in [-1,1]:
        brick("Leg",(304+side*87,125+front*64,-219),(27,27,205),7,trim)
    brick("Thigh",(304+side*39,50,-39),(61,115,42),18,teal)
brick("Hip housing",(304,98,-16),(139,100,64),25,dark)
blob("Waist",(304,85,10),(58,48,38),teal)
brick("Torso",(0,0,89),(177,134,173),47,mint,body)
brick("Panel",(0,-65,86),(86,18,57),8,dark,body)
star("Emblem",-15,-76,86,17,gold,body)
for z in [79,87,95]:
    brick("Meter",(17,-76,z),(21,4,3),1,eye,body)
blob("Neck",(0,0,168),(54,53,53),dark,body)
head = empty("Head",body)
brick("Casing",(0,0,0),(294,187,198),69,shell,head)
brick("Gasket",(4,-64,0),(256,83,166),41,dark,head)
brick("Glass",(4,-80,1),(240,69,151),34,glass,head)
for side in [-1,1]:
    brick("Receiver",(side*145,0,-4),(44,104,97),20,brass,head)
    brick("Pad",(side*164,0,-4),(20,73,71),9,teal,head)
tube("Aerial",[(-67,0,86),(-79,0,132)],6,dark,head)
blob("Beacon",(-79,0,132),(15,15,15),gold,head)
eyes = empty("Expression",head)
lenses = []
for sign in [-1,1]:
    lenses.append(blob("Eye",(sign*44,-115,0),(12,5,21),eye,eyes))
    blob("Cheek",(sign*66,-112,-24),(13,5,5),rose,eyes)
tube("Smile",[(i,-116,-17+.055*i*i) for i in range(-12,13)],2.5,eye,eyes)
upper = tube("Upper arm",[(0,0,0),(0,0,89)],20,teal)
lower = tube("Forearm",[(0,0,0),(0,0,100)],18,mint)
rest_upper = tube("Resting arm",[(0,0,0),(0,0,89)],20,teal)
rest_lower = tube("Resting forearm",[(0,0,0),(0,0,100)],18,mint)
rest_joints = [empty("Resting "+name) for name in ["shoulder","hinge","wrist"]]
joints = [empty(name) for name in ["Shoulder","Elbow","Wrist"]]
for chain in (joints,rest_joints):
    for j,r in zip(chain,[26,23,20]):
        blob("Pivot",(0,0,0),(r,r,r),dark,j)
        blob("Trim",(0,-r*.73,0),(.68*r,.31*r,.68*r),brass,j)
        blob("Cap",(0,-r,0),(.35*r,.1*r,.35*r),teal,j)


def build_hand(mirror=None):
    def label(name):
        return "Resting "+name.lower() if mirror else name
    root = empty(label("Gripper"),mirror)
    joint = empty(label("Knuckles"),root,(-25,0,0))
    brick(label("Palm"),(-13,0,0),(39,49,62),15,teal,joint)
    center = brick(label("Center pad"),(-19,0,0),(48,19,16),7.5,mint,root)
    fingers = [brick(label("Curling pad"),(0,0,0),(51,16,15),7,mint,root) for _ in range(2)]
    opposing = brick(label("Thumb"),(0,0,0),(53,18,22),8,teal,root)
    return root,joint,center,*fingers,opposing


active = build_hand()
reflection = empty("Mirror around chest",loc=(608,0,0))
reflection.scale.x = -1
planted = build_hand(reflection)
hand,knuckles,center_pad,pad_a,pad_b,thumb = active
pads = [pad_a,pad_b]
hand_tip = empty("Fingertip contact",center_pad,(24,0,0))

# A spring-loaded cap and an optical star projector share a small console.
cap_x,cap_y,top,travel = 574,-32,94,18
accent = mat("Marine lacquer", "15505e", .26, .12)
ivory = mat("Dial markings","ffdf9a",.31)
lens_mat = mat("Lens glass","1c7776",.22,.21)
star_mat = mat("Stellar gold","ffb72a",.27,.20,1.18)
spark_mat = mat("Pinpoints","fff4a8",.24,.1,3)
signal = mat("Armed","147d78",.24,.0,1)
for x in [551,775]:
    for y in [-71,43]:
        brick("Rubber foot",(x,y,5),(47,30,10),4,dark)
brick("Console",(662,-15,28),(316,157,48),19,accent)
brick("Gold piping",(662,-15,35),(317,158,7),3,brass)
brick("Porcelain deck",(662,-15,46),(314,155,22),10,shell)
brick("Readout",(654,-94,23),(190,4,16),2,glass)
for i in [-2,-1,0,1,2]:
    brick("Pulse",(654+i*29,-97,23),(21,3,6),1,signal)
for x in [528,795]:
    blob("Stud",(x,-91,25),(5,3,5),brass)
def ring(name,x,y,z,r,thick,material):
    tube(name,[(x+r*math.cos(j*math.tau/96),y+r*math.sin(j*math.tau/96),z) for j in range(97)],thick,material)
def disk(name,x,y,z,r,material):
    return lathe(name,[(0,0),(r-2,0),(r,2),(r,6),(r-3,9),(0,9)],material,center=(x,y,z))
disk("Bezel",cap_x,cap_y,56,53,dark)
ring("Gold collar",cap_x,cap_y,64,48,3,brass)
cap=lathe("Button cap",[(0,-33),(39,-33),(40,-31),(40,-8),(39.8,-6),(39,-4),
                        (37,-2),(34.5,-.5),(32,0),(30,0),(0,0)],coral)
cap_tip=empty("Button contact",cap)
ox,oy=744,-7
disk("Projector",ox,oy,56,62,teal)
disk("Optics",ox,oy,63,53,lens_mat)
ring("Iris",ox,oy,72,48,3,brass)
ring("Focus",ox,oy,72,30,2,signal)
ring("Core",ox,oy,72,13,2,signal)
for i in range(3):
    brick("Vent",(656+i*9,-19,57),(4,53,2),1,accent)
for x,y in [(523,42),(801,42),(523,-72),(801,-72)]:
    blob("Screw",(x,y,57),(4,4,1.5),brass)

# A solid two-sided five-point star rises from the lens. Bevels catch the key light.
projected = empty("Projection")
cross = []
for i in range(10):
    a=math.pi/2+i*math.pi/5
    r=71 if i%2==0 else 37
    cross.append((r*math.cos(a),r*math.sin(a)))
star_mesh=bpy.data.meshes.new("Wishing star")
star_mesh.from_pydata([xyz((x,y,z)) for y in (-10,10) for x,z in cross],[],
    [list(range(10)),list(reversed(range(10,20)))]+[(i,i+10,(i+1)%10+10,(i+1)%10) for i in range(10)])
star_ob=bpy.data.objects.new("Wishing star",star_mesh)
scene.collection.objects.link(star_ob)
finish(star_ob,"Wishing star",(0,0,0),star_mat,projected)
bevel=star_ob.modifiers.new("Polished edges","BEVEL")
bevel.width=.007
bevel.segments=5
bevel.harden_normals=True
star_ob.modifiers.new("Normals","WEIGHTED_NORMAL")
star("Glimmer",-17,-10.7,14,10,spark_mat,projected)
star("Glimmer",1,-10.7,27,4,spark_mat,projected)
motes=[]
for i in range(12):
    mo=empty("Spark pivot")
    star("Spark",0,0,0,5 if i%3 else 10,spark_mat if i%2 else gold,mo)
    motes.append(mo)
glow_data=bpy.data.lights.new("Projection light","POINT")
glow_data.color=(1,.52,.11)
glow_data.shadow_soft_size=.046
glow=bpy.data.objects.new("Projection light",glow_data)
scene.collection.objects.link(glow)
glow.location=xyz((ox,oy-18,119))
feedback=signal.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"]

def illuminate(f):
    # The circuit latches at full travel. It stays lit after release.
    on=ease(f,63,67)-ease(f,158,170)
    height=ease(f,64,91)-ease(f,151,172)
    flash=ease(f,64,74)-ease(f,74,89)
    key(glow_data,f,"energy",(.88*on+1.15*flash))
    key(feedback,f,"default_value",.02+18*on+5*flash)
    phase=math.tau*(f-83)/66
    place(projected,f,(ox-5*height,oy,69+height*(172+8*math.sin(phase))))
    key(projected,f,"rotation_euler",(.10+.08*math.sin(phase),.14*math.sin(phase+.3),
                                      -.34+1.95*(1-height)+.34*math.sin(.8*phase)))
    size=.002+.998*height+.145*flash
    key(projected,f,"scale",(size,)*3)
    for i,mo in enumerate(motes):
        u=((f-63)/66+i/12)%1
        radius=23+67*math.sin(u*math.pi*.69)
        x=ox+(-1 if i%2 else 1)*radius*(.86+.15*math.sin(i*42))
        place(mo,f,(x,oy+math.cos(11*i)*26,77+211*u))
        pulse=max(.00001,on*math.sin(math.pi*u)**1.35*(.77+.23*math.cos(11*u+2*i)))
        key(mo,f,"scale",(pulse,)*3)


def ease(f,a,b):
    u = min(1,max(0,(f-a)/(b-a)))
    return u*u*(3-2*u)


def key(o, f, attribute, value):
    setattr(o, attribute, value)
    o.keyframe_insert(data_path=attribute, frame=f)


def place(o, f, mm):
    key(o,f,"location",xyz(mm))


def arm(f, a, wrist, guide, lengths, links, pivots):
    # Project a guide beside the ribs onto the circle of valid elbow positions.
    axis = wrist-a
    l1,l2 = lengths
    d = axis.length
    assert abs(l1-l2) < d < l1+l2
    n = axis.normalized()
    u = (l1*l1-l2*l2+d*d)/(2*d)
    center = a+n*u
    offset = guide-center
    normal = offset-n*offset.dot(n)
    assert normal.length > 1
    elbow = center+normal.normalized()*math.sqrt(l1*l1-u*u)
    assert elbow.z > 23
    for ob, p in zip(pivots,(a,elbow,wrist)):
        place(ob,f,p)
    for link, p, q in ((links[0],a,elbow),(links[1],elbow,wrist)):
        place(link,f,p)
        link.rotation_mode = "QUATERNION"
        rotation = (q-p).to_track_quat("Z","Y")
        if link.rotation_quaternion.dot(rotation)<0:
            rotation.negate()
        key(link,f,"rotation_quaternion",rotation)
    return elbow


def act(f):
    illuminate(f)
    lead=ease(f,6,21)-ease(f,139,163)
    look_up=ease(f,70,95)-ease(f,137,156)
    blink=max(ease(f,i,i+3)-ease(f,i+3,i+6) for i in [9,68,124,159])
    lean=ease(f,13,48)-ease(f,87,123)
    # The finger and cap have separate tracks. The cap only moves under load.
    load=ease(f,56,64)-ease(f,75,84)
    depression=travel*load
    place(cap,f,(cap_x,cap_y,top-depression))
    base=V((304,85,-8))
    turn=Euler((.056*lean,.083*lean-.04*look_up,.11*lead))
    torso=turn.to_matrix()
    place(body,f,base)
    key(body,f,"rotation_euler",turn)
    place(head,f,(12*lead,0,261+2*math.sin(math.tau*f/90)-9*lead+19*look_up-3*load))
    key(head,f,"rotation_euler",(.115*lead-.165*look_up,-.045*lead+.11*look_up,.31*lead+.08*look_up))
    place(eyes,f,(4+12*lead,0,2-12*lead+17*look_up))
    for lens in lenses:
        key(lens,f,"scale",xyz((12+2*look_up,5,(21+3*look_up)*(1-.9*blink))))
    arm(f,base+torso@V((-88,-22,132)),V((185,-56,34)),V((191,44,37)),
        (89,100),(rest_upper,rest_lower),rest_joints)

    reach=ease(f,17,45)-ease(f,94,123)
    pose=ease(f,17,42)-ease(f,95,121)
    rise=ease(f,13,39)-ease(f,98,128)
    descent=ease(f,47,56)-ease(f,84,93)
    pitch=.52
    palm_turn=Euler((-math.pi/2,pitch*pose,-math.pi/2*(1-pose)))
    basis=palm_turn.to_matrix()
    end_basis=Euler((-math.pi/2,pitch,0)).to_matrix()
    # The pressing pad faces straight down at the end of the approach.
    end_center=V((-2,12,0))
    end_wrist=V((cap_x,cap_y,top+24))-end_basis@(end_center+V((55,0,0)))
    wrist=V((423,-56,34)).lerp(end_wrist,reach)
    wrist.z=34+(end_wrist.z-34+28)*rise-28*descent-depression
    wrist.y-=21*math.sin(math.pi*reach)
    shoulder=base+torso@V((88,-22,132+8*rise))
    guide=V((417,44,37)).lerp(V((484,22,47)),rise)
    arm(f,shoulder,wrist,guide,(89,100),(upper,lower),joints)
    place(hand,f,wrist+basis@V((55,0,0)))
    key(hand,f,"rotation_euler",palm_turn)
    place(center_pad,f,V((-10,11.9505,0)).lerp(end_center,pose))
    key(center_pad,f,"rotation_euler",(0,0,.95+pose*(math.pi/2-pitch-.95)))
    for i,pad in enumerate(pads):
        place(pad,f,(-10-9*pose,11.403-7*pose,(2*i-1)*(19+pose)))
        key(pad,f,"rotation_euler",(0,0,.95+.77*pose))
    place(thumb,f,(-26-5*pose,7.5-8*pose,-39-.7*pose))
    key(thumb,f,"rotation_euler",(0,0,math.pi/2-.40*pose))
    if f==0:
        for src,dst in zip(active,planted):
            dst.location=src.location
            dst.rotation_euler=src.rotation_euler


for frame in range(180):
    act(frame)
for frame,note in [(0,"Ready"),(13,"Lift hand"),(45,"Aim"),(56,"Touch"),(64,"On"),
                   (75,"Spring return"),(84,"Release"),(95,"Look up"),(151,"Fade"),(172,"Rest")]:
    scene.timeline_markers.new(note, frame=frame)


# Read the animated objects back from the evaluated scene, in metres.
with (dest/"contact.csv").open("w", encoding="utf-8", newline="") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow("frame hand_x hand_y hand_z prop_x prop_y prop_z visibility".split())
    for frame in range(180):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        points = [o.evaluated_get(graph).matrix_world.translation.copy() for o in (hand_tip,cap_tip)]
        writer.writerow([frame, *(f"{v:.7f}" for p in points for v in p), "tracked"])

scene.frame_set(0)
scene.render.filepath = "//frames/"
bpy.ops.wm.save_as_mainfile(filepath=str(dest/"star-switch.blend"), compress=True)
if args.animate:
    bpy.ops.render.render(animation=True)
else:
    for frame in args.frames or []:
        scene.frame_set(frame)
        scene.render.filepath = str(dest/f"{frame:04}.png")
        bpy.ops.render.render(write_still=True)

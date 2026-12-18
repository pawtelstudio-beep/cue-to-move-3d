"""Build Night Shift in a fresh Blender background session. See the project README."""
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
parser.add_argument("--take", choices=["fixed", "slip"], default="fixed")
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
scene.render.resolution_x, scene.render.resolution_y = 960, 540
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
tea = mat("Black tea", "4b2111", .13)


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
cam.location = xyz((480,-2300,640))
aim(cam, (480,0,191))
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
for x in [490,735]:
    brick("Frame", (x,389,305), (21,40,590), 5, dark)
blob("Moon", (829,502,287), (39,9,39), gold)
rng = random.Random(391)
for i in range(29):
    x,z = rng.randrange(508,970),rng.randrange(166,366)
    if math.hypot(x-829,z-287)>49:
        star("Star",x,509,z,rng.choice([1,2,3,5]),gold)
for x in range(507,1020,56):
    h = rng.randrange(85,167)
    brick("House",(x,479,h/2),(57,18,h),2,blue)
    for z in range(52,h-9,24):
        for dx in (-16,0,16):
            if rng.random()<.30:
                brick("Window",(x+dx,469,z),(6,3,9),1,gold)
lathe("Pot", [(1,0),(35,0),(45,60),(38,60),(33,48),(1,48)], coral, center=(877,348,49))
for i,(x,y,z) in enumerate([(796,333,158),(849,346,208),(935,368,201),(950,321,135),(887,304,170)]):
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
lathe("Coaster",[(1,0),(78,0),(78,4),(76,6),(1,6)],brass,center=(690,0,0))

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
# Each marker follows its own rigid part, even if the part is reposed.
# The fingertip is 24 mm from the center of the 48 mm pad.
hand_tip = empty("Pad contact",center_pad,(24,0,0))

cup = empty("Cup")
lathe("Glaze",[(0,-46),(43,-46),(48,-45),(53,-41),(55,-34),(56,48),(55,50),
                (52,51),(50,50),(49,47),(48,-33),(45,-38),(0,-38)],coral,cup,(101,0,0))
lathe("Tea",[(49,43),(48,42),(0,42)],tea,cup,(101,0,0))
# Outer midpoint of a semicircular handle. The middle pad touches its left edge.
handle = [(54,0,-32)]
for i in range(49):
    t = math.pi*i/48
    handle.append((36-25*math.sin(t),0,-32*math.cos(t)))
handle.append((54,0,32))
handle_part = tube("Handle",handle,11,coral,cup)
star("Cup star",101,-56,2,22,shell,cup)
star("Small star",123,-52,21,6,shell,cup)
# The outer edge at the handle's midpoint is at its local origin.
cup_tip = empty("Handle contact",handle_part)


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
    reach = ease(f,19,45)-ease(f,153,176)
    wrap = ease(f,45,50)-ease(f,146,152)
    lift = ease(f,55,87)-ease(f,109,139)
    lead = ease(f,8,24)-ease(f,147,174)
    savor = ease(f,86,92)-ease(f,102,108)
    blink = max(ease(f,i,i+3)-ease(f,i+3,i+6) for i in [12,128,168])
    # Shift weight around the base. Both shoulders follow the same torso.
    lean = ease(f,15,44)-ease(f,150,174)-.62*(ease(f,55,89)-ease(f,108,140))
    base = V((304,85,-8))
    turn = Euler((.06*lean,.075*lean,.08*lean))
    torso = turn.to_matrix()
    place(body,f,base)
    key(body,f,"rotation_euler",turn)
    place(head,f,(12*lead,0,261+2*math.sin(math.tau*f/90)-7*lead+8*lift))
    key(head,f,"rotation_euler",(.055*lead-.07*lift,.045*savor-.035*lean,.29*lead-.08*lean))
    place(eyes,f,(4+13*lead,0,2-12*lead+9*lift))
    for lens in lenses:
        key(lens,f,"scale",xyz((12,5,21-18*max(blink,savor))))
    # Keep the far hand supported as the opposite shoulder carries the cup.
    arm(f,base+torso@V((-88,-22,132)),V((185,-56,34)),V((191,44,37)),
        (89,100),(rest_upper,rest_lower),rest_joints)
    move = V((-32*lift-2*math.sin(math.pi*lift),-30*lift,88*lift))
    rest = V((589,0,52))
    # Lift the fingers off the desk before turning the palm toward the handle.
    roll = ease(f,19,39)-ease(f,156,175)
    free = 1-roll
    arc = math.sin(math.pi*reach)
    palm_turn = Euler((-math.pi/2*free,-.09*arc,-math.pi/2*(1-reach)))
    bend = Euler((0,-.34*lift-.055*reach,-.105*reach))
    hand_basis = palm_turn.to_matrix()
    wrist_offset = hand_basis@(V((-25,0,0))+bend.to_matrix()@V((-30,0,0)))
    wrist_path = V((423,-56,34)).lerp(rest+V((-55,0,0)),reach)
    off_desk = ease(f,15,25)-ease(f,153,179)
    wrist_path.z += 19*arc+23*(off_desk-reach)
    target = wrist_path+hand_basis@V((55,0,0))+move
    wrist = target+wrist_offset
    shoulder = base+torso@V((88,-22,132+9*lift))
    guide = V((417,44,37)).lerp(V((440,24,32)),reach)+V((-12*lift,-38*lift,60*lift))
    elbow = arm(f,shoulder,wrist,guide,(89,100),(upper,lower),joints)
    assert elbow.x > shoulder.x and wrist.x > elbow.x
    place(hand,f,target)
    key(hand,f,"rotation_euler",palm_turn)
    key(knuckles,f,"rotation_euler",bend)
    center_pos = V((-24+14*free,11.9505*free,0))
    center_angle = .95*free
    place(center_pad,f,center_pos)
    key(center_pad,f,"rotation_euler",(0,0,center_angle))
    for i, pad in enumerate(pads):
        place(pad,f,(-24+21*wrap+14*free,-23+4*wrap+34.403*free,(2*i-1)*(23-5*wrap-4*free)))
        key(pad,f,"rotation_euler",(0,0,.95*free))
    # Let the near pads clear the thumb before bringing it behind the handle.
    oppose = ease(f,28,40)-ease(f,155,167)
    place(thumb,f,(-21+14*wrap-5*free,24-4*wrap-16.5*free,-39+27*oppose+9*wrap))
    key(thumb,f,"rotation_euler",(0,0,math.pi/2*free))
    # Freeze the reflected copy of the exact opening pose on the desktop.
    if f == 0:
        for src, dst in zip(active,planted):
            dst.location = src.location
            dst.rotation_euler = src.rotation_euler
    # A single controlled motion error for the comparison take.
    drift = 44*(ease(f,56,70)-ease(f,70,84)) if args.take=="slip" else 0
    place(cup,f,rest+move+V((drift,0,0)))


for frame in range(180):
    act(frame)
for frame, note in [(0,"Rest"),(15,"Raise hand"),(20,"Turn wrist"),(40,"Ready"),(45,"Contact"),(50,"Grip"),(55,"Lift"),(70,"Inspect"),
                    (92,"Pause"),(139,"Land"),(146,"Release"),(177,"Rest")]:
    scene.timeline_markers.new(note, frame=frame)

# Read the animated objects back from the evaluated scene, in metres.
with (dest/"contact.csv").open("w", encoding="utf-8", newline="") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow("frame hand_x hand_y hand_z prop_x prop_y prop_z visibility".split())
    for frame in range(180):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        points = [o.evaluated_get(graph).matrix_world.translation.copy() for o in (hand_tip,cup_tip)]
        writer.writerow([frame, *(f"{v:.7f}" for p in points for v in p), "tracked"])

scene.frame_set(0)
scene.render.filepath = "//frames/"
bpy.ops.wm.save_as_mainfile(filepath=str(dest/"night-shift.blend"), compress=True)
if args.animate:
    bpy.ops.render.render(animation=True)
else:
    for frame in args.frames or []:
        scene.frame_set(frame)
        scene.render.filepath = str(dest/f"{frame:04}.png")
        bpy.ops.render.render(write_still=True)

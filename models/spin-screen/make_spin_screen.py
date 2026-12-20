"""
Spin Screen - a big (not huge) screen on a stand with a small spin button.

Builds the model in Blender, saves spin_screen.blend, exports spin_screen.fbx
(for Roblox Studio's 3D Importer) and renders preview pictures.

Run it with Blender:
    blender --background --python make_spin_screen.py
or with the bpy module:
    python3 make_spin_screen.py

Everything is designed in studs on a 1-stud grid; 1 stud = 0.28 m.
Origin is at the ground, in the middle of the base. Front faces -Y.
"""

import math
import os
import sys

import bpy  # must come before bmesh when run as a module
import bmesh
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(HERE, "textures")
PREVIEW_DIR = os.path.join(HERE, "preview")
STUD = 0.28          # metres per stud
CELL = 1.0           # one stud bump per 1x1 stud cell
BEVEL = 0.05         # studs
TEX_PX = 128         # pixels per stud cell

# ---------------------------------------------------------------- colours
def srgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

COLORS = {
    "Body":     srgb("#2E3C9E"),   # bright royal blue
    "BodyDark": srgb("#1D245E"),   # base plinth
    "Trim":     srgb("#FFC21F"),   # bold yellow edges
    "Metal":    srgb("#E9ECF5"),   # button ring
}
GLOWS = {
    "Screen": (srgb("#050A1C"), srgb("#2A7BFF"), 0.12),   # base colour, glow colour, strength
    "Bulb":   (srgb("#FFF3C4"), srgb("#FFE48A"), 6.0),
    "Button": (srgb("#E0101E"), srgb("#FF1020"), 0.9),
}

# ---------------------------------------------------------------- reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0


# ---------------------------------------------------------------- stud texture
def to_srgb(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)


def to_lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, np.power((c + 0.055) / 1.055, 2.4))


def stud_maps(n=TEX_PX):
    """Height, shade and normal maps for one 1x1 cell with one raised square stud."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    u = (x + 0.5) / n - 0.5          # -0.5..0.5, +u = right
    v = 0.5 - (y + 0.5) / n          # +v = up (image row 0 is the top)
    half, rad, edge = 0.29, 0.09, 0.05   # stud is 0.58 of the cell, rounded corners
    qx, qy = np.abs(u) - (half - rad), np.abs(v) - (half - rad)
    sd = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad
    h = np.clip(-sd / edge, 0, 1)
    h = h * h * (3 - 2 * h)          # smooth shoulder
    gy, gx = np.gradient(h)
    gx, gy = gx * n * edge, -gy * n * edge
    # light comes from the top-right: top/right shoulders light, bottom/left dark
    light = np.array([0.7071, 0.7071])
    slope = -(gx * light[0] + gy * light[1])
    shade = 1.0 + 0.30 * np.clip(slope, 0, None) - 0.38 * np.clip(-slope, 0, None)
    # soft drop shadow along the left and bottom outside the stud
    sh_sd = np.hypot(np.maximum(np.abs(u + 0.035) - (half - rad), 0),
                     np.maximum(np.abs(v + 0.035) - (half - rad), 0)) - rad
    drop = np.clip(1 - sh_sd / 0.05, 0, 1) * (h < 0.02)
    shade *= 1 - 0.16 * drop
    shade *= 1 + 0.05 * h            # stud tops a touch lighter
    nx, ny = -gx * 0.6, -gy * 0.6
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.dstack([nx / ln, ny / ln, nz / ln]) * 0.5 + 0.5
    return h, shade, normal


def save_png(path, rgb):
    n = rgb.shape[0]
    img = bpy.data.images.new(os.path.basename(path), n, n, alpha=True)
    px = np.ones((n, n, 4), dtype=np.float32)
    px[..., :3] = rgb[::-1]          # Blender images start at the bottom row
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


os.makedirs(TEX_DIR, exist_ok=True)
_h, SHADE, NORMAL = stud_maps()
normal_img = save_png(os.path.join(TEX_DIR, "studs_normal.png"), NORMAL)
normal_img.colorspace_settings.name = "Non-Color"
stud_overlay = np.dstack([to_srgb(0.5 * SHADE)] * 3)      # grey overlay, like VYRON's UI stud picture
save_png(os.path.join(TEX_DIR, "studs_overlay.png"), stud_overlay)


# ---------------------------------------------------------------- materials
def studded_material(name, color):
    """Colour x stud shading baked into one image, plus the shared normal map."""
    lin = to_lin(color)
    rgb = to_srgb(lin[None, None, :] * SHADE[..., None])
    img = save_png(os.path.join(TEX_DIR, f"{name.lower()}_studs.png"), rgb)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.45
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = (-500, 250)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    ntex = nt.nodes.new("ShaderNodeTexImage")
    ntex.image = normal_img
    ntex.location = (-500, -150)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (-200, -150)
    nmap.inputs["Strength"].default_value = 0.8
    nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (*lin, 1)
    return mat


def plain_material(name, color, rough=0.35, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*to_lin(color), 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    mat.diffuse_color = (*to_lin(color), 1)
    return mat


def glow_material(name, base, glow, strength):
    mat = plain_material(name, base, rough=0.2)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Emission Color"].default_value = (*to_lin(glow), 1)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


MAT = {k: studded_material(k, c) for k, c in COLORS.items() if k != "Metal"}
MAT["Metal"] = plain_material("Metal", COLORS["Metal"], rough=0.25, metallic=0.6)
MAT["TrimPlain"] = plain_material("TrimPlain", COLORS["Trim"], rough=0.4)
for k, (b, g, s) in GLOWS.items():
    MAT[k] = glow_material(k + "_Glow", b, g, s)


# ---------------------------------------------------------------- geometry helpers
def add_box(bm, x0, x1, y0, y1, z0, z1):
    verts = [bm.verts.new(Vector((x, y, z))) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    idx = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    for f in idx:
        bm.faces.new([verts[i] for i in f])


def add_wedge_x(bm, x0, x1, pts):
    """Prism along X with the given (y, z) outline (counter-clockwise seen from +X)."""
    a = [bm.verts.new(Vector((x0, y, z))) for y, z in pts]
    b = [bm.verts.new(Vector((x1, y, z))) for y, z in pts]
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    k = len(pts)
    for i in range(k):
        j = (i + 1) % k
        bm.faces.new([a[i], a[j], b[j], b[i]])


def add_prism_y(bm, x_z_pts, y0, y1):
    """Prism along Y from an (x, z) outline."""
    a = [bm.verts.new(Vector((x, y0, z))) for x, z in x_z_pts]
    b = [bm.verts.new(Vector((x, y1, z))) for x, z in x_z_pts]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    k = len(x_z_pts)
    for i in range(k):
        j = (i + 1) % k
        bm.faces.new([a[j], a[i], b[i], b[j]])


def add_cyl(bm, sides, radius, depth, matrix):
    """8-sided (or n-sided) cylinder standing on z=0 in local space, flat side to the front."""
    rot = math.pi / sides
    ring0, ring1 = [], []
    for i in range(sides):
        t = 2 * math.pi * i / sides + rot - math.pi / 2
        p = Vector((radius * math.cos(t), radius * math.sin(t), 0))
        ring0.append(bm.verts.new(matrix @ p))
        ring1.append(bm.verts.new(matrix @ (p + Vector((0, 0, depth)))))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new([ring0[i], ring0[j], ring1[j], ring1[i]])


def stud_uvs(mesh, studded):
    """UVs per face from the face's real size: whole studs, same size everywhere.
    Faces too small for whole studs map onto the flat gap of the texture."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        if abs(n.z) > 0.9:
            ua = Vector((1, 0, 0))
        else:
            ua = Vector((0, 0, 1)).cross(n).normalized()
        va = n.cross(ua).normalized()
        us = [l.vert.co.dot(ua) / STUD for l in f.loops]
        vs = [l.vert.co.dot(va) / STUD for l in f.loops]
        su, sv = max(us) - min(us), max(vs) - min(vs)
        if not studded or su < 0.8 * CELL or sv < 0.8 * CELL:
            for l in f.loops:
                l[uv].uv = (0.04, 0.04)          # flat gap corner of the tile
            continue
        cu, cv = (max(us) + min(us)) / 2, (max(vs) + min(vs)) / 2
        nu, nv = max(1, round(su / CELL)), max(1, round(sv / CELL))
        for l, a, b in zip(f.loops, us, vs):
            l[uv].uv = ((a - cu) / CELL + nu / 2, (b - cv) / CELL + nv / 2)
    bm.to_mesh(mesh)
    bm.free()


ROOT = bpy.data.objects.new("SpinScreen", None)
ROOT.empty_display_type = "PLAIN_AXES"
ROOT.empty_display_size = 1.0
scene.collection.children.link(model_col := bpy.data.collections.new("SpinScreen"))
model_col.objects.link(ROOT)


def make_part(name, mat_key, build, bevel=True, origin=None):
    """Build in studs, scale to metres, bevel, UV, give one material."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    build(bm)
    bmesh.ops.scale(bm, vec=(STUD, STUD, STUD), verts=bm.verts)
    if origin is not None:
        bmesh.ops.translate(bm, vec=-Vector(origin) * STUD, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    model_col.objects.link(ob)
    if origin is not None:
        ob.location = Vector(origin) * STUD
    if bevel:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width = BEVEL * STUD
        mod.segments = 1
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(30)
        dg = bpy.context.evaluated_depsgraph_get()
        new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        ob.modifiers.clear()
        old = ob.data
        ob.data = new
        bpy.data.meshes.remove(old)
        new.name = name
    mat = MAT[mat_key]
    ob.data.materials.append(mat)
    stud_uvs(ob.data, studded=mat_key in COLORS and mat_key != "Metal")
    for p in ob.data.polygons:
        p.use_smooth = False
    ob.parent = ROOT
    return ob


# ---------------------------------------------------------------- the model (studs)
# Base plinth, wider than everything on it
make_part("Base", "BodyDark", lambda bm: add_box(bm, -7, 7, -4, 2, 0, 1))

# Corner blocks that step outward, bold yellow
def corners(bm):
    for x0 in (-7.5, 5.5):
        for y0 in (-4.5, 0.5):
            add_box(bm, x0, x0 + 2, y0, y0 + 2, 0, 2)
make_part("BaseCorners", "Trim", corners)

# Two chunky posts holding the screen
def posts(bm):
    add_box(bm, -5, -3, 0, 2, 1, 5)
    add_box(bm, 3, 5, 0, 2, 1, 5)
make_part("Posts", "Body", posts)

# Screen housing (back box)
make_part("Housing", "Body", lambda bm: add_box(bm, -6, 6, 0, 2, 5, 13))

# Yellow frame around the screen, sticking out in front
def bezel(bm):
    add_box(bm, -6, 6, -0.5, 0, 12, 13)    # top
    add_box(bm, -6, 6, -0.5, 0, 5, 6)      # bottom
    add_box(bm, -6, -5, -0.5, 0, 6, 12)    # left
    add_box(bm, 5, 6, -0.5, 0, 6, 12)      # right
make_part("Bezel", "Trim", bezel)

# The screen itself: one flat glowing face (10 x 6 studs), no studs on it
make_part("Screen", "Screen", lambda bm: add_box(bm, -5, 5, -0.1, 0, 6, 12), bevel=False)

# Little pointers top and bottom in the middle that mark the winner
def pointers(bm):
    add_prism_y(bm, [(-0.45, 12), (0.45, 12), (0, 11.35)], -0.45, -0.1)
    add_prism_y(bm, [(-0.45, 6), (0, 6.65), (0.45, 6)], -0.45, -0.1)
make_part("Pointers", "TrimPlain", pointers)

# Top cap, overhanging the frame
make_part("TopCap", "Body", lambda bm: add_box(bm, -7, 7, -1, 2, 13, 15))

# A row of glowing bulbs on the front of the top cap
def bulbs(bm):
    rx = Matrix.Rotation(math.radians(90), 4, "X")
    for i in range(7):
        x = -6 + 2 * i
        add_cyl(bm, 8, 0.32, 0.25, Matrix.Translation((x, -1.0, 14)) @ rx)
make_part("Bulbs", "Bulb", bulbs, bevel=False)

# Control desk in front, between the posts, with a sloped top
make_part("Console", "Body", lambda bm: add_box(bm, -2, 2, -3, 0, 1, 3))
make_part("ConsoleTop", "Trim", lambda bm: add_wedge_x(bm, -2, 2, [(-3, 3), (0, 3), (0, 4)]))

# The small spin button on the slope (origin at the button's base for a press animation)
slope = math.atan2(1, 3)
n = Vector((0, -math.sin(slope), math.cos(slope)))
center = Vector((0, -1.5, 3.5))
tilt = Matrix.Rotation(slope, 4, "X")
make_part("SpinButtonRing", "Metal",
          lambda bm: add_cyl(bm, 8, 0.9, 0.2, Matrix.Translation(center) @ tilt), bevel=True)
btn_base = center + n * 0.2
make_part("SpinButton", "Button",
          lambda bm: add_cyl(bm, 8, 0.6, 0.35, Matrix.Translation(btn_base) @ tilt),
          bevel=True, origin=btn_base)

for ob in model_col.objects:
    if ob.type == "MESH":
        ob.data.validate()


# ---------------------------------------------------------------- preview scene (not exported)
prev_col = bpy.data.collections.new("Preview (not exported)")
scene.collection.children.link(prev_col)

ground_mat = studded_material("Grass", srgb("#55B33B"))
gme = bpy.data.meshes.new("Ground")
gbm = bmesh.new()
add_box(gbm, -20, 20, -20, 20, -0.4, 0)
bmesh.ops.scale(gbm, vec=(STUD, STUD, STUD), verts=gbm.verts)
gbm.to_mesh(gme)
gbm.free()
ground = bpy.data.objects.new("Ground", gme)
ground.data.materials.append(ground_mat)
stud_uvs(gme, True)
prev_col.objects.link(ground)

world = bpy.data.worlds.new("Sky")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (*to_lin(srgb("#9CC9FF")), 1)
bg.inputs["Strength"].default_value = 0.9
scene.world = world

sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.2
sun.data.angle = math.radians(8)
sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
prev_col.objects.link(sun)

cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
cam.data.lens = 50
prev_col.objects.link(cam)
scene.camera = cam


def look_at(ob, eye, target):
    ob.location = eye
    d = Vector(target) - Vector(eye)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = int(os.environ.get("SPIN_SAMPLES", "96"))
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 960
scene.render.film_transparent = False
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 90
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"

# ---------------------------------------------------------------- save, export, render
blend_path = os.path.join(HERE, "spin_screen.blend")
fbx_path = os.path.join(HERE, "spin_screen.fbx")

for ob in bpy.data.objects:
    ob.select_set(ob.name in model_col.objects)
bpy.context.view_layer.objects.active = ROOT
bpy.ops.export_scene.fbx(
    filepath=fbx_path, use_selection=True, object_types={"EMPTY", "MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
    use_mesh_modifiers=True, mesh_smooth_type="FACE", path_mode="COPY", embed_textures=True,
    bake_anim=False,
)

look_at(cam, Vector((13, -34, 14)) * STUD, Vector((0, 0, 7.4)) * STUD)

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)

if "--no-render" not in sys.argv:
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    shots = {
        "front_angle": ((13, -34, 14), (0, 0, 7.4), 50),
        "front": ((0, -38, 8), (0, 0, 7.6), 50),
        "side": ((-34, -14, 9), (0, -0.5, 7.2), 50),
        "button_closeup": ((4, -12, 9.5), (0, -1.5, 3.6), 50),
    }
    for name, (eye, tgt, lens) in shots.items():
        cam.data.lens = lens
        look_at(cam, Vector(eye) * STUD, Vector(tgt) * STUD)
        scene.render.filepath = os.path.join(PREVIEW_DIR, name + ".jpg")
        bpy.ops.render.render(write_still=True)
    # leave the saved camera on the nice angle
    cam.data.lens = 50
    look_at(cam, Vector((13, -34, 14)) * STUD, Vector((0, 0, 7.4)) * STUD)

print("done:", blend_path, fbx_path)

"""Save a finished scene for the project folder, with all pictures linked relative to the file:
python pack.py scene.blend out.blend textures_dir corridor_dir"""
import bpy, sys, os
src, out, tex, cor = (os.path.abspath(q) for q in sys.argv[1:5])
os.makedirs(cor, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
s = bpy.context.scene.render.image_settings
missing = []
for i in list(bpy.data.images):
    if i.source != 'FILE' or not i.filepath:
        continue
    p = bpy.path.abspath(i.filepath); n = os.path.basename(p)
    if n.startswith('c_'):                               # the baked corridor, at half size
        q = os.path.join(cor, n)
        if not os.path.exists(q):
            j = bpy.data.images.load(p); j.scale(2048, 2048)
            s.file_format = 'OPEN_EXR' if n.endswith('exr') else 'PNG'; s.color_mode = 'RGB'
            if n.endswith('exr'):
                s.color_depth, s.exr_codec = '16', 'DWAA'
            else:
                s.color_depth, s.compression = '8', 90
            j.save(filepath=q) if not n.endswith('exr') else j.save_render(q)
            bpy.data.images.remove(j)
    else:
        q = os.path.join(tex, n)
        if not os.path.exists(q):                         # fire and smoke are shared by both guns
            q = os.path.join(os.path.dirname(tex), 'Effects', n)
    if not os.path.exists(q):
        missing.append(n); continue
    i.filepath = q
s.file_format, s.color_mode = 'PNG', 'RGB'
bpy.context.scene.render.filepath = '//render/'
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
bad = [i.filepath for i in bpy.data.images if i.source == 'FILE' and i.filepath and not i.filepath.startswith('//')]
print('packed', os.path.basename(out), f'{os.path.getsize(out) / 1e6:.1f} MB', 'missing:', missing, 'absolute:', bad)

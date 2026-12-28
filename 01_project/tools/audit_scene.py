"""Read-only inspection of the relocated scene. Optional in-memory rebakes and rerender."""
import argparse
import json
import sys
import platform
from pathlib import Path
import bpy

root = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument('--rebake', choices=['main', 'light', 'braced', 'isolated', 'no_snow_loft'])
parser.add_argument('--render', type=Path, help='Write a new PNG for the inspection frame.')
args = parser.parse_args()
if args.rebake and args.render:
    parser.error("Compare the cached file and rebakes separately.")
bpy.ops.wm.open_mainfile(filepath=str(root / '01_project/H07.blend'),
                         load_ui=False, use_scripts=False)
scene = bpy.context.scene
objects = bpy.data.objects
world = scene.rigidbody_world
pc = world.point_cache
print('ENV', platform.system(), platform.machine(), platform.python_version(), 'bpy', bpy.app.version_string)
print('SCENE', len(scene.objects), 'objects;', len(bpy.data.materials), 'materials;', len(bpy.data.meshes), 'meshes')
paths = [p for p in bpy.utils.blend_paths(absolute=False) if p]
assert not paths and not bpy.data.libraries, paths
assert not any(t.source == 'FILE' and t.filepath and not t.packed_file for t in bpy.data.images)
assert not bpy.data.texts and not bpy.data.sounds
assert scene.camera.name == 'Dolly' and scene.camera.animation_data.action
assert scene.unit_settings.system == 'METRIC' and scene.unit_settings.scale_length == 1
assert scene.render.filepath.replace(chr(92),'/') == '//../04_render/wide/H07_'
assert (scene.frame_start, scene.frame_end, scene.render.fps, scene.render.fps_base) == (1,96,24,1)
assert (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage) == (1280,720,100)
assert (scene.render.engine,scene.cycles.samples,scene.render.image_settings.file_format,
        scene.render.image_settings.color_depth,scene.render.image_settings.color_mode)==('CYCLES',64,'PNG','16','RGB')
assert not scene.cycles.use_adaptive_sampling and scene.cycles.use_denoising
assert pc.is_baked and not pc.use_disk_cache and (pc.frame_start, pc.frame_end)==(1,96)
print('PROJECT relative output; external files=0; baked=1..96; 1280x720 RGB16; 24fps; Cycles samples=64')
run = args.rebake or 'main'
ref = json.loads((root / '03_cache' / (('main' if run in ('isolated','no_snow_loft') else run)+'.json')).read_text())
bodies = [objects[n] for n in ref['names']]
assert len(bodies)==75 and len(world.collection.objects)==76 and len(world.constraints.objects)==15
assert all(o.rigid_body.type=='ACTIVE' and not o.rigid_body.kinematic and o.animation_data is None and not o.parent
           and o.rigid_body.collision_shape=='BOX' for o in bodies)
assert all(not o.animation_data and o.rigid_body_constraint.use_breaking for o in world.constraints.objects)
print('RIG 75 simulated bodies; 1 fixed floor; 15 breakable constraints; body animation tracks=0')
if args.rebake:
    scene.frame_set(1)
    with bpy.context.temp_override(scene=scene,point_cache=pc):
        bpy.ops.ptcache.free_bake()
    assert not pc.is_baked
    for i in range(5):
        if run=='light':
            for j in range(3):
                objects['Drift %02d.%d'%(i,j)].rigid_body.mass = .05/3
        if run=='braced':
            objects['Ridge seat %02d'%i].rigid_body_constraint.use_breaking=False
        if run=='isolated':
            # The loft still experiences gravity and its support, but nothing from above.
            objects['Loft %02d'%i].rigid_body.collision_collections = tuple(k==1 for k in range(20))
    if run=='no_snow_loft':
        # Snow collides with roof and floor, never with the loft itself.
        for obj in world.collection.objects:
            if obj.name.startswith('Loft '):
                layers = (1,)
            elif obj.name.startswith(('Drift ', 'Ice ')):
                layers = (0,)
            else:
                layers = (0,1)
            obj.rigid_body.collision_collections=tuple(k in layers for k in range(20))
    scene.frame_set(1)
    with bpy.context.temp_override(scene=scene,point_cache=pc):
        bpy.ops.ptcache.bake(bake=True)
    assert pc.is_baked
peak_xyz = peak_quat = 0.
heights=[]
for frame in range(1,97):
    scene.frame_set(frame)
    heights.append([o.matrix_world.translation.z for o in bodies[:10]])
    for obj,refpose in zip(bodies,ref['motion'][frame-1]):
        pose=obj.matrix_world
        peak_xyz=max(peak_xyz,max(abs(c-e) for c,e in zip(pose.translation,refpose[:3])))
        q=pose.to_quaternion()
        peak_quat=max(peak_quat,min(max(abs(sign*c-e) for c,e in zip(q,refpose[3:])) for sign in (1,-1)))
firsts=[next((f+1 for f,v in enumerate(heights) if round(heights[0][i]*1e5)-round(v[i]*1e5)>12000),None) for i in range(10)]
print('TEST',run if args.rebake else 'embedded','roof',firsts[:5],'loft',firsts[5:])
if not args.rebake:
    print('POSE 7200 samples; maximum component error xyz=%.8g quat=%.8g'%(peak_xyz,peak_quat))
    assert max(peak_xyz,peak_quat)<0.00001
if run=='isolated':
    assert all(firsts[:4]) and not any(firsts[5:])
elif run=='no_snow_loft':
    assert all(firsts[i] and firsts[i+5] and firsts[i]<firsts[i+5] for i in range(4))
    assert firsts[4] is None and firsts[9] is None
else:
    assert firsts == ref['first'][0]+ref['first'][1], 'Different break timing'
print('PASS',run if args.rebake else 'embedded')
if args.render:
    assert args.render.suffix.lower()=='.png' and not args.render.exists()
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use=d.type=='OPTIX'
    assert any(d.use for d in prefs.devices)
    print('DEVICE', [d.name for d in prefs.devices if d.use], flush=True)
    scene.frame_set(33)
    scene.render.filepath=str(args.render.resolve())
    bpy.ops.render.render(write_still=True)
    print('RERENDER frame 33 done')

"""Render from the embedded bake to a fresh scratch directory with OptiX."""
import argparse
from pathlib import Path
import bpy
parser=argparse.ArgumentParser()
parser.add_argument('--out',required=True,type=Path)
opt=parser.parse_args()
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(root/'H07.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
pc=scene.rigidbody_world.point_cache
assert pc.is_baked and (pc.frame_start,pc.frame_end)==(1,96)
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for d in prefs.devices:
    d.use=d.type=='OPTIX'
assert any(d.use for d in prefs.devices)
print('DEVICE',[d.name for d in prefs.devices if d.use],flush=True)
opt.out.mkdir(exist_ok=False,parents=True)
for f in range(1,97):
    scene.frame_set(f)
    scene.render.filepath=str((opt.out/('frame%04d.png'%f)).resolve())
    bpy.ops.render.render(write_still=True)
    print('FRAME',f,flush=True)
print('DONE 96')

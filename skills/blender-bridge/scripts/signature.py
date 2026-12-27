"""Fingerprint of the meshes in a SAVED copy, to notice later whether the user has changed the open scene.
blender -b saved_v2.blend --python-exit-code 1 -P signature.py -- SCENE sig.json      (then use replace_meshes.py through the bridge)"""
import bpy, numpy as np, hashlib, json, sys
def signature(scene):
    r = {}
    for o in bpy.data.scenes[scene].objects:
        if o.type == 'MESH': v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); r[o.name] = hashlib.md5(v.tobytes()).hexdigest() + str([round(x, 4) for r_ in o.matrix_world for x in r_])
    return r
if __name__ == '__main__' and '--' in sys.argv: a = sys.argv[sys.argv.index('--') + 1:]; s = signature(a[0]); json.dump(s, open(a[1], 'w')); print('SIGNATURE', len(s), 'meshes')

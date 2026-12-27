# Saves a COPY of the open Blender session; the user's open file and its path stay as they are.
# Copy this file to the working folder and fill in OUT (absolute path, new name each time).
import bpy, os
OUT = r"C:\path\to\name_v1.blend"
assert not os.path.exists(OUT), "file exists, pick the next version number"
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True)
result = {"copy": OUT, "open_file": bpy.data.filepath or "(unsaved, unchanged)"}

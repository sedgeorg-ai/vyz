"""Экспорт позы покоя ORB-17 в один меш высотой 30 см для мобильного AR."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def export(destination):
    bpy.context.scene.frame_set(1)
    source = bpy.data.collections['Character']
    graph = bpy.context.evaluated_depsgraph_get()
    copies = []
    for obj in source.objects:
        if obj.type == 'MESH':
            evaluated = obj.evaluated_get(graph)
            mesh = bpy.data.meshes.new_from_object(evaluated, depsgraph=graph)
            part = bpy.data.objects.new(obj.name, mesh)
            copies.append((part, evaluated.matrix_world.copy()))
    assert copies
    scene = bpy.data.scenes.new('Mobile robot')
    scene.unit_settings.system = 'METRIC'
    bpy.context.window.scene = scene
    for part, matrix in copies:
        scene.collection.objects.link(part)
        part.matrix_world = matrix
        part.select_set(True)
    bpy.context.view_layer.objects.active = copies[0][0]
    bpy.ops.object.join()
    robot = bpy.context.object
    robot.name = 'SM_ORB17'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    decimate = robot.modifiers.new('Simplify for mobile', 'DECIMATE')
    decimate.ratio = .56
    bpy.ops.object.modifier_apply(modifier=decimate.name)
    triangles = robot.modifiers.new('Triangulate for export', 'TRIANGULATE')
    bpy.ops.object.modifier_apply(modifier=triangles.name)
    low = [min(vertex.co[i] for vertex in robot.data.vertices) for i in range(3)]
    high = [max(vertex.co[i] for vertex in robot.data.vertices) for i in range(3)]
    base = Vector(((low[0]+high[0])/2, (low[1]+high[1])/2, low[2]))
    scale = .30 / (high[2]-low[2])
    for vertex in robot.data.vertices:
        vertex.co = (vertex.co - base) * scale
    robot.data.update()
    bpy.context.view_layer.update()
    assert abs(robot.dimensions.z - .3) < 1e-6
    assert abs(min(v.co.z for v in robot.data.vertices)) < 1e-6
    assert len(robot.data.polygons) < 20000
    materials = []
    for mat in robot.data.materials:
        node = mat.node_tree.nodes.get('Principled BSDF')
        materials.append({'name': mat.name, 'base_color_rgba': list(node.inputs['Base Color'].default_value),
                          'metallic': node.inputs['Metallic'].default_value,
                          'roughness': node.inputs['Roughness'].default_value,
                          'emission_rgba': list(node.inputs['Emission Color'].default_value),
                          'emission_strength': node.inputs['Emission Strength'].default_value})
    destination.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=str(destination), use_selection=True, object_types={'MESH'},
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
                             axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE',
                             use_triangles=True, bake_anim=False, add_leaf_bones=False)
    data = {'source': 'robot.blend', 'source_parts': len(copies), 'height_m': robot.dimensions.z,
            'triangles': len(robot.data.polygons), 'materials': materials}
    destination.with_suffix('.json').write_text(json.dumps(data, indent=2), encoding='utf8')
    print(json.dumps(data))


if __name__ == '__main__':
    export(Path(sys.argv[sys.argv.index('--')+1]).resolve())

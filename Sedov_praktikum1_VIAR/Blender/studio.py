"""Общие средства моделирования для двух сцен Blender."""
from math import radians
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent


def material(name, color, roughness=.45, metal=0, glow=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    inputs = mat.node_tree.nodes.get('Principled BSDF').inputs
    inputs['Base Color'].default_value = mat.diffuse_color
    inputs['Roughness'].default_value = roughness
    inputs['Metallic'].default_value = metal
    inputs['Emission Color'].default_value = mat.diffuse_color
    inputs['Emission Strength'].default_value = glow
    return mat


def scene_for(name):
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    scene.unit_settings.system = 'METRIC'
    scene.frame_start, scene.frame_end, scene.render.fps = 1, 81, 24
    model = bpy.data.collections.new('Character')
    scene.collection.children.link(model)
    studio = bpy.data.collections.new('Studio')
    scene.collection.children.link(studio)
    return scene, model, studio


def put(obj, collection):
    for previous in tuple(obj.users_collection):
        previous.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def solid(collection, kind, name, center, size, mat, angle=(0, 0, 0), bevel=0, sides=32):
    if kind == 'ball':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=center)
    elif kind == 'box':
        bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    elif kind == 'ring':
        bpy.ops.mesh.primitive_torus_add(location=center, major_radius=1, minor_radius=.14,
                                         major_segments=40, minor_segments=10)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=1, radius2=1 if kind == 'tube' else .16,
                                        depth=1, location=center)
    obj = put(bpy.context.object, collection)
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_euler = tuple(map(radians, angle))
    obj.data.materials.append(mat)
    if kind in {'ball', 'ring'}:
        for face in obj.data.polygons:
            face.use_smooth = True
    if bevel:
        mod = obj.modifiers.new('Edge radius', 'BEVEL')
        mod.width, mod.segments = bevel, 3
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return obj


def pivot(collection, name, point, parts):
    anchor = bpy.data.objects.new(name, None)
    collection.objects.link(anchor)
    anchor.location = point
    bpy.context.view_layer.update()
    for part in parts:
        part.parent = anchor
        part.matrix_parent_inverse = anchor.matrix_world.inverted()
    return anchor


def pose(obj, data_path, index, keys):
    for frame, value in keys:
        getattr(obj, data_path)[index] = value
        obj.keyframe_insert(data_path=data_path, index=index, frame=frame)


def look_at(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def presentation(scene, studio, profile, path, center, camera_pos, width):
    floor_material = material('Backdrop', profile[0], .8)
    solid(studio, 'box', 'Studio_Floor', (0, 0, -.11), (200, 200, .2), floor_material)
    for label, point, power, size, hue in [
        ('Softbox', (-3.5, -4.5, 6), 580, 4.0, profile[1]),
        ('Bounce', (4, -2, 3.5), 320, 3.5, profile[2]),
        ('Rim', (1.5, 4, 5.5), 780, 3, profile[3]),
    ]:
        source = bpy.data.lights.new(label, 'AREA')
        source.energy, source.shape, source.size, source.color = power, 'DISK', size, hue
        light = bpy.data.objects.new(label, source)
        studio.objects.link(light)
        light.location = point
        look_at(light, center)
    data = bpy.data.cameras.new('Portrait lens')
    camera = bpy.data.objects.new('Portrait', data)
    studio.objects.link(camera)
    camera.location = camera_pos
    look_at(camera, center)
    data.type, data.ortho_scale = 'ORTHO', width
    scene.camera = camera
    world = bpy.data.worlds.new('Soft ambient')
    world.use_nodes = True
    background = world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (.22, .26, .35, 1)
    background.inputs['Strength'].default_value = .3
    scene.world = world
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 960, 960
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = f'//{path.stem}.png'
    scene.view_settings.view_transform = 'AgX'


def save(scene, model, path, generator, marker_frame):
    parts = [obj for obj in model.objects if obj.type == 'MESH']
    names = sorted({mat.name for obj in parts for mat in obj.data.materials})
    animated = [obj.name for obj in model.objects if obj.animation_data]
    assert len(parts) >= 8 and len(names) >= 3
    assert animated and any(obj.modifiers for obj in parts)
    for frame, name in [(1, 'Rest'), (marker_frame, 'Gesture'), (81, 'Rest')]:
        scene.timeline_markers.new(name, frame=frame)
    scene.frame_set(1)
    for source in [generator, ROOT / 'studio.py']:
        bpy.data.texts.load(str(source))
    for other in tuple(bpy.data.scenes):
        if other != scene:
            bpy.data.scenes.remove(other)
    bpy.ops.object.select_all(action='DESELECT')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.region_3d.view_perspective = 'CAMERA'
                space.shading.color_type = 'MATERIAL'
            elif area.type == 'TEXT_EDITOR':
                area.spaces.active.text = bpy.data.texts[generator.name]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    summary = (f'Blender {bpy.app.version_string}\nМешей: {len(parts)}\n'
               f'Материалов: {len(names)} — {", ".join(names)}\n'
               f'Анимированы: {", ".join(animated)}\nКадры: 1–81, 24 кадр/с\n')
    path.with_suffix('.txt').write_text(summary, encoding='utf8')
    print(summary)


def still(scene, path, frame):
    scene.frame_set(frame)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)

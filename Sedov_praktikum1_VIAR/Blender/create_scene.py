"""Модели, стереокамера, анимация и экспорт для заданий 1–8."""
from math import isclose, radians, tau
from pathlib import Path
import json
import struct
import sys

import bpy
from mathutils import Vector

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parent))
from studio import look_at, material
from vr_calculations import run as calculate


def make_cube():
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
    cube = bpy.context.object
    cube.name = 'VR_Cube'
    return f'Куб {cube.name}: центр {tuple(cube.location)}, вершин {len(cube.data.vertices)}, граней {len(cube.data.polygons)}'


def shade_cube():
    cube = bpy.context.scene.objects['VR_Cube']
    mat = material('VR_Cobalt', (.068, .114, .76), .30)
    cube.data.materials.append(mat)
    return f'{mat.name}: Principled BSDF, синий Base Color, Roughness 0.30'


def make_stereo(scene):
    bpy.ops.object.camera_add(location=(4, -6, 3))
    camera = bpy.context.object
    camera.name = 'VR_Camera'
    look_at(camera, (0, 0, 1))
    camera.data.lens = 29
    camera.data.stereo.interocular_distance = .065
    camera.data.stereo.convergence_distance = (Vector((0, 0, 1))-camera.location).length
    scene.camera = camera
    scene.render.use_multiview = True
    scene.render.views_format = 'STEREO_3D'
    return f'{camera.name}: Multiview, {scene.render.views_format}, IPD {camera.data.stereo.interocular_distance:.3f} м'


def optimize_sphere(center):
    # В Blender уровень 4 у икосферы даёт 1280 треугольников.
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=center)
    sphere = bpy.context.object
    sphere.name = 'VR_Sphere_Optimized'
    before = len(sphere.data.polygons)
    decimation = sphere.modifiers.new('Reduce to one quarter', 'DECIMATE')
    decimation.ratio = .25
    bpy.ops.object.modifier_apply(modifier=decimation.name)
    after = len(sphere.data.polygons)
    sphere['before_triangles'] = before
    sphere['after_triangles'] = after
    sphere['decimate_ratio'] = .25
    sphere.data.materials.append(material('Mineral_Jade', (.11, .61, .39), .46, .18))
    assert before == 1280 and after == 320
    return f'{sphere.name}: {before} → {after} треугольников (Decimate 0.25)'


def make_tiles(scene, origin):
    tiles = bpy.data.collections.new('Tiles_5x5')
    scene.collection.children.link(tiles)
    bpy.ops.mesh.primitive_cube_add(size=1)
    source = bpy.context.object
    base = source.data
    base.name = 'Ceramic tile mesh'
    base.materials.append(material('Limestone', (.67, .53, .37), .66))
    bpy.data.objects.remove(source, do_unlink=True)
    for row in range(5):
        for column in range(5):
            tile = bpy.data.objects.new(f'Tile_{row}_{column}', base)
            tiles.objects.link(tile)
            tile.location = (origin[0] + column*2, origin[1] + row*2, .5)
    assert len(tiles.objects) == 25
    assert all(obj.data == base for obj in tiles.objects)
    return f'{len(tiles.objects)} плиток, шаг 2 м, пользователей общего меша {base.users}'


def make_sun():
    bpy.ops.object.light_add(type='SUN', location=(2, -2, 4))
    sun = bpy.context.object
    sun.name = 'VR_Sun'
    sun.rotation_euler = (radians(25), radians(-20), 0)
    sun.data.energy = 4
    sun.data.angle = radians(16)
    sun.data.color = (1, .91, .79)
    return f'{sun.name}: тип {sun.data.type}, Energy {sun.data.energy:.1f}'


def animate_cube(scene):
    scene.frame_start, scene.frame_end, scene.render.fps = 1, 60, 30
    cube = scene.objects['VR_Cube']
    for frame, angle in ((1, 0), (60, tau)):
        cube.rotation_euler.z = angle
        cube.keyframe_insert(data_path='rotation_euler', index=2, frame=frame)
    action = cube.animation_data.action
    curve = action.layers[0].strips[0].channelbags[0].fcurves[0]
    for key in curve.keyframe_points:
        key.interpolation = 'LINEAR'
    assert len(curve.keyframe_points) == 2
    scene.frame_set(60)
    assert isclose(cube.rotation_euler.z, tau, abs_tol=1e-6)
    scene.frame_set(1)
    return 'Поворот вокруг Z: 0° на кадре 1, 360° на кадре 60; 2 ключа, Linear, 30 кадр/с'


def export_glb(path):
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_active_scene=True,
                              export_cameras=True, export_lights=True, export_animations=True)
    blob = path.read_bytes()
    magic, version, length, json_length, chunk = struct.unpack_from('<4sIII4s', blob)
    assert (magic, version, length, chunk) == (b'glTF', 2, len(blob), b'JSON')
    package = json.loads(blob[20:20+json_length])
    names = {node.get('name', '') for node in package['nodes']}
    assert len([name for name in names if name.startswith('Tile_')]) == 25
    assert package.get('animations') and package.get('cameras')
    assert package['extensions']['KHR_lights_punctual']['lights'][0]['type'] == 'directional'
    size = f'{length:,}'.replace(',', ' ')
    return f'{path.name}: glTF {version}, {size} байт; анимация, камера, Sun и 25 плиток проверены'


def make_scene(name):
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    scene.unit_settings.system = 'METRIC'
    return scene


def make_floor(scene):
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.02))
    floor = bpy.context.object
    floor.name = 'Matte stage'
    floor.data.materials.append(material('Plum slate', (.19, .13, .23), .86))
    world = bpy.data.worlds.new('Lilac ambient')
    world.use_nodes = True
    background = world.node_tree.nodes['Background']
    background.inputs['Color'].default_value = (.37, .41, .66, 1)
    background.inputs['Strength'].default_value = .45
    scene.world = world


def overview(scene, path):
    bpy.ops.object.camera_add(location=(13.5, -15, 14.8))
    camera = bpy.context.object
    look_at(camera, (0, 4.7, .4))
    camera.data.type, camera.data.ortho_scale = 'ORTHO', 18.0
    scene.camera = camera
    scene.render.use_multiview = False
    scene.frame_set(10)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples, scene.cycles.use_denoising = 20, True
    scene.render.resolution_x, scene.render.resolution_y = 1280, 920
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


NAMES = (
    'Создание куба', 'Материал Principled BSDF', 'Стереокамера', 'Упрощение икосферы',
    'Сетка из общих экземпляров', 'Направленный свет', 'Анимация полного оборота', 'Экспорт GLB',
)


def build():
    scene = make_scene('VR | Ceramic test range')
    outputs = [make_cube(), shade_cube(), make_stereo(scene), optimize_sphere((3.0, .15, 1)),
               make_tiles(scene, (-4, 3.1)), make_sun(), animate_cube(scene)]
    make_floor(scene)
    outputs.append(export_glb(SOURCE.with_name('vr_scene.glb')))
    text = '\n\n'.join(f'Задание {i}. {name}\n{result}'
                       for i, (name, result) in enumerate(zip(NAMES, outputs), 1))
    results = SOURCE.with_name('vr_results.txt')
    results.write_text(text + '\n\n' + calculate() + '\n', encoding='utf8')

    for filename in (SOURCE, SOURCE.with_name('vr_calculations.py'), results):
        bpy.data.texts.load(str(filename))
    for other in tuple(bpy.data.scenes):
        if other != scene:
            bpy.data.scenes.remove(other)
    cube = scene.objects['VR_Cube']
    bpy.ops.object.select_all(action='DESELECT')
    cube.select_set(True)
    bpy.context.view_layer.objects.active = cube
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                view = area.spaces.active
                rotation = Vector((-13.5, 19.7, -14.4)).to_track_quat('-Z', 'Y')
                view.region_3d.view_perspective = 'ORTHO'
                view.region_3d.view_location = (0, 4.7, .4)
                view.region_3d.view_distance = 16
                view.region_3d.view_rotation = rotation
                view.shading.color_type = 'MATERIAL'
            elif area.type == 'TEXT_EDITOR':
                area.spaces.active.text = bpy.data.texts[SOURCE.name]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE.with_name('vr_assignment.blend')))
    print(text)
    if '--no-render' not in sys.argv:
        overview(scene, SOURCE.with_name('vr_preview.png'))


if __name__ == '__main__':
    build()

"""Сохранить снимки интерфейса с кодом и результатами из запущенного Blender."""
from inspect import getsource
from math import radians
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import create_scene as vr
from vr_calculations import CASES, choose_lod, product

OUT = ROOT / 'Снимки Blender'
OUT.mkdir(exist_ok=True)
WINDOW = bpy.context.window
WINDOW.workspace = bpy.data.workspaces['Scripting']
CHARACTERS = ['robot_view', 'robot_render', 'bunny_view', 'bunny_render']
FIRST_TASK = 9 if '--calculations' in sys.argv else 1
TASKS = CHARACTERS if '--characters' in sys.argv else [f'task_{i:02}' for i in range(FIRST_TASK, 16)] + CHARACTERS
CALCULATION_IMPORTS = {
    9: 'dist, isclose',
    10: 'radians, tan',
    11: 'cos, isclose, radians, sin',
    15: 'fsum',
}


def text_block(name, content):
    document = bpy.data.texts.get(name) or bpy.data.texts.new(name)
    document.clear()
    document.write(content)
    document.cursor_set(0)
    return document


def areas():
    screen = WINDOW.screen
    code = max((area for area in screen.areas if area.type == 'TEXT_EDITOR'), key=lambda area: area.width)
    view = next(area for area in screen.areas if area != code and area.type in {'VIEW_3D', 'IMAGE_EDITOR', 'TEXT_EDITOR'})
    console = next(area for area in screen.areas if area.type == 'CONSOLE')
    return code, view, console


def console_output(console, output):
    console.spaces.active.font_size = 15
    console.spaces.active.prompt = '>>> '
    with bpy.context.temp_override(area=console):
        bpy.ops.console.clear()
        for line in output.splitlines():
            bpy.ops.console.scrollback_append(text=line, type='OUTPUT')


def code_display(area, text, size=16):
    area.type = 'TEXT_EDITOR'
    space = area.spaces.active
    space.text = text
    space.font_size = size
    space.show_line_numbers = True
    space.show_word_wrap = True
    space.top = 0


def view_display(area, center, distance, angle=(5, 7, 5), camera=False, wire=False):
    area.type = 'VIEW_3D'
    view = area.spaces.active
    view.show_region_toolbar = view.show_region_ui = False
    view.shading.color_type = 'MATERIAL'
    view.region_3d.view_rotation = (-Vector(angle)).to_track_quat('-Z', 'Y')
    view.region_3d.view_location = center
    view.region_3d.view_distance = distance
    view.region_3d.view_perspective = 'CAMERA' if camera else 'ORTHO'
    view.region_3d.view_camera_zoom = 21
    view.overlay.show_overlays = not camera
    view.overlay.show_wireframes = wire
    view.overlay.show_floor = False
    view.overlay.show_axis_x = view.overlay.show_axis_y = False


def load_scene(path):
    with bpy.data.libraries.load(str(path)) as (available, requested):
        requested.scenes = available.scenes
    scene, = requested.scenes
    WINDOW.scene = scene
    return scene


def clear_unused(keep):
    for scene in tuple(bpy.data.scenes):
        if scene != keep:
            bpy.data.scenes.remove(scene)
    for obj in tuple(bpy.data.objects):
        if not obj.users:
            bpy.data.objects.remove(obj)
    bpy.data.orphans_purge(do_recursive=True)


def task_configuration(index, view):
    if index >= 9:
        scene = vr.make_scene(f'Task {index:02}')
        clear_unused(scene)
        title, fn = CASES[index]
        definitions = []
        if names := CALCULATION_IMPORTS.get(index):
            definitions.append(f'from math import {names}')
        if index == 11:
            definitions.append(getsource(product).strip())
        if index == 13:
            definitions.append(getsource(choose_lod).strip())
        definitions.extend((getsource(fn).strip(), f'print({fn.__name__}())'))
        source = '\n\n'.join(definitions) + '\n'
        output = fn()
        view_text = text_block(f'Result_{index:02}.txt', f'Задание {index}. {title}\n\n{output}')
        code_display(view, view_text, 22)
        view.spaces.active.show_line_numbers = False
        return title, source, output

    if index == 8:
        scene = load_scene(ROOT / 'vr_assignment.blend')
    else:
        scene = vr.make_scene(f'Task {index:02}')
    clear_unused(scene)
    title = vr.NAMES[index-1]
    center, distance = (0, 0, .95), 5.5
    if index in {2, 3, 6, 7}:
        vr.make_cube()
    if index == 1:
        fn, result = vr.make_cube, vr.make_cube()
    elif index == 2:
        fn, result = vr.shade_cube, vr.shade_cube()
    elif index == 3:
        fn, result = vr.make_stereo, vr.make_stereo(scene)
        center, distance = (1.7, -2.7, 1.5), 14
    elif index == 4:
        fn, result = vr.optimize_sphere, vr.optimize_sphere((0, 0, 1))
    elif index == 5:
        fn, result = vr.make_tiles, vr.make_tiles(scene, (0, 0))
        center, distance = (4, 4, .5), 18
    elif index == 6:
        fn, result = vr.make_sun, vr.make_sun()
        center, distance = (1, -1, 1.6), 10
    elif index == 7:
        fn, result = vr.animate_cube, vr.animate_cube(scene)
        scene.frame_set(25)
        if (timeline := next((area for area in WINDOW.screen.areas if area.type == 'INFO'), None)) is not None:
            timeline.type = 'DOPESHEET_EDITOR'
        cube = scene.objects['VR_Cube']
        bpy.context.view_layer.objects.active = cube
        cube.select_set(True)
    else:
        fn, result = vr.export_glb, (f'vr_scene.glb | glTF 2 | {(ROOT/"vr_scene.glb").stat().st_size} байт\n'
                                      'В экспорт включены анимация, камера, свет и 25 плиток')
        center, distance = (0, 4.7, .4), 18
    view_display(view, center, distance, angle=(7, -12, 10), wire=index == 4)
    return title, getsource(fn), result


def character_configuration(key, view):
    name, mode = key.split('_')
    old_scene = WINDOW.scene
    if old_scene.name.startswith(('ORB-17', 'Hazel')) and (old_scene.name.startswith('ORB-17')) == (name == 'robot'):
        scene = old_scene
    else:
        scene = load_scene(ROOT / f'{name}.blend')
    clear_unused(scene)
    if mode == 'render':
        view.type = 'IMAGE_EDITOR'
        image = bpy.data.images.load(str(ROOT/f'{name}.png'), check_existing=True)
        view.spaces.active.image = image
    else:
        scene.frame_set(41)
        view_display(view, (0, 0, 1.8), 6, camera=True)
    source = (ROOT/f'{name}.py').read_text(encoding='utf8')
    return ('Робот ORB-17' if name == 'robot' else 'Заяц',
            source[source.index('def build():'):], (ROOT/f'{name}.txt').read_text(encoding='utf8'))


def configure(key):
    code, view, console = areas()
    if key.startswith('task'):
        title, source, output = task_configuration(int(key[-2:]), view)
    else:
        title, source, output = character_configuration(key, view)
    code_display(code, text_block(key+'.py', '# '+title+'\n\n'+source),
                 21 if key.startswith('task') and int(key[-2:]) >= 9 else 16)
    console_output(console, output)
    for area in WINDOW.screen.areas:
        area.tag_redraw()


def run():
    state = {'index': 0, 'phase': 'configure'}

    def tick():
        try:
            task = TASKS[state['index']]
            if state['phase'] == 'configure':
                configure(task)
                state['phase'] = 'frame'
                return .55
            if state['phase'] == 'frame':
                if task.endswith('_render'):
                    _, view, _ = areas()
                    region = next(region for region in view.regions if region.type == 'WINDOW')
                    with bpy.context.temp_override(area=view, region=region):
                        bpy.ops.image.view_all(fit_view=True)
                    view.tag_redraw()
                state['phase'] = 'capture'
                return .55
            bpy.ops.screen.screenshot(filepath=str(OUT / (task+'.png')))
            if task.startswith('task'):
                bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(task+'.blend')))
            state['index'] += 1
            state['phase'] = 'configure'
            if state['index'] == len(TASKS):
                bpy.ops.wm.quit_blender()
                return None
            return .18
        except Exception:
            print(traceback.format_exc())
            bpy.ops.wm.quit_blender()
            return None

    bpy.context.preferences.filepaths.save_version = 0
    bpy.app.timers.register(tick, first_interval=1)


if __name__ == '__main__':
    run()

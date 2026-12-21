"""Заяц из простых примитивов. Запускать в Blender 5.3."""
from functools import partial
from math import radians
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parent))
from studio import material, pivot, pose, presentation, save, scene_for, solid, still


def build():
    scene, model, studio = scene_for('Hazel | Simple hare')
    p = partial(solid, model)
    fur = material('Hazelnut', (.39, .15, .05), .82)
    cream = material('Vanilla', (.83, .63, .37), .83)
    eyes = material('Espresso', (.021, .011, .007), .32)

    p('ball', 'Body', (0, .08, .81), (.55, .46, .65), fur)
    p('ball', 'Belly patch', (0, -.30, .80), (.37, .135, .44), cream)
    p('ball', 'Round head', (0, -.055, 1.62), (.54, .45, .44), fur)
    p('ball', 'Tail', (.415, .370, .465), (.226, .20, .21), cream)
    for side in (-1, 1):
        p('ball', 'Front paw', (side*.44, -.24, .80), (.135, .155, .31), fur,
          (16, side*17, 0))
        p('ball', 'Hind paw', (side*.39, -.195, .17), (.24, .35, .17), fur,
          (0, 0, side*13))
        p('ball', 'Eye', (side*.198, -.452, 1.70), (.064, .050, .086), eyes)
    p('taper', 'Nose', (0, -.505, 1.52), (.064, .043, .10), eyes, (-90, 0, 0),
      bevel=.016, sides=12)

    p('ball', 'Upright ear', (-.25, .014, 2.355), (.147, .120, .47), fur, (0, -11, 0))
    p('ball', 'Upright ear lining', (-.259, -.081, 2.380), (.087, .039, .365),
      cream, (0, -11, 0))
    leaning_ear = p('ball', 'Leaning ear', (.38, .032, 2.27), (.156, .128, .423),
                    fur, (0, 32, 0))
    lining = p('ball', 'Leaning ear lining', (.389, -.065, 2.289), (.098, .043, .33),
               cream, (0, 32, 0))
    ear = pivot(model, 'Ear pivot', (.185, .027, 1.99), [leaning_ear, lining])
    pose(ear, 'rotation_euler', 1, [(1, 0), (41, radians(22)), (81, 0)])

    path = SOURCE.with_suffix('.blend')
    profile = ((.13, .19, .157), (1, .92, .82), (.76, .9, 1), (1, .86, .66))
    presentation(scene, studio, profile, path, (0, .015, 1.34), (3.7, -10, 3.1), 3.35)
    save(scene, model, path, SOURCE, 41)
    if '--no-render' not in sys.argv:
        still(scene, path.with_suffix('.png'), 1)
        still(scene, SOURCE.with_name('bunny_pose.png'), 41)


if __name__ == '__main__':
    build()

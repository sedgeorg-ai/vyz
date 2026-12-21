"""Робот ORB-17 из простых примитивов. Запускать в Blender 5.3."""
from functools import partial
from math import radians
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parent))
from studio import material, pivot, pose, presentation, save, scene_for, solid, still


def build():
    scene, model, studio = scene_for('ORB-17 | Simple robot')
    p = partial(solid, model)
    orange = material('Terracotta_Enamel', (.66, .145, .049), .38, .19)
    dark = material('Basalt_Polymer', (.045, .058, .084), .53, .10)
    cyan = material('Optical_Cyan', (.16, .70, .79), .33, .06, .85)

    p('box', 'Body', (0, 0, 1.45), (1.28, .67, 1.05), orange, bevel=.09)
    p('tube', 'Neck', (0, 0, 2.02), (.16, .16, .22), dark, bevel=.025)
    p('ring', 'Chest ring', (0, -.34, 1.47), (.215, .215, .21), cyan, (90, 0, 0))
    for side in (-1, 1):
        p('box', 'Arm', (side*.83, 0, 1.47), (.28, .37, .84), dark,
          (0, -side*10, 0), bevel=.05)
        p('tube', 'Leg', (side*.33, 0, .65), (.14, .14, .64), dark, bevel=.028)
        p('box', 'Foot', (side*.33, -.09, .145), (.46, .69, .29), orange, bevel=.062)

    head_parts = [
        p('ball', 'Round head', (0, 0, 2.44), (.55, .43, .46), orange),
        p('box', 'Visor', (0, -.352, 2.45), (.69, .19, .32), dark, bevel=.077),
        p('ball', 'Left eye', (-.170, -.452, 2.47), (.065, .03, .074), cyan),
        p('ball', 'Right eye', (.170, -.452, 2.47), (.065, .03, .074), cyan),
        p('tube', 'Antenna stem', (.11, 0, 3.00), (.034, .034, .29), dark, (0, 14, 0)),
        p('ball', 'Antenna cap', (.145, 0, 3.16), (.078, .078, .078), cyan),
    ]
    head = pivot(model, 'Head pivot', (0, 0, 2.04), head_parts)
    pose(head, 'rotation_euler', 2, [(1, 0), (41, radians(29)), (81, 0)])

    path = SOURCE.with_suffix('.blend')
    profile = ((.073, .105, .122), (1, .91, .81), (.72, .85, 1), (.84, .94, 1))
    presentation(scene, studio, profile, path, (0, 0, 1.58), (4.6, -10, 3.6), 3.85)
    save(scene, model, path, SOURCE, 41)
    if '--no-render' not in sys.argv:
        still(scene, path.with_suffix('.png'), 1)
        still(scene, SOURCE.with_name('robot_pose.png'), 41)


if __name__ == '__main__':
    build()

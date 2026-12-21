"""Расчёты для заданий 9–15. Запускаются обычным Python или из Blender."""
from math import cos, dist, fsum, isclose, radians, sin, tan


def eye_positions():
    center_x, depth, height = 0.0, -2.0, 1.6
    ipd = .065
    left = center_x-ipd/2, depth, height
    right = center_x+ipd/2, depth, height
    separation = dist(left, right)
    assert isclose(separation, ipd)
    return (f'Левый глаз {left}; правый глаз {right}\n'
            f'Расстояние между глазами {separation:.3f} м')


def field_of_view():
    angle, distance, object_size = 100, 5, 2
    span = 2 * distance * tan(radians(angle) / 2)
    return (f'Горизонтальный FOV {angle}°, глубина {distance} м, размер объекта {object_size} м\n'
            f'Ширина поля 2 × d × tan(FOV/2) = {span:.2f} м\n'
            f'Доля ширины {object_size/span:.1%}')


def product(first, second):
    w, x, y, z = first
    a, b, c, d = second
    return (w*a-x*b-y*c-z*d, w*b+x*a+y*d-z*c,
            w*c-x*d+y*a+z*b, w*d+x*c-y*b+z*a)


def quaternion_turn():
    half_turn = radians(90) / 2
    w, z = cos(half_turn), sin(half_turn)
    q = (w, 0, 0, z)
    vector_quaternion = (0, 0, 1, 0)
    rotated = product(product(q, vector_quaternion), (w, 0, 0, -z))[1:]
    assert all(isclose(a, b, abs_tol=1e-12) for a, b in zip(rotated, (-1, 0, 0)))
    return (f'Кватернион (w, x, y, z) = ({w:.3f}, 0, 0, {z:.3f})\n'
            f'До поворота (0, 1, 0); после q × v × q* = {tuple(round(x) for x in rotated)}')


def frame_budget():
    budget = {frequency: 1000/frequency for frequency in (72, 90, 120)}
    limits = '\n'.join(f'{frequency} Гц → {duration:.2f} мс' for frequency, duration in budget.items())
    render = 9.5
    return f'{limits}\nПри 90 Гц рендер {render:g} мс оставляет {budget[90]-render:.2f} мс бюджета'


def choose_lod(distance):
    if distance < 6:
        return 'LOD0'
    if distance < 18:
        return 'LOD1'
    if distance < 48:
        return 'LOD2'
    return 'отсечение'


def level_of_detail():
    distances = (2, 10, 35, 80)
    return '\n'.join(f'{d} м → {choose_lod(d)}' for d in distances)


def triangle_budget():
    budget, triangles, count = 1_000_000, 8_000, 150
    maximum, remainder = divmod(budget, triangles)
    needed = count * triangles
    return (f'Лимит {budget:_} треугольников, сетка объекта {triangles:_} треугольников\n'
            f'Максимум {maximum} объектов, остаток {remainder}\n'
            f'Для {count} объектов нужно {needed:_}, превышение {needed-budget:_}').replace('_', ' ')


def motion_to_photon():
    stages = (('Трекинг', 2), ('Обработка', 3), ('Рендер', 11), ('Дисплей', 4))
    total = fsum(duration for _, duration in stages)
    parts = ' + '.join(str(duration) for _, duration in stages)
    return f'{parts} = {total:g} мс\nПорог строго < 20 мс: {total < 20}'


CASES = {
    9: ('Позиции глаз', eye_positions),
    10: ('Поле зрения', field_of_view),
    11: ('Поворот кватернионом', quaternion_turn),
    12: ('Кадровый бюджет', frame_budget),
    13: ('Выбор уровня детализации', level_of_detail),
    14: ('Бюджет треугольников', triangle_budget),
    15: ('Задержка движения и вывода', motion_to_photon),
}


def run():
    return '\n\n'.join(f'Задание {number}. {name}\n{solve()}' for number, (name, solve) in CASES.items())


if __name__ == '__main__':
    print(run())

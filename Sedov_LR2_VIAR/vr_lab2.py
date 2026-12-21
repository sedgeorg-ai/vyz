"""Расчёты и контрольные примеры для лабораторной работы ВИАР № 2."""

from collections import Counter
from itertools import accumulate, repeat
from math import dist, hypot, radians


PRICES = {
    "Cardboard": 1_000,
    "Quest 2": 30_000,
    "Quest 3": 60_000,
    "Vive Pro": 100_000,
}
APPLICATIONS = ["игры", "медицина", "игры", "образование", "медицина", "игры"]


def classify(immersion, sees_real):
    cases = {("полное", False): "VR", ("частичное", True): "AR"}
    return cases.get((immersion, sees_real), "MR")


def in_fov(angle, fov):
    return 2 * abs(angle) <= fov


def distance(p1, p2):
    return dist(p1, p2)


def latency_ok(ms):
    return 0 <= ms <= 20


def to_radians(deg):
    return radians(deg)


def normalize(v):
    x, y, z = v
    length = hypot(x, y, z)
    if length == 0:
        raise ValueError("У нулевого вектора нет направления")
    return x / length, y / length, z / length


def fps_ok(frames, seconds, target=90):
    if seconds <= 0:
        raise ValueError("Длительность замера должна быть положительной")
    rate = frames / seconds
    return rate, rate >= target


def affordable(budget):
    selected = []
    for model, price in PRICES.items():
        if price <= budget:
            selected.append(model)
    return selected


def usage_counts(items):
    return Counter(items)


def most_common(items):
    leaders = usage_counts(items).most_common(1)
    return leaders[0][0] if leaders else None


def lerp(a, b, t):
    return (1 - t) * a + t * b


def can_grab(hand, obj, reach=0.3):
    return distance(hand, obj) <= reach


def vr_devices(catalog):
    return [entry["name"] for entry in catalog if entry["type"] == "VR"]


def total_latency(network, render, display):
    return sum((network, render, display))


def frame_positions(speed, fps, frames):
    if fps <= 0:
        raise ValueError("Частота кадров должна быть положительной")
    per_frame = speed / fps
    return list(accumulate(repeat(per_frame, frames)))


def main():
    origin = (0, 0, 0)
    catalog = [
        {"name": "Quest 2", "type": "VR"},
        {"name": "HoloLens 2", "type": "AR"},
        {"name": "PlayStation VR", "type": "VR"},
    ]
    latency = total_latency(8, 6, 4)
    results = [
        [classify("полное", False), classify("частичное", True), classify("полное", True)],
        [in_fov(angle, 110) for angle in (10, 45, 60)],
        distance(origin, (1, 2, 2)),
        [latency_ok(ms) for ms in (12, 20, 35)],
        [round(to_radians(angle), 6) for angle in (0, 90, 180)],
        normalize((0, 3, 4)),
        fps_ok(540, 6),
        affordable(35_000),
        dict(usage_counts(APPLICATIONS)),
        most_common(APPLICATIONS),
        [lerp(0, 10, t) for t in (0, 0.5, 1)],
        [can_grab(origin, point) for point in ((0.1, 0.1, 0.1), (1, 1, 1))],
        vr_devices(catalog),
        (latency, latency_ok(latency)),
        [round(x, 6) for x in frame_positions(2, 90, 3)],
    ]
    for number, result in enumerate(results, 1):
        print(f"{number:2}. {result}")


if __name__ == "__main__":
    main()

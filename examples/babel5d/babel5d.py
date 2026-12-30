"""Reversible mixed-radix view of a Babelia decimal location."""
import argparse
import sys

RADICES = tuple(27**width for width in (6, 6, 5, 5, 5))
CAPACITY = 27**27
WIDTH = 38  # 10**38 < 27**27 < 10**39


def point(value):
    if type(value) is not int or not 0 <= value < CAPACITY:
        raise ValueError("index outside the five-dimensional grid")
    axes = []
    for radix in reversed(RADICES):
        value, axis = divmod(value, radix)
        axes.append(axis)
    return tuple(reversed(axes))


def index(axes):
    if len(axes) != 5:
        raise ValueError("expected five axes")
    value = 0
    for axis, radix in zip(axes, RADICES):
        if type(axis) is not int or not 0 <= axis < radix:
            raise ValueError("axis out of range")
        value = value * radix + axis
    return value


def encode(digits):
    if not digits.isdigit() or not digits.isascii() or digits.startswith("0") and len(digits) > 1:
        raise ValueError("expected canonical decimal location")
    first = len(digits) % WIDTH or WIDTH
    yield point(int(digits[:first]))
    for start in range(first, len(digits), WIDTH):
        yield point(int(digits[start:start + WIDTH]))


def decode(points):
    parts = []
    for axes in points:
        value = index(axes)
        if value >= 10**WIDTH or parts == ["0"]:
            raise ValueError("noncanonical location block")
        parts.append(str(value) if not parts else str(value).zfill(WIDTH))
    if not parts:
        raise ValueError("missing location")
    return "".join(parts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("encode", "decode"))
    if parser.parse_args().mode == "encode":
        for axes in encode(sys.stdin.read()):
            print(*axes)
    else:
        sys.stdout.write(decode(tuple(map(int, line.split())) for line in sys.stdin))

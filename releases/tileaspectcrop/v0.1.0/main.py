# SPDX-License-Identifier: MIT
import json
import sys


from math import gcd


def solve(data):
    if type(data) is not list or len(data) != 4:
        raise ValueError()
    a, b, budget, grid = data
    if any(type(v) is not int for v in (a, b, budget)) or min(a,b) <= 0 or budget < 0:
        raise ValueError()
    if type(grid) is not list or not grid:
        raise ValueError()
    for row in grid:
        if type(row) is not list or not row or len(row) != len(grid[0]):
            raise ValueError()
        if any(type(x) is not int or x < 0 for x in row):
            raise ValueError()
    divisor = gcd(a,b)
    a, b = a // divisor, b // divisor
    width, height = len(grid[0]), len(grid)
    sums = [[0] * (width + 1)]
    for row in grid:
        line = [0]
        for x, value in enumerate(row, 1):
            line.append(line[-1] + sums[-1][x] - sums[-1][x-1] + (value == 0))
        sums.append(line)
    low, high = 1, min(width // a, height // b)
    result = [[], 0]
    while low <= high:
        scale = (low + high) // 2
        dx, dy = a * scale, b * scale
        best = None
        for y in range(height - dy + 1):
            for x in range(width - dx + 1):
                right, bottom = x + dx, y + dy
                holes = sums[bottom][right] - sums[y][right] - sums[bottom][x] + sums[y][x]
                candidate = (holes, [x, y, right, bottom])
                if holes <= budget and (best is None or candidate < best):
                    best = candidate
        if best is None:
            high = scale - 1
        else:
            result = [best[1], best[0]]
            low = scale + 1
    return result


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)

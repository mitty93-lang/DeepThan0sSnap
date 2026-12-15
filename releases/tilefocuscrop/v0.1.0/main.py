# SPDX-License-Identifier: MIT
import json
import sys


def solve(data):
    if type(data) is not list or len(data) != 4:
        raise ValueError()
    width, height, subject, grid = data
    if type(subject) is not list or len(subject) != 4:
        raise ValueError()
    if any(type(x) is not int for x in [width, height, *subject]) or min(width,height) < 1:
        raise ValueError()
    if type(grid) is not list or not grid:
        raise ValueError()
    for row in grid:
        if type(row) is not list or not row or len(row) != len(grid[0]):
            raise ValueError()
        if any(type(x) is not int or x < 0 for x in row):
            raise ValueError()
    left, top, right, bottom = subject
    cols, rows = len(grid[0]), len(grid)
    if not (0 <= left < right <= cols and 0 <= top < bottom <= rows):
        raise ValueError()
    if not (right-left <= width <= cols and bottom-top <= height <= rows):
        return []
    holes = [0] * cols
    best = None
    for y, row in enumerate(grid):
        total = 0
        for x, value in enumerate(row):
            holes[x] += value == 0
            if y >= height:
                holes[x] -= grid[y-height][x] == 0
            total += holes[x]
            if x >= width:
                total -= holes[x-width]
            a, b = x+1-width, y+1-height
            if 0 <= a <= left and 0 <= b <= top and right <= x+1 and bottom <= y+1:
                distance = (2*a+width-left-right)**2 + (2*b+height-top-bottom)**2
                candidate = (total, distance, [a,b,x+1,y+1])
                if best is None or candidate < best:
                    best = candidate
    return [best[2],best[0]]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)

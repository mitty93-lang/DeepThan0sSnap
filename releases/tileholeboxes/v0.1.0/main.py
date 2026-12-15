# SPDX-License-Identifier: MIT
import json
import sys


def solve(grid):
    if type(grid) is not list or not grid:
        raise ValueError()
    for row in grid:
        if type(row) is not list or not row or len(row) != len(grid[0]):
            raise ValueError()
        if any(type(value) is not int or value < 0 for value in row):
            raise ValueError()
    height, width = len(grid), len(grid[0])
    seen = set()
    boxes = []
    for y, row in enumerate(grid):
        for x, value in enumerate(row):
            if value or (x, y) in seen:
                continue
            pending = [(x, y)]
            seen.add((x, y))
            left = right = x
            top = bottom = y
            count = 0
            while pending:
                i, j = pending.pop()
                count += 1
                left, right = min(left, i), max(right, i)
                top, bottom = min(top, j), max(bottom, j)
                for a, b in ((i-1,j), (i+1,j), (i,j-1), (i,j+1)):
                    if 0 <= a < width and 0 <= b < height:
                        if grid[b][a] == 0 and (a, b) not in seen:
                            seen.add((a, b))
                            pending.append((a, b))
            boxes.append([left, top, right+1, bottom+1, count])
    return boxes


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)

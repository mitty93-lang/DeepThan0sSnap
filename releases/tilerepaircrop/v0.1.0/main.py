# SPDX-License-Identifier: MIT
import json
import sys


def solve(data):
    if type(data) is not list or len(data) != 2:
        raise ValueError()
    budget, grid = data
    if type(budget) is not int or budget < 0 or type(grid) is not list or not grid:
        raise ValueError()
    for row in grid:
        if type(row) is not list or not row or len(row) != len(grid[0]):
            raise ValueError()
        if any(type(x) is not int or x < 0 for x in row):
            raise ValueError()
    best = (0, 0, [])
    for top in range(len(grid)):
        holes = [0] * len(grid[0])
        for y in range(top, len(grid)):
            left = used = 0
            for x, count in enumerate(grid[y]):
                holes[x] += count == 0
                used += holes[x]
                while used > budget:
                    used -= holes[left]
                    left += 1
                if left <= x:
                    area = (x + 1 - left) * (y + 1 - top)
                    best = min(best, (-area, used, [left, top, x+1, y+1]))
    return [best[2], best[1]]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)

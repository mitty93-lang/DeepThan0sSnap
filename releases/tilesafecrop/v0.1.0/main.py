# SPDX-License-Identifier: MIT
import json
import sys


def solve(grid):
    if type(grid) is not list or not grid or type(grid[0]) is not list or not grid[0]:
        raise ValueError()
    width = len(grid[0])
    heights = [0] * (width + 1)
    best = []
    area = 0
    for bottom, row in enumerate(grid, 1):
        if type(row) is not list or len(row) != width:
            raise ValueError()
        for x, count in enumerate(row):
            if type(count) is not int or count < 0:
                raise ValueError()
            heights[x] = heights[x] + 1 if count else 0
        stack = []
        for right, height in enumerate(heights):
            left = right
            while stack and stack[-1][1] > height:
                left, span = stack.pop()
                candidate = [left, bottom - span, right, bottom]
                size = span * (right - left)
                if size > area or (size == area and candidate < best):
                    best, area = candidate, size
            if height and (not stack or stack[-1][1] < height):
                stack.append((left, height))
    return best


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)

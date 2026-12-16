# SPDX-License-Identifier: MIT
import json
import sys


def solve(data):
    if type(data) is not list or len(data) != 3:
        raise ValueError()
    width, height, frames = data
    if type(width) is not int or type(height) is not int or min(width, height) < 1:
        raise ValueError()
    if type(frames) is not list or not frames:
        raise ValueError()
    for frame in frames:
        if type(frame) is not list or not frame or len(frame) != len(frames[0]):
            raise ValueError()
        for row in frame:
            if type(row) is not list or not row or len(row) != len(frames[0][0]):
                raise ValueError()
            if any(type(x) is not int or x < 0 for x in row):
                raise ValueError()
    cols = len(frames[0][0])
    if width > cols or height > len(frames[0]):
        return []
    scores = {}
    for frame in frames:
        holes = [0] * cols
        for y, row in enumerate(frame):
            total = 0
            for x, value in enumerate(row):
                holes[x] += value == 0
                if y >= height:
                    holes[x] -= frame[y-height][x] == 0
                total += holes[x]
                if x >= width:
                    total -= holes[x-width]
                if x+1 >= width and y+1 >= height:
                    box = (x+1-width, y+1-height, x+1, y+1)
                    worst, cumulative = scores.get(box, (0, 0))
                    scores[box] = (max(worst, total), cumulative + total)
    score, box = min((score, box) for box, score in scores.items())
    return [list(box), score[0], score[1]]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)

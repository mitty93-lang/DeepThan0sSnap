# SPDX-License-Identifier: MIT
import json
import sys


def relax(line, penalty):
    for direction in (1, -1):
        indices = range(1,len(line)) if direction == 1 else range(len(line)-2,-1,-1)
        for i in indices:
            cost, origin = line[i-direction]
            line[i] = min(line[i], (cost+penalty, origin))
    return line


def solve(data):
    if type(data) is not list or len(data) != 4:
        raise ValueError()
    width, height, penalty, frames = data
    if any(type(v) is not int or v < 0 for v in (width, height, penalty)):
        raise ValueError()
    if min(width,height) < 1 or type(frames) is not list or not frames:
        raise ValueError()
    parents = []
    costs = {}
    for frame in frames:
        if type(frame) is not list or len(frame) < height or len(frame) != len(frames[0]):
            raise ValueError()
        sums = []
        for row in frame:
            if type(row) is not list or len(row) < width or len(row) != len(frames[0][0]):
                raise ValueError()
            if any(type(x) is not int or x < 0 for x in row):
                raise ValueError()
            if not sums:
                sums.append([0]*(len(row)+1))
            line = [0]
            for i, value in enumerate(row, 1):
                line.append(line[-1] + sums[-1][i] - sums[-1][i-1] + (value == 0))
            sums.append(line)
        xs = range(len(frame[0])-width+1)
        ys = range(len(frame)-height+1)
        if costs:
            rows = [relax([(costs[x,y], (x,y)) for x in xs], penalty) for y in ys]
            columns = [relax([rows[y][x] for y in ys], penalty) for x in xs]
            parents.append({(x,y):columns[x][y][1] for x in xs for y in ys})
        for x in xs:
            for y in ys:
                holes = sums[y+height][x+width] - sums[y][x+width] - sums[y+height][x] + sums[y][x]
                costs[x,y] = holes + (columns[x][y][0] if parents else 0)
    total, position = min((cost, point) for point, cost in costs.items())
    path = [position]
    for links in reversed(parents):
        path.append(links[path[-1]])
    return [total, [list(point) for point in reversed(path)]]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)

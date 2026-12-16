# SPDX-License-Identifier: MIT
import json
import sys


def solve(data):
    if type(data) is not list or len(data) != 3:
        raise ValueError()
    width, penalty, frames = data
    if type(width) is not int or width < 1 or type(penalty) is not int or penalty < 0:
        raise ValueError()
    if type(frames) is not list or not frames:
        raise ValueError()
    parents = []
    costs = []
    for frame in frames:
        if type(frame) is not list or not frame or len(frame) != len(frames[0]):
            raise ValueError()
        for row in frame:
            if type(row) is not list or len(row) < width or len(row) != len(frames[0][0]):
                raise ValueError()
            if any(type(x) is not int or x < 0 for x in row):
                raise ValueError()
        prefix = [0]
        for column in zip(*frame):
            prefix.append(prefix[-1] + column.count(0))
        holes = [prefix[i+width] - prefix[i] for i in range(len(prefix)-width)]
        if not costs:
            costs = holes
            continue
        best = [(cost, x) for x, cost in enumerate(costs)]
        for direction in (1, -1):
            positions = range(1,len(best)) if direction == 1 else range(len(best)-2,-1,-1)
            for x in positions:
                cost, source = best[x-direction]
                best[x] = min(best[x], (cost + penalty, source))
        parents.append([source for _, source in best])
        costs = [value + missing for (value, _), missing in zip(best, holes)]
    total, edge = min((cost, x) for x, cost in enumerate(costs))
    path = [edge]
    for links in reversed(parents):
        path.append(links[path[-1]])
    return [total, path[::-1]]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)

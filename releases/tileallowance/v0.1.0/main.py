# SPDX-License-Identifier: MIT
import json
import sys


from collections import deque


def minima(line, radius):
    result = []
    queue = deque()
    right = 0
    for center in range(len(line)):
        while right < len(line) and right <= center + radius:
            while queue and line[queue[-1]] >= line[right]:
                queue.pop()
            queue.append(right)
            right += 1
        while queue[0] < center - radius:
            queue.popleft()
        result.append(line[queue[0]])
    return result


def route(data):
    if type(data) is not list or len(data) != 6:
        raise ValueError()
    width, height, dx, dy, cap, frames = data
    if any(type(v) is not int or v < 0 for v in (width, height, dx, dy, cap)):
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
            rows = [minima([(costs[x,y], (x,y)) for x in xs], dx) for y in ys]
            columns = [minima([rows[y][x] for y in ys], dy) for x in xs]
            parents.append({(x,y):columns[x][y][1] for x in xs for y in ys})
        for x in xs:
            for y in ys:
                holes = sums[y+height][x+width] - sums[y][x+width] - sums[y+height][x] + sums[y][x]
                costs[x,y] = (holes if holes <= cap else float("inf")) + (columns[x][y][0] if parents else 0)
    total, position = min((cost, point) for point, cost in costs.items())
    if total == float("inf"):
        return []
    path = [position]
    for links in reversed(parents):
        path.append(links[path[-1]])
    return [total, [list(point) for point in reversed(path)]]


def solve(data):
    if type(data) is not list or len(data) != 5:
        raise ValueError()
    w, h, cap, budget, frames = data
    if type(budget) is not int or budget < 0:
        raise ValueError()
    def path(radius):
        answer = route([w, h, radius, radius, cap, frames])
        return answer if answer and answer[0] <= budget else []
    stationary = path(0)
    if stationary:
        return [0, *stationary]
    lo, hi = 1, max(len(frames[0])-h, len(frames[0][0])-w)
    if hi < lo or not path(hi):
        return []
    while lo < hi:
        middle = (lo + hi)//2
        if path(middle):
            hi = middle
        else:
            lo = middle+1
    return [lo, *path(lo)]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)

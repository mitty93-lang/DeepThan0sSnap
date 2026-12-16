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
    if type(data) is not list or len(data) != 7:
        raise ValueError()
    width, height, dx, dy, cap, frames, exclusions = data
    if any(type(v) is not int or v < 0 for v in (width, height, dx, dy, cap)):
        raise ValueError()
    if min(width,height) < 1 or type(frames) is not list or not frames:
        raise ValueError()
    parents = []
    costs = {}
    if type(exclusions) is not list or len(exclusions) != len(frames):
        raise ValueError()
    for frame, point in zip(frames, exclusions):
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
        if point is not None:
            if type(point) is not list or len(point)!=4 or any(type(i) is not int for i in point):
                raise ValueError()
            if not (0<=point[0]<point[2]<=len(frame[0]) and 0<=point[1]<point[3]<=len(frame)):
                raise ValueError()
        xs = range(len(frame[0])-width+1)
        ys = range(len(frame)-height+1)
        if costs:
            rows = [minima([(costs[x,y], (x,y)) for x in xs], dx) for y in ys]
            columns = [minima([rows[y][x] for y in ys], dy) for x in xs]
            parents.append({(x,y):columns[x][y][1] for x in xs for y in ys})
        for x in xs:
            for y in ys:
                holes = sums[y+height][x+width] - sums[y][x+width] - sums[y+height][x] + sums[y][x]
                allowed = point is None or (x+width <= point[0] or point[2] <= x or y+height <= point[1] or point[3] <= y)
                costs[x,y] = (holes if allowed and holes <= cap else float("inf")) + (columns[x][y][0] if parents else 0)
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
    w, h, cap, frames, exclusions = data
    def query(r):
        return route([w, h, r, r, cap, frames, exclusions])
    zero = query(0)
    maximum = max(len(frames[0])-h, len(frames[0][0])-w)
    last = query(maximum) if maximum else zero
    if not last:
        return []
    rows = [[0, *zero]] if zero else []
    while not rows or rows[-1][1] > last[0]:
        lo = rows[-1][0]+1 if rows else 1
        hi = maximum
        while lo < hi:
            mid = (lo+hi)//2
            candidate = query(mid)
            if candidate and (not rows or candidate[0] < rows[-1][1]):
                hi = mid
            else:
                lo = mid+1
        rows.append([lo, *query(lo)])
    return rows


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)

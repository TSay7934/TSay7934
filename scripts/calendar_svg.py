"""Plan a collision-free snake that pursues actual GitHub activity."""
from datetime import date, timedelta


def grid(calendar):
    start, end = (date.fromisoformat(calendar[k]) for k in ("start", "end"))
    first = start - timedelta(days=(start.weekday() + 1) % 7)
    count = (end - first).days // 7 + 1
    cells, months = {}, []
    for x in range(count):
        for y in range(7):
            day = first + timedelta(days=x * 7 + y)
            if not start <= day <= end:
                continue
            cells[x, y] = calendar["active"].get(day.isoformat(), [0, 0])
            if day.day == 1:
                months.append((x, "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[day.month-1]))
    return count, cells, months


def reach(n, body, tail_only=False, avoid=frozenset()):
    """Shortest orthogonal trails. A cell clears as the moving tail passes it."""
    head = body[-1]
    free_at = {q: i+1 for i, q in enumerate(body)}
    moves = [(1, 0), (0, -1), (-1, 0), (0, 1)]
    paths = {head: []}
    queue = [head]
    for pos in queue:
        x, y = pos
        trail = paths[pos]
        px, py = trail[-2] if len(trail) > 1 else head if trail else body[-2]
        forward = (x-px, y-py)
        for dx, dy in (forward, *moves):
            q = x+dx, y+dy
            if not (0 <= q[0] < n and 0 <= q[1] < 7) or q in paths:
                continue
            if q in avoid or free_at.get(q, 0) > len(trail)+1:
                continue
            paths[q] = trail + [q]
            if tail_only and q == body[0]:
                return paths
            queue.append(q)
    return paths


def plan(n, cells, length=14, order="count"):
    """Consume one tier at a time. Crossing a locked day never scores it."""
    index = {"count": 0, "level": 1}[order]
    pending = {pos: values[index] for pos, values in cells.items() if values[0]}
    hit = {}
    path = [(x, 3) for x in range(-length, 0)]

    def advance(pos):
        path.append(pos)
        if pos in pending and pending[pos] == min(pending.values()):
            hit[pos] = len(path)-1
            del pending[pos]

    entry = min(n//2 + 1, max(1, min((p[0] for p in pending), default=n)-2))
    for x in range(entry):
        r = path[-1][1]
        advance((x, r))
        target = {4: 5, 10: 2, 15: 4, 20: 1, 24: 2}.get(x, r)
        while r != target:
            r += 1 if r < target else -1
            advance((x, r))

    stalled = 0
    while pending:
        tier = min(pending.values())
        targets = {p for p, v in pending.items() if v == tier}
        locked = pending.keys() - targets
        body = path[-length:]
        trail = []
        # Route around brighter cells where possible. If they enclose a
        # target we can cross them, leaving them lit for the correct tier.
        for avoid in ([locked, set()] if locked else [set()]):
            paths = reach(n, body, avoid=avoid)
            for goal in sorted(targets & paths.keys(), key=lambda p: (len(paths[p]), p)):
                if not paths[goal]:
                    continue
                future = (body + paths[goal])[-length:]
                entering = future[0][0] < 0
                escape = reach(n, future, tail_only=not entering)
                if (any(x >= length for x, _ in escape) if entering else future[0] in escape):
                    trail = paths[goal]
                    break
            if trail:
                break
        if not trail:
            # Move out of a narrow pocket as the tail clears it. If the tail
            # is outside the field or looping, extend into free space first.
            trail = paths.get(body[0], [])[:1]
            if not trail or stalled >= 2*length:
                for dest in sorted(paths, key=lambda q: (-len(paths[q]), q)):
                    candidate = paths[dest]
                    future = (body + candidate)[-length:]
                    if candidate and future[0] in reach(n, future, tail_only=True):
                        trail = candidate
                        break
        if not trail or stalled > 6*(length+n):
            raise ValueError("Cannot advance snake safely")
        before = len(pending)
        for pos in trail:
            advance(pos)
        stalled = stalled + len(trail) if len(pending) == before else 0
    return path, hit


def route(n, cells, length=14, order="count"):
    return plan(n, cells, length, order)[0]


def exit_field(n, path, length):
    # The snake leaves via the closest free edge. Move the tail first if needed.
    for _ in range(length+1):
        paths = reach(n, path[-length:])
        exits = [p for p in paths if p[0] in (0, n-1) or p[1] in (0, 6)]
        if exits:
            x, y = min(exits, key=lambda p: len(paths[p]))
            path.extend(paths[x, y])
            dx, dy = ((-1, 0) if x == 0 else (1, 0) if x == n-1 else
                      (0, -1) if y == 0 else (0, 1))
            path.extend((x + dx*i, y + dy*i) for i in range(1, length + 2))
            return
        path.append(paths[path[-length]][0])
    raise ValueError("No collision-free exit found")


def render(s, y, calendar, cfg):
    n, cells, months = grid(calendar)
    p = s.pad
    span = s.w - 2*p
    step = span / n
    size = step * .80
    gap = step * .1
    total = sum(c for c, _ in cells.values())
    active = len(calendar["active"])
    s.icon("snake", p+12, y-7, 25)
    s.label(p+36, y, "Contribution Snake", 20 if s.mobile else 22, weight=700)
    counts = f"{total:,} contribution" + ("" if total == 1 else "s")
    if not s.mobile:
        counts += f"  /  {active} active day" + ("" if active == 1 else "s")
    s.label(s.w-p, y-1, counts, 14 if s.mobile else 16, s.muted, end=True)
    y += 36
    last = -100
    for x, name in months:
        if x*step < last+42 or span-x*step < 26:
            continue
        s.label(p+step*x, y, name, 13 if s.mobile else 15, s.muted)
        last = x*step
    y += 12
    length = cfg["length"]
    path, eaten = plan(n, cells, length, cfg.get("order", "count"))
    hit = {pos: i-length+1 for pos, i in eaten.items()}
    exit_field(n, path, length)
    path = path[length-1:]  # Keep one off-screen frame at the entrance.
    speed = cfg["steps_per_second"]
    frames = len(path)-1
    duration = frames / speed
    first = min(hit.values(), default=frames//2)
    start = min(frames-length-1, max(length, min(first-5, 42)))
    s.add(f'<g transform="translate({p+gap:.3f} {y+gap:.3f})">')
    keyframes, angles = [], []
    facing = {(1,0): 0, (0,1): 90, (-1,0): 180, (0,-1): 270}
    previous = None
    for i, (x, r) in enumerate(path):
        nx, ny = path[i+1] if i < frames else path[i]
        angle = facing.get((nx-x, ny-r), previous)
        if angle != previous or i == frames:
            keyframes.append(f'{100*i/frames:.5f}%{{transform:translate({x*step:.2f}px,{r*step:.2f}px)}}')
            angles.append(f'{100*i/frames:.5f}%{{transform:rotate({angle}deg)}}')
        if i == start:
            initial_angle = angle
        previous = angle
    s.css.append("@keyframes crawl{" + "".join(keyframes) + "}")
    s.css.append("@keyframes face{" + "".join(angles) + "}")
    s.css.append(f'.snake{{animation:crawl {duration:.5f}s linear infinite}}')
    s.css.append(f'.eyes{{animation:face {duration:.5f}s step-end {-start/speed:.5f}s infinite}}')
    restore = 100*(frames-min(5, length-1))/frames
    s.add(f'<defs><rect id="cell" width="{size:.2f}" height="{size:.2f}" rx="{size*.19:.2f}"/></defs>')
    for (x, r), (count, level) in cells.items():
        pos = f'x="{x*step:.2f}" y="{r*step:.2f}"'
        s.add(f'<use xlink:href="#cell" {pos} fill="{s.levels[0]}"/>')
        if count:
            at = hit[(x, r)]
            name = f'e{at}'
            s.css.append(f'@keyframes {name}{{0%,{100*(at-.35)/frames:.4f}%{{opacity:1}}'
                         f'{100*at/frames:.4f}%,{restore:.4f}%{{opacity:0}}100%{{opacity:1}}}}')
            s.add(f'<use xlink:href="#cell" {pos} fill="{s.levels[level]}" '
                  f'style="animation:{name} {duration:.5f}s linear {-start/speed:.5f}s infinite"/>')
    s.add(f'<clipPath id="field"><rect x="-1" y="-1" width="{span:.2f}" height="{step*7+2:.2f}"/></clipPath>')
    s.add('<g clip-path="url(#field)">')
    for j in reversed(range(length)):
        x, r = path[start-j]
        opacity = 1 - .67 * (j / length) ** 1.25
        s.add(f'<g class="snake" transform="translate({x*step:.2f} {r*step:.2f})" '
              f'style="animation-delay:{(j-start)/speed:.5f}s" opacity="{opacity:.3f}">')
        s.add(f'<use xlink:href="#cell" fill="{s.accent}"/>')
        if not j:
            s.add(f'<g transform="translate({size/2:.2f} {size/2:.2f})">'
                  f'<g class="eyes" transform="rotate({initial_angle})">')
            for v in (-.21, .21):
                s.add(f'<circle cx="{size*.18:.2f}" cy="{size*v:.2f}" r="{size*.105:.2f}" fill="{s.bg}"/>')
            s.add("</g></g>")
        s.add("</g>")
    s.add("</g></g>")
    return y + step * 7 + (24 if s.mobile else 34)

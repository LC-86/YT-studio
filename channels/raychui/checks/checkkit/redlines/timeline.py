"""沿底座的 60 fps 镜头取样；所有屏上高度折到 1080p。"""
from dataclasses import dataclass

import numpy as np

from ..baseline import spans
from ..episode import FPS, eval_track, rect_area, rect_overlap, step_value
from ..reveals import _own_visible
from ..rules import camera_still


def zig_stops(ep):
    end = ep.frame(ep.front_start if ep.front_start is not None else ep.duration)
    still = np.asarray(camera_still(ep)[:end])
    zig = ep.route['zig']
    # 停站期间脚底就是 zig.path。排除 walk 和收脚（约 0.22s），无需为只读检查取用整片精灵。
    library = zig['source']['kind'] == 'library'
    for action in zig.get('actions', []):
        if action['action'] == 'walk':
            still[ep.frame(action['start']):ep.frame(action['end'] + (.25 if library else 0))] = False
    feet = ep.path_feet if library else ep.zig_feet
    ux = (feet[:end, 0] - np.asarray(ep.views)[:end, 0]) * ep.camera[:end, 2] / ep.frame_w
    stops = []
    for start, stop in spans(still):
        if stop - start < FPS:
            continue
        middle = (start + stop) // 2
        station = max(ep.stations, key=lambda item: (rect_overlap(ep.views[middle], item[1]), -rect_area(item[1])))[0]
        sample = ux[start:stop]
        stops.append(dict(station=station, t=float(start/FPS), duration=float((stop-start)/FPS),
                          u_x=float(np.median(sample)), right_fraction=float(np.mean(sample >= .78))))
    later = [s for s in stops if s['t'] > 0]
    pinned = None
    if len(later) >= 2:
        pinned = next((s for s in later if s['duration'] > 8 and s['right_fraction'] >= .95), None)
        if not pinned and all(s['u_x'] >= .78 for s in later):
            pinned = later[0]
    return stops, pinned


def value(el, key, t, default):
    v = el.get(key, default)
    return default if isinstance(v, str) else eval_track(v, t)


@dataclass
class Placement:
    origin: tuple
    chain: list
    order: int

    @property
    def el(self):
        return self.chain[-1]

    def sources(self):
        if self.el['type'] == 'frames':
            for n in range(self.el['count']):
                yield self.el['src'] % n
        elif self.el['type'] == 'image':
            src = self.el['src']
            if isinstance(src, str):
                yield src
            else:
                yield from dict.fromkeys(step['v'] for step in src['steps'])

    def geometry(self, t, native):
        x, y = self.origin
        scale = alpha = 1
        for node in self.chain:
            if not _own_visible(node, t):
                return None
            x += (value(node, 'x', t, 0) + value(node, 'translateX', t, 0)) * scale
            y += (value(node, 'y', t, 0) + value(node, 'translateY', t, 0)) * scale
            scale *= value(node, 'scale', t, 1)
            alpha *= value(node, 'opacity', t, 1)
        w = value(self.el, 'width', t, native[0])
        h = value(self.el, 'height', t, w * native[1] / native[0])
        return x, y, w * scale, h * scale, alpha


def placements(layout):
    def walk(origin, chain):
        yield origin, chain
        for child in chain[-1].get('children', []):
            yield from walk(origin, [*chain, child])
    order = 0
    for section in [*layout.get('decor', []), *layout['stations']]:
        region = section.get('region', {})
        for el in section['elements']:
            for origin, chain in walk((region.get('x', 0), region.get('y', 0)), [el]):
                yield Placement(origin, chain, order)
                order += 1


def brand_exposure(ep, placement, source, native, inset, layers):
    """取该次使用最清楚的展示时刻，不把进场淡入和移出画面当成遮挡。"""
    el = placement.el
    src = el['src']
    times = set(range(0, ep.n_frames, FPS // 4))
    for node in placement.chain:
        times.update(ep.frame(w.get('from', 0)) for w in node.get('show', []))
    if isinstance(src, dict):
        times.update(ep.frame(s['t']) for s in src['steps'])
    covers = [p for p in layers if (p.el.get('z', 0), p.order) > (el.get('z', 0), placement.order)
              and (p.el.get('background') or p.el['type'] == 'image') and 'height' in p.el and 'width' in p.el]
    best = (0, 0, 0)
    for i in sorted(times):
        t = i / FPS
        if isinstance(src, dict) and step_value(src['steps'], t) != source:
            continue
        geom = placement.geometry(t, native)
        if not geom:
            continue
        x, y, w, h, alpha = geom
        dx, dy, dw, dh = inset
        x, y, w, h = x + dx*w, y + dy*h, dw*w, dh*h
        box = (x, y, x+w, y+h)
        if not rect_area(box):
            continue
        visible = rect_overlap(box, ep.views[i]) / rect_area(box)
        if visible < .5 or alpha < .5:
            continue
        for other in covers:
            overlay = other.geometry(t, (1, 1))
            if overlay:
                a, b, u, v, opacity = overlay
                visible = min(visible, 1 - opacity * rect_overlap(box, (a,b,a+u,b+v)) / rect_area(box))
        if visible >= .5:
            best = max(best, (h * ep.camera[i, 2] * 1080 / ep.frame_h, visible*alpha, t))
    return best

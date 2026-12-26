"""An eight-legged spider that traverses its web and casts silk between anchors."""
import math
import time


class Spider:
    def __init__(self, canvas):
        self.c = canvas
        self.start = time.monotonic()
        self.dimensions = None

    def draw(self, speaking=False):
        c = self.c
        w, h = c.winfo_width(), c.winfo_height()
        if min(w, h) < 30:
            return
        if self.dimensions != (w, h):
            self.dimensions = w, h
            c.delete("all")
            for ox, oy, direction in [(0, 0, 1), (w, h, -1)]:
                prev = []
                for ring in range(1, 9):
                    points = []
                    for ray in range(8):
                        angle = math.pi * ray / 14
                        dist = ring * min(w, h) * .10
                        points.append((ox + direction * dist * math.cos(angle),
                                       oy + direction * dist * math.sin(angle)))
                    c.create_line(points, fill="#23324d", smooth=True)
                    if prev:
                        for a,b in zip(prev, points):
                            c.create_line(a,b,fill="#162740")
                    prev = points
        c.delete("moving")
        t = time.monotonic() - self.start
        x = w * (.50 + .28 * math.sin(t * .31))
        y = h * (.52 + .18 * math.sin(t * .56))
        scale = max(.58, min(w / 730, h / 420, 1.15))
        phase = t % 7
        side = 0 if int(t / 7) % 2 == 0 else w
        if phase < 4.7:
            reach = min(1, phase * 3)
            c.create_line(x, y, x + (side-x)*reach, y + (h*.19-y)*reach,
                          fill="#aec5df" if phase < .5 else "#4b647e", tags="moving")
        angle = math.atan2(h * .18 * .56 * math.cos(t*.56), w * .28 * .31 * math.cos(t*.31)) + math.pi/2
        def at(a,b):
            return (x + scale*(a*math.cos(angle)-b*math.sin(angle)),
                    y + scale*(a*math.sin(angle)+b*math.cos(angle)))
        def body(points, color):
            c.create_polygon([at(a,b) for a,b in points], fill=color, tags="moving")
        for d in (-1, 1):
            for i, (knee, foot) in enumerate([(-32,-58),(-15,-29),(9,20),(26,54)]):
                step = math.sin(t * (6 if speaking else 4) + i*2.7 + d) * 5
                c.create_line(at(d*8, -9+i*5), at(d*(26+i), knee), at(d*(39+i)+step, foot+step),
                              width=max(2,int(3*scale)), fill="#ff4a64", tags="moving")
        body([(-12,-5),(-9,-17),(0,-23),(9,-17),(12,-5),(0,1)], "#ff536b")
        body([(0,2),(13,-2),(16,10),(10,24),(0,35),(-10,24),(-16,10),(-13,-2)], "#e3294b")
        body([(0,8),(6,5),(0,23),(-6,5)], "#131d32")

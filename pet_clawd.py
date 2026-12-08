#!/usr/bin/env python3
"""Pet Clawd: click and drag on Clawd to pet it. Press q to quit."""
import math
import os
import random
import re
import select
import sys
import termios
import tty

ORANGE = (215, 119, 87)
DARK = (30, 20, 18)
HEART = (244, 184, 154)  # #F4B89A soft apricot, a lighter tint of the body orange
BLUSH = (232, 84, 80)  # #E85450 saturated rose-red: redder and punchier than the body, not darker

# Each grid char is one "pixel" rendered 2 cells wide.
#   X body, E eye, B blush spot, . empty
IDLE = [
    "..XXXXXXXXXX..",
    "..XXXXXXXXXX..",
    "..XXEXXXXEXX..",
    "XXXXEXXXXEXXXX",
    "XXXXXXXXXXXXXX",
    "..XXXXXXXXXX..",
    "..XXXXXXXXXX..",
    "...X.X..X.X...",
    "...X.X..X.X...",
]
# Happy: arms raised, blush under the eyes.
HAPPY = [
    "..XXXXXXXXXX..",
    "..XXXXXXXXXX..",
    "XXXXEXXXXEXXXX",
    "XXXXEXXXXEXXXX",
    "..XBXXXXXXBX..",
    "..XXXXXXXXXX..",
    "..XXXXXXXXXX..",
    "...X.X..X.X...",
    "...X.X..X.X...",
]
W, H = len(IDLE[0]) * 2, len(IDLE)

PURRS = ["purr~", "♥", "hehe", "more pls", "mrrp~", "♥ ♥"]
MOUSE_RE = re.compile(rb"\x1b\[<(\d+);(\d+);(\d+)([Mm])")


def bg(c):
    return f"\x1b[48;2;{c[0]};{c[1]};{c[2]}m"


def fg(c):
    return f"\x1b[38;2;{c[0]};{c[1]};{c[2]}m"


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Clawd:
    def __init__(self):
        self.energy = 0.0
        self.dragging = False
        self.last = None
        self.dir = 0
        self.hearts = []  # [x, y, age]
        self.frame = 0
        self.blink = 0
        self.ox = self.oy = 0  # top-left of sprite (0-based)

    def hit(self, x, y):
        return self.ox - 1 <= x < self.ox + W + 1 and self.oy - 1 <= y < self.oy + H + 1

    def mouse(self, b, x, y, release):
        x, y = x - 1, y - 1
        if release:
            self.dragging, self.last = False, None
            return
        motion = b & 32
        if not motion and (b & 3) == 0:  # left press
            self.dragging = self.hit(x, y)
            self.last = (x, y)
        elif motion and self.dragging and self.last:
            dx, dy = x - self.last[0], y - self.last[1]
            if self.hit(x, y) and (dx or dy):
                self.energy = min(10.0, self.energy + min(math.hypot(dx, dy), 4) * 0.25)
                if dx:
                    self.dir = 1 if dx > 0 else -1
                if random.random() < 0.35:
                    self.hearts.append([x + random.randint(-2, 2), y - 1, 0])
            self.last = (x, y)

    def tick(self):
        self.frame += 1
        self.energy = max(0.0, self.energy * 0.985 - 0.01)
        for h in self.hearts:
            h[2] += 1
            if h[2] % 3 == 0:
                h[1] -= 1
                h[0] += random.choice((-1, 0, 0, 1))
        self.hearts = [h for h in self.hearts if h[2] < 36 and h[1] >= 0]
        if self.blink > 0:
            self.blink -= 1
        elif random.random() < 0.012:
            self.blink = 3

    def render(self, cols, rows):
        happy = self.energy > 0.3
        excited = self.energy > 6
        cx, cy = (cols - W) // 2, (rows - H) // 2 - 1
        wiggle = self.dir if happy and (self.frame // 3) % 2 else 0
        bounce = -1 if excited and (self.frame // 4) % 2 else 0
        if not happy and (self.frame // 30) % 2:
            bounce = -1 if (self.frame // 30) % 4 == 1 else 0  # gentle idle bob
        self.ox, self.oy = cx, cy
        ox, oy = cx + wiggle, cy + bounce

        out = ["\x1b[0m\x1b[H\x1b[J"]
        grid = HAPPY if happy else IDLE
        eye_top = next(i for i, l in enumerate(grid) if "E" in l)
        for r, line in enumerate(grid):
            for c, p in enumerate(line):
                if p == ".":
                    continue
                out.append(f"\x1b[{oy + r + 1};{ox + c * 2 + 1}H")
                if p == "X":
                    out.append(bg(ORANGE) + "  ")
                elif p == "B":
                    out.append(bg(BLUSH) + "  ")
                elif p == "E":
                    if happy:
                        # Upper eye pixel becomes a ^ arc, lower one fills in.
                        top = r == eye_top
                        out.append(bg(ORANGE) + fg(DARK) + ("╱╲" if top else "  "))
                    elif self.blink:
                        top = r == eye_top
                        out.append(bg(ORANGE) + fg(DARK) + ("  " if top else "▁▁"))
                    else:
                        out.append(bg(DARK) + "  ")
                out.append("\x1b[0m")

        caption = ""
        if excited:
            caption = "✨ so happy ✨"
        elif happy and self.dragging:
            caption = PURRS[(self.frame // 20) % len(PURRS)]
        elif happy:
            caption = "content ♥"
        if caption:
            out.append(f"\x1b[{cy + H + 2};{(cols - len(caption)) // 2 + 1}H{fg(HEART)}{caption}\x1b[0m")

        for x, y, age in self.hearts:
            if 0 <= x < cols and 0 <= y < rows:
                # Over the sprite, keep the pixel's colour behind the heart
                # instead of punching a hole to the terminal background.
                under = None
                r, c = y - oy, (x - ox) // 2
                if 0 <= r < H and 0 <= x - ox < W:
                    p = grid[r][c]
                    if p == "X" or (p == "E" and (happy or self.blink)):
                        under = ORANGE
                    elif p == "B":
                        under = BLUSH
                    elif p == "E":
                        under = DARK
                col = mix(HEART, under or DARK, age / 36)
                back = bg(under) if under else ""
                out.append(f"\x1b[{y + 1};{x + 1}H{back}{fg(col)}♥\x1b[0m")

        hint = "click & drag on Clawd to pet · q to quit"
        out.append(f"\x1b[{rows};{max(1, (cols - len(hint)) // 2 + 1)}H\x1b[2m{hint}\x1b[0m")
        return "".join(out)


def main():
    if not sys.stdin.isatty():
        sys.exit("pet_clawd needs an interactive terminal")
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    w = sys.stdout.write
    try:
        tty.setcbreak(fd)
        w("\x1b[?1049h\x1b[?25l\x1b[?1002h\x1b[?1006h")
        clawd, buf = Clawd(), b""
        while True:
            if select.select([fd], [], [], 0.05)[0]:
                buf += os.read(fd, 4096)
                for m in MOUSE_RE.finditer(buf):
                    b, x, y, kind = m.groups()
                    clawd.mouse(int(b), int(x), int(y), kind == b"m")
                rest = MOUSE_RE.sub(b"", buf)
                if b"q" in rest or b"Q" in rest:
                    break
                # Keep a possibly incomplete escape sequence for the next read.
                i = buf.rfind(b"\x1b")
                buf = buf[i:] if i != -1 and not MOUSE_RE.match(buf, i) and len(buf) - i < 32 else b""
            clawd.tick()
            cols, rows = os.get_terminal_size()
            w(clawd.render(cols, rows))
            sys.stdout.flush()
    except KeyboardInterrupt:
        pass
    finally:
        w("\x1b[?1006l\x1b[?1002l\x1b[?25h\x1b[0m\x1b[?1049l")
        sys.stdout.flush()
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)


if __name__ == "__main__":
    main()

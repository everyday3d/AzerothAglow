"""Reads the Azeroth Aglow pixels and drives WLED.

Usage: python azeroth_aglow.py [wled-ip] [--effects] [--reverse]

By default the strip mirrors the colours on screen, left to right, and game events
take it over. --effects uses a zone colour and WLED effects instead. --reverse
flips the strip if left and right come out swapped.
"""
import json, socket, sys, time, urllib.request

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
HOST = ARGS[0] if ARGS else "wled.local"
EFFECTS = "--effects" in sys.argv
REVERSE = "--reverse" in sys.argv
SIZE = 8

COLUMNS = 60               # slices of the screen, spread over the strip
UDP_PORT = 21324           # WLED realtime
HOLD = 2                   # seconds WLED waits after the last frame before reverting

ZONE = (15, 60)            # Running: slow waves in the zone colour
COMBAT = (255, 0, 0)

# (WLED effect, speed) for the colours the addon uses for events
EVENTS = {
    COMBAT: (40, 180),         # combat: Scanner
    (60, 0, 0): (2, 40),       # dead: slow Breathe
    (255, 200, 0): (42, 128),  # level up: Fireworks
    (160, 0, 255): (13, 180),  # boss kill: Theater
    (255, 128, 0): (17, 180),  # legendary: Twinkle
    (0, 255, 0): (3, 200),     # /wled: Wipe
}
LOW_HEALTH = (100, 200)    # Heartbeat

# Events that take the strip over while it is mirroring the screen
TAKEOVER = {(255, 200, 0), (160, 0, 255), (255, 128, 0), (0, 255, 0)}


def near(a, b, tol=40):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def decode(marker, mood, low):
    """Return (color, effect, speed), or None if the addon isn't on screen."""
    if not near(marker, (255, 0, 255)):
        return None
    if low[0] > 180 and low[1] < 80:
        return ((255, 0, 0),) + LOW_HEALTH
    for color, look in EVENTS.items():
        if near(mood, color, 8):
            return (color,) + look
    return (tuple(mood),) + ZONE


def takes_over(state):
    """While mirroring, does this state replace the screen colours?"""
    return state[1] == LOW_HEALTH[0] or state[0] in TAKEOVER


def vivid(r, g, b, boost=1.7):
    """Averaged screen colours look muddy on LEDs, so push them from grey."""
    grey = (r + g + b) / 3
    return tuple(max(0, min(255, int(grey + (c - grey) * boost))) for c in (r, g, b))


def columns(raw, width, height, count=COLUMNS):
    """Average colour of each vertical slice of a BGRA image.

    Skips the top and bottom of the screen, where the UI sits.
    """
    ys = [int(height * (0.10 + 0.65 * i / 15)) for i in range(16)]
    out = []
    for c in range(count):
        xs = [int(width * (c + (i + 0.5) / 4) / count) for i in range(4)]
        r = g = b = 0
        for y in ys:
            row = y * width
            for x in xs:
                p = (row + x) * 4
                b += raw[p]
                g += raw[p + 1]
                r += raw[p + 2]
        n = len(xs) * len(ys)
        out.append((r / n, g / n, b / n))
    return out


def packet(cols, leds, combat=False, reverse=False):
    """A WLED DRGB packet: one colour per LED, taken from the screen slices."""
    colors = []
    for r, g, b in cols:
        if combat:                       # red tint so a fight still shows
            r, g, b = r * 0.6 + 100, g * 0.6, b * 0.6
        colors.append(vivid(r, g, b))
    if reverse:
        colors.reverse()
    data = bytearray([2, HOLD])
    for i in range(leds):
        data += bytes(colors[i * len(colors) // leds])
    return bytes(data)


def post(body):
    req = urllib.request.Request(f"http://{HOST}/json/state", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=2).close()


def send(color, fx, sx):
    # Black second colour and palette 0, so effects use only our colour
    post({"on": True, "transition": 3, "live": False,
          "seg": [{"col": [list(color), [0, 0, 0], [0, 0, 0]],
                   "fx": fx, "sx": sx, "ix": 128, "pal": 0}]})


def led_count():
    with urllib.request.urlopen(f"http://{HOST}/json/info", timeout=5) as r:
        return min(json.load(r)["leds"]["count"], 490)   # DRGB limit


def main():
    import mss
    leds = None
    if not EFFECTS:
        try:
            leds = led_count()
            post({"on": True})
        except OSError as e:
            sys.exit(f"WLED not reachable: {e}")
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    last = None
    smooth = None
    with getattr(mss, "MSS", getattr(mss, "mss", None))() as sct:
        mon = sct.monitors[1]
        region = {"left": mon["left"], "top": mon["top"], "width": SIZE * 3, "height": SIZE}
        print(f"Watching screen, sending to {HOST}. Ctrl+C to stop.")
        while True:
            start = time.monotonic()
            img = sct.grab(region)
            state = decode(*(img.pixel(i * SIZE + SIZE // 2, SIZE // 2) for i in range(3)))
            mirror = bool(state) and not EFFECTS and not takes_over(state)
            if mirror:
                last = None
                full = sct.grab(mon)
                new = columns(full.raw, full.width, full.height)
                smooth = new if smooth is None else [
                    tuple(o * 0.5 + n * 0.5 for o, n in zip(a, b)) for a, b in zip(smooth, new)]
                udp.sendto(packet(smooth, leds, state[0] == COMBAT, REVERSE), (HOST, UDP_PORT))
                time.sleep(max(0, 0.04 - (time.monotonic() - start)))
                continue
            if state and state != last:
                try:
                    send(*state)
                    last = state
                    print("->", state)
                except OSError as e:
                    print("WLED not reachable:", e)
                    time.sleep(2)
            time.sleep(0.1)


if __name__ == "__main__":
    main()

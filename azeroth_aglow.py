"""Reads the Azeroth Aglow pixels and drives WLED.

Usage: python azeroth_aglow.py [wled-ip] [--effects] [--reverse]

By default the strip mirrors the colours on screen, left to right, and game events
take it over. --effects uses a zone colour and WLED effects instead. --reverse
flips the strip if left and right come out swapped.
"""
import json, math, socket, sys, time, urllib.request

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


BLOCKS = 10
BARS = ("health", "power", "cast", "breath", "flight", "target", "foe",
        "sign", "arm", "cool", "party1", "party2", "party3", "party4", "party5")
REGION = (SIZE * BLOCKS, SIZE + 4 * len(BARS))


def extras(pixel):
    """What the addon says beyond the mood colour. pixel(x, y) gives (r, g, b).

    Returns None for an older addon, whose corner holds only three blocks.
    """
    block = [pixel(i * SIZE + SIZE // 2, SIZE // 2) for i in range(BLOCKS)]
    if not near(block[3], (0, 255, 255)):
        return None
    out = {}
    for row, name in enumerate(BARS):
        y = SIZE + row * 4 + 2
        lit = [p for p in (pixel(x, y) for x in range(REGION[0])) if max(p) > 100]
        out[name] = len(lit) / REGION[0]
        out[name + "_color"] = tuple(lit[0]) if lit else (0, 0, 0)
    # an addon before 1.4 has no "sign" row: what is under its corner is just the game
    sign = out["sign_color"]
    new = out["sign"] > 0.9 and (near(sign, (255, 0, 255)) or near(sign, (255, 255, 0)))
    out["kick"] = new and out["arm"] > 0.9 and out["cool"] < 0.03
    party = [(out["party%d" % i], out["party%d_color" % i]) for i in range(1, 6)]
    party = [(share, colour) for share, colour in party if new and share > 0]
    out["group"] = []
    for share, (r, g, b) in party:
        state = "dead" if r > 150 and g < 100 else "away" if r > 80 and g > 80 and b > 80 else "alive"
        out["group"].append((state, share))
    hurt = any(state != "alive" or share < 0.97 for state, share in out["group"])
    if len(out["group"]) < 2 or not (near(sign, (255, 255, 0)) or hurt):
        out["group"] = []
    flags, alert, cast, timers, gauges = block[4], block[5], block[6], block[7], block[8]
    fight = block[9]
    out["targeting"] = fight[0] > 128
    out["foe_casting"] = fight[1] > 128
    out["sweep"] = "start" if fight[2] > 190 else "won" if fight[2] > 80 else None
    out["resting"] = flags[0] > 128
    out["ghost"] = flags[1] > 128
    out["mounted"] = flags[2] if flags[2] > 100 else 0
    out["alert"] = tuple(alert) if max(alert) > 100 else None
    out["casting"] = {2: "casting", 1: "landed", 0: "stopped"}[
        cast.index(max(cast))] if max(cast) > 100 else None
    out["breathing"] = timers[0] > 128
    out["flying"] = timers[1] > 128
    out["flight_known"] = timers[2] > 128
    out["gauges"] = gauges[0] > 128 and (
        gauges[1] > 128 or out["health"] < 0.97 or (gauges[2] > 128 and out["power"] < 0.97))
    return out


def scale(color, k):
    return tuple(max(0, min(255, int(c * k))) for c in color)


def party_scene(group, n, t):
    """The strip in a piece for each member, you first: filled to their health, green to red, blinking when low."""
    out = [(0, 0, 0)] * n
    k = len(group)
    for i, (state, share) in enumerate(group):
        start, end = i * n // k, (i + 1) * n // k - (1 if i < k - 1 else 0)    # a dark LED between pieces
        size = end - start
        for j in range(size):
            if state == "dead":
                out[start + j] = (60, 0, 0)
            elif state == "away":
                out[start + j] = (20, 20, 20)
            elif j < share * size:
                if share < 0.35:
                    out[start + j] = (255, 0, 0) if int(t * 8) % 2 else (60, 0, 0)
                else:
                    out[start + j] = (255, 170, 0) if share < 0.65 else (0, 230, 40)
    return out


def scene(x, n, t):
    """The LED colours for whatever extra is going on, or None to carry on as usual.

    x is what extras() returned, n the number of LEDs, t the time in seconds.
    """
    if x.get("kick"):                             # the one thing that cannot wait
        return [(255, 255, 255) if int(t * 14) % 2 else (0, 0, 0)] * n
    if x["alert"]:
        k = 0.15 + 0.85 * abs(math.sin(t * 4))
        return [scale(x["alert"], k)] * n
    if x["breathing"]:
        air = x["breath"]
        low = air < 0.25
        water = (255, 0, 0) if low else (0, 110, 255)
        k = (1 if int(t * 8) % 2 else 0.25) if low else 1
        return [scale(water, k * (0.8 + 0.2 * math.sin(t * 2 + i / 9))) if i < air * n
                else (0, 0, 8) for i in range(n)]
    if x.get("group"):                            # a healer who ticked it wants this over their own bars
        return party_scene(x["group"], n, t)
    if x["foe_casting"]:
        filled = x["foe"] * n
        return [(235, 190, 255) if abs(i - filled) < 2 else (150, 20, 255) if i < filled
                else (14, 0, 22) for i in range(n)]
    if x["sweep"]:
        reach = min(1, x.get("age", 0) / 0.6) * n / 2
        color = (255, 20, 0) if x["sweep"] == "start" else (0, 255, 90)
        fade = max(0, min(1, (1.2 - x.get("age", 0)) / 0.5))
        return [scale(color, fade) if abs(i - (n - 1) / 2) <= reach else (0, 0, 0) for i in range(n)]
    if x["casting"] == "casting":
        head = x["cast"] * (n - 1)
        tail = max(4, n // 4)
        return [(220, 240, 255) if abs(i - head) < 2
                else scale((60, 120, 255), 1 - (head - i) / tail) if 0 < head - i < tail
                else (4, 4, 14) for i in range(n)]
    if x["casting"] == "landed":
        return [(200, 230, 255)] * n
    if x["casting"] == "stopped":
        return [(255, 0, 0) if int(t * 16) % 2 else (40, 0, 0)] * n
    if x["ghost"]:
        return [scale((120, 170, 255), 0.12 + 0.35 * (0.5 + 0.5 * math.sin(t * 1.3 + i / 14))
                      * (0.5 + 0.5 * math.sin(t * 0.7 - i / 23))) for i in range(n)]
    if x["flying"]:
        at = x["flight"] if x["flight_known"] else (t / 8) % 1
        head = at * (n - 1)
        return [(255, 220, 120) if abs(i - head) < max(2, n // 60)
                else (20, 50, 90) if i < head else (4, 10, 24) for i in range(n)]
    if x["mounted"]:
        move = t * (x["mounted"] - 100) / 4
        return [scale((255, 150, 30), max(0.05, math.sin((i - move) / 4)) ** 3) for i in range(n)]
    if x["targeting"]:
        foe = x["target"]
        red = scale((255, 190, 0), 0.6 + 0.4 * math.sin(t * 9)) if foe < 0.2 else (255, 25, 10)
        if not x["gauges"]:                       # the whole strip is the enemy
            return [red if i < foe * n else (10, 0, 0) for i in range(n)]
        half = n // 2                             # you on one end, the enemy on the other
        out = [(0, 0, 0)] * n
        for i in range(half):
            if i < x["health"] * half:
                out[i] = x["health_color"]
            if i < foe * half:
                out[n - 1 - i] = red
        return out
    if x["gauges"]:
        half = n // 2
        out = [(0, 0, 0)] * n
        for i in range(half):
            if i < x["health"] * half:
                out[i] = x["health_color"]
            if i < x["power"] * half:
                out[n - 1 - i] = x["power_color"]
        return out
    if x["resting"]:
        return [scale((255, 90, 10), 0.35 + 0.18 * math.sin(t * 3 + i * 0.9)
                      + 0.12 * math.sin(t * 7.3 + i * 2.3)) for i in range(n)]
    return None


def frame(colors, reverse=False):
    """A WLED DRGB packet from one colour per LED."""
    data = bytearray([2, HOLD])
    for color in (reversed(colors) if reverse else colors):
        data += bytes(color)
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


class Screen:
    """The screen grabber, which waits and starts over when Windows refuses a grab: a locked or sleeping
    screen, a permission prompt or a change of display mode all do that for a moment."""

    def __init__(self, make, error):
        self.make, self.error = make, error
        self.sct = make()

    def grab(self, region):
        waiting = False
        while True:
            try:
                if self.sct is None:
                    self.sct = self.make()
                img = self.sct.grab(region)
            except self.error:
                if not waiting:
                    print("Windows would not let me read the screen. Waiting for it to come back.")
                    waiting = True
                if self.sct is not None:
                    try:
                        self.sct.close()
                    except Exception:       # it is being thrown away either way
                        pass
                    self.sct = None
                time.sleep(1)
                continue
            if waiting:
                print("The screen is back.")
            return img


def wake():
    """Switch the strip on. Done when the addon shows up, not before, so starting the program leaves the lights alone."""
    try:
        post({"on": True})
        return True
    except OSError as e:
        print("WLED not reachable:", e)
        return False


def main(stop=None):
    """stop is a threading.Event the tray program sets to end the loop."""
    import mss
    from mss.exception import ScreenShotError
    try:
        leds = led_count()
    except OSError as e:
        sys.exit(f"WLED not reachable: {e}")
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    last = None
    smooth = None
    swept, since = None, 0
    awake = False
    screen = Screen(getattr(mss, "MSS", getattr(mss, "mss", None)), ScreenShotError)
    mon = screen.sct.monitors[1]
    region = {"left": mon["left"], "top": mon["top"], "width": REGION[0], "height": REGION[1]}
    print(f"Watching screen, sending to {HOST}. Ctrl+C to stop.")
    while not (stop and stop.is_set()):
        start = time.monotonic()
        img = screen.grab(region)
        state = decode(*(img.pixel(i * SIZE + SIZE // 2, SIZE // 2) for i in range(3)))
        if not state:
            awake, last = False, None
        elif not awake:
            awake = wake()
        # low health and the big moments come first, then the extras, then the screen
        if state and not takes_over(state):
            x = extras(img.pixel)
            if x:
                if x["sweep"] != swept:
                    swept, since = x["sweep"], start
                x["age"] = start - since
            colors = scene(x, leds, start) if x else None
            if colors:
                last, smooth = None, None
                udp.sendto(frame(colors, REVERSE), (HOST, UDP_PORT))
                time.sleep(max(0, 0.04 - (time.monotonic() - start)))
                continue
        mirror = bool(state) and not EFFECTS and not takes_over(state)
        if mirror:
            last = None
            full = screen.grab(mon)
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

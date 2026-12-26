"""Reads the Azeroth Aglow pixels and drives WLED. Usage: python azeroth_aglow.py [wled-ip]"""
import json, sys, time, urllib.request

HOST = sys.argv[1] if len(sys.argv) > 1 else "wled.local"
SIZE = 8


def near(a, b, tol=40):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


ZONE = (15, 60)            # Running: slow waves in the zone colour

# (WLED effect, speed) for the colours the addon uses for events
EVENTS = {
    (255, 0, 0): (40, 180),    # combat: Scanner
    (60, 0, 0): (2, 40),       # dead: slow Breathe
    (255, 200, 0): (42, 128),  # level up: Fireworks
    (160, 0, 255): (13, 180),  # boss kill: Theater
    (255, 128, 0): (17, 180),  # legendary: Twinkle
    (0, 255, 0): (3, 200),     # /wled: Wipe
}
LOW_HEALTH = (100, 200)    # Heartbeat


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


def send(color, fx, sx):
    # Black second colour and palette 0, so effects use only our colour
    body = {"on": True, "transition": 3,
            "seg": [{"col": [list(color), [0, 0, 0], [0, 0, 0]],
                     "fx": fx, "sx": sx, "ix": 128, "pal": 0}]}
    req = urllib.request.Request(f"http://{HOST}/json/state", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=2).close()


def main():
    import mss
    last = None
    with getattr(mss, "MSS", getattr(mss, "mss", None))() as sct:
        mon = sct.monitors[1]
        region = {"left": mon["left"], "top": mon["top"], "width": SIZE * 3, "height": SIZE}
        print(f"Watching screen, sending to {HOST}. Ctrl+C to stop.")
        while True:
            img = sct.grab(region)
            state = decode(*(img.pixel(i * SIZE + SIZE // 2, SIZE // 2) for i in range(3)))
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

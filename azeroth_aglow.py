"""Reads the Azeroth Aglow pixels and drives WLED. Usage: python azeroth_aglow.py [wled-ip]"""
import json, sys, time, urllib.request

HOST = sys.argv[1] if len(sys.argv) > 1 else "wled.local"
SIZE = 8


def near(a, b, tol=40):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def decode(marker, mood, low):
    """Return (color, effect), or None if the addon isn't on screen."""
    if not near(marker, (255, 0, 255)):
        return None
    if low[0] > 180 and low[1] < 80:
        return (255, 0, 0), 2          # 2 = Breathe
    return tuple(mood), 0              # 0 = Solid


def send(color, fx):
    body = {"on": True, "transition": 3,
            "seg": [{"col": [list(color)], "fx": fx, "sx": 200}]}
    req = urllib.request.Request(f"http://{HOST}/json/state", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=2).close()


def main():
    import mss
    last = None
    with mss.mss() as sct:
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

"""Checks what the lights do for the kick strobe and group health, with a made-up screen. Run: py test_effects.py"""
import azeroth_aglow as aglow

S = aglow.SIZE


def screen(bars, cyan=True):
    """bars: name -> (filled share, colour)"""
    def pixel(x, y):
        if y < S:
            return (0, 255, 255) if cyan and x // S == 3 else (0, 0, 0)
        name = aglow.BARS[(y - S) // 4]
        share, colour = bars.get(name, (0, (0, 0, 0)))
        return colour if x < share * aglow.REGION[0] else (0, 0, 0)
    return pixel


green, red, white = (0, 255, 0), (255, 0, 0), (255, 255, 255)
calm, fight = (1, (255, 0, 255)), (1, (255, 255, 0))
x = aglow.extras(screen({"sign": calm, "arm": (1, white)}))
assert x["kick"] and aglow.scene(x, 30, 0.1)[0] == white
x = aglow.extras(screen({"sign": calm, "arm": (1, white), "cool": (0.6, white)}))
assert not x["kick"], "on cooldown"
full = {"party1": (1, green), "party2": (1, green)}
assert aglow.extras(screen(dict(full, sign=calm)))["group"] == [], "all well and out of a fight"
assert len(aglow.extras(screen(dict(full, sign=fight)))["group"]) == 2
x = aglow.extras(screen({"sign": calm, "party1": (1, green), "party2": (0.2, green), "party3": (1, red),
                         "party4": (1, (128, 128, 128))}))
assert [s for s, _ in x["group"]] == ["alive", "alive", "dead", "away"], x["group"]
strip = aglow.scene(x, 43, 0.2)
assert len(strip) == 43 and strip[0] == (0, 230, 40) and strip[9] == (0, 0, 0) and strip[23] == (60, 0, 0), strip
assert aglow.extras(screen({"party1": (1, green), "party2": (1, green), "arm": (1, white)}))["group"] == []
assert not aglow.extras(screen({"arm": (1, white)}))["kick"], "an older addon"
assert aglow.extras(screen({}, cyan=False)) is None
print("all passed")

# Azeroth Aglow

Makes a WLED strip react to World of Warcraft: Forever.

The addon paints three small squares in the top-left corner of the game. The Python
script reads them off the screen and sends the colour to WLED over its JSON API.

| In game | Strip |
|---|---|
| Out of combat | Slow waves in your zone's colour, teal if it has none |
| Combat | Red scanner |
| Health under 35% | Red heartbeat |
| Dead or ghost | Slow dim red breathing |
| Level up | Gold fireworks |
| Boss kill | Purple theater chase |
| Legendary loot | Orange twinkle |
| `/wled` | 5 second green wipe, as a test |

The effects are set in `azeroth_aglow.py` (WLED effect number and speed).

## Install

1. Copy the `AzerothAglow` folder into `World of Warcraft\_forever_\Interface\AddOns`.
2. Restart the game.
3. Install Python 3, then:

```powershell
py -m pip install -r requirements.txt
py azeroth_aglow.py <your WLED address>
```

Without an address the script tries `wled.local`. Press Ctrl+C to stop it.

## Limits

- Windows screen capture of the main monitor. The game must fill it, so the squares
  sit in its top-left corner.
- Hiding the UI (Alt+Z) leaves the strip on its last colour.
- Zone colours are matched on English zone names.

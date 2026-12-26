# Azeroth Aglow

Makes a WLED strip react to World of Warcraft: Forever.

The addon paints three small squares in the top-left corner of the game. The Python
script reads them off the screen and sends the colour to WLED over its JSON API.

| In game | Strip |
|---|---|
| Out of combat | A colour for your zone, teal if it has none |
| Combat | Red |
| Health under 35% | Breathing red |
| Dead or ghost | Dim red |
| Level up | Gold flash |
| Boss kill | Purple flash |
| Legendary loot | Orange flash |
| `/wled` | 5 second green test flash |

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

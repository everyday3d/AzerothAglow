<p align="center"><img src="docs/logo.png" alt="Azeroth Aglow" width="320"></p>

# Azeroth Aglow

Your WLED light strip plays along with World of Warcraft: Forever. It mirrors the
colours on your screen, turns reddish in combat, and reacts to low health, level ups,
boss kills and legendary loot.

It comes in two parts, and you need both:

- **the addon**, which shows the game's state as a small patch of coloured squares in the top-left corner
- **the app** (`AzerothAglow.exe`), which reads your screen and talks to WLED. No Python needed

## What you need

- World of Warcraft: Forever on Windows
- A light strip running [WLED](https://kno.wled.ge/), on the same network as your PC

## 1. Install the addon

Install **Azeroth Aglow** with the CurseForge app. Or copy the `AzerothAglow` folder into
`World of Warcraft\_forever_\Interface\AddOns`. Then restart the game.

## 2. Get the app

[**Download AzerothAglow.exe**](https://github.com/everyday3d/AzerothAglow/releases/latest/download/AzerothAglow.exe),
put it anywhere you like and double-click it.

**Expect a blue warning box.** We are a small developer and our app is new and not code-signed, so Windows will likely say
**"Windows protected your PC"**. Click **More info**, then **Run anyway**. The full source is here if you would rather read it first.

The app looks for your WLED strip on your home network. If it finds one it just uses it; if it
finds several, or none, it asks you which.

## 3. Play

It sits by the clock. Right-click its icon to:

- say the strip starts on your right
- use zone effects instead of your screen's colours
- start it with Windows
- choose a different strip
- quit

Type `/wled` in game: the strip wipes green for 5 seconds.

It keeps its settings and a log in `%APPDATA%\AzerothAglow`.

## Running the Python script instead

If you would rather run the script than the app, this is how. The app's tray menu does what the
command line options below do.

### Install Python

Download Python 3 from [python.org](https://www.python.org/downloads/) and run the
installer. Tick **Add python.exe to PATH**.

### Get the script

[**Download AzerothAglow-script.zip**](https://github.com/everyday3d/AzerothAglow/releases/latest/download/AzerothAglow-script.zip)
and unzip it somewhere easy, for example `C:\AzerothAglow`.

Open PowerShell (press Start, type `powershell`, press Enter) and install the one
package the script needs:

```powershell
py -m pip install mss
```

### Find your WLED address

It is the address you type into a browser to open your strip's WLED page, such as
`192.168.0.50`. The WLED app and your router's device list show it too.

You type it at the end of the command below. You do not need to count your lights: the
script asks WLED.

### Run it

In PowerShell, using your own address:

```powershell
py C:\AzerothAglow\azeroth_aglow.py 192.168.0.50
```

Leave that window open while you play. Type `/wled` in game: the strip wipes green for
5 seconds. Press Ctrl+C in the window to stop.

## Which end your strip starts at

The strip's first light is usually at the end wired to the controller. As you sit at your
screen:

- **Starts on your left:** nothing to add.
- **Starts on your right:** add `--reverse` to the command:

```powershell
py C:\AzerothAglow\azeroth_aglow.py 192.168.0.50 --reverse
```

Not sure? Run it without, then turn your character so something bright is on the left of
the screen. If the right end of the strip lights up, add `--reverse`.

The screen is mapped along the strip from one end to the other, so it suits a strip in a
straight line. A strip wrapped around the monitor won't line up with each side. The script
reads how many lights you have from WLED.

## Pick your effects in game

Type `/wled` for a window of tick boxes. `/wled test` turns the strip green for five seconds.

| Tick box | What the strip does |
|----------|---------------------|
| Cast bar | A light runs along the strip as you cast, flashes when it lands, stutters red if interrupted |
| Breath meter | Blue water that drains while you are underwater, blinking red near the end |
| Health and power gauges | In a fight or when hurt: health from one end, mana, rage or energy from the other |
| Inn fireside | A warm flicker while you rest |
| Alerts | Pulses for a whisper (pink), ready check (green), summon (purple), battleground (orange) |
| Ghost mode | Drifting pale blue while you are a ghost, a white burst when you are back |
| Flight paths | A light travels the strip. From the second flight on a route, it arrives when you do |
| Mount | An orange chase that speeds up with you |
| Target health | In a fight the strip is your enemy's health, gold below 20%. With the gauges ticked, you are on one end and the enemy on the other |
| Enemy casting | A purple bar fills while your target casts |
| Fight start and end | A red sweep out from the middle as you pull, a green one when you come out alive |
| Aggro warning | An orange flash when something turns on you while you are in a group |
| Kick now | A fast white strobe when your target is casting and your interrupt is ready |
| Group health | Off until you tick it. In a party the strip splits into a piece for each of you, filled to their health: green, then amber, then blinking red. It shows in a fight or when someone is hurt |
| Loot colours | A short flash in green, blue or purple for what you just picked up |

The addon and the app (or script) have to be the same version for these.

| Add to the command | What it does |
|---|---|
| `--reverse` | Flips the strip, if left and right come out swapped |
| `--effects` | A colour for your zone and WLED effects, instead of mirroring the screen |

## What the strip does

While mirroring (the normal mode), the strip follows your screen from left to right,
with a red tint in combat. These take it over:

| In game | Strip |
|---|---|
| Health under 35% | Red heartbeat |
| Level up | Gold fireworks |
| Boss kill | Purple theater chase |
| Legendary loot | Orange twinkle |
| `/wled` | Green wipe |

With `--effects` it also shows slow waves in your zone's colour out of combat, a red
scanner in combat, and slow dim red breathing while you are dead.

## If nothing happens

- **"WLED not reachable"**: the address is wrong, or the strip is on another network.
- **Nothing is printed and nothing changes**: the script can't see the coloured squares. Run
  the game full screen or maximised on your main monitor, with the UI showing.
- **`py` is not recognised**: install Python again from python.org.

## Limits

- The script watches your main monitor only.
- Hiding the UI (Alt+Z) stops the mirroring.
- Zone colours in `--effects` mode are matched on English zone names.

## Source code

All rights reserved. The source is here for anyone to read; please don't copy or redistribute it. See [LICENSE](LICENSE).

- `azeroth_aglow.py`: reads the screen and drives the strip
- `azeroth_aglow_app.py`: the tray app around it
- `AzerothAglow/`: the addon
 build the exe yourself: `py -m pip install pyinstaller mss pillow`, then `.\tools\build_exe.ps1`.

## Get BoxerUI

[![BoxerUI: the all-in-one UI](https://raw.githubusercontent.com/everyday3d/BoxerUI/main/art/header.png)](https://www.curseforge.com/wow/addons/boxerui)

**[BoxerUI](https://www.curseforge.com/wow/addons/boxerui)** is our all-in-one UI: one download, one glass look, one very good boxer.

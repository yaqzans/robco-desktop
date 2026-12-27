# RobCo Desktop

A Fallout-style terminal that replaces your Linux desktop. It looks like an old RobCo monitor, but it works: open apps, search files, manage projects, write notes, play radio and hack a terminal, with the mouse or the keyboard.

![Main screen](screenshots/main.png)

| Hacking minigame | Radio |
|---|---|
| ![Hacking](screenshots/hack.png) | ![Radio](screenshots/radio.png) |

| Amber mode | Startup |
|---|---|
| ![Amber](screenshots/amber.png) | ![Startup](screenshots/boot.png) |

| Quest log | Startup screen |
|---|---|
| ![Quest log](screenshots/quests.png) | ![Startup screen](screenshots/startup.png) |

| Search | Projects |
|---|---|
| ![Search](screenshots/search.png) | ![Projects](screenshots/projects.png) |

| Sound settings | A glitch |
|---|---|
| ![Sound settings](screenshots/sounds.png) | ![Glitch](screenshots/glitch.png) |

## Features

- **Search:** start typing to find apps, projects, files and pages. It also does sums (`12*7`), starts timers (`timer 10 tea`) and searches the web.
- **Projects:** lists `~/Projects` with git status. Open Claude Code in a project, start a new one, or download one from GitHub.
- **Quest log:** your to-do list as quests with objectives, XP and levels.
- **System messages:** low battery, finished downloads, waiting updates and timers are typed on the prompt line. Click a message to act on it.
- **Holotapes:** notes, saved as plain text in `~/Documents/Holotapes`.
- **Radio:** internet stations, controls for Spotify and other players, and a live visualizer.
- **Hacking minigame:** guess the password in four tries. Matching brackets remove duds or restore your attempts. Four security levels, with XP for each win.
- **Working casing:** every part of the control deck does something. See below.
- **Info panel:** time, battery and open windows. Weather is optional.
- **Old monitor feel:** worn metal casing modelled on the in-game terminals, curved glass, scanlines, afterglow, a picture jolt between pages, flicker, static, rolling and tearing faults, startup text, switch-off effect, screensaver, and green or amber text.
- **Sounds:** generated from scratch, with separate volume and on/off switches.

## Requirements

Made on Linux Mint 22 with Cinnamon on X11. Other X11 desktops may work but haven't been tested. Wayland isn't supported.

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0 \
  gir1.2-gstreamer-1.0 gstreamer1.0-plugins-good gstreamer1.0-pulseaudio pulseaudio-utils curl git
```

Optional: `gcc`, which makes drawing about twice as fast (the installer uses it if it's there), [Claude Code](https://code.claude.com/docs/en/setup), [GitHub CLI](https://cli.github.com) and Spotify. The command line entries use `gnome-terminal`.

## Install

Download this repository, open a terminal in its folder and run:

```bash
./install.sh
```

It installs for your user only and doesn't need sudo. It also downloads two fonts (Fixedsys Excelsior and VT323), hides normal desktop icons, and starts the terminal at login.

## Use

The terminal is your desktop, so it sits behind your windows. Press **Super+D** (Windows key + D) to show it.

| Input | Action |
|---|---|
| Click | Open an entry |
| Right-click | Back to the main menu |
| Type | Search |
| Hold a knob and move up or right, or scroll over it | Turn it up (down or left turns it down) |
| Up / Down, Enter | Move and select |
| Escape | Back |

### The control deck

| Part | What it does |
|---|---|
| DISK, NET and CELL lamps | Blink with real disk and network activity. CELL is steady when fine, blinks slowly when charging and fast when low |
| CLAUDE, WEB, FILES, RADIO | Open the Claude app, your browser, your folders and the radio |
| Speaker slots | Radio on or off. They glow while it plays |
| VOLUME, BRIGHT | Smooth volume and screen brightness |
| COLOR | Green or amber |
| LOCK | Lock the screen |
| Orange button | Power menu |
| Bare metal | Hit it and see |

Color, brightness, effects, screensaver and weather are on the **Display** page. Radio stations are listed near the top of `extras.py`.

## Startup and login screens (optional)

Makes the computer start, shut down and log in like a RobCo terminal. This one changes system files, so it needs sudo. Made for Linux Mint.

```bash
sudo ./install-boot.sh            # install
sudo ./install-boot.sh --remove   # put the old ones back
```

## Uninstall

```bash
./uninstall.sh
```

This brings your desktop icons back. Your holotapes and projects are kept.

## Privacy

There is no tracking. It goes online only to play radio, talk to GitHub when you use those entries, and look up weather if you enter a city, which is sent to [Open-Meteo](https://open-meteo.com).

## Development

- `robco.py`: window, drawing, basic pages and the minigame
- `extras.py`: search, projects, holotapes, radio, info panel and effects
- `quests.py`, `notices.py`: quest log, system messages and timers
- `boot/`: startup and login screens, drawn by `tools/make_boot.py`
- `warp.c`: bends the picture onto the glass. Without it, a slower Python version is used
- `tools/make_sounds.py`: generates the sounds
- `tools/make_casing.py`: draws the casing (needs Pillow and numpy)

Run the tests, which also save a picture of every page:

```bash
mkdir -p /tmp/shots && python3 robco.py --shots /tmp/shots
```

If it crashes, it restarts itself and logs the reason in `~/.local/share/robco/error.log`.

## Disclaimer

An unofficial fan project, not affiliated with or endorsed by Bethesda. Fallout and RobCo belong to their owners. It contains no files from the games.

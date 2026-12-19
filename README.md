# Screenshot Organizer

A small Python tool for [Hyprland](https://hypr.land/) that watches your screenshots folder and automatically sorts every new screenshot into a folder named after the app it was taken in.

A screenshot of a Claude tab in Brave becomes `Browser/Claude_19-12-2026-11-44-06.png`, a terminal screenshot becomes `Terminal/Foot_...png`, and so on. Rules live in a simple config file, so adding a new app does not require touching the code.

## How it works

1. [`watchdog`](https://pypi.org/project/watchdog/) watches the screenshots folder for new files.
2. When a file appears, the script asks Hyprland (`hyprctl`) which window is active.
3. If the active window is `swappy` (the screenshot editor), it takes the previously focused window instead, i.e. the one you actually captured.
4. The window's `class` and `title` are matched against the rules in `config.toml`. The first matching rule wins.
5. The file is moved to `<screenshots dir>/<folder>/` and renamed to `<prefix>_<dd-mm-YYYY-HH-MM-SS>.png`.

If no rule matches, the file goes to `Other/Screenshot_<timestamp>.png`. If a name is already taken, a counter (`_1`, `_2`, ...) is added.

## Requirements

- Linux with [Hyprland](https://hypr.land/) (the `hyprctl` command must be available)
- Python 3.11+ (uses the built-in `tomllib`)
- [`watchdog`](https://pypi.org/project/watchdog/)
- A screenshot workflow that saves files into one folder, e.g. `grim` + `slurp` + `swappy`

## Installation

```bash
git clone https://github.com/mayhemGG1/screenshot_organizer.git
cd screenshot_organizer
```

Install `watchdog`, either with pip:

```bash
pip install -r requirements.txt
```

or, on Arch Linux:

```bash
sudo pacman -S python-watchdog
```

## Usage

```bash
python screenshot_organizer.py ~/Pictures/Screenshots
```

The argument is the folder where your screenshots are saved. Subfolders (`Browser`, `Terminal`, ...) are created inside it automatically. Stop the script with `Ctrl+C`.

## Configuration

Rules are defined in `config.toml`, next to the script. Each rule is a `[[rules]]` block:

```toml
[[rules]]
class = "brave-browser"
title = "claude"
folder = "Browser"
prefix = "Claude"

[[rules]]
class = "foot"
folder = "Terminal"
prefix = "Foot"
```

| Field    | Required | Description                                                          |
|----------|----------|----------------------------------------------------------------------|
| `class`  | yes      | Part of the window class to match                                    |
| `title`  | no       | Part of the window title to match. If omitted, any title matches     |
| `folder` | yes      | Subfolder the screenshot is moved to                                 |
| `prefix` | yes      | Beginning of the new file name                                       |

Matching rules:

- Matching is **case-insensitive** and checks whether the value is *contained* in the class/title, not whether it is equal.
- Rules are checked **top to bottom, and the first match wins**. Put specific rules above general ones.

To find the `class` and `title` of a window, focus it and run:

```bash
hyprctl activewindow
```

or list all windows with `hyprctl clients`.

## Autostart

### Hyprland 0.55+ (Lua config)

Add this to your `hyprland.lua`, using full paths:

```lua
hl.on("hyprland.start", function()
  hl.exec_cmd("/usr/bin/python /path/to/screenshot_organizer.py /path/to/Screenshots")
end)
```

Keep the command inside `hyprland.start`, otherwise it runs again on every config reload.

### Older Hyprland (hyprlang config)

Add this to `hyprland.conf`:

```ini
exec-once = /usr/bin/python /path/to/screenshot_organizer.py /path/to/Screenshots
```

Check that it is running after login:

```bash
pgrep -af screenshot_organizer
```

## Project structure

```
screenshot_organizer/
├── screenshot_organizer.py   # the script
├── config.toml               # sorting rules
├── requirements.txt
├── .gitignore
└── README.md
```

## Known limitations

- Hyprland only: window detection relies on `hyprctl`.
- Every new file in the watched folder is moved and renamed, not only `.png` files.
- The `swappy` handling assumes the captured window is the previously focused one.

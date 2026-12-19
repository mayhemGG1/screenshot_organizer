from __future__ import annotations

import logging
import shutil
import sys
import time
from pathlib import Path
import tomllib

import subprocess
import json

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from datetime import datetime

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger(__name__)

def load_rules():
    path = Path(__file__).with_name("config.toml")
    with open(path, "rb") as f:
        data = tomllib.load(f)
    return data["rules"]

def hyprctl_json(subcommand):
    try:
        result = subprocess.run(["hyprctl", subcommand, "-j"], capture_output=True, text=True)
        if result.returncode != 0:
            logger.warning(result.stderr)
            return None
    except FileNotFoundError:
        logger.warning("Not found file: hyprctl")
        return None
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        logger.warning("Output empty or this not a JSON")
        return None
    return data


def get_window():
    data = hyprctl_json("activewindow")
    if data is None:
        return None
    window_info = {
        "class": data.get("class"),
        "title": data.get("title"),
    }
    if data.get("class") == "swappy":
        data_swappy = hyprctl_json("clients")
        if data_swappy is None:
            return None
        for dat in data_swappy:
            focus = dat.get("focusHistoryID")
            if focus == 1:
                window_swappy = {
                    "class": dat.get("class"),
                    "title": dat.get("title"),
                }
                return window_swappy
    return window_info
    

def match_rule(window, rules):
    if window is None:
        return "Other", "Screenshot"
    title = window.get("title")
    clas = window.get("class")
    if title is None:
        return "Other", "Screenshot"
    for rule in rules:
        if (rule["class"].lower() in clas.lower()) and (rule.get("title", "").lower() in title.lower()):
            return rule["folder"], rule["prefix"]
    return "Other", "Screenshot"

class FileOrganizerHandler(FileSystemEventHandler):
    def __init__(self, base_dir: Path, rules) -> None:
        self.base_dir = base_dir
        self.rules = rules

    def on_created(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        window = get_window()
        folder, prefix = match_rule(window, self.rules)
        source = Path(event.src_path)
        logger.info("New file: %s; window: %s; folder: %s; prefix: %s", source.name, window, folder, prefix)
        target_dir = self.base_dir / folder
        target_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%d-%m-%Y-%H-%M-%S")
        base_name = f"{prefix}_{timestamp}"
        new_name = f"{prefix}_{timestamp}{source.suffix}"
        target = target_dir / new_name
        counter = 1
        while target.exists():
            target = target_dir / f"{base_name}_{counter}{source.suffix}"
            counter += 1
        try:
            shutil.move(str(source), str(target))
            logger.info("Moved %s -> %s", source.name, target)
        except OSError as error:
            logger.warning(f"Error in move {new_name}. Error: {error}")
            return


path = sys.argv[1] if len(sys.argv) > 1 else sys.exit("Usage: python screenshot_organizer.py <screenshots_dir>\nExample: python screenshot_organizer.py ~/Pictures/Screenshots")
base_dir = Path(path).resolve()


event_handler = FileOrganizerHandler(base_dir, load_rules())
observer = Observer()
observer.schedule(event_handler, str(base_dir), recursive=False)
observer.start()

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    logger.info("Зупинено користувачем.")
finally:
    observer.stop()
    observer.join()
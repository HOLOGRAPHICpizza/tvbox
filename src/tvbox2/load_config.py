from .shared import *

import tomllib
import json

CONFIG_DIR = Path.home() / ".config"
CONFIG_FILE = CONFIG_DIR / "tvbox.toml"
STATE_DIR = Path.home() / ".local" / "state"
STATE_FILE = STATE_DIR / "tvboxstaterc"

DEFAULT_CONFIG = """\
gpiozero_enabled = false    # enable gpiozero for Raspberry Pi
lirc_enabled = false        # enable LIRC support

media_dir = "~/tvbox_media"

fullscreen = false          # enable full-screen mode
splash_min = 2              # minimum number of seconds to display splash screen
splash_max = 25             # maximum number of seconds to display splash screen
vaapi_enabled = false       # vlc option to make hardware decoding work on Intel i5 skylake graphics
pause_delay = 0.8           # delay after switching to a paused channel before actual pause
"""

DEFAULT_STATE = {
    'last_channel': 1,   # default to channel 1
    'channel_clocks': {}
}

def load_config() -> dict:
    # ensure config file exists
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG_FILE.exists():
        pwint(f"Creating default config at {CONFIG_FILE}")
        CONFIG_FILE.write_text(DEFAULT_CONFIG, encoding="utf-8")

    # load and return toml config
    # tomllib requires the file to be opened in read-binary ('rb') mode
    with open(CONFIG_FILE, "rb") as f:
        return tomllib.load(f)

def load_state():
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        with open(STATE_FILE, 'r') as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        pwint(f"Could not read {STATE_FILE}")
        return DEFAULT_STATE
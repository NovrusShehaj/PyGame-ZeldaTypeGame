"""Engine constants: window, timing, tiles, draw order and colours.

Weapon stats, player tuning, object hitboxes and key bindings live in ``data/*.toml``.
"""

WIDTH = 1280
HEIGHT = 720
FPS = 60
TILESIZE = 64

# Seconds simulated by one frame. A stall longer than this cannot teleport the player.
MAX_DT = 0.05

MAP_COLS = 57
MAP_ROWS = 50

# Draw order for future UI. The world itself is Y-sorted rather than layered.
LAYER_GROUND = 0
LAYER_GRASS = 1
LAYER_OBJECT = 2
LAYER_PLAYER = 3
LAYER_WEAPON = 4
LAYER_DEBUG = 10

COLOR_BLACK = "black"
COLOR_WHITE = "white"
COLOR_DEBUG_TEXT = "White"
COLOR_DEBUG_BG = "Black"

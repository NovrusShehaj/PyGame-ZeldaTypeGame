"""Engine constants: window, timing, tiles, draw order and colours.

Weapon stats, player tuning, object hitboxes and key bindings live in ``data/*.toml``.
"""

WIDTH = 1280
HEIGHT = 720
FPS = 60
TILESIZE = 64

# The window caption and the name used by menus and the credits.
GAME_TITLE = "The Hollow Shrine"

# Seconds simulated by one frame. A stall longer than this cannot teleport the player.
MAX_DT = 0.05

# Attack feel: the weapon appears after the wind-up and disappears before the lock ends.
ATTACK_WINDUP_MS = 48
ATTACK_RECOVERY_MS = 64

# A hit this large freezes the action for a few frames and shakes the camera.
HEAVY_HIT = 20
HIT_STOP_FRAMES = 3

# How quickly the camera catches the clamped target. Higher is snappier.
CAMERA_LERP = 10.0

# The area the game opens in, and the spawn point inside it.
START_AREA = "overworld"
START_SPAWN = "start"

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

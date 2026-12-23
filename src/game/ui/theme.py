"""Colours, sizes and the font used by the HUD and menus.

The font is Wingtip Pixel by SpritePilot, CC0 1.0. It is drawn on an 8 px grid, so
only sizes that are multiples of 8 stay sharp.
"""

FONT_NAME = "wingtip-pixel.ttf"
FONT_SMALL = 16
FONT_MEDIUM = 32
FONT_LARGE = 48

HEALTH = (196, 48, 48)
ENERGY = (48, 140, 210)
BAR_BG = (16, 16, 20)
BAR_BORDER = (236, 236, 236)
EXP = (240, 214, 96)
HIGHLIGHT = (255, 206, 64)
PANEL = (12, 16, 28)
PANEL_EDGE = (220, 220, 230)
TEXT = (240, 240, 240)
DIM = (0, 0, 0, 150)
FADE = (0, 0, 0)
MUTED = (150, 150, 160)
# Drop shadow under HUD text, so labels stay readable on the shrine's pale floor.
TEXT_SHADOW = (8, 10, 18)

BAR_WIDTH = 220
BAR_HEIGHT = 18
BOX = 68
MARGIN = 16

SPAWN_COLORS = {
    390: (80, 190, 70),
    391: (90, 220, 255),
    392: (240, 140, 40),
    393: (180, 80, 220),
    394: (255, 255, 255),
}
SPAWN_NAMES = {390: "bamboo", 391: "spirit", 392: "raccoon", 393: "squid", 394: "player"}

"""Colours, sizes and the font used by the HUD and menus.

``joystix.ttf`` is flagged in CREDITS.md and must be replaced before release.
"""

FONT_NAME = "joystix.ttf"
FONT_SMALL = 14
FONT_MEDIUM = 18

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
MUTED = (150, 150, 160)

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

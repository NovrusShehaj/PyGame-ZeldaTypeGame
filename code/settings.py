from paths import asset

# game setup
WIDTH = 1280
HEIGHT = 720
FPS = 60
TILESIZE = 64

PLAYER_SPAWN_ID = 394

# weapons
weapon_data = {
    "sword": {
        "cooldown": 100,
        "damage": 15,
        "graphic": asset("graphics", "weapons", "sword", "full.png"),
    },
    "lance": {
        "cooldown": 400,
        "damage": 30,
        "graphic": asset("graphics", "weapons", "lance", "full.png"),
    },
    "axe": {
        "cooldown": 300,
        "damage": 20,
        "graphic": asset("graphics", "weapons", "axe", "full.png"),
    },
    "rapier": {
        "cooldown": 50,
        "damage": 8,
        "graphic": asset("graphics", "weapons", "rapier", "full.png"),
    },
    "sai": {
        "cooldown": 80,
        "damage": 10,
        "graphic": asset("graphics", "weapons", "sai", "full.png"),
    },
}

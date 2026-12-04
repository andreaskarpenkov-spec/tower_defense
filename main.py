import calendar
import json
import math
import multiprocessing
import os
import random
import subprocess
import sys
from datetime import date, datetime, timedelta

import pygame
import wiki_sync

pygame.init()

WIDTH, HEIGHT = 840, 640
FPS = 60
ACHIEVEMENT_CHECK_INTERVAL = 10.0
GRID_SIZE = 40
PATH_WIDTH = 36
START_MONEY = 120
START_LIVES = 8
MINE_COST = 65
MINE_DAMAGE = 160
WALKER_COST = 60
WALKER_DAMAGE = 24
MEDIC_TOUCH_RANGE = 26
MEDIC_HEAL_RATE = 30
FONT = pygame.font.SysFont("arial", 18)
BACKSTORY_TITLE_FONT = pygame.font.SysFont("arial", 34, bold=True)
PI_FISH_MARKER_FONT = pygame.font.SysFont("arial", 12, bold=True)
MATRIX_RAIN_FONT = pygame.font.SysFont("monospace", 10, bold=True)
ALLY_BADGE_FONT = pygame.font.SysFont("arial", 8, bold=True)

TOWER_TYPES = {
    "basic": {
        "name": "Basic",
        "range": 140,
        "cooldown": 0.75,
        "damage": 18,
        "cost": 75,
        "color": (40, 110, 200),
        "ring": (100, 180, 240),
    },
    "warden": {
        "name": "Warden",
        "range": 180,
        "cooldown": 0.9,
        "damage": 30,
        "cost": 0,
        "win_cost": 1,
        "color": (130, 180, 110),
        "ring": (180, 240, 160),
    },
    "nova": {
        "name": "Nova",
        "range": 200,
        "cooldown": 1.3,
        "damage": 48,
        "cost": 0,
        "win_cost": 2,
        "color": (170, 110, 210),
        "ring": (220, 160, 255),
    },
    "mine_tower": {
        "name": "Mine Tower",
        "range": 170,
        "cooldown": 1.2,
        "damage": 30,
        "cost": 140,
        "color": (215, 150, 90),
        "ring": (255, 210, 150),
    },
    "rapid": {
        "name": "Rapid",
        "range": 110,
        "cooldown": 0.35,
        "damage": 10,
        "cost": 90,
        "color": (180, 180, 60),
        "ring": (220, 220, 120),
    },
    "sniper": {
        "name": "Sniper",
        "range": 220,
        "cooldown": 1.4,
        "damage": 40,
        "cost": 120,
        "color": (140, 40, 180),
        "ring": (200, 120, 230),
    },
    "freeze": {
        "name": "Freeze",
        "range": 150,
        "cooldown": 1.8,
        "damage": 8,
        "cost": 110,
        "color": (110, 190, 255),
        "ring": (170, 230, 255),
    },
    "cactus": {
        "name": "Cactus",
        "range": 0,
        "cooldown": 0.6,
        "damage": 32,
        "cost": 95,
        "color": (80, 165, 85),
        "ring": (145, 220, 125),
    },
    "phantom": {
        "name": "Phantom",
        "range": 190,
        "cooldown": 0.9,
        "damage": 34,
        "cost": 150,
        "color": (95, 180, 195),
        "ring": (145, 230, 240),
    },
    "milk_bob": {
        "name": "Milk Bob",
        "range": 175,
        "cooldown": 1.6,
        "damage": 28,
        "cost": 175,
        "color": (245, 245, 225),
        "ring": (255, 255, 245),
    },
    "boinger": {
        "name": "Boinger",
        "range": 170,
        "cooldown": 1.1,
        "damage": 14,
        "cost": 100,
        "color": (120, 220, 220),
        "ring": (180, 250, 255),
        "move_speed": 120,
    },
    "spawner": {
        "name": "Spawner",
        "range": 0,
        "cooldown": 1.5,
        "damage": 0,
        "cost": 0,
        "win_cost": 5,
        "color": (210, 180, 100),
        "ring": (255, 220, 150),
    },
    "gunner": {
        "name": "Runny Pew-Pew",
        "range": 155,
        "cooldown": 0.65,
        "damage": 24,
        "cost": 130,
        "color": (220, 100, 70),
        "ring": (255, 170, 130),
        "move_speed": 70,
    },
}

TOWER_UNLOCK_WAVES = {
    "basic": 1,
    "mine_tower": 99,
    "rapid": 2,
    "sniper": 3,
    "freeze": 4,
    "boinger": 5,
    "walker": 6,
    "gunner": 6,
    "phantom": 7,
    "milk_bob": 8,
    "mine": 2,
}
TOWER_DIRECTORY_SHORTCUTS = (
    ("1", "basic"),
    ("2", "rapid"),
    ("3", "sniper"),
    ("4", "mine"),
    ("5", "freeze"),
    ("6", "boinger"),
    ("7", "walker"),
    ("8", "mine_tower"),
    ("9", "warden"),
    ("0", "nova"),
    ("A", "spawner"),
    ("B", "gunner"),
    ("C", "cactus"),
    ("D", "phantom"),
    ("E", "milk_bob"),
)

SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savegame.json")
MAP_UNLOCK_COST = 20
MAP_UNLOCK_COSTS = {"Spiral": MAP_UNLOCK_COST, "Roundabout": 30}
STICKMAN_COSTUMES = {
    "classic": {"name": "Classic", "price": 0, "body": (35, 35, 48), "accent": (255, 220, 90), "shirt": (205, 65, 65), "hat": (255, 240, 180)},
}
STICKMAN_HATS = {
    "classic": {"name": "Sick-man Hat", "price": 0},
    "loser": {"name": "Loser Hat", "price": 10},
    "war": {"name": "War Helmet", "price": 5},
    "wizard": {"name": "Wizard Hat", "price": 15},
    "headphones": {"name": "Headphones", "price": 10},
    "graduation": {"name": "Graduation Hat", "price": 10},
    "bicycle": {"name": "Bicycle Helmet", "price": 10},
    "cardboard": {"name": "Cardboard Box", "price": 15},
    "powder": {"name": "Chef Hat", "price": 10},
}
STICKMAN_LEGS = {
    "classic": {"name": "Bare Feet", "price": 0},
    "hermes": {"name": "Hermes Sandals", "price": 10},
    "boots": {"name": "Boots", "price": 5},
}
STICKMAN_SUITS = {
    "classic": {"name": "Default Suit", "price": 0},
    "fish": {"name": "Fish Suit", "price": 70},
    "cactus": {"name": "Cactus Suit", "price": 45},
    "jetpack": {"name": "Jetpack", "price": 50},
}
STICKMAN_OBJECTS = {
    "none": {"name": "No Object", "price": 0},
    "magic_hat": {"name": "Magic Hat", "price": 75},
    "sword": {"name": "Sword", "price": 50},
}

ACHIEVEMENTS = {
    "developer_mode": {"name": "Hacker", "description": "Open developer mode"},
    "the_beginning": {"name": "The Beginning", "description": "Place your first tower"},
    "first_wave": {"name": "First Wave", "description": "Clear wave 1"},
    "wave_six": {"name": "Wave Six", "description": "Clear wave 6"},
    "spiral_map": {"name": "Spiral Map", "description": "Unlock the Spiral map"},
    "first_costume": {"name": "Style Check", "description": "Buy a costume item"},
    "code_rain": {"name": "Code Rain", "description": "Clear wave 3"},
    "bullet_time": {"name": "Bullet-Time Tactician", "description": "Clear wave 4 without losing a life"},
    "matrix_dodge": {"name": "Matrix Dodge", "description": "Make a flyer evade a tower"},
    "exit_construct": {"name": "Exit the Construct", "description": "Win the campaign"},
    "slaver": {"name": "Slaver", "description": "Win the campaign using only one type of tower"},
    "poor_choice": {"name": "Poor Choice", "description": "Win the campaign without upgrading a tower"},
}
BESTIARY = {
    "ground": {"name": "Ground", "speed": "standard", "notes": "The basic enemy that marches down the path."},
    "flyer": {"name": "Flyer", "speed": "fast and evasive", "notes": "A winged enemy that dodges towers and appears in later waves."},
    "shooter": {"name": "Shooter", "speed": "mid-speed with ranged fire", "notes": "This enemy launches projectiles at nearby towers."},
    "lightning": {"name": "Lightning", "speed": "3x regular speed", "notes": "A blinding fast enemy that first appears in wave 6."},
    "shielder": {"name": "Shielder", "speed": "slow but stubborn", "notes": "A wave 6 defender that carries an orbiting shield that blocks incoming projectiles."},
    "ghost": {"name": "Ghost", "speed": "standard", "notes": "A wave 7 spirit that flashes visible for 10 sec then invisible for 5 sec."},
    "medic": {"name": "Medic", "speed": "standard", "notes": "A wave 9 support enemy that heals nearby allies when they touch."},
    "present": {"name": "Present", "speed": "standard", "notes": "A surprise enemy that sometimes emerges from gift boxes on the Present Maze."},
    "cake": {"name": "Cake", "speed": "standard", "notes": "A birthday treat that drops from the sky onto the path on Birthday Rush."},
    "earth": {"name": "Earth", "speed": "standard", "notes": "An Earth Day enemy that emerges away from the path and joins the route."},
    "pi": {"name": "Pi", "speed": "standard", "notes": "A Pi Day enemy shaped like the Greek letter pi."},
    "pie": {"name": "Pie", "speed": "standard", "notes": "A Pi Day enemy shaped like a slice of pie."},
    "chocolate": {"name": "Chocolate Monster", "speed": "standard", "notes": "Hatches from an Easter egg on That's the easter bunny!."},
    "earth": {"name": "Earth", "speed": "standard", "notes": "An Earth Day enemy that emerges away from the path and joins the route."},
}
ACHIEVEMENT_POPUP_SECONDS = 5.0
ACHIEVEMENT_POPUPS = []


def queue_achievement_popup(achievement_id):
    if achievement_id not in ACHIEVEMENTS:
        return False
    if any(popup["achievement_id"] == achievement_id for popup in ACHIEVEMENT_POPUPS):
        return False
    ACHIEVEMENT_POPUPS.append({
        "achievement_id": achievement_id,
        "remaining": ACHIEVEMENT_POPUP_SECONDS,
    })
    return True


def award_achievement(achievements, achievement_id):
    if achievement_id not in ACHIEVEMENTS or achievement_id in achievements:
        return False
    achievements.add(achievement_id)
    queue_achievement_popup(achievement_id)
    return True


def update_achievement_popups(dt):
    for popup in ACHIEVEMENT_POPUPS:
        popup["remaining"] -= dt
    ACHIEVEMENT_POPUPS[:] = [popup for popup in ACHIEVEMENT_POPUPS if popup["remaining"] > 0]


def load_achievements():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                achievements = data.get("achievements", [])
                if isinstance(achievements, str):
                    achievements = [achievements]
                if isinstance(achievements, list):
                    return {achievement for achievement in achievements if achievement in ACHIEVEMENTS}
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return set()


def load_progress():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                unlocked = {
                    tower
                    for tower in data.get("unlocked_towers", [])
                    if tower in TOWER_UNLOCK_WAVES or tower in {"basic", "cactus"}
                }
                win_coins = int(data.get("win_coins", 0) or 0)
                if win_coins < 0:
                    win_coins = 0
                return unlocked, win_coins
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {"basic"}, 0


def get_tower_directory_entries(unlocked_towers, highest_cleared_wave, win_coins, sandbox=False, unlocked_only=False):
    entries = []
    unlocked_towers = set(unlocked_towers)
    for shortcut, tower_id in TOWER_DIRECTORY_SHORTCUTS:
        if tower_id == "mine":
            name = "Mine"
            details = f"Blast damage {MINE_DAMAGE} | Cost ${MINE_COST}"
            unlocked = sandbox or tower_id in unlocked_towers or highest_cleared_wave >= TOWER_UNLOCK_WAVES[tower_id]
            unlock_hint = f"Unlock: wave {TOWER_UNLOCK_WAVES[tower_id]}"
        elif tower_id == "walker":
            name = "Walker"
            details = f"Contact damage {WALKER_DAMAGE} | Cost ${WALKER_COST}"
            unlocked = sandbox or tower_id in unlocked_towers or highest_cleared_wave >= TOWER_UNLOCK_WAVES[tower_id]
            unlock_hint = f"Unlock: wave {TOWER_UNLOCK_WAVES[tower_id]}"
        else:
            info = TOWER_TYPES[tower_id]
            name = info["name"]
            if tower_id == "cactus":
                details = f"Contact damage {info['damage']} | Cost ${info['cost']}"
                unlocked = sandbox or tower_id in unlocked_towers
                unlock_hint = "Secret tower"
            elif "win_cost" in info:
                details = f"Damage {info['damage']} | Cost {info['win_cost']} win coins"
                unlocked = sandbox or win_coins >= info["win_cost"]
                unlock_hint = f"Need {info['win_cost']} win coins"
            else:
                details = f"Range {info['range']} | Damage {info['damage']} | Cost ${info['cost']}"
                wave_required = TOWER_UNLOCK_WAVES.get(tower_id)
                if tower_id == "phantom":
                    unlocked = sandbox or highest_cleared_wave >= wave_required
                elif tower_id == "milk_bob":
                    unlocked = sandbox or highest_cleared_wave >= wave_required
                else:
                    unlocked = sandbox or tower_id in unlocked_towers or (
                        wave_required is not None and highest_cleared_wave >= wave_required
                    )
                if tower_id == "mine_tower":
                    unlock_hint = "Secret tower"
                elif wave_required is not None:
                    unlock_hint = f"Unlock: wave {wave_required}"
                else:
                    unlock_hint = "Unlocked"
        entries.append({
            "tower_id": tower_id,
            "shortcut": shortcut,
            "name": name,
            "details": details,
            "unlocked": unlocked,
            "unlock_hint": "Available" if unlocked else unlock_hint,
        })
    return [entry for entry in entries if entry["unlocked"]] if unlocked_only else entries


def load_developer_mode_state():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                return bool(data.get("developer_mode_opened", False))
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return False


def load_unlocks():
    unlocked_towers, _ = load_progress()
    return unlocked_towers


def load_stickman_costumes():
    default_costumes = {"classic"}
    default_equipped = "classic"
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                unlocked = {
                    costume_id for costume_id in data.get("stickman_costumes", []) if costume_id in STICKMAN_COSTUMES
                }
                if not unlocked:
                    unlocked = default_costumes.copy()
                equipped = data.get("equipped_stickman_costume", default_equipped)
                if equipped not in STICKMAN_COSTUMES or equipped not in unlocked:
                    equipped = next(iter(sorted(unlocked))) if unlocked else default_equipped
                return unlocked, equipped
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return default_costumes.copy(), default_equipped


def load_stickman_hat_text():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                text = str(data.get("stickman_hat_text", "sick-man") or "sick-man").strip()
                if text:
                    return text[:16]
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return "sick-man"


def load_stickman_hat():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict) and data.get("stickman_hat") in STICKMAN_HATS:
                return data["stickman_hat"]
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return "classic"


def load_stickman_legs():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict) and data.get("stickman_legs") in STICKMAN_LEGS:
                return data["stickman_legs"]
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return "classic"


def load_stickman_object():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict) and data.get("stickman_object") in STICKMAN_OBJECTS:
                return data["stickman_object"]
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return "none"


def load_stickman_suit():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict) and data.get("stickman_suit") in STICKMAN_SUITS:
                return data["stickman_suit"]
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return "classic"


def load_stickman_legs_unlocked():
    unlocked = {"classic"}
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                unlocked.update(leg_id for leg_id in data.get("stickman_legs_unlocked", []) if leg_id in STICKMAN_LEGS)
                equipped = data.get("stickman_legs")
                if equipped in STICKMAN_LEGS:
                    unlocked.add(equipped)
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return unlocked


def load_stickman_suits():
    unlocked = {"classic"}
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                unlocked.update(suit_id for suit_id in data.get("stickman_suits", []) if suit_id in STICKMAN_SUITS)
                equipped = data.get("stickman_suit")
                if equipped in STICKMAN_SUITS:
                    unlocked.add(equipped)
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return unlocked


def load_stickman_objects():
    unlocked = {"none"}
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                unlocked.update(object_id for object_id in data.get("stickman_objects", []) if object_id in STICKMAN_OBJECTS)
                equipped = data.get("stickman_object")
                if equipped in STICKMAN_OBJECTS:
                    unlocked.add(equipped)
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return unlocked


def load_stickman_hats():
    unlocked = {"classic"}
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                unlocked.update(hat_id for hat_id in data.get("stickman_hats", []) if hat_id in STICKMAN_HATS)
                equipped = data.get("stickman_hat")
                if equipped in STICKMAN_HATS:
                    unlocked.add(equipped)
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return unlocked


def load_enemy_kills():
    default_kills = {enemy_id: 0 for enemy_id in BESTIARY}
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                enemy_kills = data.get("enemy_kills", {})
                if isinstance(enemy_kills, dict):
                    for enemy_id in BESTIARY:
                        value = enemy_kills.get(enemy_id, 0)
                        try:
                            default_kills[enemy_id] = max(0, int(value))
                        except (TypeError, ValueError):
                            default_kills[enemy_id] = 0
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return default_kills


def save_unlocks(unlocked_towers, win_coins=0, unlocked_maps=None, highest_cleared_wave=None, stickman_costumes=None, equipped_stickman_costume=None, developer_mode_opened=None, stickman_hat_text=None, stickman_hat=None, stickman_hats=None, stickman_legs=None, stickman_legs_unlocked=None, stickman_suit=None, stickman_suits=None, stickman_object=None, stickman_objects=None, achievements=None, enemy_kills=None):
    try:
        if unlocked_maps is None:
            unlocked_maps = load_unlocked_maps()
        saved_highest_cleared_wave = load_highest_cleared_wave()
        if highest_cleared_wave is None:
            highest_cleared_wave = saved_highest_cleared_wave
        else:
            requested_highest_cleared_wave = int(highest_cleared_wave)
            if not 0 <= requested_highest_cleared_wave <= len(WAVES):
                requested_highest_cleared_wave = saved_highest_cleared_wave
            highest_cleared_wave = max(
                saved_highest_cleared_wave,
                requested_highest_cleared_wave,
            )
        if achievements is None:
            achievements = load_achievements()
        if stickman_costumes is None:
            stickman_costumes, _ = load_stickman_costumes()
        if equipped_stickman_costume is None:
            _, equipped_stickman_costume = load_stickman_costumes()
        if developer_mode_opened is None:
            developer_mode_opened = load_developer_mode_state()
        if stickman_hat_text is None:
            stickman_hat_text = load_stickman_hat_text()
        if stickman_hat is None:
            stickman_hat = load_stickman_hat()
        if stickman_hat not in STICKMAN_HATS:
            stickman_hat = "classic"
        if stickman_hats is None:
            stickman_hats = load_stickman_hats()
        stickman_hats = set(stickman_hats) | {"classic", stickman_hat}
        if stickman_legs is None:
            stickman_legs = load_stickman_legs()
        if stickman_legs not in STICKMAN_LEGS:
            stickman_legs = "classic"
        if stickman_legs_unlocked is None:
            stickman_legs_unlocked = load_stickman_legs_unlocked()
        stickman_legs_unlocked = set(stickman_legs_unlocked) | {"classic", stickman_legs}
        if stickman_suit is None:
            stickman_suit = load_stickman_suit()
        if stickman_suit not in STICKMAN_SUITS:
            stickman_suit = "classic"
        if stickman_suits is None:
            stickman_suits = load_stickman_suits()
        stickman_suits = set(stickman_suits) | {"classic", stickman_suit}
        if stickman_object is None:
            stickman_object = "none"
        if stickman_object not in STICKMAN_OBJECTS:
            stickman_object = "none"
        if stickman_objects is None:
            stickman_objects = load_stickman_objects()
        stickman_objects = set(stickman_objects) | {"none", stickman_object}
        if equipped_stickman_costume not in STICKMAN_COSTUMES:
            equipped_stickman_costume = "classic"
        achievements = {achievement for achievement in set(achievements) if achievement in ACHIEVEMENTS}
        if enemy_kills is None:
            enemy_kills = load_enemy_kills()
        enemy_kills = {enemy_id: max(0, int(value)) for enemy_id, value in dict(enemy_kills).items() if enemy_id in BESTIARY}
        for enemy_id in BESTIARY:
            enemy_kills.setdefault(enemy_id, 0)
        with open(SAVE_FILE, "w", encoding="utf-8") as save_file:
            json.dump(
                {
                    "unlocked_towers": sorted(unlocked_towers),
                    "win_coins": int(win_coins),
                    "unlocked_maps": sorted(unlocked_maps),
                    "highest_cleared_wave": int(highest_cleared_wave),
                    "stickman_costumes": sorted(stickman_costumes),
                    "equipped_stickman_costume": equipped_stickman_costume,
                    "stickman_hat_text": str(stickman_hat_text or "sick-man")[:16],
                    "stickman_hat": stickman_hat,
                    "stickman_hats": sorted(stickman_hats),
                    "stickman_legs": stickman_legs,
                    "stickman_legs_unlocked": sorted(stickman_legs_unlocked),
                    "stickman_suit": stickman_suit,
                    "stickman_suits": sorted(stickman_suits),
                    "stickman_object": stickman_object,
                    "stickman_objects": sorted(stickman_objects),
                    "developer_mode_opened": bool(developer_mode_opened),
                    "achievements": sorted(achievements),
                    "enemy_kills": {enemy_id: enemy_kills.get(enemy_id, 0) for enemy_id in BESTIARY},
                },
                save_file,
            )
    except OSError:
        pass


def check_achievements(game=None):
    achievements = load_achievements()
    highest_cleared_wave = load_highest_cleared_wave()
    if game is not None and not game.sandbox:
        highest_cleared_wave = max(highest_cleared_wave, game.highest_cleared_wave)

    if load_developer_mode_state():
        award_achievement(achievements, "developer_mode")
    if highest_cleared_wave >= 1:
        award_achievement(achievements, "first_wave")
    if highest_cleared_wave >= 6:
        award_achievement(achievements, "wave_six")
    if highest_cleared_wave >= 3:
        award_achievement(achievements, "code_rain")
    if game is not None and not game.sandbox and game.victory:
        award_achievement(achievements, "exit_construct")
        if len(game.used_tower_types) == 1:
            award_achievement(achievements, "slaver")
        if not game.upgraded_any_tower:
            award_achievement(achievements, "poor_choice")
    if "Spiral" in load_unlocked_maps():
        award_achievement(achievements, "spiral_map")
    if (
        load_stickman_costumes()[0] - {"classic"}
        or load_stickman_hats() - {"classic"}
        or load_stickman_legs_unlocked() - {"classic"}
        or load_stickman_suits() - {"classic"}
        or load_stickman_objects() - {"none"}
    ):
        award_achievement(achievements, "first_costume")

    if game is not None:
        game.achievements = set(achievements)
    if achievements != load_achievements():
        unlocked_towers, saved_win_coins = load_progress()
        save_unlocks(
            game.unlocked_towers if game is not None and not game.sandbox else unlocked_towers,
            game.win_coins if game is not None and not game.sandbox else saved_win_coins,
            load_unlocked_maps(),
            highest_cleared_wave=highest_cleared_wave,
            achievements=achievements,
        )
    return achievements


def update_achievement_check_timer(elapsed, dt, game=None):
    elapsed += dt
    if elapsed >= ACHIEVEMENT_CHECK_INTERVAL:
        check_achievements(game)
        elapsed %= ACHIEVEMENT_CHECK_INTERVAL
    return elapsed


MAPS = {
    "Classic": [
        (0, 200),
        (280, 200),
        (280, 480),
        (560, 480),
        (560, 140),
        (840, 140),
    ],
    "Loop": [
        (0, 320),
        (160, 320),
        (160, 160),
        (520, 160),
        (520, 480),
        (320, 480),
        (320, 240),
        (840, 240),
    ],
    "Cross": [
        (0, 320),
        (260, 320),
        (260, 120),
        (420, 120),
        (420, 520),
        (580, 520),
        (580, 320),
        (840, 320),
    ],
    "Spiral": [
        (0, 120),
        (720, 120),
        (720, 520),
        (120, 520),
        (120, 240),
        (600, 240),
        (600, 400),
        (280, 400),
        (280, 320),
        (840, 320),
    ],
    "Roundabout": [
        (0, 320),
        (290, 320),
        (302, 278),
        (325, 242),
        (360, 218),
        (400, 207),
        (440, 207),
        (480, 218),
        (515, 242),
        (538, 278),
        (550, 320),
        (538, 362),
        (515, 398),
        (480, 422),
        (440, 433),
        (400, 433),
        (360, 422),
        (325, 398),
        (302, 362),
        (290, 320),
        (302, 278),
        (325, 242),
        (360, 218),
        (400, 207),
        (440, 207),
        (480, 218),
        (515, 242),
        (538, 278),
        (550, 320),
        (840, 320),
    ],
}

SEASONAL_MAPS = {
    "present maze": {
        "holiday": "Christmas",
        "availability_label": "December 24-26",
        "start": (12, 24),
        "end": (12, 26),
        "path": MAPS["Spiral"],
        "background": (28, 43, 62),
        "no_grid": True,
        "decoration_theme": "christmas",
        "present_spawn_chance": 0.18,
        "present_boxes": [
            (180, 170), (380, 170), (580, 170),
            (680, 280), (680, 400),
            (540, 480), (340, 480), (180, 480),
            (170, 430), (170, 300),
            (320, 280), (500, 280),
            (560, 350), (450, 440), (370, 350),
        ],
    },
    "Gobble Gobble": {
        "holiday": "Thanksgiving",
        "availability_rule": "thanksgiving_week",
        "availability_label": "Thanksgiving week (Monday-Sunday)",
        "path": MAPS["Classic"],
        "background": (65, 53, 38),
        "decoration_theme": "thanksgiving",
        "turkey": True,
    },
    "paint dash": {
        "holiday": "Holi",
        "availability_rule": "holi_day",
        "availability_label": "Holi day (India)",
        "path": MAPS["Classic"],
        "background": (72, 48, 62),
        "decoration_theme": "holi",
        "paint_dash": True,
    },
    "birthday rush": {
        "holiday": "Birthday",
        "availability_label": "January 16",
        "start": (1, 16),
        "end": (1, 16),
        "path": MAPS["Spiral"],
        "background": (255, 225, 175),
        "no_grid": True,
        "decoration_theme": "birthday",
        "cake_spawn_interval": (7.0, 15.0),
    },
    "ThRiLlErO": {
        "holiday": "Halloween",
        "availability_label": "October 31",
        "start": (10, 31),
        "end": (10, 31),
        "path": MAPS["Classic"],
        "background": (15, 12, 24),
        "no_grid": True,
        "decoration_theme": "halloween",
        "pumpkin_spotlights": True,
    },
    "muddy mud": {
        "holiday": "Earth Day",
        "availability_label": "April 22",
        "start": (4, 22),
        "end": (4, 22),
        "path": MAPS["Classic"],
        "background": (49, 62, 42),
        "decoration_theme": "earth_day",
        "earth_spawn_interval": (8.0, 14.0),
    },
    "homework": {
        "holiday": "Back to School",
        "availability_rule": "homework_week",
        "availability_label": "Week of August 19 (Monday-Sunday)",
        "path": MAPS["Classic"],
        "background": (48, 57, 78),
        "decoration_theme": "back_to_school",
        "homework_freeze_interval": 10.0,
        "homework_freeze_duration": 3.0,
        "homework_freeze_count": 3,
    },
    "1 fish, 2 fish, pi fish, pie fish": {
        "holiday": "Pi Day",
        "availability_label": "March 14",
        "start": (3, 14),
        "end": (3, 14),
        "path": MAPS["Classic"],
        "background": (28, 72, 92),
        "decoration_theme": "pi_day",
        "pi_day_fish": True,
        "pi_day_drop_interval": (8.0, 14.0),
    },
    "hat's away!": {
        "holiday": "St. Patrick's Day",
        "availability_label": "March 17",
        "start": (3, 17),
        "end": (3, 17),
        "path": MAPS["Classic"],
        "background": (28, 72, 48),
        "decoration_theme": "st_patricks_day",
        "leprechaun": True,
    },
    "circle of lamps": {
        "holiday": "Diwali",
        "availability_rule": "diwali_day",
        "availability_label": "Diwali day (India)",
        "path": MAPS["Classic"],
        "background": (48, 34, 24),
        "decoration_theme": "diwali",
        "diwali_lamps": True,
    },
    "boom boom": {
        "holiday": "Lunar New Year",
        "availability_rule": "lunar_new_year",
        "availability_label": "Lunar New Year day",
        "path": MAPS["Classic"],
        "background": (70, 28, 35),
        "decoration_theme": "lunar_new_year",
        "boom_boom_firework_interval": 12.0,
    },
    "Independence!": {
        "holiday": "Independence Day",
        "availability_label": "July 4",
        "start": (7, 4),
        "end": (7, 4),
        "path": MAPS["Classic"],
        "background": (36, 44, 68),
        "decoration_theme": "independence_day",
        "independence_shooter_interval": 10.0,
        "independence_shooter_duration": 20.0,
    },
    "That's the easter bunny!": {
        "holiday": "Easter",
        "availability_rule": "easter_day",
        "availability_label": "Easter Sunday",
        "path": MAPS["Classic"],
        "background": (70, 88, 65),
        "decoration_theme": "easter",
        "easter_egg_interval": 15.0,
        "easter_egg_hatch_delay": 4.0,
    },
}

MAP_BACKGROUNDS = {
    "Classic": (20, 25, 35),
    "Loop": (18, 30, 24),
    "Cross": (28, 22, 38),
    "Spiral": (40, 90, 55),
    "Roundabout": (47, 91, 56),
}

DEFAULT_MAP = "Classic"
FREE_MAPS = {"Classic", "Loop", "Cross"}
MAP_SELECTION_HOTKEYS = {
    pygame.K_1: "Classic",
    pygame.K_2: "Loop",
    pygame.K_3: "Cross",
    pygame.K_4: "Spiral",
    pygame.K_5: "Roundabout",
}
SPIRAL_BUY_RECT = pygame.Rect(300, 195, 90, 26)
ROUNDABOUT_BUY_RECT = pygame.Rect(320, 225, 90, 26)
MAP_BUY_RECTS = {
    "Spiral": SPIRAL_BUY_RECT,
    "Roundabout": ROUNDABOUT_BUY_RECT,
}
BACKSTORY_RECT = pygame.Rect(40, 390, 180, 42)
BACKSTORY_SCENE_DURATION = 4.5
BACKSTORY_SCENE_COUNT = 4
BACKSTORY_DURATION = BACKSTORY_SCENE_DURATION * BACKSTORY_SCENE_COUNT
MUSIC_DIRECTORY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "music")
BACKSTORY_MUSIC_PATH = os.path.join(MUSIC_DIRECTORY, "Monster roads backstory.wav")
GAMEPLAY_MUSIC_PATH = os.path.join(MUSIC_DIRECTORY, "Monster roads playing theme.wav")
BACKSTORY_STORY_LINES = (
    "Another great war has occured, and the only survivors are",
    "You and, sick-man stickman?!? Anyway, with the enemies",
    "marching in, you have to stop them. Or else, they will",
    "quickly end you. Let's hope sick-man stickman can help!",
)
HOME_COSTUMES_RECT = pygame.Rect(240, 390, 180, 42)
HOME_TURKEY_CLICK_RECT = pygame.Rect(WIDTH - 165, HEIGHT - 150, 150, 120)
HOME_TURKEY_SPEECH_RECT = pygame.Rect(WIDTH - 180, 430, 180, 40)
HOME_TURKEY_SPEECH_DURATION = 3.0
HOME_CHRISTMAS_LIGHT_CLICK_RADIUS = 12
HOME_BIRTHDAY_BALLOON_POINTS = ((650, 104), (700, 78), (750, 104), (800, 82), (775, 154))
HOME_BIRTHDAY_SMALL_BALLOON_POINTS = (
    (690, 91),
    (770, 145),
    (655, 218),
    (782, 300),
    (700, 390),
    (780, 470),
)
HOME_BIRTHDAY_BALLOON_POP_DURATION = 0.45
HOME_SEASONAL_CLICK_ANIMATION_DURATION = 0.55
SEASONAL_MAPS_BUTTON_RECT = pygame.Rect(240, 445, 180, 42)
MINIGAMES_BUTTON_RECT = pygame.Rect(240, 500, 180, 42)
MINIGAMES_BACK_RECT = pygame.Rect(40, HEIGHT - 62, 150, 40)
SLOT_MACHINE_SPIN_RECT = pygame.Rect(WIDTH // 2 - 110, 430, 220, 48)
SLOT_MACHINE_ENEMIES = ("ground", "flyer", "shooter", "lightning", "shielder", "ghost", "medic")
SLOT_MACHINE_TAB_RECT = pygame.Rect(190, 132, 210, 38)
WHACK_A_MOLE_TAB_RECT = pygame.Rect(440, 132, 210, 38)
WHACK_A_MOLE_PLAY_RECT = pygame.Rect(WIDTH // 2 - 110, 450, 220, 48)
WHACK_A_MOLE_DURATION = 30.0
WHACK_A_MOLE_MONSTER_COUNT = 20
WHACK_A_MOLE_TARGET_INTERVAL = 0.75
WHACK_A_MOLE_ENTRY_COST = 20
WHACK_A_MOLE_REWARD_PER_HIT = 1
WHACK_A_MOLE_PENALTY_PER_NEGATIVE_POINT = 1
WHACK_A_MOLE_MONSTERS = SLOT_MACHINE_ENEMIES
WHACK_A_MOLE_TOWERS = tuple(TOWER_TYPES)
WHACK_A_MOLE_HOLE_RECTS = tuple(
    pygame.Rect(177 + column * 168, 252 + row * 62, 150, 56)
    for row in range(3)
    for column in range(3)
)
SEASONAL_MAPS_BACK_RECT = pygame.Rect(40, HEIGHT - 62, 150, 40)
SEASONAL_MAPS_DATE_RECT = pygame.Rect(WIDTH - 220, 28, 180, 38)
SEASONAL_MAPS_VIEWPORT_RECT = pygame.Rect(
    40,
    112,
    WIDTH - 80,
    SEASONAL_MAPS_BACK_RECT.top - 124,
)
SEASONAL_DATE_PANEL_RECT = pygame.Rect(WIDTH // 2 - 210, HEIGHT // 2 - 220, 420, 440)
SEASONAL_DATE_PREVIOUS_MONTH_RECT = pygame.Rect(WIDTH // 2 - 170, HEIGHT // 2 - 148, 42, 34)
SEASONAL_DATE_NEXT_MONTH_RECT = pygame.Rect(WIDTH // 2 + 128, HEIGHT // 2 - 148, 42, 34)
SEASONAL_DATE_CLOSE_RECT = pygame.Rect(WIDTH // 2 - 55, HEIGHT // 2 + 173, 110, 34)
SEASONAL_DATE_GRID_RECT = pygame.Rect(WIDTH // 2 - 147, HEIGHT // 2 - 102, 294, 240)
ACHIEVEMENTS_BUTTON_RECT = pygame.Rect(440, 340, 220, 42)
BESTIARY_BUTTON_RECT = pygame.Rect(440, 395, 220, 42)
WIKI_BUTTON_RECT = pygame.Rect(440, 450, 220, 42)
PHONE_MODE_BUTTON_RECT = pygame.Rect(440, 505, 220, 48)
PHONE_START_BUTTON_RECT = pygame.Rect(40, 445, 180, 48)
PHONE_TOWER_BUTTON_RECT = pygame.Rect(20, HEIGHT - 60, 190, 48)
PHONE_TOWER_PANEL_RECT = pygame.Rect(40, 52, WIDTH - 80, 520)
PHONE_TOWER_CLOSE_RECT = pygame.Rect(WIDTH - 120, 66, 54, 34)
PHONE_TOWER_CHOICES = (
    "basic",
    "rapid",
    "sniper",
    "mine",
    "freeze",
    "boinger",
    "walker",
    "mine_tower",
    "warden",
    "nova",
    "spawner",
    "gunner",
    "cactus",
    "phantom",
    "milk_bob",
)
HOME_BUTTON_RECT = pygame.Rect(WIDTH // 2 - 90, HEIGHT // 2 + 58, 180, 38)
HOME_COSTUME_WINDOW_RECT = pygame.Rect(120, 70, 600, 560)
HOME_COSTUME_CLOSE_RECT = pygame.Rect(650, 84, 52, 24)


def is_seasonal_map_available(map_name, today=None):
    seasonal_map = SEASONAL_MAPS.get(map_name)
    if seasonal_map is None:
        return False
    today = today or date.today()
    if seasonal_map.get("availability_rule") == "thanksgiving_week":
        thanksgiving = thanksgiving_date(today.year)
        return thanksgiving - timedelta(days=3) <= today <= thanksgiving + timedelta(days=3)
    if seasonal_map.get("availability_rule") == "homework_week":
        august_19 = date(today.year, 8, 19)
        week_start = august_19 - timedelta(days=august_19.weekday())
        return week_start <= today < week_start + timedelta(days=7)
    if seasonal_map.get("availability_rule") == "holi_day":
        return today == holi_date(today.year)
    if seasonal_map.get("availability_rule") == "diwali_day":
        return today == diwali_date(today.year)
    if seasonal_map.get("availability_rule") == "lunar_new_year":
        return today == lunar_new_year_date(today.year)
    if seasonal_map.get("availability_rule") == "easter_day":
        return today == easter_date(today.year)
    current_day = (today.month, today.day)
    start_day = seasonal_map["start"]
    end_day = seasonal_map["end"]
    if start_day <= end_day:
        return start_day <= current_day <= end_day
    return current_day >= start_day or current_day <= end_day


def home_turkey_clicked(position, today=None):
    return (
        HOME_TURKEY_CLICK_RECT.collidepoint(position)
        and is_seasonal_map_available("Gobble Gobble", today)
    )


def christmas_light_positions():
    return tuple(
        (
            12 + index * (WIDTH - 24) // 16,
            8 + round(6 * math.sin(index * math.pi / 4)),
        )
        for index in range(17)
    )


def home_christmas_light_index_at(position, today=None):
    if not is_seasonal_map_available("present maze", today):
        return None
    click_x, click_y = position
    for index, (x, y) in enumerate(christmas_light_positions()):
        if (
            abs(click_x - x) <= HOME_CHRISTMAS_LIGHT_CLICK_RADIUS
            and y + 3 <= click_y <= y + 27
        ):
            return index
    return None


def home_christmas_light_clicked(position, today=None):
    return home_christmas_light_index_at(position, today) is not None


def home_birthday_balloon_index_at(position, today=None):
    if not is_seasonal_map_available("birthday rush", today):
        return None
    small_balloon_offset = len(HOME_BIRTHDAY_BALLOON_POINTS)
    for index, (x, y) in enumerate(HOME_BIRTHDAY_SMALL_BALLOON_POINTS):
        if pygame.Rect(x - 8, y - 12, 16, 20).collidepoint(position):
            return small_balloon_offset + index
    for index, (x, y) in enumerate(HOME_BIRTHDAY_BALLOON_POINTS):
        if pygame.Rect(x - 17, y - 23, 34, 45).collidepoint(position):
            return index
    return None


def home_seasonal_decoration_at(position, today=None):
    click_targets = {
        "halloween": tuple(
            (pygame.Rect(x - 30, y - 25, 60, 50), (x, y), (255, 170, 72))
            for x, y in ((710, 128), (790, 252), (710, 382), (790, 512))
        ),
        "holi": tuple(
            (pygame.Rect(x - 50, y - 50, 100, 100), (x, y), (255, 110, 180))
            for x, y in ((685, 120), (790, 267), (690, 428), (790, 530))
        ),
        "earth_day": (
            (pygame.Rect(688, 330, 125, 175), (748, 397), (91, 190, 96)),
            (pygame.Rect(668, 324, 48, 48), (692, 348), (255, 220, 105)),
        ),
        "back_to_school": (
            (pygame.Rect(655, 425, 170, 120), (740, 485), (225, 235, 250)),
        ),
        "pi_day": (
            (pygame.Rect(685, 410, 118, 118), (744, 470), (240, 190, 115)),
        ),
        "st_patricks_day": (
            (pygame.Rect(715, 365, 110, 115), (767, 420), (82, 185, 88)),
            *tuple(
                (pygame.Rect(x - 22, y - 22, 44, 44), (x, y), (112, 205, 103))
                for x, y in ((690, 420), (815, 355), (690, 520), (812, 540))
            ),
        ),
        "diwali": tuple(
            (
                pygame.Rect(x - 24, y - 28, 48, 45),
                (x, y - 8),
                (255, 211, 105),
            )
            for index, x in enumerate((570, 625, 680, 735, 790))
            for y in (588 - (index % 2) * 10,)
        ),
        "lunar_new_year": tuple(
            (pygame.Rect(x - 26, y - 10, 52, 70), (x, y + 20), (245, 90, 75))
            for x, y in ((690, 125), (750, 148), (810, 127))
        ),
        "independence_day": (
            *tuple(
                (pygame.Rect(x - 42, y - 42, 84, 84), (x, y), color)
                for x, y, color in (
                    (680, 140, (255, 210, 88)),
                    (790, 280, (247, 95, 90)),
                    (690, 330, (122, 184, 255)),
                    (800, 470, (255, 210, 88)),
                )
            ),
            (pygame.Rect(715, 385, 115, 155), (770, 455), (255, 255, 240)),
        ),
        "easter": tuple(
            (pygame.Rect(x - 18, y - 24, 36, 48), (x, y - 1), color)
            for x, y, color in (
                (668, 548, (239, 159, 189)),
                (712, 535, (117, 184, 226)),
                (760, 548, (246, 207, 104)),
                (802, 535, (170, 135, 211)),
                (670, 495, (239, 159, 189)),
                (700, 495, (117, 184, 226)),
                (730, 495, (246, 207, 104)),
                (760, 495, (170, 135, 211)),
            )
        ),
    }

    for map_name, seasonal_map in SEASONAL_MAPS.items():
        theme = seasonal_map.get("decoration_theme")
        if theme not in click_targets or not is_seasonal_map_available(map_name, today):
            continue
        for hit_rect, center, color in click_targets[theme]:
            if hit_rect.collidepoint(position):
                return theme, center, color
    return None


def draw_home_seasonal_click_animation(surface, theme, center, color, progress):
    x, y = center
    progress = clamp(progress, 0, 1)
    if theme == "halloween":
        pygame.draw.circle(surface, (255, 190, 65), center, round(8 + progress * 13), 2)
        pygame.draw.polygon(surface, (255, 235, 135), ((x - 8, y - 3), (x - 2, y - 1), (x - 7, y + 3)))
        pygame.draw.polygon(surface, (255, 235, 135), ((x + 8, y - 3), (x + 2, y - 1), (x + 7, y + 3)))
        pygame.draw.polygon(
            surface,
            (255, 210, 105),
            ((x - 7, y + 7), (x - 3, y + 5), (x, y + 8), (x + 3, y + 5), (x + 7, y + 7), (x, y + 12)),
        )
    elif theme == "holi":
        powder_colors = ((255, 75, 145), (255, 195, 55), (70, 210, 170), (135, 105, 255))
        for index in range(16):
            angle = index * math.tau / 16
            distance = round(4 + progress * 30)
            dot = (round(x + math.cos(angle) * distance), round(y + math.sin(angle) * distance))
            pygame.draw.circle(surface, powder_colors[index % len(powder_colors)], dot, 3 + index % 3)
    elif theme == "earth_day":
        stem_height = round(8 + progress * 28)
        pygame.draw.line(surface, (92, 175, 76), (x, y + 18), (x, y + 18 - stem_height), 3)
        leaf_y = y + 18 - stem_height
        pygame.draw.ellipse(surface, (70, 190, 84), (x - 15, leaf_y - 6, 14, 8))
        pygame.draw.ellipse(surface, (100, 210, 92), (x + 1, leaf_y - 10, 14, 8))
        pygame.draw.circle(surface, (255, 215, 90), (x, leaf_y - 5), 3)
    elif theme == "back_to_school":
        grade = BACKSTORY_TITLE_FONT.render("A+", True, (55, 125, 210))
        surface.blit(grade, grade.get_rect(center=(x, y - 14)))
        pygame.draw.line(surface, (220, 75, 65), (x - 12, y + 12), (x - 12 + round(24 * progress), y + 12), 3)
    elif theme == "pi_day":
        rise = round(24 * progress)
        slice_points = ((x - 13, y - rise), (x + 13, y - rise), (x, y - 18 - rise))
        pygame.draw.polygon(surface, (245, 205, 125), slice_points)
        pygame.draw.polygon(surface, (160, 95, 55), slice_points, 2)
        pygame.draw.circle(surface, (190, 65, 55), (x, y - 8 - rise), 3)
    elif theme == "st_patricks_day":
        for index, dx in enumerate((-18, 0, 18)):
            coin_y = y - round(progress * (18 + index * 6))
            pygame.draw.circle(surface, (255, 211, 75), (x + dx, coin_y), 7)
            pygame.draw.circle(surface, (181, 120, 35), (x + dx, coin_y), 7, 1)
            pygame.draw.line(surface, (255, 242, 165), (x + dx, coin_y - 4), (x + dx, coin_y + 4), 2)
    elif theme == "diwali":
        flame_height = round(8 + progress * 19)
        pygame.draw.polygon(
            surface,
            (255, 145, 35),
            ((x, y + 8), (x - 8, y + 4), (x - 3, y - flame_height), (x + 5, y - flame_height + 2), (x + 8, y + 4)),
        )
        pygame.draw.polygon(
            surface,
            (255, 235, 115),
            ((x, y + 4), (x - 3, y + 2), (x, y - flame_height + 6), (x + 4, y + 2)),
        )
    elif theme == "lunar_new_year":
        sway = round(math.sin(progress * math.pi) * 7)
        lantern_y = y - round(progress * 10)
        pygame.draw.line(surface, (248, 202, 97), (x, lantern_y - 17), (x + sway, lantern_y - 11), 2)
        pygame.draw.ellipse(surface, (194, 44, 49), (x - 9 + sway, lantern_y - 11, 18, 22))
        pygame.draw.line(surface, (255, 218, 112), (x + sway, lantern_y + 11), (x + sway, lantern_y + 19), 2)
    elif theme == "independence_day":
        firework_colors = ((255, 210, 88), (247, 95, 90), (122, 184, 255), (255, 255, 240))
        for index in range(12):
            angle = index * math.tau / 12
            inner = round(progress * 6)
            outer = round(progress * 30)
            pygame.draw.line(
                surface,
                firework_colors[index % len(firework_colors)],
                (round(x + math.cos(angle) * inner), round(y + math.sin(angle) * inner)),
                (round(x + math.cos(angle) * outer), round(y + math.sin(angle) * outer)),
                3,
            )
    elif theme == "easter":
        chick_y = y - round(progress * 16)
        pygame.draw.ellipse(surface, (255, 222, 90), (x - 9, chick_y - 8, 18, 16))
        pygame.draw.circle(surface, (70, 55, 40), (x + 4, chick_y - 3), 1)
        pygame.draw.polygon(surface, (245, 130, 45), ((x + 7, chick_y), (x + 13, chick_y + 2), (x + 7, chick_y + 4)))
        pygame.draw.polygon(surface, (238, 193, 224), ((x - 12, y + 10), (x - 1, y + 4), (x - 5, y + 15)))
        pygame.draw.polygon(surface, (238, 193, 224), ((x + 12, y + 10), (x + 1, y + 4), (x + 5, y + 15)))


def thanksgiving_date(year):
    thursdays = [
        week[calendar.THURSDAY]
        for week in calendar.monthcalendar(year, 11)
        if week[calendar.THURSDAY]
    ]
    return date(year, 11, thursdays[3])


def easter_date(year):
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return date(year, month, day)


def diwali_date(year):
    observed_dates = {
        2025: date(2025, 10, 20),
        2026: date(2026, 11, 8),
        2027: date(2027, 10, 29),
        2028: date(2028, 10, 17),
        2029: date(2029, 11, 5),
        2030: date(2030, 10, 26),
        2031: date(2031, 11, 14),
    }
    if year in observed_dates:
        return observed_dates[year]

    target = datetime(year, 11, 1, 12)
    target_julian_day = 2451545 + (target - datetime(2000, 1, 1, 12)).total_seconds() / 86400
    phase_index = round((target_julian_day - 2451550.09766) / 29.530588861)
    new_moons = []
    for offset in range(-1, 2):
        k = phase_index + offset
        t = k / 1236.85
        eccentricity = 1 - 0.002516 * t - 0.0000074 * t * t
        mean_anomaly = math.radians(
            2.5534 + 29.1053567 * k - 0.0000014 * t * t - 0.00000011 * t**3
        )
        moon_anomaly = math.radians(
            201.5643 + 385.81693528 * k + 0.0107582 * t * t
            + 0.00001238 * t**3 - 0.000000058 * t**4
        )
        latitude_argument = math.radians(
            160.7108 + 390.67050284 * k - 0.0016118 * t * t
            - 0.00000227 * t**3 + 0.000000011 * t**4
        )
        ascending_node = math.radians(
            124.7746 - 1.56375588 * k + 0.0020672 * t * t + 0.00000215 * t**3
        )
        correction = (
            -0.40720 * math.sin(moon_anomaly)
            + 0.17241 * eccentricity * math.sin(mean_anomaly)
            + 0.01608 * math.sin(2 * moon_anomaly)
            + 0.01039 * math.sin(2 * latitude_argument)
            + 0.00739 * eccentricity * math.sin(moon_anomaly - mean_anomaly)
            - 0.00514 * eccentricity * math.sin(moon_anomaly + mean_anomaly)
            + 0.00208 * eccentricity**2 * math.sin(2 * mean_anomaly)
            - 0.00111 * math.sin(moon_anomaly - 2 * latitude_argument)
            - 0.00057 * math.sin(moon_anomaly + 2 * latitude_argument)
            + 0.00056 * eccentricity * math.sin(2 * moon_anomaly + mean_anomaly)
            - 0.00042 * math.sin(3 * moon_anomaly)
            + 0.00042 * eccentricity * math.sin(mean_anomaly + 2 * latitude_argument)
            + 0.00038 * eccentricity * math.sin(mean_anomaly - 2 * latitude_argument)
            - 0.00024 * eccentricity * math.sin(2 * moon_anomaly - mean_anomaly)
            - 0.00017 * math.sin(ascending_node)
        )
        julian_day = 2451550.09766 + 29.530588861 * k + 0.00015437 * t**2 - 0.00000015 * t**3 + 0.00000000073 * t**4 + correction
        new_moons.append(datetime(2000, 1, 1, 12) + timedelta(days=julian_day - 2451545))
    new_moon = min(new_moons, key=lambda moment: abs((moment - target).total_seconds()))
    india_local_time = new_moon + timedelta(hours=5, minutes=30)
    return india_local_time.date()


def lunar_new_year_date(year):
    observed_dates = {
        2025: date(2025, 1, 29),
        2026: date(2026, 2, 17),
        2027: date(2027, 2, 6),
        2028: date(2028, 1, 26),
        2029: date(2029, 2, 13),
        2030: date(2030, 2, 3),
        2031: date(2031, 1, 23),
        2032: date(2032, 2, 11),
        2033: date(2033, 1, 31),
        2034: date(2034, 2, 19),
        2035: date(2035, 2, 8),
    }
    if year in observed_dates:
        return observed_dates[year]

    target = datetime(year, 2, 5, 12)
    target_julian_day = 2451545 + (target - datetime(2000, 1, 1, 12)).total_seconds() / 86400
    phase_index = round((target_julian_day - 2451550.09766) / 29.530588861)
    new_moons = []
    for k in range(phase_index - 1, phase_index + 2):
        t = k / 1236.85
        eccentricity = 1 - 0.002516 * t - 0.0000074 * t * t
        mean_anomaly = math.radians(
            2.5534 + 29.1053567 * k - 0.0000014 * t * t - 0.00000011 * t**3
        )
        moon_anomaly = math.radians(
            201.5643 + 385.81693528 * k + 0.0107582 * t * t
            + 0.00001238 * t**3 - 0.000000058 * t**4
        )
        latitude_argument = math.radians(
            160.7108 + 390.67050284 * k - 0.0016118 * t * t
            - 0.00000227 * t**3 + 0.000000011 * t**4
        )
        ascending_node = math.radians(
            124.7746 - 1.56375588 * k + 0.0020672 * t * t + 0.00000215 * t**3
        )
        correction = (
            -0.40720 * math.sin(moon_anomaly)
            + 0.17241 * eccentricity * math.sin(mean_anomaly)
            + 0.01608 * math.sin(2 * moon_anomaly)
            + 0.01039 * math.sin(2 * latitude_argument)
            + 0.00739 * eccentricity * math.sin(moon_anomaly - mean_anomaly)
            - 0.00514 * eccentricity * math.sin(moon_anomaly + mean_anomaly)
            + 0.00208 * eccentricity**2 * math.sin(2 * mean_anomaly)
            - 0.00111 * math.sin(moon_anomaly - 2 * latitude_argument)
            - 0.00057 * math.sin(moon_anomaly + 2 * latitude_argument)
            + 0.00056 * eccentricity * math.sin(2 * moon_anomaly + mean_anomaly)
            - 0.00042 * math.sin(3 * moon_anomaly)
            + 0.00042 * eccentricity * math.sin(mean_anomaly + 2 * latitude_argument)
            + 0.00038 * eccentricity * math.sin(mean_anomaly - 2 * latitude_argument)
            - 0.00024 * math.sin(2 * moon_anomaly - mean_anomaly)
            - 0.00017 * math.sin(ascending_node)
        )
        julian_day = (
            2451550.09766 + 29.530588861 * k + 0.00015437 * t**2
            - 0.00000015 * t**3 + 0.00000000073 * t**4 + correction
        )
        utc_new_moon = datetime(2000, 1, 1, 12) + timedelta(days=julian_day - 2451545)
        china_date = (utc_new_moon + timedelta(hours=8)).date()
        if date(year, 1, 21) <= china_date <= date(year, 2, 20):
            new_moons.append(china_date)
    if not new_moons:
        raise ValueError(f"Could not determine Lunar New Year for {year}")
    return new_moons[0]


def holi_date(year):
    observed_dates = {
        2025: date(2025, 3, 14),
        2026: date(2026, 3, 4),
        2027: date(2027, 3, 22),
        2028: date(2028, 3, 11),
    }
    if year in observed_dates:
        return observed_dates[year]

    target = datetime(year, 3, 15, 12)
    target_julian_day = 2451545 + (target - datetime(2000, 1, 1, 12)).total_seconds() / 86400
    phase_index = round((target_julian_day - 2451550.09766) / 29.530588861 - 0.5) + 0.5
    full_moons = []
    for offset in range(-2, 3):
        k = phase_index + offset
        t = k / 1236.85
        eccentricity = 1 - 0.002516 * t - 0.0000074 * t * t
        mean_anomaly = math.radians(
            2.5534 + 29.1053567 * k - 0.0000014 * t * t - 0.00000011 * t**3
        )
        moon_anomaly = math.radians(
            201.5643 + 385.81693528 * k + 0.0107582 * t * t
            + 0.00001238 * t**3 - 0.000000058 * t**4
        )
        latitude_argument = math.radians(
            160.7108 + 390.67050284 * k - 0.0016118 * t * t
            - 0.00000227 * t**3 + 0.000000011 * t**4
        )
        ascending_node = math.radians(
            124.7746 - 1.56375588 * k + 0.0020672 * t * t + 0.00000215 * t**3
        )
        correction = (
            -0.40614 * math.sin(moon_anomaly)
            + 0.17302 * eccentricity * math.sin(mean_anomaly)
            + 0.01614 * math.sin(2 * moon_anomaly)
            + 0.01043 * math.sin(2 * latitude_argument)
            + 0.00734 * eccentricity * math.sin(moon_anomaly - mean_anomaly)
            - 0.00515 * eccentricity * math.sin(moon_anomaly + mean_anomaly)
            + 0.00209 * eccentricity**2 * math.sin(2 * mean_anomaly)
            - 0.00111 * math.sin(moon_anomaly - 2 * latitude_argument)
            - 0.00057 * math.sin(moon_anomaly + 2 * latitude_argument)
            + 0.00056 * eccentricity * math.sin(2 * moon_anomaly + mean_anomaly)
            - 0.00042 * math.sin(3 * moon_anomaly)
            + 0.00042 * eccentricity * math.sin(mean_anomaly + 2 * latitude_argument)
            + 0.00038 * eccentricity * math.sin(mean_anomaly - 2 * latitude_argument)
            - 0.00024 * eccentricity * math.sin(2 * moon_anomaly - mean_anomaly)
            - 0.00017 * math.sin(ascending_node)
            - 0.00007 * math.sin(moon_anomaly + 2 * mean_anomaly)
            + 0.00004 * math.sin(2 * moon_anomaly - 2 * latitude_argument)
            + 0.00004 * math.sin(3 * mean_anomaly)
            + 0.00003 * math.sin(moon_anomaly + mean_anomaly - 2 * latitude_argument)
            + 0.00003 * math.sin(2 * moon_anomaly + 2 * latitude_argument)
            - 0.00003 * math.sin(moon_anomaly + mean_anomaly + 2 * latitude_argument)
            + 0.00003 * math.sin(moon_anomaly - mean_anomaly + 2 * latitude_argument)
            - 0.00002 * math.sin(moon_anomaly - mean_anomaly - 2 * latitude_argument)
            - 0.00002 * math.sin(3 * mean_anomaly + moon_anomaly)
            + 0.00002 * math.sin(4 * moon_anomaly)
        )
        julian_day = (
            2451550.09766 + 29.530588861 * k + 0.00015437 * t * t
            - 0.000000150 * t**3 + 0.00000000073 * t**4 + correction
        )
        full_moon_utc = datetime(2000, 1, 1, 12) + timedelta(days=julian_day - 2451545)
        full_moon_india = full_moon_utc + timedelta(hours=5, minutes=30)
        if date(year, 2, 15) <= full_moon_india.date() <= date(year, 4, 15):
            holi_day = full_moon_india.date()
            if full_moon_india.hour >= 16:
                holi_day += timedelta(days=1)
            full_moons.append((abs((holi_day - date(year, 3, 15)).days), holi_day))
    if not full_moons:
        raise ValueError(f"Could not determine Holi date for {year}")
    return min(full_moons)[1]


def get_map_path(map_name):
    if map_name in MAPS:
        return MAPS[map_name]
    return SEASONAL_MAPS[map_name]["path"]


def is_map_available_for_play(map_name, today=None):
    return map_name in MAPS or is_seasonal_map_available(map_name, today)


def shift_calendar_month(current_month, months):
    month_index = current_month.year * 12 + current_month.month - 1 + months
    year, month_index = divmod(month_index, 12)
    return date(year, month_index + 1, 1)


def draw_seasonal_date_panel(surface, current_date, calendar_month=None):
    calendar_month = calendar_month or current_date.replace(day=1)
    panel = pygame.Surface(SEASONAL_DATE_PANEL_RECT.size, pygame.SRCALPHA)
    panel.fill((8, 12, 20, 225))
    surface.blit(panel, SEASONAL_DATE_PANEL_RECT.topleft)
    pygame.draw.rect(surface, (205, 180, 230), SEASONAL_DATE_PANEL_RECT, 2, border_radius=10)

    title = FONT.render("Select an in-game date", True, (255, 235, 190))
    surface.blit(title, title.get_rect(center=(SEASONAL_DATE_PANEL_RECT.centerx, SEASONAL_DATE_PANEL_RECT.y + 28)))
    month_label = FONT.render(calendar_month.strftime("%B %Y"), True, (255, 255, 255))
    surface.blit(month_label, month_label.get_rect(center=(SEASONAL_DATE_PANEL_RECT.centerx, SEASONAL_DATE_PANEL_RECT.y + 72)))

    buttons = {}
    for key, rect, label in (
        ("previous_month", SEASONAL_DATE_PREVIOUS_MONTH_RECT, "<"),
        ("next_month", SEASONAL_DATE_NEXT_MONTH_RECT, ">"),
        ("close", SEASONAL_DATE_CLOSE_RECT, "Close"),
    ):
        pygame.draw.rect(surface, (85, 105, 145), rect, border_radius=6)
        pygame.draw.rect(surface, (180, 205, 245), rect, 2, border_radius=6)
        text = FONT.render(label, True, (255, 255, 255))
        surface.blit(text, text.get_rect(center=rect.center))
        buttons[key] = rect

    cell_width = SEASONAL_DATE_GRID_RECT.width // 7
    cell_height = SEASONAL_DATE_GRID_RECT.height // 6
    for weekday_index, weekday in enumerate(calendar.day_abbr):
        weekday_text = FONT.render(weekday, True, (175, 195, 220))
        weekday_rect = weekday_text.get_rect(
            center=(SEASONAL_DATE_GRID_RECT.x + weekday_index * cell_width + cell_width // 2,
                    SEASONAL_DATE_GRID_RECT.y - 20)
        )
        surface.blit(weekday_text, weekday_rect)

    first_weekday, days_in_month = calendar.monthrange(calendar_month.year, calendar_month.month)
    day_buttons = {}
    for day in range(1, days_in_month + 1):
        cell_index = first_weekday + day - 1
        row, column = divmod(cell_index, 7)
        rect = pygame.Rect(
            SEASONAL_DATE_GRID_RECT.x + column * cell_width + 2,
            SEASONAL_DATE_GRID_RECT.y + row * cell_height + 2,
            cell_width - 4,
            cell_height - 4,
        )
        selected = (
            calendar_month.year == current_date.year
            and calendar_month.month == current_date.month
            and day == current_date.day
        )
        day_date = date(calendar_month.year, calendar_month.month, day)
        seasonal_day = any(is_seasonal_map_available(name, day_date) for name in SEASONAL_MAPS)
        fill = (105, 78, 125) if selected else (74, 105, 82) if seasonal_day else (48, 58, 75)
        border = (225, 195, 245) if selected else (150, 210, 160) if seasonal_day else (95, 110, 135)
        pygame.draw.rect(surface, fill, rect, border_radius=4)
        pygame.draw.rect(surface, border, rect, 1, border_radius=4)
        day_text = FONT.render(str(day), True, (255, 255, 255))
        surface.blit(day_text, day_text.get_rect(center=rect.center))
        day_buttons[day] = rect
    buttons["days"] = day_buttons
    return buttons


def seasonal_maps_scroll_limit(map_count):
    content_height = max(0, (map_count - 1) * 64 + 52)
    return max(0, content_height - SEASONAL_MAPS_VIEWPORT_RECT.height)


def draw_seasonal_maps_menu(surface, today=None, scroll_offset=0):
    today = today or date.today()
    surface.fill((18, 24, 36))
    title = FONT.render("Seasonal Maps", True, (255, 235, 180))
    surface.blit(title, (40, 34))
    details = FONT.render("Available only during their listed holiday dates (local calendar).", True, (190, 205, 220))
    surface.blit(details, (40, 68))

    map_buttons = {}
    pygame.draw.rect(surface, (85, 105, 145), SEASONAL_MAPS_DATE_RECT, border_radius=6)
    pygame.draw.rect(surface, (180, 205, 245), SEASONAL_MAPS_DATE_RECT, 2, border_radius=6)
    date_text = FONT.render(f"Date: {today:%Y-%m-%d}", True, (255, 255, 255))
    surface.blit(date_text, date_text.get_rect(center=SEASONAL_MAPS_DATE_RECT.center))
    map_buttons["select_date"] = SEASONAL_MAPS_DATE_RECT
    if not SEASONAL_MAPS:
        empty_text = FONT.render("No seasonal maps have been added yet.", True, (220, 220, 220))
        surface.blit(empty_text, (50, 130))
        instruction = FONT.render("Tell me which seasonal maps and holidays to add.", True, (170, 190, 210))
        surface.blit(instruction, (50, 164))
    else:
        scroll_limit = seasonal_maps_scroll_limit(len(SEASONAL_MAPS))
        scroll_offset = clamp(int(scroll_offset), 0, scroll_limit)
        previous_clip = surface.get_clip()
        surface.set_clip(SEASONAL_MAPS_VIEWPORT_RECT)
        for index, (map_name, seasonal_map) in enumerate(SEASONAL_MAPS.items()):
            row = pygame.Rect(
                SEASONAL_MAPS_VIEWPORT_RECT.x,
                SEASONAL_MAPS_VIEWPORT_RECT.y + index * 64 - scroll_offset,
                SEASONAL_MAPS_VIEWPORT_RECT.width,
                52,
            )
            available = is_seasonal_map_available(map_name, today)
            row_color = (55, 100, 75) if available else (48, 54, 66)
            border_color = (160, 225, 175) if available else (105, 115, 130)
            pygame.draw.rect(surface, row_color, row, border_radius=6)
            pygame.draw.rect(surface, border_color, row, 2, border_radius=6)
            name_text = FONT.render(map_name, True, (255, 255, 255))
            window_label = seasonal_map.get("availability_label")
            if window_label is None:
                start = seasonal_map["start"]
                end = seasonal_map["end"]
                window_label = f"{start[0]:02}/{start[1]:02}-{end[0]:02}/{end[1]:02}"
            holiday_text = FONT.render(f"{seasonal_map['holiday']} ({window_label})", True, (215, 225, 235))
            status_text = FONT.render("PLAY" if available else "CLOSED", True, (190, 255, 200) if available else (175, 180, 190))
            surface.blit(name_text, (row.x + 14, row.y + 5))
            surface.blit(holiday_text, (row.x + 14, row.y + 28))
            surface.blit(status_text, (row.right - status_text.get_width() - 14, row.y + 16))
            visible_row = row.clip(SEASONAL_MAPS_VIEWPORT_RECT)
            if visible_row:
                map_buttons[map_name] = visible_row
        surface.set_clip(previous_clip)

        if scroll_limit:
            track = pygame.Rect(
                SEASONAL_MAPS_VIEWPORT_RECT.right + 8,
                SEASONAL_MAPS_VIEWPORT_RECT.y,
                8,
                SEASONAL_MAPS_VIEWPORT_RECT.height,
            )
            content_height = SEASONAL_MAPS_VIEWPORT_RECT.height + scroll_limit
            thumb_height = max(32, track.height * track.height // content_height)
            thumb_travel = track.height - thumb_height
            thumb_y = track.y + round(thumb_travel * scroll_offset / scroll_limit)
            pygame.draw.rect(surface, (45, 54, 70), track, border_radius=4)
            pygame.draw.rect(
                surface,
                (180, 195, 220),
                (track.x, thumb_y, track.width, thumb_height),
                border_radius=4,
            )
            hint = FONT.render("Scroll to see more", True, (170, 190, 210))
            surface.blit(hint, (SEASONAL_MAPS_BACK_RECT.right + 24, SEASONAL_MAPS_BACK_RECT.y + 10))

    pygame.draw.rect(surface, (85, 105, 145), SEASONAL_MAPS_BACK_RECT, border_radius=6)
    pygame.draw.rect(surface, (180, 205, 245), SEASONAL_MAPS_BACK_RECT, 2, border_radius=6)
    back_text = FONT.render("Back", True, (255, 255, 255))
    surface.blit(back_text, (SEASONAL_MAPS_BACK_RECT.x + 52, SEASONAL_MAPS_BACK_RECT.y + 9))
    return map_buttons


def load_unlocked_maps():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                saved_maps = data.get("unlocked_maps", [])
                return FREE_MAPS | {map_name for map_name in saved_maps if map_name in MAPS}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return set(FREE_MAPS)


def purchase_map(map_name, win_coins, unlocked_maps):
    cost = MAP_UNLOCK_COSTS.get(map_name, MAP_UNLOCK_COST)
    if map_name not in MAPS or map_name in unlocked_maps or win_coins < cost:
        return win_coins, False
    unlocked_maps.add(map_name)
    return win_coins - cost, True


def map_selection_for_hotkey(key, unlocked_maps):
    map_name = MAP_SELECTION_HOTKEYS.get(key)
    return map_name if map_name in unlocked_maps else None


def load_highest_cleared_wave():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
            if isinstance(data, dict):
                highest_cleared_wave = int(data.get("highest_cleared_wave", 0) or 0)
                if 0 <= highest_cleared_wave <= len(WAVES):
                    return highest_cleared_wave
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        pass
    return 0

WAVES = [
    {"count": 5, "speed": 4.0, "hp": 180, "reward": 18},
    {"count": 7, "speed": 5.0, "hp": 230, "reward": 24},
    {"count": 9, "speed": 6.0, "hp": 300, "reward": 28},
    {"count": 12, "speed": 7.2, "hp": 390, "reward": 34},
    {"count": 15, "speed": 8.5, "hp": 520, "reward": 42},
    {"count": 18, "speed": 9.5, "hp": 650, "reward": 50},
    {"count": 22, "speed": 10.5, "hp": 780, "reward": 60},
    {"count": 30, "speed": 11.5, "hp": 900, "reward": 70},
    {"count": 36, "speed": 12.5, "hp": 1050, "reward": 80},
]

SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Python Tower Defense")
CLOCK = pygame.time.Clock()


def clamp(value, minimum, maximum):
    return max(minimum, min(value, maximum))


def draw_sword(surface, hand_x, hand_y, facing=1, scale=1.0):
    direction_x = facing * 0.62
    direction_y = -0.78
    perpendicular_x = -direction_y
    perpendicular_y = direction_x

    def point(distance, offset=0):
        return (
            round(hand_x + direction_x * distance * scale + perpendicular_x * offset * scale),
            round(hand_y + direction_y * distance * scale + perpendicular_y * offset * scale),
        )

    blade_base = point(9)
    blade_tip = point(52)
    blade_points = [blade_base, point(52, 4), blade_tip, point(52, -4)]
    pygame.draw.polygon(surface, (75, 85, 105), blade_points)
    pygame.draw.polygon(surface, (205, 220, 235), [blade_base, point(52, 2), blade_tip, point(52, -2)])
    pygame.draw.line(surface, (255, 255, 255), point(12, 1), point(47, 1), max(1, round(2 * scale)))
    pygame.draw.line(surface, (135, 95, 55), point(-14), point(7), max(1, round(8 * scale)))
    pygame.draw.line(surface, (210, 170, 100), point(9, -12), point(9, 12), max(2, round(4 * scale)))
    pygame.draw.circle(surface, (225, 185, 110), point(-15), max(2, round(4 * scale)))


def draw_stickman_preview(surface, center_x, center_y, costume_id, facing=1, hat_id="classic", hat_text="sick-man", leg_id="classic", suit_id="classic", object_id="none"):
    costume = STICKMAN_COSTUMES.get(costume_id, STICKMAN_COSTUMES["classic"])
    x = int(center_x)
    y = int(center_y)
    ink = (250, 250, 250)
    accent = costume["accent"]
    if suit_id == "jetpack":
        pygame.draw.rect(surface, (110, 120, 140), (x - 12, y - 38, 24, 23), border_radius=5)
        pygame.draw.rect(surface, (255, 180, 80), (x - 8, y - 6, 4, 10), border_radius=2)
        pygame.draw.rect(surface, (255, 180, 80), (x + 4, y - 6, 4, 10), border_radius=2)
    elif suit_id == "cactus":
        pygame.draw.rect(surface, (80, 180, 90), (x - 12, y - 12, 24, 32), border_radius=5)
        for spine_x in (-8, -3, 3, 8):
            pygame.draw.line(surface, (120, 220, 110), (x + spine_x, y - 9), (x + spine_x, y + 16), 1)
    elif suit_id == "fish":
        pygame.draw.rect(surface, (80, 160, 220), (x - 12, y - 18, 24, 32), border_radius=7)
        pygame.draw.polygon(surface, (140, 220, 255), [(x + 10, y - 5), (x + 19, y - 1), (x + 10, y + 4)])
        pygame.draw.line(surface, (210, 235, 255), (x - 5, y - 5), (x + 5, y - 5), 1)
        pygame.draw.line(surface, (210, 235, 255), (x - 5, y + 5), (x + 5, y + 5), 1)
    if object_id == "magic_hat":
        off_x = x + 18
        off_y = y - 10
        pygame.draw.circle(surface, (220, 140, 255), (off_x, off_y - 8), 10)
        pygame.draw.polygon(surface, (255, 180, 255), [(off_x - 10, off_y - 6), (off_x + 10, off_y - 6), (off_x + 4, off_y - 22), (off_x - 4, off_y - 22)])
        pygame.draw.line(surface, (245, 235, 255), (x + 12, y - 4), (off_x, off_y - 4), 2)
        for spark in [(off_x - 8, off_y - 18), (off_x + 4, off_y - 20), (off_x + 10, off_y - 14)]:
            pygame.draw.circle(surface, (255, 255, 255), spark, 2)
    elif object_id == "sword":
        draw_sword(surface, x + facing * 13, y - 12, facing)
    pygame.draw.circle(surface, accent, (x, y - 42), 17)
    pygame.draw.circle(surface, ink, (x, y - 42), 17, 3)
    if hat_id == "loser":
        pygame.draw.polygon(surface, (125, 125, 135), [(x - 20, y - 65), (x + 20, y - 65), (x, y - 103)])
        pygame.draw.ellipse(surface, (80, 80, 90), (x - 26, y - 70, 52, 13))
        rendered_hat_text = pygame.font.SysFont("arial", 12, bold=True).render("L", True, (230, 230, 240))
        surface.blit(rendered_hat_text, (x - rendered_hat_text.get_width() // 2, y - 81))
    elif hat_id == "war":
        pygame.draw.ellipse(surface, (85, 95, 110), (x - 28, y - 78, 56, 28))
        pygame.draw.rect(surface, (125, 135, 150), (x - 31, y - 69, 62, 10), border_radius=4)
        pygame.draw.polygon(surface, (210, 70, 70), [(x - 5, y - 78), (x, y - 94), (x + 5, y - 78)])
    elif hat_id == "wizard":
        pygame.draw.polygon(surface, (75, 45, 125), [(x - 22, y - 66), (x + 22, y - 66), (x + 4, y - 108), (x - 5, y - 108)])
        pygame.draw.ellipse(surface, (45, 25, 80), (x - 27, y - 71, 54, 13))
        pygame.draw.circle(surface, (245, 220, 90), (x - 7, y - 79), 3)
    elif hat_id == "headphones":
        pygame.draw.arc(surface, (70, 190, 220), (x - 28, y - 75, 56, 48), 0, math.pi, 5)
        pygame.draw.rect(surface, (70, 190, 220), (x - 31, y - 55, 9, 20), border_radius=4)
        pygame.draw.rect(surface, (70, 190, 220), (x + 22, y - 55, 9, 20), border_radius=4)
    elif hat_id == "graduation":
        pygame.draw.polygon(surface, (35, 35, 45), [(x - 30, y - 71), (x, y - 84), (x + 30, y - 71), (x, y - 58)])
        pygame.draw.rect(surface, (55, 55, 65), (x - 17, y - 65, 34, 12))
        pygame.draw.line(surface, (245, 210, 80), (x + 20, y - 70), (x + 26, y - 47), 2)
        pygame.draw.circle(surface, (245, 210, 80), (x + 26, y - 45), 3)
    elif hat_id == "bicycle":
        pygame.draw.ellipse(surface, (235, 70, 55), (x - 27, y - 80, 54, 30))
        pygame.draw.rect(surface, (245, 220, 90), (x - 29, y - 68, 58, 8), border_radius=4)
        pygame.draw.line(surface, (170, 40, 35), (x - 12, y - 80), (x - 18, y - 68), 3)
        pygame.draw.line(surface, (170, 40, 35), (x + 4, y - 80), (x + 10, y - 68), 3)
    elif hat_id == "cardboard":
        pygame.draw.rect(surface, (170, 115, 55), (x - 28, y - 88, 56, 30), border_radius=2)
        pygame.draw.line(surface, (115, 75, 35), (x, y - 88), (x, y - 58), 2)
        pygame.draw.line(surface, (115, 75, 35), (x - 28, y - 73), (x + 28, y - 73), 2)
    elif hat_id == "powder":
        pygame.draw.circle(surface, (245, 245, 240), (x - 18, y - 74), 15)
        pygame.draw.circle(surface, (245, 245, 240), (x, y - 82), 17)
        pygame.draw.circle(surface, (245, 245, 240), (x + 18, y - 74), 15)
        pygame.draw.ellipse(surface, (225, 225, 220), (x - 30, y - 72, 60, 13))
    else:
        pygame.draw.ellipse(surface, (25, 25, 35), (x - 34, y - 67, 68, 13))
        pygame.draw.rect(surface, costume["body"], (x - 28, y - 89, 56, 29), border_radius=5)
        pygame.draw.rect(surface, costume["shirt"], (x - 28, y - 68, 56, 9))
        rendered_hat_text = pygame.font.SysFont("arial", 11, bold=True).render(hat_text, True, costume["hat"])
        surface.blit(rendered_hat_text, (x - rendered_hat_text.get_width() // 2, y - 70))
    pygame.draw.line(surface, ink, (x, y - 25), (x, y + 25), 5)
    pygame.draw.line(surface, ink, (x, y - 9), (x - facing * 28, y + 10), 5)
    pygame.draw.line(surface, ink, (x, y - 9), (x + facing * 28, y - 24), 5)
    pygame.draw.line(surface, ink, (x, y + 25), (x - facing * 22, y + 58), 5)
    pygame.draw.line(surface, ink, (x, y + 25), (x + facing * 22, y + 58), 5)
    if leg_id == "hermes":
        pygame.draw.ellipse(surface, (120, 95, 70), (x - 24, y + 58, 18, 9))
        pygame.draw.ellipse(surface, (120, 95, 70), (x + 6, y + 58, 18, 9))
        pygame.draw.line(surface, (120, 95, 70), (x - 17, y + 58), (x - 12, y + 38), 3)
        pygame.draw.line(surface, (120, 95, 70), (x + 17, y + 58), (x + 12, y + 38), 3)
        pygame.draw.polygon(surface, (210, 215, 255), [(x - 22, y + 44), (x - 8, y + 38), (x - 14, y + 52)])
        pygame.draw.polygon(surface, (210, 215, 255), [(x + 18, y + 44), (x + 4, y + 38), (x + 12, y + 52)])
    elif leg_id == "boots":
        pygame.draw.rect(surface, (85, 55, 45), (x - 20, y + 56, 16, 12), border_radius=2)
        pygame.draw.rect(surface, (85, 55, 45), (x + 4, y + 56, 16, 12), border_radius=2)
    pygame.draw.circle(surface, accent, (x - 6, y - 46), 2)
    pygame.draw.circle(surface, accent, (x + 6, y - 46), 2)


class Enemy:
    def __init__(self, path_points, speed, hp, reward, enemy_type="ground"):
        self.path = path_points
        self.base_speed = speed
        self.speed = speed
        self.max_hp = hp
        self.hp = hp
        self.reward = reward
        self.type = enemy_type
        self.segment = 0
        self.x, self.y = self.path[0]
        self.finished = False
        self.cooldown = 0.9
        self.time_since_shot = 0.0
        self.attack_damage = 15
        self.projectiles = []
        self.slow_timer = 0.0
        self.slow_amount = 1.0
        self.loser_hat = False
        self.dodged_tower = False
        self.ghost_visible = True
        self.ghost_phase_timer = 10.0
        self.shield_angle = 0.0
        self.shield_radius = 30
        self.falling = False
        self.fall_target = None
        self.earth_join_target = None
        self.earth_rumble_timer = 0.0
        self.earth_rumble_time = 0.0
        self.earth_emerge_timer = 0.0
        self.homework_frozen_timer = 0.0
        self.homework_animation_time = 0.0
        self.independence_ally_timer = 0.0
        self.independence_animation_time = 0.0

    def blocks_projectile_path(self, start_x, start_y, end_x, end_y, projectile_radius=5):
        if self.type != "shielder":
            return False

        shield_x = self.x + math.cos(self.shield_angle) * self.shield_radius
        shield_y = self.y + math.sin(self.shield_angle) * self.shield_radius
        cosine = math.cos(self.shield_angle)
        sine = math.sin(self.shield_angle)

        def to_local(x, y):
            relative_x = x - shield_x
            relative_y = y - shield_y
            return relative_x * cosine + relative_y * sine, -relative_x * sine + relative_y * cosine

        local_start = to_local(start_x, start_y)
        local_end = to_local(end_x, end_y)
        half_width = 14 + projectile_radius
        half_height = 6 + projectile_radius
        minimum_t = 0.0
        maximum_t = 1.0
        for origin, destination, extent in zip(local_start, local_end, (half_width, half_height)):
            delta = destination - origin
            if abs(delta) < 1e-9:
                if origin < -extent or origin > extent:
                    return False
                continue
            entry = (-extent - origin) / delta
            exit = (extent - origin) / delta
            if entry > exit:
                entry, exit = exit, entry
            minimum_t = max(minimum_t, entry)
            maximum_t = min(maximum_t, exit)
            if minimum_t > maximum_t:
                return False
        return maximum_t >= 0.0 and minimum_t <= 1.0

    def is_visible(self):
        if self.type != "ghost":
            return True
        return self.ghost_visible

    def update(self, dt, towers, enemies=None):
        if self.finished:
            return
        if self.independence_ally_timer > 0:
            self.independence_animation_time += dt
        if self.homework_frozen_timer > 0:
            self.homework_frozen_timer = max(0.0, self.homework_frozen_timer - dt)
            self.homework_animation_time += dt
            return
        if self.type == "earth" and self.earth_rumble_timer > 0:
            self.earth_rumble_timer = max(0.0, self.earth_rumble_timer - dt)
            self.earth_rumble_time += dt
            if self.earth_rumble_timer == 0:
                self.earth_emerge_timer = 0.45
            return
        if self.type == "earth" and self.earth_emerge_timer > 0:
            self.earth_emerge_timer = max(0.0, self.earth_emerge_timer - dt)
            return
        if self.falling and self.fall_target is not None:
            target_x, target_y = self.fall_target
            dx, dy = target_x - self.x, target_y - self.y
            distance = math.hypot(dx, dy)
            step = 280 * dt
            if distance <= step or distance == 0:
                self.x, self.y = target_x, target_y
                self.falling = False
            else:
                self.x += dx / distance * step
                self.y += dy / distance * step
            return
        if self.type == "shielder":
            self.shield_angle += dt * 2.4
        if self.type == "ghost":
            self.ghost_phase_timer -= dt
            if self.ghost_phase_timer <= 0:
                self.ghost_visible = not self.ghost_visible
                self.ghost_phase_timer = 10.0 if self.ghost_visible else 5.0
        if self.slow_timer > 0:
            self.slow_timer -= dt
            if self.slow_timer <= 0:
                self.slow_timer = 0.0
                self.slow_amount = 1.0
        self.speed = self.base_speed * self.slow_amount
        if self.type == "earth" and self.earth_join_target is not None:
            target_x, target_y = self.earth_join_target
            dx, dy = target_x - self.x, target_y - self.y
            distance = math.hypot(dx, dy)
            step = self.speed * dt
            if distance <= step or distance == 0:
                self.x, self.y = target_x, target_y
                self.earth_join_target = None
            else:
                self.x += dx / distance * step
                self.y += dy / distance * step
            return
        if self.segment >= len(self.path) - 1:
            self.finished = True
            return

        tx, ty = self.path[self.segment + 1]
        dx, dy = tx - self.x, ty - self.y
        distance = math.hypot(dx, dy)
        if distance == 0:
            self.segment += 1
            return

        if self.type == "flyer":
            dir_x, dir_y = dx / distance, dy / distance
            avoid_x = 0.0
            avoid_y = 0.0
            for tower in towers:
                tx_dist = tower.x - self.x
                ty_dist = tower.y - self.y
                tower_dist = math.hypot(tx_dist, ty_dist)
                danger_radius = tower.range + 24
                if 0 < tower_dist < danger_radius:
                    self.dodged_tower = True
                    strength = (danger_radius - tower_dist) / danger_radius
                    avoid_x -= (tx_dist / tower_dist) * strength * 70
                    avoid_y -= (ty_dist / tower_dist) * strength * 70
            steer_x = dir_x * 1.2 + avoid_x
            steer_y = dir_y * 1.2 + avoid_y
            steer_dist = math.hypot(steer_x, steer_y)
            if steer_dist < 0.1:
                steer_x, steer_y = dir_x, dir_y
                steer_dist = math.hypot(steer_x, steer_y)
            dir_x = steer_x / steer_dist
            dir_y = steer_y / steer_dist
            step = self.speed * dt
            self.x += dir_x * step
            self.y += dir_y * step
            if math.hypot(self.x - tx, self.y - ty) < 18:
                self.segment += 1
            self.x = clamp(self.x, 0, WIDTH)
            self.y = clamp(self.y, 0, HEIGHT)
            return

        if self.type == "shooter":
            self.time_since_shot += dt
            if self.time_since_shot >= self.cooldown:
                if self.independence_ally_timer > 0:
                    targets = [
                        enemy for enemy in (enemies or [])
                        if enemy is not self
                        and enemy.independence_ally_timer <= 0
                        and not enemy.is_dead()
                        and not enemy.reached_goal()
                    ]
                    if targets:
                        target = min(
                            targets,
                            key=lambda enemy: math.hypot(enemy.x - self.x, enemy.y - self.y),
                        )
                        self.projectiles.append(
                            ShooterProjectile(self.x, self.y, target, self.attack_damage)
                        )
                        self.time_since_shot = 0.0
                else:
                    self.time_since_shot = 0.0
                    if towers:
                        eligible_towers = [
                            tower for tower in towers
                            if tower.type != "nova" and not tower.shooter_immunity
                        ]
                        if eligible_towers:
                            target_tower = min(eligible_towers, key=lambda tower: math.hypot(tower.x - self.x, tower.y - self.y))
                            self.projectiles.append(ShooterProjectile(self.x, self.y, target_tower, self.attack_damage))
            step = self.speed * dt
            if step >= distance:
                self.x, self.y = tx, ty
                self.segment += 1
            else:
                self.x += dx / distance * step
                self.y += dy / distance * step
            return

        step = self.speed * dt
        if step >= distance:
            self.x, self.y = tx, ty
            self.segment += 1
        else:
            self.x += dx / distance * step
            self.y += dy / distance * step

    def heal_touching_allies(self, enemies, dt):
        if (
            self.type != "medic"
            or self.is_dead()
            or self.reached_goal()
            or self.homework_frozen_timer > 0
        ):
            return
        for ally in enemies:
            if ally is self or ally.is_dead() or ally.reached_goal():
                continue
            if math.hypot(ally.x - self.x, ally.y - self.y) <= MEDIC_TOUCH_RANGE:
                ally.hp = min(ally.max_hp, ally.hp + MEDIC_HEAL_RATE * dt)

    def draw(self, surface):
        center_x, center_y = int(self.x), int(self.y)
        earth_rumbling = self.type == "earth" and self.earth_rumble_timer > 0
        independence_ally = self.independence_ally_timer > 0
        if independence_ally:
            pulse = (math.sin(self.independence_animation_time * 7) + 1) / 2
            aura_size = 66 + round(pulse * 6)
            aura = pygame.Surface((aura_size, aura_size), pygame.SRCALPHA)
            aura_center = (aura_size // 2, aura_size // 2)
            pygame.draw.circle(
                aura,
                (70, 180, 255, 24 + round(pulse * 20)),
                aura_center,
                31 + round(pulse * 3),
            )
            pygame.draw.circle(aura, (95, 220, 255, 200), aura_center, 28, 2)
            surface.blit(aura, (center_x - aura_size // 2, center_y - aura_size // 2))
        if self.falling and self.fall_target is not None:
            shadow_x, shadow_y = self.fall_target
            pygame.draw.ellipse(surface, (75, 58, 68), (shadow_x - 17, shadow_y + 7, 34, 8))
        if self.type == "flyer":
            wing_color = (70, 150, 155)
            body_color = (115, 205, 210)
            pygame.draw.polygon(
                surface,
                wing_color,
                [(center_x - 8, center_y), (center_x - 25, center_y - 10), (center_x - 18, center_y + 8)],
            )
            pygame.draw.polygon(
                surface,
                wing_color,
                [(center_x + 8, center_y), (center_x + 25, center_y - 10), (center_x + 18, center_y + 8)],
            )
            pygame.draw.circle(surface, body_color, (center_x, center_y), 13)
            pygame.draw.polygon(
                surface,
                (45, 105, 110),
                [(center_x - 7, center_y - 10), (center_x, center_y - 20), (center_x + 7, center_y - 10)],
            )
            eye_color = (255, 245, 150)
        elif self.type == "shooter":
            body_color = (100, 190, 220) if independence_ally else (190, 105, 55)
            outline_color = (35, 75, 115) if independence_ally else (105, 55, 35)
            pygame.draw.polygon(
                surface,
                outline_color,
                [(center_x - 14, center_y - 8), (center_x - 8, center_y - 17), (center_x, center_y - 12),
                 (center_x + 8, center_y - 17), (center_x + 14, center_y - 8), (center_x + 11, center_y + 12),
                 (center_x, center_y + 18), (center_x - 11, center_y + 12)],
            )
            pygame.draw.circle(surface, body_color, (center_x, center_y), 12)
            gun_color = (205, 240, 255) if independence_ally else (70, 35, 25)
            pygame.draw.line(surface, gun_color, (center_x + 8, center_y + 5), (center_x + 22, center_y + 1), 5)
            eye_color = (225, 250, 255) if independence_ally else (255, 220, 100)
        elif self.type == "lightning":
            pygame.draw.polygon(
                surface,
                (220, 220, 80),
                [(center_x - 12, center_y - 8), (center_x - 2, center_y - 10), (center_x - 7, center_y - 22),
                 (center_x + 12, center_y - 9), (center_x + 3, center_y - 7), (center_x + 9, center_y + 10),
                 (center_x - 5, center_y + 8), (center_x - 1, center_y + 18), (center_x - 12, center_y + 6)],
            )
            pygame.draw.circle(surface, (255, 245, 120), (center_x, center_y), 11)
            eye_color = (255, 255, 255)
        elif self.type == "shielder":
            pygame.draw.circle(surface, (50, 80, 120), (center_x, center_y), self.shield_radius, 2)
            orbit_x = center_x + math.cos(self.shield_angle) * self.shield_radius
            orbit_y = center_y + math.sin(self.shield_angle) * self.shield_radius
            shield_surface = pygame.Surface((38, 22), pygame.SRCALPHA)
            pygame.draw.rect(shield_surface, (120, 180, 255), (3, 3, 32, 16), border_radius=3)
            pygame.draw.rect(shield_surface, (200, 230, 255), (7, 6, 24, 10), border_radius=2)
            rotated_shield = pygame.transform.rotate(shield_surface, -math.degrees(self.shield_angle))
            surface.blit(rotated_shield, rotated_shield.get_rect(center=(int(orbit_x), int(orbit_y))))
            pygame.draw.circle(surface, (110, 150, 210), (center_x, center_y), 12)
            eye_color = (230, 245, 255)
        elif self.type == "ghost":
            if not self.is_visible():
                return
            pygame.draw.circle(surface, (215, 230, 255), (center_x, center_y), 12)
            pygame.draw.circle(surface, (130, 150, 200), (center_x, center_y), 7)
            eye_color = (240, 255, 255)
        elif self.type == "medic":
            pygame.draw.polygon(surface, (225, 235, 240), [
                (center_x - 10, center_y - 1),
                (center_x - 14, center_y + 15),
                (center_x + 14, center_y + 15),
                (center_x + 10, center_y - 1),
                (center_x, center_y + 4),
            ])
            pygame.draw.polygon(surface, (105, 165, 185), [
                (center_x - 4, center_y - 1),
                (center_x, center_y + 5),
                (center_x + 4, center_y - 1),
                (center_x + 3, center_y + 12),
                (center_x - 3, center_y + 12),
            ])
            pygame.draw.circle(surface, (230, 180, 140), (center_x, center_y - 7), 9)
            pygame.draw.arc(surface, (95, 65, 50), (center_x - 9, center_y - 17, 18, 16), math.pi, math.tau, 4)
            pygame.draw.circle(surface, (220, 235, 245), (center_x, center_y - 14), 3, 1)
            pygame.draw.line(surface, (65, 105, 120), (center_x - 8, center_y + 2), (center_x - 5, center_y + 12), 2)
            pygame.draw.arc(surface, (65, 105, 120), (center_x - 7, center_y + 7, 14, 12), 0, math.pi, 2)
            pygame.draw.circle(surface, (65, 105, 120), (center_x + 5, center_y + 15), 2)
            eye_color = (255, 255, 220)
        elif self.type == "present":
            pygame.draw.rect(surface, (170, 45, 50), (center_x - 13, center_y - 9, 26, 22), border_radius=3)
            pygame.draw.rect(surface, (225, 75, 65), (center_x - 15, center_y - 12, 30, 7), border_radius=2)
            pygame.draw.rect(surface, (245, 205, 85), (center_x - 3, center_y - 11, 6, 24))
            pygame.draw.rect(surface, (245, 205, 85), (center_x - 13, center_y - 3, 26, 4))
            pygame.draw.ellipse(surface, (245, 205, 85), (center_x - 8, center_y - 17, 8, 6), 2)
            pygame.draw.ellipse(surface, (245, 205, 85), (center_x, center_y - 17, 8, 6), 2)
            eye_color = (255, 245, 180)
        elif self.type == "cake":
            pygame.draw.rect(surface, (235, 155, 95), (center_x - 14, center_y - 5, 28, 17), border_radius=4)
            pygame.draw.rect(surface, (255, 230, 205), (center_x - 14, center_y - 8, 28, 6), border_radius=3)
            pygame.draw.rect(surface, (245, 185, 125), (center_x - 10, center_y - 15, 20, 9), border_radius=3)
            pygame.draw.rect(surface, (255, 240, 220), (center_x - 10, center_y - 17, 20, 5), border_radius=2)
            for candle_x, candle_color in zip(
                (center_x - 5, center_x, center_x + 5),
                ((255, 95, 125), (90, 180, 255), (130, 220, 125)),
            ):
                pygame.draw.line(surface, candle_color, (candle_x, center_y - 17), (candle_x, center_y - 23), 2)
                pygame.draw.circle(surface, (255, 220, 90), (candle_x, center_y - 25), 2)
            eye_color = (255, 255, 235)
        elif self.type == "chocolate":
            pygame.draw.polygon(surface, (83, 43, 35), [
                (center_x - 15, center_y - 8),
                (center_x - 9, center_y - 17),
                (center_x, center_y - 12),
                (center_x + 9, center_y - 17),
                (center_x + 15, center_y - 6),
                (center_x + 12, center_y + 11),
                (center_x, center_y + 18),
                (center_x - 12, center_y + 11),
            ])
            pygame.draw.circle(surface, (133, 72, 48), (center_x, center_y), 12)
            pygame.draw.circle(surface, (205, 143, 88), (center_x - 5, center_y - 5), 3)
            pygame.draw.circle(surface, (205, 143, 88), (center_x + 5, center_y + 5), 3)
            eye_color = (255, 230, 160)
        elif self.type == "pi":
            pygame.draw.circle(surface, (110, 75, 165), (center_x, center_y), 18)
            pygame.draw.circle(surface, (190, 160, 235), (center_x, center_y), 18, 2)
            pygame.draw.rect(surface, (255, 245, 220), (center_x - 14, center_y - 11, 28, 5), border_radius=2)
            pygame.draw.rect(surface, (255, 245, 220), (center_x - 10, center_y - 7, 5, 19), border_radius=2)
            pygame.draw.rect(surface, (255, 245, 220), (center_x + 5, center_y - 7, 5, 19), border_radius=2)
            eye_color = (255, 255, 230)
        elif self.type == "pie":
            pygame.draw.circle(surface, (190, 105, 48), (center_x, center_y), 15)
            pygame.draw.circle(surface, (245, 195, 115), (center_x, center_y), 12)
            pygame.draw.polygon(surface, (170, 75, 45), [
                (center_x - 12, center_y - 8),
                (center_x + 14, center_y - 3),
                (center_x + 1, center_y + 13),
            ])
            pygame.draw.polygon(surface, (240, 175, 95), [
                (center_x - 8, center_y - 5),
                (center_x + 9, center_y - 2),
                (center_x + 1, center_y + 8),
            ])
            pygame.draw.line(surface, (255, 225, 160), (center_x - 5, center_y - 4), (center_x + 5, center_y - 2), 2)
            pygame.draw.line(surface, (255, 225, 160), (center_x - 1, center_y - 1), (center_x + 4, center_y + 4), 2)
            eye_color = (255, 255, 225)
        elif self.type == "earth":
            rumbling = self.earth_rumble_timer > 0
            shake = round(math.sin(self.earth_rumble_time * 38) * 3) if rumbling else 0
            emerge_ratio = 1.0 - min(1.0, self.earth_emerge_timer / 0.45)
            body_height = 3 if rumbling else max(3, round(22 * emerge_ratio))
            pygame.draw.ellipse(
                surface,
                (67, 45, 28),
                (center_x - 17 + shake, center_y + 10 - body_height, 34, body_height + 8),
            )
            pygame.draw.ellipse(
                surface,
                (112, 78, 42),
                (center_x - 14 + shake, center_y + 7 - body_height, 28, body_height),
            )
            if rumbling:
                pygame.draw.line(
                    surface, (42, 34, 24),
                    (center_x - 10 + shake, center_y + 7),
                    (center_x - 7 + shake, center_y + 2),
                    2,
                )
                pygame.draw.line(
                    surface, (42, 34, 24),
                    (center_x + 8 + shake, center_y + 6),
                    (center_x + 5 + shake, center_y + 1),
                    2,
                )
            else:
                pygame.draw.circle(surface, (137, 101, 55), (center_x - 7, center_y - body_height + 3), 4)
                pygame.draw.circle(surface, (137, 101, 55), (center_x + 7, center_y - body_height + 3), 4)
            eye_color = (245, 235, 190)
        else:
            pygame.draw.polygon(
                surface,
                (125, 35, 45),
                [(center_x - 14, center_y - 5), (center_x - 11, center_y - 18), (center_x - 4, center_y - 12),
                 (center_x, center_y - 22), (center_x + 5, center_y - 12), (center_x + 13, center_y - 18),
                 (center_x + 14, center_y + 8), (center_x + 5, center_y + 17), (center_x - 7, center_y + 15)],
            )
            pygame.draw.circle(surface, (215, 55, 65), (center_x, center_y), 12)
            eye_color = (255, 235, 120)

        if not earth_rumbling and self.type != "pi":
            pygame.draw.circle(surface, eye_color, (center_x - 5, center_y - 3), 3)
            pygame.draw.circle(surface, eye_color, (center_x + 5, center_y - 3), 3)
            pygame.draw.circle(surface, (35, 25, 25), (center_x - 5, center_y - 3), 1)
            pygame.draw.circle(surface, (35, 25, 25), (center_x + 5, center_y - 3), 1)
            pygame.draw.arc(surface, (45, 20, 20), (center_x - 7, center_y + 1, 14, 9), 0.2, math.pi - 0.2, 2)
        if self.loser_hat and not earth_rumbling:
            pygame.draw.polygon(
                surface,
                (125, 125, 135),
                [(center_x - 10, center_y - 30), (center_x + 10, center_y - 30), (center_x, center_y - 52)],
            )
            pygame.draw.ellipse(surface, (80, 80, 90), (center_x - 13, center_y - 33, 26, 7))
            loser_text = pygame.font.SysFont("arial", 8, bold=True).render("L", True, (230, 230, 240))
            surface.blit(loser_text, (center_x - loser_text.get_width() // 2, center_y - 40))
        for projectile in self.projectiles:
            projectile.draw(surface)
        if not earth_rumbling:
            hp_ratio = self.hp / self.max_hp
            bar_width = 24
            bar_height = 4
            bar_x = self.x - bar_width / 2
            bar_y = self.y - 20
            pygame.draw.rect(surface, (40, 40, 40), (bar_x - 1, bar_y - 1, bar_width + 2, bar_height + 2))
            pygame.draw.rect(surface, (60, 60, 60), (bar_x, bar_y, bar_width, bar_height))
            pygame.draw.rect(surface, (80, 200, 80), (bar_x, bar_y, bar_width * hp_ratio, bar_height))
        if self.homework_frozen_timer > 0:
            pencil_lift = round(math.sin(self.homework_animation_time * 12) * 2)
            pygame.draw.line(
                surface,
                (80, 45, 28),
                (center_x - 17, center_y + 12),
                (center_x + 17, center_y + 12),
                4,
            )
            pygame.draw.polygon(surface, (245, 235, 205), [
                (center_x - 12, center_y + 3),
                (center_x - 1, center_y + 6),
                (center_x - 1, center_y + 16),
                (center_x - 12, center_y + 13),
            ])
            pygame.draw.polygon(surface, (255, 248, 220), [
                (center_x + 12, center_y + 3),
                (center_x + 1, center_y + 6),
                (center_x + 1, center_y + 16),
                (center_x + 12, center_y + 13),
            ])
            pygame.draw.line(surface, (125, 165, 190), (center_x - 9, center_y + 8), (center_x - 3, center_y + 10), 1)
            pygame.draw.line(surface, (125, 165, 190), (center_x + 9, center_y + 8), (center_x + 3, center_y + 10), 1)
            pygame.draw.line(
                surface,
                (225, 180, 95),
                (center_x + 14, center_y + 5 - pencil_lift),
                (center_x + 5, center_y - 4 - pencil_lift),
                3,
            )
            pygame.draw.circle(surface, (55, 45, 35), (center_x + 5, center_y - 4 - pencil_lift), 2)
        if independence_ally:
            orbit_time = self.independence_animation_time * 2.2
            for index, color in enumerate(((255, 95, 100), (245, 245, 255), (100, 180, 255))):
                angle = orbit_time + index * math.tau / 3
                star_x = center_x + round(math.cos(angle) * 29)
                star_y = center_y + round(math.sin(angle) * 23)
                pygame.draw.circle(surface, color, (star_x, star_y), 3)
                pygame.draw.circle(surface, (255, 255, 255), (star_x, star_y), 1)

            badge = pygame.Rect(center_x - 19, center_y - 37, 38, 13)
            pygame.draw.rect(surface, (25, 55, 95), badge, border_radius=5)
            pygame.draw.rect(surface, (125, 220, 255), badge, 1, border_radius=5)
            badge_text = ALLY_BADGE_FONT.render("ALLY", True, (235, 250, 255))
            surface.blit(badge_text, badge_text.get_rect(center=badge.center))

    def is_dead(self):
        return self.hp <= 0

    def reached_goal(self):
        return self.finished


class Tower:
    def __init__(self, x, y, tower_type="basic", path_points=None):
        self.x = x
        self.y = y
        self.type = tower_type
        self.range = TOWER_TYPES[tower_type]["range"]
        self.cooldown = TOWER_TYPES[tower_type]["cooldown"]
        self.damage = TOWER_TYPES[tower_type]["damage"]
        self.color = TOWER_TYPES[tower_type]["color"]
        self.ring = TOWER_TYPES[tower_type]["ring"]
        self.time_since_shot = 0.0
        self.aim_angle = -math.pi / 2
        self.target = None
        if self.type == "spawner":
            self.spawn_timer = 0.0
        self.health = 120
        self.burning_timer = 0.0
        self.burning_animation_time = 0.0
        self.shooter_immunity = False
        if self.type == "boinger":
            self.move_speed = TOWER_TYPES[self.type]["move_speed"]
            angle = random.uniform(0, math.tau)
            self.vx = math.cos(angle) * self.move_speed
            self.vy = math.sin(angle) * self.move_speed
        if self.type == "gunner":
            self.path_points = path_points or []
            self.move_speed = TOWER_TYPES[self.type]["move_speed"]
            self.path_segment = 0
            if len(self.path_points) > 1:
                closest_distance = float("inf")
                for index in range(len(self.path_points) - 1):
                    start_x, start_y = self.path_points[index]
                    end_x, end_y = self.path_points[index + 1]
                    distance, progress = self._segment_projection(
                        self.x, self.y, start_x, start_y, end_x, end_y
                    )
                    if distance <= closest_distance:
                        closest_distance = distance
                        self.path_segment = index
                        self.x = start_x + (end_x - start_x) * progress
                        self.y = start_y + (end_y - start_y) * progress

    def _distance_to_segment(self, px, py, x1, y1, x2, y2):
        distance, _ = self._segment_projection(px, py, x1, y1, x2, y2)
        return distance

    def _segment_projection(self, px, py, x1, y1, x2, y2):
        dx = x2 - x1
        dy = y2 - y1
        if dx == 0 and dy == 0:
            return math.hypot(px - x1, py - y1), 0.0
        t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
        t = max(0, min(1, t))
        closest_x = x1 + t * dx
        closest_y = y1 + t * dy
        return math.hypot(px - closest_x, py - closest_y), t

    def is_dead(self):
        return self.health <= 0

    def update(self, dt, enemies):
        if self.type == "spawner":
            self.spawn_timer += dt
            if self.spawn_timer >= self.cooldown:
                self.spawn_timer = 0.0
                return "spawn_walker"
            return None

        if self.type == "cactus":
            self.time_since_shot += dt
            touching = [
                enemy
                for enemy in enemies
                if not enemy.is_dead()
                and not enemy.reached_goal()
                and enemy.independence_ally_timer <= 0
                and (enemy.type != "ghost" or enemy.is_visible())
                and math.hypot(enemy.x - self.x, enemy.y - self.y) <= 28
            ]
            if touching and self.time_since_shot >= self.cooldown:
                for enemy in touching:
                    enemy.hp -= self.damage
                self.time_since_shot = 0.0
            return None

        if self.type == "gunner" and len(self.path_points) > 1:
            target_x, target_y = self.path_points[self.path_segment + 1]
            dx = target_x - self.x
            dy = target_y - self.y
            distance = math.hypot(dx, dy)
            step = self.move_speed * dt
            if distance <= step or distance == 0:
                self.x, self.y = target_x, target_y
                self.path_segment += 1
                if self.path_segment >= len(self.path_points) - 1:
                    self.path_segment = 0
                    self.x, self.y = self.path_points[0]
            else:
                self.x += dx / distance * step
                self.y += dy / distance * step

        if self.type in ("flyer", "boinger"):
            self.x += self.vx * dt
            self.y += self.vy * dt
            if self.x <= GRID_SIZE // 2 or self.x >= WIDTH - GRID_SIZE // 2:
                self.vx *= -1
                self.x = clamp(self.x, GRID_SIZE // 2, WIDTH - GRID_SIZE // 2)
            if self.y <= GRID_SIZE // 2 or self.y >= HEIGHT - GRID_SIZE // 2:
                self.vy *= -1
                self.y = clamp(self.y, GRID_SIZE // 2, HEIGHT - GRID_SIZE // 2)

        self.time_since_shot += dt
        eligible_enemies = [
            enemy
            for enemy in enemies
            if not enemy.is_dead()
            and not enemy.reached_goal()
            and enemy.independence_ally_timer <= 0
            and (enemy.type != "ghost" or enemy.is_visible() or self.type == "phantom")
            and math.hypot(enemy.x - self.x, enemy.y - self.y) <= self.range
        ]
        if self.target not in eligible_enemies:
            self.target = None
        if self.target is None and eligible_enemies:
            self.target = min(
                eligible_enemies,
                key=lambda enemy: math.hypot(enemy.x - self.x, enemy.y - self.y),
            )
        if self.target is None:
            return None

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        self.aim_angle = math.atan2(dy, dx)
        if self.time_since_shot < self.cooldown:
            return None
        self.time_since_shot = 0.0
        if self.target:
            if self.type == "freeze":
                return FreezeProjectile(self.x, self.y, self.target, self.damage, self.color)
            if self.type == "mine_tower":
                return BombProjectile(self.x, self.y, self.target, self.damage, self.color, enemies=enemies)
            if self.type == "milk_bob":
                return BombProjectile(
                    self.x,
                    self.y,
                    self.target,
                    self.damage,
                    self.color,
                    speed=320,
                    splash_radius=72,
                    enemies=enemies,
                    explosion_color=(235, 245, 255),
                    trail_color=(225, 240, 255),
                    highlight_color=(255, 255, 255),
                )
            return Projectile(self.x, self.y, self.target, self.damage, self.color)

    def draw(self, surface, show_range=True):
        base_x, base_y = int(self.x), int(self.y)
        pygame.draw.circle(surface, (20, 20, 20), (base_x, base_y + 3), 18)
        pygame.draw.circle(surface, (50, 50, 50), (base_x, base_y), 16)
        pygame.draw.circle(surface, self.color, (base_x, base_y), 12)
        if self.shooter_immunity:
            pygame.draw.circle(surface, (180, 255, 180), (base_x, base_y), 14, 2)
        if self.health < 120:
            health_ratio = self.health / 120
            pygame.draw.rect(surface, (60, 60, 60), (base_x - 14, base_y - 28, 28, 4))
            pygame.draw.rect(surface, (80, 220, 80), (base_x - 14, base_y - 28, 28 * health_ratio, 4))

        if self.type == "basic":
            pygame.draw.rect(surface, (70, 80, 96), (base_x - 8, base_y - 12, 16, 20))
            pygame.draw.rect(surface, (120, 140, 170), (base_x - 6, base_y - 10, 12, 16))
            barrel_end_x = base_x + int(math.cos(self.aim_angle) * 18)
            barrel_end_y = base_y + int(math.sin(self.aim_angle) * 18)
            pygame.draw.line(surface, (220, 230, 240), (base_x, base_y - 2), (barrel_end_x, barrel_end_y), 3)
        elif self.type == "rapid":
            pygame.draw.rect(surface, (90, 90, 60), (base_x - 10, base_y - 12, 20, 22))
            pygame.draw.rect(surface, (150, 150, 90), (base_x - 8, base_y - 10, 16, 18))
            barrel_end_x = base_x + int(math.cos(self.aim_angle) * 16)
            barrel_end_y = base_y + int(math.sin(self.aim_angle) * 16)
            pygame.draw.line(surface, (255, 255, 180), (base_x - 3, base_y - 2), (barrel_end_x - 3, barrel_end_y), 3)
            pygame.draw.line(surface, (255, 255, 180), (base_x + 3, base_y - 2), (barrel_end_x + 3, barrel_end_y), 3)
        elif self.type == "sniper":
            pygame.draw.rect(surface, (70, 40, 90), (base_x - 8, base_y - 12, 16, 22))
            pygame.draw.rect(surface, (140, 70, 170), (base_x - 6, base_y - 10, 12, 18))
            barrel_end_x = base_x + int(math.cos(self.aim_angle) * 24)
            barrel_end_y = base_y + int(math.sin(self.aim_angle) * 24)
            pygame.draw.line(surface, (240, 180, 255), (base_x, base_y - 2), (barrel_end_x, barrel_end_y), 4)
        elif self.type == "freeze":
            pygame.draw.rect(surface, (60, 100, 150), (base_x - 10, base_y - 14, 20, 24))
            pygame.draw.rect(surface, (150, 220, 255), (base_x - 8, base_y - 12, 16, 20))
            barrel_end_x = base_x + int(math.cos(self.aim_angle) * 18)
            barrel_end_y = base_y + int(math.sin(self.aim_angle) * 18)
            pygame.draw.line(surface, (180, 240, 255), (base_x, base_y - 2), (barrel_end_x, barrel_end_y), 4)
            pygame.draw.circle(surface, (220, 250, 255), (base_x, base_y - 12), 5)
        elif self.type == "cactus":
            pygame.draw.rect(surface, (45, 105, 55), (base_x - 6, base_y - 12, 12, 25), border_radius=5)
            pygame.draw.rect(surface, (55, 145, 70), (base_x - 4, base_y - 10, 8, 21), border_radius=4)
            pygame.draw.line(surface, (45, 105, 55), (base_x - 5, base_y + 1), (base_x - 12, base_y + 1), 5)
            pygame.draw.line(surface, (45, 105, 55), (base_x - 12, base_y + 1), (base_x - 12, base_y - 6), 5)
            pygame.draw.line(surface, (45, 105, 55), (base_x + 5, base_y - 4), (base_x + 12, base_y - 4), 5)
            pygame.draw.line(surface, (45, 105, 55), (base_x + 12, base_y - 4), (base_x + 12, base_y - 10), 5)
            for thorn_y in (-7, 0, 7):
                pygame.draw.line(surface, (225, 240, 190), (base_x - 2, base_y + thorn_y), (base_x - 6, base_y + thorn_y - 2), 2)
                pygame.draw.line(surface, (225, 240, 190), (base_x + 2, base_y + thorn_y), (base_x + 6, base_y + thorn_y - 2), 2)
        elif self.type == "phantom":
            pulse = round(math.sin(self.time_since_shot * 2.5) * 2)
            pygame.draw.polygon(surface, (45, 105, 120), [
                (base_x - 11, base_y + 10),
                (base_x - 8, base_y - 7),
                (base_x, base_y - 16),
                (base_x + 8, base_y - 7),
                (base_x + 11, base_y + 10),
            ])
            pygame.draw.polygon(surface, (105, 205, 210), [
                (base_x - 7, base_y + 8),
                (base_x - 5, base_y - 6),
                (base_x, base_y - 12),
                (base_x + 5, base_y - 6),
                (base_x + 7, base_y + 8),
            ])
            pygame.draw.circle(surface, (220, 255, 245), (base_x, base_y - 2 + pulse), 3)
            barrel_end_x = base_x + int(math.cos(self.aim_angle) * 18)
            barrel_end_y = base_y + int(math.sin(self.aim_angle) * 18)
            pygame.draw.line(surface, (190, 250, 245), (base_x, base_y), (barrel_end_x, barrel_end_y), 3)
        elif self.type == "milk_bob":
            pygame.draw.rect(surface, (190, 205, 215), (base_x - 9, base_y - 10, 18, 23), border_radius=4)
            pygame.draw.rect(surface, (250, 250, 235), (base_x - 7, base_y - 8, 14, 19), border_radius=3)
            pygame.draw.rect(surface, (180, 215, 230), (base_x - 8, base_y - 2, 16, 7), border_radius=2)
            pygame.draw.rect(surface, (225, 235, 240), (base_x - 4, base_y - 15, 8, 6), border_radius=2)
            pygame.draw.rect(surface, (130, 170, 190), (base_x - 5, base_y - 18, 10, 4), border_radius=1)
            barrel_end_x = base_x + int(math.cos(self.aim_angle) * 18)
            barrel_end_y = base_y + int(math.sin(self.aim_angle) * 18)
            pygame.draw.line(surface, (230, 245, 255), (base_x, base_y - 1), (barrel_end_x, barrel_end_y), 3)
        elif self.type == "warden":
            pygame.draw.rect(surface, (25, 50, 25), (base_x - 12, base_y - 14, 24, 28))
            pygame.draw.rect(surface, (100, 170, 90), (base_x - 10, base_y - 12, 20, 24))
            pygame.draw.arc(surface, (170, 240, 160), (base_x - 16, base_y - 18, 32, 32), math.pi * 0.15, math.pi * 1.85, 3)
            pygame.draw.line(surface, (200, 255, 200), (base_x, base_y - 14), (base_x + int(math.cos(self.aim_angle) * 18), base_y + int(math.sin(self.aim_angle) * 18)), 3)
            pygame.draw.circle(surface, (200, 255, 200), (base_x, base_y - 16), 4)
        elif self.type == "nova":
            for i in range(4):
                angle = self.aim_angle + i * (math.pi / 2)
                ray_x = base_x + int(math.cos(angle) * 14)
                ray_y = base_y + int(math.sin(angle) * 14)
                pygame.draw.line(surface, (220, 170, 255), (base_x, base_y), (ray_x, ray_y), 2)
            pygame.draw.circle(surface, (100, 60, 150), (base_x, base_y), 14)
            pygame.draw.circle(surface, (220, 160, 255), (base_x, base_y), 9)
            pygame.draw.circle(surface, (255, 240, 255), (base_x, base_y), 4)
            barrel_end_x = base_x + int(math.cos(self.aim_angle) * 18)
            barrel_end_y = base_y + int(math.sin(self.aim_angle) * 18)
            pygame.draw.line(surface, (255, 210, 255), (base_x, base_y), (barrel_end_x, barrel_end_y), 3)
        elif self.type == "mine_tower":
            pygame.draw.rect(surface, (90, 70, 50), (base_x - 10, base_y - 12, 20, 22))
            pygame.draw.rect(surface, (150, 110, 70), (base_x - 8, base_y - 10, 16, 18))
            barrel_end_x = base_x + int(math.cos(self.aim_angle) * 16)
            barrel_end_y = base_y + int(math.sin(self.aim_angle) * 16)
            pygame.draw.line(surface, (80, 60, 45), (base_x, base_y - 1), (barrel_end_x, barrel_end_y), 3)
            pygame.draw.circle(surface, (255, 140, 70), (base_x + int(math.cos(self.aim_angle) * 10), base_y + int(math.sin(self.aim_angle) * 10)), 6)
        elif self.type == "spawner":
            pygame.draw.rect(surface, (180, 150, 70), (base_x - 12, base_y - 12, 24, 24))
            pygame.draw.rect(surface, (220, 190, 120), (base_x - 9, base_y - 9, 18, 18))
            for i in range(4):
                angle = (self.aim_angle + i * math.pi / 2)
                exit_x = base_x + int(math.cos(angle) * 10)
                exit_y = base_y + int(math.sin(angle) * 10)
                pygame.draw.circle(surface, (255, 220, 150), (exit_x, exit_y), 4)
        elif self.type == "gunner":
            pygame.draw.rect(surface, (90, 45, 35), (base_x - 11, base_y - 12, 22, 24))
            pygame.draw.rect(surface, (220, 100, 70), (base_x - 8, base_y - 10, 16, 20))
            barrel_end_x = base_x + int(math.cos(self.aim_angle) * 23)
            barrel_end_y = base_y + int(math.sin(self.aim_angle) * 23)
            pygame.draw.line(surface, (255, 220, 170), (base_x, base_y - 2), (barrel_end_x, barrel_end_y), 5)
            pygame.draw.circle(surface, (255, 230, 180), (base_x, base_y - 12), 5)
        if self.type in ("flyer", "boinger"):
            pygame.draw.polygon(surface, (100, 200, 200), [
                (base_x - 12, base_y),
                (base_x + 12, base_y - 8),
                (base_x + 12, base_y + 8),
            ])
            pygame.draw.circle(surface, (160, 240, 240), (base_x, base_y), 10)
            barrel_end_x = base_x + int(math.cos(self.aim_angle) * 18)
            barrel_end_y = base_y + int(math.sin(self.aim_angle) * 18)
            pygame.draw.line(surface, (220, 255, 255), (base_x, base_y), (barrel_end_x, barrel_end_y), 3)

        if self.burning_timer > 0:
            flicker = round(math.sin(self.burning_animation_time * 18) * 2)
            for offset, flame_height in ((-10, 13), (0, 19), (10, 12)):
                flame_x = base_x + offset
                flame_y = base_y - 9 + flicker
                pygame.draw.polygon(surface, (225, 65, 20), [
                    (flame_x - 5, flame_y + 7),
                    (flame_x - 3, flame_y - flame_height // 2),
                    (flame_x + flicker // 2, flame_y - flame_height),
                    (flame_x + 5, flame_y + 7),
                ])
                pygame.draw.polygon(surface, (255, 185, 45), [
                    (flame_x - 2, flame_y + 5),
                    (flame_x, flame_y - flame_height // 2),
                    (flame_x + 3, flame_y + 5),
                ])
            seconds_left = math.ceil(self.burning_timer)
            fire_text = FONT.render(str(seconds_left), True, (255, 235, 160))
            surface.blit(fire_text, fire_text.get_rect(center=(base_x, base_y - 30)))

        if show_range:
            pygame.draw.circle(surface, self.ring, (base_x, base_y), self.range, 1)


APP_ICON = pygame.Surface((48, 48), pygame.SRCALPHA)
Tower(24, 24, "basic").draw(APP_ICON, show_range=False)
pygame.display.set_icon(APP_ICON)


class Projectile:
    def __init__(self, x, y, target, damage, color, speed=520):
        self.x = x
        self.y = y
        self.target = target
        self.damage = damage
        self.color = color
        self.speed = speed
        self.active = True

    def update(self, dt):
        if (
            not self.active
            or self.target.is_dead()
            or self.target.reached_goal()
            or getattr(self.target, "independence_ally_timer", 0) > 0
        ):
            self.active = False
            return False

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        distance = math.hypot(dx, dy)
        step = min(self.speed * dt, distance)
        next_x = self.x if distance == 0 else self.x + dx / distance * step
        next_y = self.y if distance == 0 else self.y + dy / distance * step
        if hasattr(self.target, "blocks_projectile_path") and self.target.blocks_projectile_path(self.x, self.y, next_x, next_y):
            self.active = False
            return False
        if distance <= 6 or distance == 0:
            self.target.hp -= self.damage
            self.active = False
            return False

        if step >= distance:
            self.x, self.y = self.target.x, self.target.y
            self.target.hp -= self.damage
            self.active = False
            return False
        self.x += dx / distance * step
        self.y += dy / distance * step
        return True

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), 5)


class PaintballProjectile(Projectile):
    def draw(self, surface):
        center = (int(self.x), int(self.y))
        pygame.draw.circle(surface, (245, 245, 235), center, 7)
        pygame.draw.circle(surface, self.color, center, 5)
        pygame.draw.circle(surface, (255, 255, 255), (center[0] - 1, center[1] - 2), 2)


class PaintDashShooter:
    COLORS = ((255, 70, 130), (255, 190, 45), (90, 220, 130), (90, 170, 255), (180, 90, 230))

    def __init__(self):
        self.spawn_timer = 20.0
        self.visible_timer = 0.0
        self.x = WIDTH / 2
        self.y = HEIGHT / 2
        self.direction = 1

    def update(self, dt, enemies, projectiles):
        self.visible_timer = max(0.0, self.visible_timer - dt)
        self.spawn_timer -= dt
        if self.spawn_timer > 0:
            return

        self.spawn_timer += 20.0
        self.x = random.uniform(55, WIDTH - 55)
        self.y = random.uniform(95, HEIGHT - 75)
        self.visible_timer = 2.0
        targets = [
            enemy for enemy in enemies
            if not enemy.is_dead() and not enemy.reached_goal()
        ]
        if not targets:
            return
        target = min(targets, key=lambda enemy: math.hypot(enemy.x - self.x, enemy.y - self.y))
        self.direction = 1 if target.x >= self.x else -1
        projectiles.append(
            PaintballProjectile(
                self.x + self.direction * 16,
                self.y - 12,
                target,
                damage=30,
                color=random.choice(self.COLORS),
                speed=600,
            )
        )

    def draw(self, surface):
        if self.visible_timer <= 0:
            return
        x, y = round(self.x), round(self.y)
        facing = self.direction
        ink = (250, 250, 250)
        pygame.draw.circle(surface, (225, 185, 110), (x, y - 22), 9)
        pygame.draw.circle(surface, ink, (x, y - 22), 9, 2)
        pygame.draw.ellipse(surface, (25, 25, 35), (x - 18, y - 35, 36, 7))
        pygame.draw.rect(surface, (80, 55, 45), (x - 15, y - 48, 30, 15), border_radius=3)
        pygame.draw.rect(surface, (180, 65, 75), (x - 15, y - 37, 30, 5))
        pygame.draw.line(surface, ink, (x, y - 13), (x, y + 12), 3)
        pygame.draw.line(surface, ink, (x, y - 5), (x - facing * 13, y + 5), 3)
        pygame.draw.line(surface, ink, (x, y - 5), (x + facing * 13, y - 12), 3)
        pygame.draw.line(surface, ink, (x, y + 12), (x - 10, y + 29), 3)
        pygame.draw.line(surface, ink, (x, y + 12), (x + 10, y + 29), 3)
        gun_x = x + facing * 16
        gun_y = y - 12
        pygame.draw.line(surface, (45, 50, 60), (x + facing * 8, y - 8), (gun_x, gun_y), 4)
        pygame.draw.rect(
            surface,
            (65, 75, 90),
            (gun_x if facing > 0 else gun_x - 17, gun_y - 4, 17, 8),
            border_radius=2,
        )
        pygame.draw.circle(surface, (100, 220, 245), (gun_x + facing * 5, gun_y), 2)


class PumpkinSpotlights:
    def __init__(self):
        self.time = 0.0
        self.phases = (-math.pi / 2, math.pi / 2)

    def update(self, dt):
        self.time += dt

    def _light_position(self, phase):
        x = WIDTH * (0.5 + 0.34 * math.sin(self.time * 0.42 + phase))
        y = 55 + 18 * math.sin(self.time * 0.7 + phase)
        return round(x), round(y)

    def draw(self, surface):
        darkness = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        darkness.fill((5, 4, 12, 255))
        positions = [self._light_position(phase) for phase in self.phases]
        for x, y in positions:
            beam_points = [
                (x - 14, y + 8),
                (x + 14, y + 8),
                (x + 95, HEIGHT),
                (x - 95, HEIGHT),
            ]
            pygame.draw.polygon(darkness, (0, 0, 0, 0), beam_points)
        surface.blit(darkness, (0, 0))

        for x, y in positions:
            pygame.draw.ellipse(surface, (245, 135, 32), (x - 22, y - 10, 44, 32))
            for rib_offset in (-10, 0, 10):
                pygame.draw.ellipse(
                    surface,
                    (205, 95, 22),
                    (x + rib_offset - 7, y - 8, 14, 28),
                    2,
                )
            pygame.draw.rect(surface, (95, 135, 45), (x - 4, y - 18, 8, 10), border_radius=3)
            pygame.draw.circle(surface, (35, 20, 25), (x - 8, y + 1), 3)
            pygame.draw.circle(surface, (35, 20, 25), (x + 8, y + 1), 3)
            pygame.draw.polygon(
                surface,
                (70, 25, 30),
                [(x - 6, y + 10), (x + 6, y + 10), (x, y + 16)],
            )


class FreezeProjectile(Projectile):
    def __init__(self, x, y, target, damage, color, speed=420, slow_amount=0.4, slow_time=2.2):
        super().__init__(x, y, target, damage, color, speed)
        self.slow_amount = slow_amount
        self.slow_time = slow_time

    def update(self, dt):
        if (
            not self.active
            or self.target.is_dead()
            or self.target.reached_goal()
            or getattr(self.target, "independence_ally_timer", 0) > 0
        ):
            self.active = False
            return False

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        distance = math.hypot(dx, dy)
        step = min(self.speed * dt, distance)
        next_x = self.x if distance == 0 else self.x + dx / distance * step
        next_y = self.y if distance == 0 else self.y + dy / distance * step
        if hasattr(self.target, "blocks_projectile_path") and self.target.blocks_projectile_path(self.x, self.y, next_x, next_y):
            self.active = False
            return False
        if distance <= 6 or distance == 0:
            self.target.hp -= self.damage
            self.target.slow_amount = self.slow_amount
            self.target.slow_timer = self.slow_time
            self.active = False
            return False

        if step >= distance:
            self.x, self.y = self.target.x, self.target.y
            self.target.hp -= self.damage
            self.target.slow_amount = self.slow_amount
            self.target.slow_timer = self.slow_time
            self.active = False
            return False
        self.x += dx / distance * step
        self.y += dy / distance * step
        return True

    def draw(self, surface):
        pygame.draw.circle(surface, (140, 220, 255), (int(self.x), int(self.y)), 5)
        pygame.draw.circle(surface, (220, 250, 255), (int(self.x), int(self.y)), 2)


class ShooterProjectile:
    def __init__(self, x, y, target, damage, speed=320):
        self.x = x
        self.y = y
        self.target = target
        self.damage = damage
        self.speed = speed
        self.active = True

    def update(self, dt):
        if (
            not self.active
            or self.target is None
            or self.target.is_dead()
            or getattr(self.target, "independence_ally_timer", 0) > 0
        ):
            self.active = False
            return False
        if hasattr(self.target, "reached_goal") and self.target.reached_goal():
            self.active = False
            return False
        if hasattr(self.target, "is_projectile_blocked") and self.target.is_projectile_blocked(self.x, self.y):
            self.active = False
            return False

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        distance = math.hypot(dx, dy)
        if distance <= 6 or distance == 0:
            if hasattr(self.target, "health"):
                self.target.health -= self.damage
            else:
                self.target.hp -= self.damage
            self.active = False
            return False

        step = self.speed * dt
        if step >= distance:
            self.x, self.y = self.target.x, self.target.y
            if hasattr(self.target, "health"):
                self.target.health -= self.damage
            else:
                self.target.hp -= self.damage
            self.active = False
            return False
        self.x += dx / distance * step
        self.y += dy / distance * step
        return True

    def draw(self, surface):
        pygame.draw.circle(surface, (255, 120, 60), (int(self.x), int(self.y)), 4)
        pygame.draw.circle(surface, (255, 190, 120), (int(self.x), int(self.y)), 2)


class Explosion:
    def __init__(self, x, y, radius=52, damage=0, color=(255, 150, 80), duration=0.35):
        self.x = x
        self.y = y
        self.radius = radius
        self.damage = damage
        self.color = color
        self.duration = duration
        self.time = 0.0
        self.active = True

    def update(self, dt):
        self.time += dt
        if self.time >= self.duration:
            self.active = False
            return False
        return True

    def draw(self, surface):
        progress = min(self.time / max(self.duration, 0.001), 1.0)
        glow_radius = int(self.radius * (0.2 + progress * 0.9))
        alpha = max(0, 255 - int(progress * 230))
        flash = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(flash, (self.color[0], self.color[1], self.color[2], alpha), (glow_radius, glow_radius), glow_radius)
        surface.blit(flash, (self.x - glow_radius, self.y - glow_radius))
        pygame.draw.circle(surface, (255, 220, 160), (int(self.x), int(self.y)), max(4, int(glow_radius * 0.18)))


class SeasonalFirework:
    COLORS = ((255, 75, 65), (255, 205, 70), (90, 225, 190), (180, 110, 255))

    def __init__(self, x, y, target_x, target_y, damage, glitchy=False):
        self.x = float(x)
        self.y = float(y)
        self.target_x = float(target_x)
        self.target_y = float(target_y)
        self.damage = damage
        self.glitchy = glitchy
        self.speed = 360 if not glitchy else 420
        self.radius = 13
        self.hit_targets = set()
        self.color = (100, 245, 255) if glitchy else random.choice(self.COLORS)
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        distance = math.hypot(dx, dy)
        self.vx = 0.0 if distance == 0 else dx / distance
        self.vy = 0.0 if distance == 0 else dy / distance
        self.remaining_distance = distance
        self.active = True
        self.time = 0.0

    def update(self, dt):
        start = (self.x, self.y)
        self.time += dt
        step = min(self.speed * dt, self.remaining_distance)
        self.x += self.vx * step
        self.y += self.vy * step
        self.remaining_distance -= step
        if self.remaining_distance <= 0:
            self.active = False
        return start, (self.x, self.y)

    def draw(self, surface):
        x, y = round(self.x), round(self.y)
        if self.glitchy:
            jitter = 4 if int(self.time * 30) % 2 else -4
            pygame.draw.line(surface, (255, 55, 190), (x - 16, y + 9), (x + jitter, y - 10), 3)
            pygame.draw.line(surface, (70, 245, 255), (x + 12, y + 12), (x + jitter, y - 10), 2)
            pygame.draw.circle(surface, (255, 255, 255), (x + jitter, y - 10), 5)
        else:
            tail_x = round(x - self.vx * 18)
            tail_y = round(y - self.vy * 18)
            pygame.draw.line(surface, self.color, (tail_x, tail_y), (x, y), 4)
            pygame.draw.circle(surface, (255, 245, 190), (x, y), 5)


class BombProjectile:
    def __init__(
        self,
        x,
        y,
        target,
        damage,
        color,
        speed=260,
        splash_radius=52,
        enemies=None,
        explosion_color=(255, 140, 80),
        trail_color=(255, 120, 40),
        highlight_color=(255, 180, 120),
    ):
        self.x = x
        self.y = y
        self.target = target
        self.damage = damage
        self.color = color
        self.speed = speed
        self.splash_radius = splash_radius
        self.enemies = enemies or []
        self.explosion_color = explosion_color
        self.trail_color = trail_color
        self.highlight_color = highlight_color
        self.active = True
        self.explosion = None
        self.trail = []
        self.trail_timer = 0.0

    def _apply_damage(self, enemy):
        if (
            enemy is None
            or enemy.is_dead()
            or enemy.reached_goal()
            or enemy.independence_ally_timer > 0
        ):
            return
        if hasattr(enemy, "health"):
            enemy.health -= self.damage
        else:
            enemy.hp -= self.damage

    def _explode(self):
        if self.target is not None:
            self._apply_damage(self.target)
        for enemy in self.enemies:
            if enemy is self.target:
                continue
            if enemy.is_dead() or enemy.reached_goal() or enemy.independence_ally_timer > 0:
                continue
            if math.hypot(enemy.x - self.x, enemy.y - self.y) <= self.splash_radius:
                damage = self.damage * 0.7
                if hasattr(enemy, "health"):
                    enemy.health -= damage
                else:
                    enemy.hp -= damage
        self.explosion = Explosion(
            self.x,
            self.y,
            radius=self.splash_radius,
            damage=self.damage,
            color=self.explosion_color,
        )

    def update(self, dt):
        if (
            not self.active
            or self.target is None
            or self.target.is_dead()
            or getattr(self.target, "independence_ally_timer", 0) > 0
        ):
            self.active = False
            return False
        if hasattr(self.target, "reached_goal") and self.target.reached_goal():
            self.active = False
            return False

        self.trail_timer += dt
        if self.trail_timer >= 0.05:
            self.trail_timer = 0.0
            self.trail.append((self.x, self.y))
            if len(self.trail) > 8:
                self.trail.pop(0)

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        distance = math.hypot(dx, dy)
        step = min(self.speed * dt, distance)
        next_x = self.x if distance == 0 else self.x + dx / distance * step
        next_y = self.y if distance == 0 else self.y + dy / distance * step
        if hasattr(self.target, "blocks_projectile_path") and self.target.blocks_projectile_path(self.x, self.y, next_x, next_y):
            self.active = False
            return False
        if distance <= 10 or distance == 0:
            self._explode()
            self.active = False
            return False

        if step >= distance:
            self.x, self.y = self.target.x, self.target.y
            self._explode()
            self.active = False
            return False
        self.x += dx / distance * step
        self.y += dy / distance * step
        return True

    def draw(self, surface):
        for i, (px, py) in enumerate(self.trail):
            radius = max(2, 8 - i)
            alpha = max(20, 120 - i * 12)
            flame = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(flame, (*self.trail_color, alpha), (radius, radius), radius)
            surface.blit(flame, (int(px) - radius, int(py) - radius))
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), 6)
        pygame.draw.circle(surface, self.highlight_color, (int(self.x), int(self.y)), 3)


class Mine:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.damage = MINE_DAMAGE
        self.radius = 26
        self.active = True

    def update(self, enemies):
        for enemy in enemies:
            if enemy.is_dead() or enemy.reached_goal() or enemy.independence_ally_timer > 0:
                continue
            if math.hypot(enemy.x - self.x, enemy.y - self.y) <= self.radius:
                enemy.hp -= self.damage
                self.active = False
                return True
        return False

    def draw(self, surface):
        pygame.draw.rect(surface, (180, 80, 80), (self.x - 10, self.y - 10, 20, 20), border_radius=4)
        pygame.draw.circle(surface, (255, 180, 120), (self.x, self.y), 6)
        pygame.draw.circle(surface, (255, 100, 100), (self.x, self.y), self.radius, 1)


class Walker:
    def __init__(self, x, y, path_points, damage=WALKER_DAMAGE, speed=60):
        self.x = x
        self.y = y
        self.path = path_points
        self.damage = damage
        self.speed = speed
        self.radius = 16
        self.active = True
        self.hit_timer = 0.0
        self.target_index = self._find_closest_segment_index()

    def _find_closest_segment_index(self):
        best_index = 0
        best_dist = float("inf")
        for i in range(len(self.path) - 1):
            x1, y1 = self.path[i]
            x2, y2 = self.path[i + 1]
            proj = self._closest_point_on_segment(self.x, self.y, x1, y1, x2, y2)
            dist = math.hypot(self.x - proj[0], self.y - proj[1])
            if dist < best_dist:
                best_dist = dist
                best_index = i
        return best_index

    def _closest_point_on_segment(self, px, py, x1, y1, x2, y2):
        dx = x2 - x1
        dy = y2 - y1
        if dx == 0 and dy == 0:
            return x1, y1
        t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
        t = max(0, min(1, t))
        return x1 + t * dx, y1 + t * dy

    def update(self, dt, enemies):
        if not self.active:
            return False

        if self.target_index < 0:
            self.target_index = 0

        target_x, target_y = self.path[self.target_index]
        dx = target_x - self.x
        dy = target_y - self.y
        distance = math.hypot(dx, dy)
        if distance <= 2:
            if self.target_index > 0:
                self.target_index -= 1
            else:
                self.active = False
                return False
        else:
            step = self.speed * dt
            if step >= distance:
                self.x, self.y = target_x, target_y
                if self.target_index > 0:
                    self.target_index -= 1
                else:
                    self.active = False
                    return False
            else:
                self.x += dx / distance * step
                self.y += dy / distance * step

        self.hit_timer = max(0.0, self.hit_timer - dt)
        for enemy in enemies:
            if enemy.is_dead() or enemy.reached_goal() or enemy.independence_ally_timer > 0:
                continue
            if math.hypot(enemy.x - self.x, enemy.y - self.y) <= self.radius + 12:
                if self.hit_timer <= 0.0:
                    enemy.hp -= self.damage
                    self.hit_timer = 0.35
        return True

    def draw(self, surface):
        pygame.draw.circle(surface, (200, 140, 80), (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, (240, 190, 120), (int(self.x), int(self.y)), self.radius - 6)
        pygame.draw.circle(surface, (255, 255, 255), (int(self.x), int(self.y)), 4)


class Turkey:
    def __init__(self):
        self.x = WIDTH / 2
        self.y = HEIGHT / 2
        self.direction = 1
        self.speed = 90
        self.radius = 22
        self.target = None
        self.target_timer = 2.0
        self.eat_cooldown = 0.0
        self.eating_duration = 1.2
        self.eating_timer = 0.0
        self.roam_x = random.uniform(60, WIDTH - 60)
        self.roam_y = random.uniform(60, HEIGHT - 60)

    def update(self, dt, towers, enemies):
        self.eat_cooldown = max(0.0, self.eat_cooldown - dt)
        self.eating_timer = max(0.0, self.eating_timer - dt)
        if self.eating_timer > 0:
            return

        if self.target is not None and self.target not in towers and self.target not in enemies:
            self.target = None
        self.target_timer -= dt
        if self.target is None and self.target_timer <= 0:
            targets = list(towers) + [
                enemy for enemy in enemies
                if not enemy.is_dead() and not enemy.reached_goal()
            ]
            if targets:
                self.target = random.choice(targets)
            self.target_timer = random.uniform(6.0, 10.0)

        if self.target is not None:
            target_x, target_y = self.target.x, self.target.y
        else:
            target_x, target_y = self.roam_x, self.roam_y
            if math.hypot(target_x - self.x, target_y - self.y) <= 8:
                self.roam_x = random.uniform(60, WIDTH - 60)
                self.roam_y = random.uniform(60, HEIGHT - 60)
                target_x, target_y = self.roam_x, self.roam_y

        dx = target_x - self.x
        dy = target_y - self.y
        distance = math.hypot(dx, dy)
        if distance > 0:
            step = min(self.speed * dt, distance)
            self.x += dx / distance * step
            self.y += dy / distance * step
            self.direction = 1 if dx >= 0 else -1

        if (
            self.target is not None
            and self.eat_cooldown <= 0
            and math.hypot(self.target.x - self.x, self.target.y - self.y) <= self.radius + 8
        ):
            if self.target in towers:
                towers.remove(self.target)
            elif self.target in enemies:
                self.target.hp = 0
            self.target = None
            self.eat_cooldown = 6.0
            self.target_timer = self.eat_cooldown
            self.eating_timer = self.eating_duration

    def draw(self, surface):
        eating_progress = self.eating_duration - self.eating_timer
        peck = abs(math.sin(eating_progress * math.pi)) if self.eating_timer > 0 else 0
        draw_turkey_sprite(surface, self.x, self.y, self.direction, peck)


def draw_turkey_sprite(surface, x, y, facing=1, peck=0):
    center_x, center_y = round(x), round(y)
    body_y = center_y + round(peck * 2)
    tail_x = center_x - facing * 13
    for offset, color in zip((-14, 0, 14), ((175, 55, 45), (220, 135, 45), (190, 85, 40))):
        pygame.draw.polygon(surface, color, [
            (tail_x, body_y),
            (tail_x - facing * 19, body_y + offset - 8),
            (tail_x - facing * 22, body_y + offset + 8),
        ])
    pygame.draw.ellipse(surface, (125, 70, 42), (center_x - 17, body_y - 10, 34, 24))
    pygame.draw.ellipse(surface, (165, 100, 55), (center_x - 7, body_y - 17, 25, 20))
    head_x = center_x + facing * 15
    head_y = body_y - 14 + round(peck * 6)
    pygame.draw.circle(surface, (165, 100, 55), (head_x, head_y), 8)
    beak_tip_x = head_x + facing * (18 if peck > 0 else 15)
    beak_open = round(peck * 7)
    pygame.draw.polygon(surface, (235, 180, 55), [
        (head_x + facing * 6, head_y),
        (beak_tip_x, head_y + 1),
        (head_x + facing * 6, head_y + 3),
    ])
    if beak_open:
        pygame.draw.polygon(surface, (55, 35, 25), [
            (head_x + facing * 6, head_y + 3),
            (beak_tip_x, head_y + 1 + beak_open),
            (head_x + facing * 6, head_y + 5),
        ])
        pygame.draw.polygon(surface, (235, 180, 55), [
            (head_x + facing * 6, head_y + 5),
            (beak_tip_x, head_y + 1 + beak_open),
            (head_x + facing * 6, head_y + 3 + beak_open),
        ])
        pygame.draw.circle(
            surface,
            (245, 220, 150),
            (head_x + facing * 18, head_y + 5 + beak_open),
            2,
        )
    pygame.draw.ellipse(surface, (185, 45, 50), (head_x + facing * 3, head_y + 3, 5, 10))
    pygame.draw.circle(surface, (255, 245, 220), (head_x + facing * 2, head_y - 2), 2)
    pygame.draw.circle(surface, (35, 25, 20), (head_x + facing * 3, head_y - 2), 1)
    pygame.draw.line(surface, (225, 175, 65), (center_x - 7, body_y + 9), (center_x - 9, body_y + 16), 2)
    pygame.draw.line(surface, (225, 175, 65), (center_x + 7, body_y + 9), (center_x + 9, body_y + 16), 2)


class PiDayFish:
    COLORS = (
        (75, 190, 220),
        (245, 175, 75),
        (170, 125, 220),
        (105, 200, 145),
    )
    START_POSITIONS = ((110, 75), (330, 145), (550, 485), (755, 555))
    DROP_COUNTS = (1, 2, 1, 1)
    SPECIAL_ENEMY_TYPES = (None, None, "pi", "pie")

    def __init__(self, fish_index, drop_interval):
        self.fish_index = fish_index
        self.x, self.base_y = self.START_POSITIONS[fish_index]
        self.y = float(self.base_y)
        self.direction = 1 if fish_index % 2 == 0 else -1
        self.speed = 38 + fish_index * 5
        self.time = 0.0
        self.drop_timer = random.uniform(*drop_interval)

    def update(self, dt):
        self.time += dt
        self.x += self.direction * self.speed * dt
        if self.x < 36 or self.x > WIDTH - 36:
            self.direction *= -1
            self.x = clamp(self.x, 36, WIDTH - 36)
        self.y = self.base_y + math.sin(self.time * 2.4 + self.fish_index) * 13

    def draw(self, surface):
        center_x, center_y = round(self.x), round(self.y)
        facing = self.direction
        tail_wag = round(math.sin(self.time * 9) * 4)
        color = self.COLORS[self.fish_index]
        shadow_color = tuple(max(0, channel - 55) for channel in color)
        pygame.draw.polygon(surface, shadow_color, [
            (center_x - facing * 10, center_y),
            (center_x - facing * 23, center_y - 9 + tail_wag),
            (center_x - facing * 23, center_y + 9 + tail_wag),
        ])
        pygame.draw.ellipse(surface, shadow_color, (center_x - 17, center_y - 11, 34, 22))
        pygame.draw.ellipse(surface, color, (center_x - 14, center_y - 10, 28, 19))
        pygame.draw.polygon(surface, color, [
            (center_x, center_y - 6),
            (center_x + facing * 8, center_y - 17),
            (center_x + facing * 12, center_y - 3),
        ])
        pygame.draw.circle(surface, (255, 250, 225), (center_x + facing * 8, center_y - 3), 4)
        pygame.draw.circle(surface, (25, 35, 45), (center_x + facing * 9, center_y - 3), 2)
        pygame.draw.circle(surface, (220, 245, 245), (center_x - facing * 3, center_y + 2), 3, 1)
        badge = pygame.Rect(center_x - 10, center_y - 29, 20, 17)
        pygame.draw.rect(surface, (32, 42, 60), badge, border_radius=5)
        pygame.draw.rect(surface, (235, 240, 250), badge, 1, border_radius=5)
        if self.fish_index < 2:
            count_label = PI_FISH_MARKER_FONT.render(str(self.fish_index + 1), True, (255, 255, 255))
            surface.blit(count_label, count_label.get_rect(center=badge.center))
        elif self.fish_index == 2:
            pygame.draw.line(surface, (255, 255, 255), (center_x - 6, center_y - 24), (center_x + 6, center_y - 24), 2)
            pygame.draw.line(surface, (255, 255, 255), (center_x - 3, center_y - 23), (center_x - 3, center_y - 15), 2)
            pygame.draw.line(surface, (255, 255, 255), (center_x + 3, center_y - 23), (center_x + 3, center_y - 15), 2)
        else:
            pygame.draw.polygon(surface, (245, 180, 95), [
                (center_x - 6, center_y - 15),
                (center_x + 6, center_y - 17),
                (center_x + 2, center_y - 26),
            ])
            pygame.draw.line(surface, (255, 235, 190), (center_x - 3, center_y - 17), (center_x + 3, center_y - 18), 1)


class LeprechaunHat:
    def __init__(self, x, y, target, speed=420):
        self.x = float(x)
        self.y = float(y)
        self.target = target
        self.speed = speed
        self.active = True
        self.hit = False

    def update(self, dt):
        if not self.active or self.target.is_dead() or self.target.reached_goal():
            self.active = False
            return False

        dx = self.target.x - self.x
        dy = self.target.y - self.y
        distance = math.hypot(dx, dy)
        step = self.speed * dt
        if distance <= step + 10 or distance == 0:
            self.x, self.y = self.target.x, self.target.y
            self.target.reward = 0
            self.target.hp = 0
            self.active = False
            self.hit = True
            return False

        self.x += dx / distance * step
        self.y += dy / distance * step
        return True

    def draw(self, surface):
        x, y = round(self.x), round(self.y)
        pygame.draw.ellipse(surface, (25, 75, 38), (x - 13, y + 3, 26, 6))
        pygame.draw.rect(surface, (35, 125, 58), (x - 8, y - 8, 16, 11), border_radius=3)
        pygame.draw.rect(surface, (35, 125, 58), (x - 12, y, 24, 4), border_radius=2)
        pygame.draw.rect(surface, (235, 190, 55), (x - 8, y - 2, 16, 3))


class LeprechaunCoinBurst:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.duration = 2.4
        self.time = 0.0
        self.coins = []
        for index in range(9):
            angle = math.tau * index / 9
            speed = random.uniform(35, 105)
            self.coins.append({
                "x": float(x),
                "y": float(y),
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed - 35,
                "phase": random.uniform(0, math.tau),
            })

    def update(self, dt):
        self.time += dt
        for coin in self.coins:
            coin["x"] += coin["vx"] * dt
            coin["y"] += coin["vy"] * dt
            coin["vy"] += 90 * dt
        return self.time < self.duration

    def draw(self, surface):
        fade = max(0.0, 1.0 - self.time / self.duration)
        for coin in self.coins:
            x, y = round(coin["x"]), round(coin["y"])
            width = max(2, round(7 * abs(math.cos(self.time * 8 + coin["phase"]))))
            pygame.draw.ellipse(surface, (120, 80, 20), (x - width // 2, y - 3, width + 1, 7))
            gold = (255, round(185 * fade + 45), 35)
            pygame.draw.ellipse(surface, gold, (x - width // 2, y - 4, width + 1, 7))
            if width > 3:
                pygame.draw.line(surface, (255, 240, 145), (x, y - 3), (x, y + 1), 1)


class Leprechaun:
    def __init__(self):
        self.x = WIDTH / 2
        self.y = HEIGHT / 2
        self.vx = 105.0
        self.vy = 72.0
        self.run_time = 0.0
        self.turn_timer = 0.0
        self.throw_timer = 20.0
        self.hat = None

    def update(self, dt, enemies, coin_bursts, explosions):
        self.run_time += dt
        self.turn_timer -= dt
        if self.turn_timer <= 0:
            angle = random.uniform(0, math.tau)
            speed = random.uniform(85, 145)
            self.vx = math.cos(angle) * speed
            self.vy = math.sin(angle) * speed
            self.turn_timer = random.uniform(0.7, 1.6)

        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < 28 or self.x > WIDTH - 28:
            self.x = clamp(self.x, 28, WIDTH - 28)
            self.vx *= -1
        if self.y < 50 or self.y > HEIGHT - 32:
            self.y = clamp(self.y, 50, HEIGHT - 32)
            self.vy *= -1

        self.throw_timer -= dt
        if self.throw_timer <= 0:
            targets = [
                enemy for enemy in enemies
                if not enemy.is_dead() and not enemy.reached_goal()
            ]
            if targets:
                target = random.choice(targets)
                self.hat = LeprechaunHat(self.x, self.y - 20, target)
            self.throw_timer = 20.0

        if self.hat is not None and not self.hat.update(dt):
            target = self.hat.target
            if self.hat.hit:
                coin_bursts.append(LeprechaunCoinBurst(target.x, target.y))
                explosions.append(Explosion(
                    target.x,
                    target.y,
                    radius=34,
                    color=(255, 205, 55),
                    duration=0.28,
                ))
            self.hat = None

    def draw(self, surface):
        x, y = round(self.x), round(self.y)
        stride = round(math.sin(self.run_time * 13) * 5)
        facing = 1 if self.vx >= 0 else -1

        pygame.draw.ellipse(surface, (25, 55, 35), (x - 13, y + 21, 26, 7))
        pygame.draw.line(surface, (35, 115, 55), (x, y - 5), (x, y + 13), 7)
        pygame.draw.line(surface, (30, 95, 45), (x, y + 1), (x - facing * 10, y + 8 + stride), 4)
        pygame.draw.line(surface, (30, 95, 45), (x, y + 1), (x + facing * 10, y + 7 - stride), 4)
        pygame.draw.line(surface, (45, 70, 38), (x, y + 12), (x - 7, y + 23 - stride), 4)
        pygame.draw.line(surface, (45, 70, 38), (x, y + 12), (x + 7, y + 23 + stride), 4)

        pygame.draw.circle(surface, (245, 195, 135), (x, y - 12), 9)
        pygame.draw.circle(surface, (235, 105, 45), (x - 8, y - 11), 4)
        pygame.draw.circle(surface, (235, 105, 45), (x + 8, y - 11), 4)
        pygame.draw.arc(surface, (235, 105, 45), (x - 7, y - 9, 14, 12), 0, math.pi, 3)
        pygame.draw.circle(surface, (35, 35, 25), (x + facing * 3, y - 14), 2)

        if self.hat is None:
            pygame.draw.ellipse(surface, (25, 75, 38), (x - 14, y - 25, 28, 7))
            pygame.draw.rect(surface, (35, 125, 58), (x - 9, y - 39, 18, 15), border_radius=3)
            pygame.draw.rect(surface, (35, 125, 58), (x - 14, y - 27, 28, 4), border_radius=2)
            pygame.draw.rect(surface, (235, 190, 55), (x - 9, y - 30, 18, 4))

        if self.hat is not None:
            self.hat.draw(surface)


class DiwaliLamp:
    COLORS = ((255, 195, 65), (255, 125, 45), (255, 225, 125), (245, 155, 55))

    def __init__(self, lamp_index):
        self.x = 100 + lamp_index * 190
        self.y = 95 + (lamp_index % 2) * 280
        angle = lamp_index * math.tau / 4
        self.vx = math.cos(angle) * 85
        self.vy = math.sin(angle) * 65
        self.phase = lamp_index * 1.7
        self.color = self.COLORS[lamp_index]

    def update(self, dt, towers):
        self.phase += dt * 5
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < 22 or self.x > WIDTH - 22:
            self.x = clamp(self.x, 22, WIDTH - 22)
            self.vx *= -1
        if self.y < 38 or self.y > HEIGHT - 22:
            self.y = clamp(self.y, 38, HEIGHT - 22)
            self.vy *= -1

        for tower in towers:
            if tower.burning_timer <= 0 and math.hypot(tower.x - self.x, tower.y - self.y) <= 25:
                tower.burning_timer = 10.0
                tower.burning_animation_time = 0.0

    def draw(self, surface):
        x, y = round(self.x), round(self.y)
        flicker = round(math.sin(self.phase) * 2)
        pygame.draw.ellipse(surface, (75, 43, 25), (x - 13, y + 3, 26, 6))
        pygame.draw.polygon(surface, (185, 90, 38), [
            (x - 12, y),
            (x - 7, y + 7),
            (x + 7, y + 7),
            (x + 12, y),
            (x, y + 3),
        ])
        pygame.draw.ellipse(surface, (235, 155, 55), (x - 11, y - 2, 22, 8))
        pygame.draw.ellipse(surface, (255, 210, 105), (x - 7, y - 1, 14, 5))
        pygame.draw.polygon(surface, self.color, [
            (x - 5, y - 3),
            (x - 3, y - 11 - flicker),
            (x, y - 17 - flicker),
            (x + 4, y - 9 - flicker),
            (x + 5, y - 3),
        ])
        pygame.draw.circle(surface, (255, 245, 185), (x, y - 6 - flicker), 3)


class EasterEgg:
    def __init__(self, x, y, target_x, target_y, segment, hatch_delay=4.0):
        self.start_x = float(x)
        self.start_y = float(y)
        self.x = float(x)
        self.y = float(y)
        self.target_x = float(target_x)
        self.target_y = float(target_y)
        self.segment = segment
        self.hatch_delay = hatch_delay
        self.flight_duration = max(
            0.3,
            math.hypot(target_x - x, target_y - y) / 330,
        )
        self.flight_time = 0.0
        self.landed = False
        self.hatch_timer = hatch_delay

    def update(self, dt):
        if not self.landed:
            self.flight_time = min(self.flight_duration, self.flight_time + dt)
            progress = self.flight_time / self.flight_duration
            self.x = self.start_x + (self.target_x - self.start_x) * progress
            arc = math.sin(progress * math.pi) * 55
            self.y = self.start_y + (self.target_y - self.start_y) * progress - arc
            if progress >= 1:
                self.landed = True
                self.x = self.target_x
                self.y = self.target_y
        else:
            self.hatch_timer = max(0.0, self.hatch_timer - dt)
        return self.landed and self.hatch_timer <= 0

    def draw(self, surface):
        x, y = round(self.x), round(self.y)
        pygame.draw.ellipse(surface, (75, 50, 35), (x - 11, y + 9, 22, 6))
        pygame.draw.ellipse(surface, (255, 235, 215), (x - 9, y - 12, 18, 24))
        pygame.draw.ellipse(surface, (220, 70, 95), (x - 9, y - 3, 18, 5))
        if self.landed and self.hatch_timer < 1.5:
            crack_y = y - 4
            pygame.draw.line(surface, (135, 85, 55), (x - 4, crack_y - 6), (x, crack_y), 2)
            pygame.draw.line(surface, (135, 85, 55), (x, crack_y), (x - 2, crack_y + 6), 2)
            pygame.draw.line(surface, (135, 85, 55), (x, crack_y), (x + 5, crack_y + 4), 2)


class EasterBunny:
    def __init__(self, egg_interval=15.0, hatch_delay=4.0):
        self.x = WIDTH / 2
        self.y = HEIGHT / 2
        self.vx = 100.0
        self.vy = 65.0
        self.turn_timer = 0.0
        self.run_time = 0.0
        self.throw_timer = egg_interval
        self.egg_interval = egg_interval
        self.hatch_delay = hatch_delay

    def update(self, dt, eggs, path_points):
        self.run_time += dt
        self.turn_timer -= dt
        if self.turn_timer <= 0:
            angle = random.uniform(0, math.tau)
            speed = random.uniform(80, 140)
            self.vx = math.cos(angle) * speed
            self.vy = math.sin(angle) * speed
            self.turn_timer = random.uniform(0.8, 1.8)

        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < 32 or self.x > WIDTH - 32:
            self.x = clamp(self.x, 32, WIDTH - 32)
            self.vx *= -1
        if self.y < 55 or self.y > HEIGHT - 45:
            self.y = clamp(self.y, 55, HEIGHT - 45)
            self.vy *= -1

        self.throw_timer -= dt
        if self.throw_timer <= 0:
            segment = random.randrange(len(path_points) - 1)
            start_x, start_y = path_points[segment]
            end_x, end_y = path_points[segment + 1]
            progress = random.uniform(0.2, 0.8)
            target_x = start_x + (end_x - start_x) * progress
            target_y = start_y + (end_y - start_y) * progress
            eggs.append(EasterEgg(
                self.x,
                self.y,
                target_x,
                target_y,
                segment,
                hatch_delay=self.hatch_delay,
            ))
            self.throw_timer = self.egg_interval

    def draw(self, surface):
        x, y = round(self.x), round(self.y)
        hop = round(abs(math.sin(self.run_time * 9)) * 4)
        pygame.draw.ellipse(surface, (35, 45, 35), (x - 22, y + 17, 44, 9))
        pygame.draw.ellipse(surface, (245, 245, 230), (x - 17, y - 2 - hop, 34, 24))
        pygame.draw.ellipse(surface, (250, 248, 238), (x - 12, y - 20 - hop, 24, 23))
        pygame.draw.ellipse(surface, (250, 248, 238), (x - 12, y - 42 - hop, 8, 25))
        pygame.draw.ellipse(surface, (250, 248, 238), (x + 3, y - 43 - hop, 8, 25))
        pygame.draw.ellipse(surface, (235, 145, 160), (x - 10, y - 40 - hop, 4, 17))
        pygame.draw.ellipse(surface, (235, 145, 160), (x + 5, y - 41 - hop, 4, 17))
        pygame.draw.circle(surface, (35, 30, 30), (x - 4, y - 14 - hop), 2)
        pygame.draw.circle(surface, (35, 30, 30), (x + 5, y - 14 - hop), 2)
        pygame.draw.circle(surface, (235, 120, 140), (x + 1, y - 8 - hop), 3)
        pygame.draw.arc(
            surface,
            (105, 65, 38),
            (x + 9, y - 7 - hop, 20, 20),
            0,
            math.pi,
            3,
        )
        pygame.draw.ellipse(surface, (110, 65, 55), (x + 12, y + 1 - hop, 7, 10))
        pygame.draw.ellipse(surface, (80, 145, 85), (x + 19, y - hop, 7, 11))
        pygame.draw.ellipse(surface, (245, 215, 90), (x + 13, y + 3 - hop, 4, 6))
        pygame.draw.ellipse(surface, (245, 240, 220), (x + 20, y + 2 - hop, 4, 7))
        pygame.draw.polygon(surface, (165, 112, 62), [
            (x + 8, y + 5 - hop),
            (x + 29, y + 5 - hop),
            (x + 26, y + 20 - hop),
            (x + 11, y + 20 - hop),
        ])
        pygame.draw.line(surface, (105, 65, 38), (x + 8, y + 5 - hop), (x + 29, y + 5 - hop), 3)
        for weave_y in (10, 15):
            pygame.draw.line(
                surface,
                (205, 155, 95),
                (x + 11, y + weave_y - hop),
                (x + 27, y + weave_y - hop),
                1,
            )
        pygame.draw.line(surface, (120, 75, 42), (x + 15, y + 7 - hop), (x + 14, y + 18 - hop), 1)
        pygame.draw.line(surface, (120, 75, 42), (x + 22, y + 7 - hop), (x + 23, y + 18 - hop), 1)


class Game:
    def __init__(self, path_points, sandbox=False, map_name=None):
        self.path_points = path_points
        self.map_name = map_name or self._detect_map_name(path_points)
        seasonal_background = SEASONAL_MAPS.get(self.map_name, {}).get("background", (20, 25, 35))
        self.background_color = MAP_BACKGROUNDS.get(self.map_name, seasonal_background)
        self.sandbox = sandbox
        self.developer_mode = False
        self.insta_cash = False
        self.developer_code = "sick_man"
        self.developer_buffer = ""
        self.enemies_paused = False
        self.enemies = []
        self.towers = []
        self.projectiles = []
        self.explosions = []
        self.mines = []
        self.turkey = Turkey() if SEASONAL_MAPS.get(self.map_name, {}).get("turkey") else None
        self.diwali_lamps = (
            [DiwaliLamp(index) for index in range(4)]
            if SEASONAL_MAPS.get(self.map_name, {}).get("diwali_lamps")
            else []
        )
        self.leprechaun = Leprechaun() if SEASONAL_MAPS.get(self.map_name, {}).get("leprechaun") else None
        self.leprechaun_coin_bursts = []
        easter_map = SEASONAL_MAPS.get(self.map_name, {})
        self.easter_bunny = (
            EasterBunny(
                egg_interval=easter_map["easter_egg_interval"],
                hatch_delay=easter_map["easter_egg_hatch_delay"],
            )
            if "easter_egg_interval" in easter_map
            else None
        )
        self.easter_eggs = []
        pi_day_drop_interval = SEASONAL_MAPS.get(self.map_name, {}).get("pi_day_drop_interval")
        self.pi_day_fish = (
            [PiDayFish(index, pi_day_drop_interval) for index in range(4)]
            if pi_day_drop_interval
            else []
        )
        boom_boom_interval = SEASONAL_MAPS.get(self.map_name, {}).get("boom_boom_firework_interval")
        self.boom_boom_timer = boom_boom_interval or 0.0
        self.boom_boom_fireworks = []
        independence_interval = SEASONAL_MAPS.get(self.map_name, {}).get("independence_shooter_interval")
        self.independence_shooter_timer = independence_interval or 0.0
        self.paint_dash = PaintDashShooter() if SEASONAL_MAPS.get(self.map_name, {}).get("paint_dash") else None
        self.pumpkin_spotlights = (
            PumpkinSpotlights()
            if SEASONAL_MAPS.get(self.map_name, {}).get("pumpkin_spotlights")
            else None
        )
        cake_spawn_interval = SEASONAL_MAPS.get(self.map_name, {}).get("cake_spawn_interval")
        self.cake_spawn_timer = random.uniform(*cake_spawn_interval) if cake_spawn_interval else 0.0
        earth_spawn_interval = SEASONAL_MAPS.get(self.map_name, {}).get("earth_spawn_interval")
        self.earth_spawn_timer = random.uniform(*earth_spawn_interval) if earth_spawn_interval else 0.0
        self.homework_timer = SEASONAL_MAPS.get(self.map_name, {}).get("homework_freeze_interval", 0.0)
        self.money = START_MONEY
        self.lives = START_LIVES
        self.wave_index = 0
        self.spawned = 0
        self.wave_timer = 0.0
        self.wave_delay = 2.0
        self.next_spawn = 0.0
        self.wave_ready = False
        self.wave_button_rect = pygame.Rect(WIDTH - 250, 330, 220, 40)
        self.game_over = False
        self.victory = False
        self.selected_tower = "basic"
        self.used_tower_types = set()
        self.upgraded_any_tower = False
        self.walkers = []
        self.key_buffer = ""
        self.dragged_enemy = None
        self.drag_offset = (0, 0)
        self.developer_spawn_type = "ground"
        self.developer_stickman_active = False
        self.developer_stickman_x = WIDTH / 2
        self.developer_stickman_y = HEIGHT / 2
        self.developer_stickman_vx = 130.0
        self.developer_stickman_vy = 95.0
        self.developer_stickman_time = 0.0
        self.developer_stickman_turn_timer = 0.0
        self.magic_hat_particle_timer = 0.0
        self.magic_hat_particles = []
        self.jetpack_flame_timer = 0.0
        self.jetpack_flames = []
        self.achievements = load_achievements()
        self.enemy_kills = load_enemy_kills()
        self.stickman_costume_menu_unlocked = load_developer_mode_state()
        self.stickman_costume_menu_open = False
        self.stickman_costume_button_rect = pygame.Rect(20, 90, 170, 30)
        self.stickman_costume_window_rect = pygame.Rect(220, 130, 400, 260)
        self.stickman_costume_close_rect = pygame.Rect(548, 142, 52, 24)
        self.stickman_hat_text = load_stickman_hat_text()
        self.stickman_hat = load_stickman_hat()
        self.stickman_legs = load_stickman_legs()
        self.stickman_suit = load_stickman_suit()
        self.stickman_object = load_stickman_object()
        self.unlocked_stickman_hats = load_stickman_hats()
        self.unlocked_stickman_legs = load_stickman_legs_unlocked()
        self.unlocked_stickman_suits = load_stickman_suits()
        self.unlocked_stickman_objects = load_stickman_objects()
        self.unlocked_stickman_costumes, self.equipped_stickman_costume = load_stickman_costumes()
        if self.sandbox:
            self.unlocked_towers = {"basic"}
            self.money = 1_000_000
            self.lives = 1000
            _, self.win_coins = load_progress()
            self.highest_cleared_wave = 0
            self.unlocked_stickman_costumes = set(STICKMAN_COSTUMES)
            self.unlocked_stickman_legs = set(STICKMAN_LEGS)
            self.equipped_stickman_costume = self.equipped_stickman_costume if self.equipped_stickman_costume in self.unlocked_stickman_costumes else "classic"
        else:
            self.unlocked_towers, self.win_coins = load_progress()
            self.wave_six_cleared = load_highest_cleared_wave() >= 6
            self.highest_cleared_wave = load_highest_cleared_wave()
            self.unlocked_towers.discard("gunner")
            if self.wave_six_cleared:
                self.unlocked_towers.add("gunner")
            if self.equipped_stickman_costume not in self.unlocked_stickman_costumes:
                self.equipped_stickman_costume = "classic"
        if self.sandbox:
            self.wave_six_cleared = False
        self.victory_coins_awarded = False
        self._apply_unlocks_from_progress()

    def _detect_map_name(self, path_points):
        for map_name, points in MAPS.items():
            if points == path_points:
                return map_name
        return "Classic"

    def _apply_unlocks_from_progress(self):
        if self.sandbox:
            return
        for tower_type, wave_required in TOWER_UNLOCK_WAVES.items():
            if tower_type != "basic" and self.highest_cleared_wave >= wave_required:
                self.unlocked_towers.add(tower_type)
            elif tower_type in {"phantom", "milk_bob"}:
                self.unlocked_towers.discard(tower_type)

    def is_tower_unlocked(self, tower_type):
        if self.sandbox:
            return True
        if tower_type == "gunner":
            return self.wave_six_cleared
        if tower_type == "phantom":
            return self.highest_cleared_wave >= TOWER_UNLOCK_WAVES[tower_type]
        if tower_type == "milk_bob":
            return self.highest_cleared_wave >= TOWER_UNLOCK_WAVES[tower_type]
        if tower_type == "basic":
            return True
        return tower_type in self.unlocked_towers

    def unlock_towers(self):
        if self.game_over:
            return
        self._apply_unlocks_from_progress()

    def complete_wave_unlocks(self):
        if self.game_over or self.sandbox:
            return
        if self.wave_index >= len(WAVES):
            return
        wave = WAVES[self.wave_index]
        if self.spawned < wave["count"]:
            return
        if not all(enemy.is_dead() or enemy.reached_goal() for enemy in self.enemies):
            return
        self.highest_cleared_wave = max(self.highest_cleared_wave, self.wave_index + 1)
        if self.wave_index + 1 >= 1:
            self.unlock_achievement("first_wave")
        if self.wave_index + 1 >= 3:
            self.unlock_achievement("code_rain")
        if self.wave_index + 1 >= 4 and self.lives == START_LIVES:
            self.unlock_achievement("bullet_time")
        if self.wave_index + 1 >= 6:
            self.wave_six_cleared = True
            self.unlock_achievement("wave_six")
        self._apply_unlocks_from_progress()
        save_unlocks(
            self.unlocked_towers,
            self.win_coins,
            highest_cleared_wave=self.highest_cleared_wave,
        )

    def unlock_mine_tower_if_ready(self):
        if self.is_tower_unlocked("mine_tower"):
            return
        for mine in self.mines:
            above = any(tower.x == mine.x and tower.y == mine.y - GRID_SIZE for tower in self.towers)
            below = any(tower.x == mine.x and tower.y == mine.y + GRID_SIZE for tower in self.towers)
            if above and below:
                self.unlocked_towers.add("mine_tower")
                save_unlocks(
                    self.unlocked_towers,
                    self.win_coins,
                    highest_cleared_wave=self.highest_cleared_wave,
                )
                return

    def unlock_cactus_from_walker(self, walker, previous_position):
        if self.sandbox or "cactus" in self.unlocked_towers:
            return False
        previous_x, previous_y = previous_position
        for tower in self.towers:
            if tower.type != "freeze":
                continue
            distance = tower._distance_to_segment(
                tower.x, tower.y, previous_x, previous_y, walker.x, walker.y
            )
            if distance <= walker.radius + 16:
                self.unlocked_towers.add("cactus")
                save_unlocks(
                    self.unlocked_towers,
                    self.win_coins,
                    load_unlocked_maps(),
                    highest_cleared_wave=self.highest_cleared_wave,
                    achievements=self.achievements,
                    enemy_kills=self.enemy_kills,
                )
                return True
        return False

    def upgrade_tower(self, mouse_pos):
        for tower in self.towers:
            if math.hypot(tower.x - mouse_pos[0], tower.y - mouse_pos[1]) <= 24:
                if tower.burning_timer > 0:
                    if self.can_afford_cash(40):
                        self.spend_cash(40)
                        tower.burning_timer = 0.0
                        tower.burning_animation_time = 0.0
                    return True
                if tower.shooter_immunity:
                    return False
                if not self.can_afford_cash(80):
                    return False
                tower.shooter_immunity = True
                self.upgraded_any_tower = True
                self.spend_cash(80)
                return True
        return False

    def can_afford_cash(self, amount):
        return self.insta_cash or self.money >= amount

    def spend_cash(self, amount):
        if not self.insta_cash:
            self.money -= amount

    def upgrade_all_towers(self):
        for tower in self.towers:
            tower.shooter_immunity = True
        if self.towers:
            self.upgraded_any_tower = True

    def unlock_achievement(self, achievement_id):
        if not award_achievement(self.achievements, achievement_id):
            return False
        save_unlocks(
            self.unlocked_towers,
            self.win_coins,
            load_unlocked_maps(),
            highest_cleared_wave=self.highest_cleared_wave,
            stickman_costumes=self.unlocked_stickman_costumes,
            equipped_stickman_costume=self.equipped_stickman_costume,
            developer_mode_opened=self.stickman_costume_menu_unlocked,
            stickman_hat_text=self.stickman_hat_text,
            stickman_hat=self.stickman_hat,
            stickman_hats=self.unlocked_stickman_hats,
            stickman_legs=self.stickman_legs,
            stickman_legs_unlocked=self.unlocked_stickman_legs,
            stickman_suit=self.stickman_suit,
            stickman_suits=self.unlocked_stickman_suits,
            stickman_object=self.stickman_object,
            stickman_objects=self.unlocked_stickman_objects,
            achievements=self.achievements,
        )
        return True

    def register_key(self, key):
        if self.developer_mode:
            return
        if isinstance(key, int):
            key_name = pygame.key.name(key)
            if key_name in {"underscore", "minus"}:
                key_name = "_"
        else:
            key_name = str(key)
        self.developer_buffer += key_name.lower()
        if len(self.developer_buffer) > len(self.developer_code):
            self.developer_buffer = self.developer_buffer[-len(self.developer_code):]
        if self.developer_buffer.endswith(self.developer_code):
            self.developer_mode = True
            self.developer_stickman_active = True
            self.stickman_costume_menu_unlocked = True
            self.unlock_achievement("developer_mode")
            save_unlocks(
                self.unlocked_towers,
                self.win_coins,
                load_unlocked_maps(),
                highest_cleared_wave=self.highest_cleared_wave,
                stickman_costumes=self.unlocked_stickman_costumes,
                equipped_stickman_costume=self.equipped_stickman_costume,
                developer_mode_opened=True,
                achievements=self.achievements,
            )
            self.developer_buffer = ""

    def register_cheat_key(self, key):
        self.register_key(key)
        if self.game_over:
            return
        self.key_buffer += key
        if len(self.key_buffer) > 12:
            self.key_buffer = self.key_buffer[-12:]
        if "soft&ball" in self.key_buffer.lower():
            self.upgrade_all_towers()
            self.key_buffer = ""

    def toggle_enemy_pause(self):
        if self.developer_mode:
            self.enemies_paused = not self.enemies_paused

    def move_enemies(self, dx, dy):
        if not self.developer_mode:
            return
        for enemy in self.enemies:
            if enemy.is_dead() or enemy.reached_goal():
                continue
            enemy.x = clamp(enemy.x + dx, 0, WIDTH)
            enemy.y = clamp(enemy.y + dy, 0, HEIGHT)

    def set_developer_spawn_type(self, enemy_type):
        if enemy_type in {"ground", "flyer", "shooter", "lightning", "shielder", "ghost", "medic"}:
            self.developer_spawn_type = enemy_type

    def developer_spawn_enemy(self):
        if not self.developer_mode:
            return
        enemy_type = self.developer_spawn_type
        if enemy_type == "ground":
            enemy = Enemy(self.path_points, speed=5.0, hp=180, reward=18, enemy_type="ground")
        elif enemy_type == "flyer":
            enemy = Enemy(self.path_points, speed=6.0, hp=160, reward=26, enemy_type="flyer")
        elif enemy_type == "shooter":
            enemy = Enemy(self.path_points, speed=4.5, hp=220, reward=28, enemy_type="shooter")
        elif enemy_type == "lightning":
            enemy = Enemy(self.path_points, speed=18.0, hp=220, reward=35, enemy_type="lightning")
        elif enemy_type == "shielder":
            enemy = Enemy(self.path_points, speed=4.8, hp=260, reward=40, enemy_type="shielder")
        elif enemy_type == "medic":
            enemy = Enemy(self.path_points, speed=5.0, hp=240, reward=45, enemy_type="medic")
        else:
            enemy = Enemy(self.path_points, speed=5.0, hp=210, reward=36, enemy_type="ghost")
        self.enemies.append(enemy)

    def begin_enemy_drag(self, mouse_pos):
        if not self.developer_mode:
            return False
        candidates = [
            enemy
            for enemy in self.enemies
            if not enemy.is_dead() and not enemy.reached_goal()
        ]
        if not candidates:
            return False
        enemy = min(candidates, key=lambda item: math.hypot(item.x - mouse_pos[0], item.y - mouse_pos[1]))
        if math.hypot(enemy.x - mouse_pos[0], enemy.y - mouse_pos[1]) > 18:
            return False
        self.dragged_enemy = enemy
        self.drag_offset = (enemy.x - mouse_pos[0], enemy.y - mouse_pos[1])
        return True

    def drag_enemy(self, mouse_pos):
        if not self.developer_mode or self.dragged_enemy is None:
            return
        target_x = clamp(mouse_pos[0] + self.drag_offset[0], 0, WIDTH)
        target_y = clamp(mouse_pos[1] + self.drag_offset[1], 0, HEIGHT)
        nearest_distance = float("inf")
        nearest_segment = 0
        nearest_point = self.path_points[0]
        for segment, (start, end) in enumerate(zip(self.path_points, self.path_points[1:])):
            start_x, start_y = start
            end_x, end_y = end
            dx, dy = end_x - start_x, end_y - start_y
            length_squared = dx * dx + dy * dy
            progress = 0.0 if length_squared == 0 else clamp(
                ((target_x - start_x) * dx + (target_y - start_y) * dy) / length_squared,
                0.0,
                1.0,
            )
            point = (start_x + progress * dx, start_y + progress * dy)
            distance = math.hypot(target_x - point[0], target_y - point[1])
            if distance < nearest_distance:
                nearest_distance = distance
                nearest_segment = segment
                nearest_point = point

        self.dragged_enemy.segment = nearest_segment
        self.dragged_enemy.x, self.dragged_enemy.y = nearest_point
        self.dragged_enemy.falling = False
        self.dragged_enemy.fall_target = None
        self.dragged_enemy.earth_join_target = None

    def end_enemy_drag(self):
        self.dragged_enemy = None
        self.drag_offset = (0, 0)

    def update_developer_stickman(self, dt):
        if not self.developer_stickman_active:
            return
        self.developer_stickman_time += dt
        self.developer_stickman_turn_timer -= dt
        if self.developer_stickman_turn_timer <= 0:
            direction = random.uniform(0, math.tau)
            speed = random.uniform(90, 170)
            self.developer_stickman_vx = math.cos(direction) * speed
            self.developer_stickman_vy = math.sin(direction) * speed
            self.developer_stickman_turn_timer = random.uniform(0.35, 1.1)
        self.developer_stickman_x += self.developer_stickman_vx * dt
        self.developer_stickman_y += self.developer_stickman_vy * dt
        if self.developer_stickman_x < 24 or self.developer_stickman_x > WIDTH - 24:
            self.developer_stickman_vx *= -1
            self.developer_stickman_x = clamp(self.developer_stickman_x, 24, WIDTH - 24)
        if self.developer_stickman_y < 30 or self.developer_stickman_y > HEIGHT - 24:
            self.developer_stickman_vy *= -1
            self.developer_stickman_y = clamp(self.developer_stickman_y, 30, HEIGHT - 24)
        if self.stickman_object == "magic_hat":
            self.magic_hat_particle_timer -= dt
            while self.magic_hat_particle_timer <= 0:
                facing = 1 if self.developer_stickman_vx >= 0 else -1
                hat_x = self.developer_stickman_x + facing * 28
                hat_y = self.developer_stickman_y - 42
                particle_shape = random.choices(
                    ("star", "coin", "cube", "orb", "house", "hut", "office_building", "dancing_cat"),
                    weights=(24, 24, 20, 20, 6, 6, 4, 4),
                )[0]
                self.magic_hat_particles.append({
                    "x": hat_x + random.uniform(-5, 5),
                    "y": hat_y + random.uniform(-24, -16),
                    "vx": random.uniform(-100, 100),
                    "vy": random.uniform(-150, -45),
                    "life": random.uniform(0.8, 1.4),
                    "color": random.choice([(255, 225, 90), (100, 220, 255), (255, 120, 190), (170, 255, 130)]),
                    "shape": particle_shape,
                    "size": random.randint(8, 10) if particle_shape in ("house", "hut", "office_building") else random.randint(9, 11) if particle_shape == "dancing_cat" else random.randint(3, 6),
                    "dance_phase": random.uniform(0, math.tau) if particle_shape == "dancing_cat" else 0,
                })
                self.magic_hat_particle_timer += 0.14
        else:
            self.magic_hat_particle_timer = 0.0
        if self.stickman_suit == "jetpack":
            self.jetpack_flame_timer -= dt
            while self.jetpack_flame_timer <= 0:
                speed = max(1, math.hypot(self.developer_stickman_vx, self.developer_stickman_vy))
                direction_x = self.developer_stickman_vx / speed
                direction_y = self.developer_stickman_vy / speed
                for nozzle_offset in (-6, 6):
                    flame_speed = random.uniform(55, 100)
                    self.jetpack_flames.append({
                        "x": self.developer_stickman_x + nozzle_offset,
                        "y": self.developer_stickman_y + 18,
                        "vx": -direction_x * flame_speed * 0.35 + random.uniform(-18, 18),
                        "vy": 75 - direction_y * flame_speed * 0.2 + random.uniform(-12, 12),
                        "life": random.uniform(0.2, 0.38),
                        "size": random.randint(3, 6),
                        "color": random.choice([(255, 90, 30), (255, 145, 35), (255, 205, 65)]),
                    })
                self.jetpack_flame_timer += 0.045
        else:
            self.jetpack_flame_timer = 0.0
        for particle in self.magic_hat_particles:
            particle["life"] -= dt
            particle["x"] += particle["vx"] * dt
            particle["y"] += particle["vy"] * dt
            particle["vy"] += 180 * dt
            if particle["shape"] == "dancing_cat":
                particle["dance_phase"] = (particle["dance_phase"] + dt * 14) % math.tau
        self.magic_hat_particles = [particle for particle in self.magic_hat_particles if particle["life"] > 0]
        for flame in self.jetpack_flames:
            flame["life"] -= dt
            flame["x"] += flame["vx"] * dt
            flame["y"] += flame["vy"] * dt
            flame["vy"] += 100 * dt
        self.jetpack_flames = [flame for flame in self.jetpack_flames if flame["life"] > 0]

    def tag_touched_enemies(self):
        if not self.developer_stickman_active:
            return
        for enemy in self.enemies:
            if enemy.is_dead() or enemy.reached_goal():
                continue
            if math.hypot(enemy.x - self.developer_stickman_x, enemy.y - self.developer_stickman_y) <= 25:
                enemy.loser_hat = True

    def buy_hat_text(self, new_text):
        cleaned = str(new_text or "").strip()[:16]
        if not cleaned:
            return False
        if self.sandbox:
            self.stickman_hat_text = cleaned
            return True
        if not self.can_afford_win_coins(5):
            return False
        self.spend_win_coins(5)
        self.stickman_hat_text = cleaned
        save_unlocks(
            self.unlocked_towers,
            self.win_coins,
            load_unlocked_maps(),
            highest_cleared_wave=self.highest_cleared_wave,
            stickman_costumes=self.unlocked_stickman_costumes,
            equipped_stickman_costume=self.equipped_stickman_costume,
            developer_mode_opened=self.stickman_costume_menu_unlocked,
            stickman_hat_text=self.stickman_hat_text,
        )
        return True

    def buy_stickman_hat(self, hat_id):
        if hat_id not in STICKMAN_HATS:
            return False
        hat_info = STICKMAN_HATS[hat_id]
        if hat_id not in self.unlocked_stickman_hats and not self.sandbox:
            if not self.can_afford_win_coins(hat_info["price"]):
                return False
            self.spend_win_coins(hat_info["price"])
        self.unlocked_stickman_hats.add(hat_id)
        self.stickman_hat = hat_id
        if not self.sandbox:
            save_unlocks(
                self.unlocked_towers,
                self.win_coins,
                load_unlocked_maps(),
                highest_cleared_wave=self.highest_cleared_wave,
                stickman_costumes=self.unlocked_stickman_costumes,
                equipped_stickman_costume=self.equipped_stickman_costume,
                developer_mode_opened=self.stickman_costume_menu_unlocked,
                stickman_hat_text=self.stickman_hat_text,
                stickman_hat=self.stickman_hat,
                stickman_hats=self.unlocked_stickman_hats,
                stickman_legs=self.stickman_legs,
            )
        return True

    def buy_stickman_legs(self, leg_id):
        if leg_id not in STICKMAN_LEGS:
            return False
        if leg_id not in self.unlocked_stickman_legs and not self.sandbox:
            if not self.can_afford_win_coins(STICKMAN_LEGS[leg_id]["price"]):
                return False
            self.spend_win_coins(STICKMAN_LEGS[leg_id]["price"])
        self.unlocked_stickman_legs.add(leg_id)
        self.stickman_legs = leg_id
        if not self.sandbox:
            save_unlocks(
                self.unlocked_towers,
                self.win_coins,
                load_unlocked_maps(),
                highest_cleared_wave=self.highest_cleared_wave,
                stickman_costumes=self.unlocked_stickman_costumes,
                equipped_stickman_costume=self.equipped_stickman_costume,
                developer_mode_opened=self.stickman_costume_menu_unlocked,
                stickman_hat_text=self.stickman_hat_text,
                stickman_hat=self.stickman_hat,
                stickman_hats=self.unlocked_stickman_hats,
                stickman_legs=self.stickman_legs,
                stickman_legs_unlocked=self.unlocked_stickman_legs,
            )
        return True

    def buy_stickman_suit(self, suit_id):
        if suit_id not in STICKMAN_SUITS:
            return False
        if suit_id not in self.unlocked_stickman_suits and not self.sandbox:
            if not self.can_afford_win_coins(STICKMAN_SUITS[suit_id]["price"]):
                return False
            self.spend_win_coins(STICKMAN_SUITS[suit_id]["price"])
        self.unlocked_stickman_suits.add(suit_id)
        self.stickman_suit = suit_id
        if not self.sandbox:
            save_unlocks(
                self.unlocked_towers,
                self.win_coins,
                load_unlocked_maps(),
                highest_cleared_wave=self.highest_cleared_wave,
                stickman_costumes=self.unlocked_stickman_costumes,
                equipped_stickman_costume=self.equipped_stickman_costume,
                developer_mode_opened=self.stickman_costume_menu_unlocked,
                stickman_hat_text=self.stickman_hat_text,
                stickman_hat=self.stickman_hat,
                stickman_hats=self.unlocked_stickman_hats,
                stickman_legs=self.stickman_legs,
                stickman_legs_unlocked=self.unlocked_stickman_legs,
                stickman_suit=self.stickman_suit,
                stickman_suits=self.unlocked_stickman_suits,
            )
        return True

    def buy_stickman_object(self, object_id):
        if object_id not in STICKMAN_OBJECTS:
            return False
        if object_id not in self.unlocked_stickman_objects and not self.sandbox:
            if not self.can_afford_win_coins(STICKMAN_OBJECTS[object_id]["price"]):
                return False
            self.spend_win_coins(STICKMAN_OBJECTS[object_id]["price"])
        self.unlocked_stickman_objects.add(object_id)
        self.stickman_object = object_id
        if not self.sandbox:
            save_unlocks(
                self.unlocked_towers,
                self.win_coins,
                load_unlocked_maps(),
                highest_cleared_wave=self.highest_cleared_wave,
                stickman_costumes=self.unlocked_stickman_costumes,
                equipped_stickman_costume=self.equipped_stickman_costume,
                developer_mode_opened=self.stickman_costume_menu_unlocked,
                stickman_hat_text=self.stickman_hat_text,
                stickman_hat=self.stickman_hat,
                stickman_hats=self.unlocked_stickman_hats,
                stickman_legs=self.stickman_legs,
                stickman_legs_unlocked=self.unlocked_stickman_legs,
                stickman_suit=self.stickman_suit,
                stickman_suits=self.unlocked_stickman_suits,
                stickman_object=self.stickman_object,
                stickman_objects=self.unlocked_stickman_objects,
            )
        return True

    def draw_developer_stickman(self, surface):
        if not self.developer_stickman_active:
            return
        x = int(self.developer_stickman_x)
        y = int(self.developer_stickman_y)
        step = math.sin(self.developer_stickman_time * 10) * 7
        facing = 1 if self.developer_stickman_vx >= 0 else -1
        for flame in self.jetpack_flames:
            flame_x = round(flame["x"])
            flame_y = round(flame["y"])
            velocity_length = max(1, math.hypot(flame["vx"], flame["vy"]))
            direction_x = flame["vx"] / velocity_length
            direction_y = flame["vy"] / velocity_length
            perpendicular_x = -direction_y
            perpendicular_y = direction_x
            size = max(1, round(flame["size"] * min(1, flame["life"] / 0.2)))
            tip = (round(flame_x + direction_x * size * 2), round(flame_y + direction_y * size * 2))
            base_left = (round(flame_x - perpendicular_x * size), round(flame_y - perpendicular_y * size))
            base_right = (round(flame_x + perpendicular_x * size), round(flame_y + perpendicular_y * size))
            pygame.draw.polygon(surface, flame["color"], [tip, base_left, base_right])
            inner_tip = (round(flame_x + direction_x * size), round(flame_y + direction_y * size))
            pygame.draw.polygon(surface, (255, 235, 120), [inner_tip, (flame_x, flame_y), base_right])
        costume = STICKMAN_COSTUMES.get(self.equipped_stickman_costume, STICKMAN_COSTUMES["classic"])
        ink = (250, 250, 250)
        accent = costume["accent"]
        body = costume["body"]
        shirt = costume["shirt"]
        hat_color = costume["hat"]
        pygame.draw.circle(surface, accent, (x, y - 22), 9)
        pygame.draw.circle(surface, ink, (x, y - 22), 9, 2)
        if self.stickman_hat == "loser":
            pygame.draw.polygon(surface, (125, 125, 135), [(x - 11, y - 32), (x + 11, y - 32), (x, y - 52)])
            pygame.draw.ellipse(surface, (80, 80, 90), (x - 14, y - 36, 28, 7))
            rendered_hat_text = pygame.font.SysFont("arial", 8, bold=True).render("L", True, (230, 230, 240))
            surface.blit(rendered_hat_text, (x - rendered_hat_text.get_width() // 2, y - 43))
        elif self.stickman_hat == "war":
            pygame.draw.ellipse(surface, (85, 95, 110), (x - 16, y - 39, 32, 17))
            pygame.draw.rect(surface, (125, 135, 150), (x - 18, y - 34, 36, 6), border_radius=3)
            pygame.draw.polygon(surface, (210, 70, 70), [(x - 3, y - 39), (x, y - 49), (x + 3, y - 39)])
        elif self.stickman_hat == "wizard":
            pygame.draw.polygon(surface, (75, 45, 125), [(x - 11, y - 33), (x + 11, y - 33), (x + 2, y - 57), (x - 3, y - 57)])
            pygame.draw.ellipse(surface, (45, 25, 80), (x - 14, y - 37, 28, 7))
            pygame.draw.circle(surface, (245, 220, 90), (x - 4, y - 42), 2)
        elif self.stickman_hat == "headphones":
            pygame.draw.arc(surface, (70, 190, 220), (x - 14, y - 39, 28, 25), 0, math.pi, 3)
            pygame.draw.rect(surface, (70, 190, 220), (x - 16, y - 29, 5, 11), border_radius=2)
            pygame.draw.rect(surface, (70, 190, 220), (x + 11, y - 29, 5, 11), border_radius=2)
        elif self.stickman_hat == "graduation":
            pygame.draw.polygon(surface, (35, 35, 45), [(x - 15, y - 37), (x, y - 44), (x + 15, y - 37), (x, y - 30)])
            pygame.draw.rect(surface, (55, 55, 65), (x - 9, y - 34, 18, 6))
            pygame.draw.line(surface, (245, 210, 80), (x + 10, y - 37), (x + 13, y - 25), 1)
            pygame.draw.circle(surface, (245, 210, 80), (x + 13, y - 24), 2)
        elif self.stickman_hat == "bicycle":
            pygame.draw.ellipse(surface, (235, 70, 55), (x - 14, y - 40, 28, 16))
            pygame.draw.rect(surface, (245, 220, 90), (x - 15, y - 34, 30, 5), border_radius=2)
            pygame.draw.line(surface, (170, 40, 35), (x - 6, y - 40), (x - 9, y - 34), 2)
            pygame.draw.line(surface, (170, 40, 35), (x + 2, y - 40), (x + 5, y - 34), 2)
        elif self.stickman_hat == "cardboard":
            pygame.draw.rect(surface, (170, 115, 55), (x - 14, y - 44, 28, 16), border_radius=1)
            pygame.draw.line(surface, (115, 75, 35), (x, y - 44), (x, y - 28), 1)
            pygame.draw.line(surface, (115, 75, 35), (x - 14, y - 36), (x + 14, y - 36), 1)
        elif self.stickman_hat == "powder":
            pygame.draw.circle(surface, (245, 245, 240), (x - 9, y - 36), 8)
            pygame.draw.circle(surface, (245, 245, 240), (x, y - 40), 9)
            pygame.draw.circle(surface, (245, 245, 240), (x + 9, y - 36), 8)
            pygame.draw.ellipse(surface, (225, 225, 220), (x - 15, y - 37, 30, 7))
        else:
            pygame.draw.ellipse(surface, (25, 25, 35), (x - 18, y - 35, 36, 7))
            pygame.draw.rect(surface, body, (x - 15, y - 48, 30, 15), border_radius=3)
            pygame.draw.rect(surface, shirt, (x - 15, y - 37, 30, 5))
            rendered_hat_text = pygame.font.SysFont("arial", 7, bold=True).render(self.stickman_hat_text, True, hat_color)
            surface.blit(rendered_hat_text, (x - rendered_hat_text.get_width() // 2, y - 38))
        pygame.draw.line(surface, ink, (x, y - 13), (x, y + 12), 3)
        pygame.draw.line(surface, ink, (x, y - 5), (x - facing * 13, y + 5), 3)
        pygame.draw.line(surface, ink, (x, y - 5), (x + facing * 13, y - 12), 3)
        pygame.draw.line(surface, ink, (x, y + 12), (x - facing * (10 + step), y + 29), 3)
        pygame.draw.line(surface, ink, (x, y + 12), (x + facing * (10 + step), y + 29), 3)
        if self.stickman_legs == "hermes":
            pygame.draw.ellipse(surface, (120, 95, 70), (x - 13, y + 24, 10, 5))
            pygame.draw.ellipse(surface, (120, 95, 70), (x + 4, y + 24, 10, 5))
            pygame.draw.line(surface, (120, 95, 70), (x - 10, y + 24), (x - 8, y + 12), 2)
            pygame.draw.line(surface, (120, 95, 70), (x + 10, y + 24), (x + 8, y + 12), 2)
            pygame.draw.polygon(surface, (210, 215, 255), [(x - 12, y + 16), (x - 4, y + 12), (x - 7, y + 22)])
            pygame.draw.polygon(surface, (210, 215, 255), [(x + 9, y + 16), (x + 2, y + 12), (x + 5, y + 22)])
        elif self.stickman_legs == "boots":
            pygame.draw.rect(surface, (85, 55, 45), (x - 12, y + 22, 9, 9), border_radius=2)
            pygame.draw.rect(surface, (85, 55, 45), (x + 4, y + 22, 9, 9), border_radius=2)
        if self.stickman_suit == "jetpack":
            pygame.draw.rect(surface, (110, 120, 140), (x - 11, y - 20, 22, 27), border_radius=5)
            pygame.draw.rect(surface, (255, 180, 80), (x - 5, y + 8, 4, 10), border_radius=2)
            pygame.draw.rect(surface, (255, 180, 80), (x + 1, y + 8, 4, 10), border_radius=2)
        elif self.stickman_suit == "cactus":
            pygame.draw.rect(surface, (80, 180, 90), (x - 10, y - 12, 20, 25), border_radius=5)
            for spine_x in (-6, -2, 2, 6):
                pygame.draw.line(surface, (120, 220, 110), (x + spine_x, y - 8), (x + spine_x, y + 12), 1)
        elif self.stickman_suit == "fish":
            pygame.draw.rect(surface, (80, 160, 220), (x - 9, y - 18, 18, 28), border_radius=6)
            pygame.draw.polygon(surface, (140, 220, 255), [(x + 8, y - 5), (x + 16, y - 2), (x + 8, y + 4)])
            pygame.draw.line(surface, (210, 235, 255), (x - 4, y - 5), (x + 4, y - 5), 1)
            pygame.draw.line(surface, (210, 235, 255), (x - 4, y + 5), (x + 4, y + 5), 1)
        if self.stickman_object == "magic_hat":
            hand_x = x + facing * 16
            hand_y = y - 4
            hat_x = hand_x + facing * 12
            hat_y = hand_y - 18
            pygame.draw.line(surface, (245, 235, 255), (x + facing * 8, y - 4), (hat_x, hat_y), 2)
            pygame.draw.circle(surface, (220, 140, 255), (hat_x, hat_y - 8), 10)
            pygame.draw.polygon(surface, (255, 180, 255), [(hat_x - 10, hat_y - 6), (hat_x + 10, hat_y - 6), (hat_x + 4, hat_y - 22), (hat_x - 4, hat_y - 22)])
            for spark in [(hat_x - 8, hat_y - 18), (hat_x + 4, hat_y - 20), (hat_x + 10, hat_y - 14)]:
                pygame.draw.circle(surface, (255, 255, 255), spark, 2)
        elif self.stickman_object == "sword":
            draw_sword(surface, x + facing * 13, y - 12, facing, scale=0.65)
        pygame.draw.circle(surface, accent, (x - 3, y - 24), 1)
        pygame.draw.circle(surface, accent, (x + 3, y - 24), 1)
        for particle in self.magic_hat_particles:
            particle_x = round(particle["x"])
            particle_y = round(particle["y"])
            size = particle["size"]
            shape = particle["shape"]
            color = particle["color"]
            if shape == "star":
                points = [
                    (particle_x, particle_y - size),
                    (particle_x + size // 2, particle_y - size // 2),
                    (particle_x + size, particle_y),
                    (particle_x + size // 2, particle_y + size // 2),
                    (particle_x, particle_y + size),
                    (particle_x - size // 2, particle_y + size // 2),
                    (particle_x - size, particle_y),
                    (particle_x - size // 2, particle_y - size // 2),
                ]
                pygame.draw.polygon(surface, color, points)
            elif shape == "coin":
                pygame.draw.ellipse(surface, color, (particle_x - size, particle_y - size, size * 2, size * 2))
                pygame.draw.line(surface, (255, 255, 220), (particle_x, particle_y - size // 2), (particle_x, particle_y + size // 2), 1)
            elif shape == "cube":
                pygame.draw.rect(surface, color, (particle_x - size, particle_y - size, size * 2, size * 2))
            elif shape == "house":
                pygame.draw.rect(surface, color, (particle_x - size, particle_y - size // 3, size * 2, size))
                pygame.draw.polygon(surface, (190, 75, 65), [
                    (particle_x - size - 2, particle_y - size // 3),
                    (particle_x, particle_y - size - 2),
                    (particle_x + size + 2, particle_y - size // 3),
                ])
                pygame.draw.rect(surface, (95, 65, 55), (particle_x - 2, particle_y + size // 4, 4, size // 2))
            elif shape == "hut":
                pygame.draw.rect(surface, (190, 145, 85), (particle_x - size, particle_y - size // 4, size * 2, size))
                pygame.draw.polygon(surface, (125, 85, 45), [
                    (particle_x - size - 3, particle_y - size // 4),
                    (particle_x, particle_y - size),
                    (particle_x + size + 3, particle_y - size // 4),
                ])
                pygame.draw.rect(surface, (90, 65, 45), (particle_x - 2, particle_y + size // 4, 4, size // 2))
            elif shape == "office_building":
                building_rect = pygame.Rect(particle_x - size, particle_y - size * 2, size * 2, size * 3)
                pygame.draw.rect(surface, (105, 130, 155), building_rect, border_radius=2)
                pygame.draw.rect(surface, (55, 70, 90), building_rect, 1, border_radius=2)
                for window_row in range(3):
                    for window_column in (-1, 0):
                        window_rect = pygame.Rect(
                            particle_x + window_column * size // 2 - 1,
                            particle_y - size * 2 + 3 + window_row * (size - 1),
                            max(2, size // 3),
                            max(2, size // 3),
                        )
                        pygame.draw.rect(surface, (255, 225, 125), window_rect)
                pygame.draw.line(surface, (75, 95, 120), (particle_x, particle_y - size * 2), (particle_x, particle_y - size * 2 - 3), 2)
            elif shape == "dancing_cat":
                phase = particle["dance_phase"]
                bob = round(math.sin(phase) * 2)
                head_y = particle_y - size + bob
                radius = max(3, size // 2)
                leg_swing = round(math.sin(phase) * size / 2)
                pygame.draw.lines(surface, color, False, [
                    (particle_x + size // 2, particle_y + bob),
                    (particle_x + size, particle_y - size // 2 + bob),
                    (particle_x + size + leg_swing, particle_y - size + bob),
                ], max(1, size // 5))
                pygame.draw.ellipse(surface, color, (particle_x - size // 2, particle_y - size // 2 + bob, size, size))
                pygame.draw.line(surface, color, (particle_x - size // 3, particle_y + bob), (particle_x - size, particle_y - size // 2 + bob - leg_swing), max(1, size // 4))
                pygame.draw.line(surface, color, (particle_x + size // 3, particle_y + bob), (particle_x + size, particle_y - size // 2 + bob + leg_swing), max(1, size // 4))
                pygame.draw.line(surface, color, (particle_x - 2, particle_y + size // 3 + bob), (particle_x - size // 2 - leg_swing, particle_y + size + bob), max(1, size // 4))
                pygame.draw.line(surface, color, (particle_x + 2, particle_y + size // 3 + bob), (particle_x + size // 2 + leg_swing, particle_y + size + bob), max(1, size // 4))
                pygame.draw.circle(surface, color, (particle_x, head_y), radius)
                pygame.draw.polygon(surface, color, [
                    (particle_x - radius, head_y - radius // 2),
                    (particle_x - radius, head_y - radius * 2),
                    (particle_x - radius // 3, head_y - radius),
                ])
                pygame.draw.polygon(surface, color, [
                    (particle_x + radius, head_y - radius // 2),
                    (particle_x + radius, head_y - radius * 2),
                    (particle_x + radius // 3, head_y - radius),
                ])
                pygame.draw.circle(surface, (35, 35, 45), (particle_x - 2, head_y), 1)
                pygame.draw.circle(surface, (35, 35, 45), (particle_x + 2, head_y), 1)
                pygame.draw.circle(surface, (245, 130, 155), (particle_x, head_y + 2), 1)
            else:
                pygame.draw.circle(surface, color, (particle_x, particle_y), size)

    def can_buy_win_tower(self, tower_type):
        tower_info = TOWER_TYPES.get(tower_type, {})
        win_cost = tower_info.get("win_cost", 0)
        if win_cost <= 0:
            return False
        return self.can_afford_win_coins(win_cost)

    def can_afford_win_coins(self, amount):
        return self.insta_cash or self.win_coins >= amount

    def spend_win_coins(self, amount):
        if not self.insta_cash:
            self.win_coins -= amount

    def buy_stickman_costume(self, costume_id):
        if costume_id not in STICKMAN_COSTUMES:
            return False
        costume_info = STICKMAN_COSTUMES[costume_id]
        if costume_id in self.unlocked_stickman_costumes:
            self.equipped_stickman_costume = costume_id
            if not self.sandbox:
                save_unlocks(
                    self.unlocked_towers,
                    self.win_coins,
                    load_unlocked_maps(),
                    highest_cleared_wave=self.highest_cleared_wave,
                    stickman_costumes=self.unlocked_stickman_costumes,
                    equipped_stickman_costume=self.equipped_stickman_costume,
                )
            return True
        if self.sandbox:
            self.unlocked_stickman_costumes.add(costume_id)
            self.equipped_stickman_costume = costume_id
            return True
        if not self.can_afford_win_coins(costume_info["price"]):
            return False
        self.spend_win_coins(costume_info["price"])
        self.unlocked_stickman_costumes.add(costume_id)
        self.equipped_stickman_costume = costume_id
        save_unlocks(
            self.unlocked_towers,
            self.win_coins,
            load_unlocked_maps(),
            highest_cleared_wave=self.highest_cleared_wave,
            stickman_costumes=self.unlocked_stickman_costumes,
            equipped_stickman_costume=self.equipped_stickman_costume,
        )
        return True

    def start_next_wave(self):
        if self.game_over or self.wave_index + 1 >= len(WAVES):
            return
        self.wave_index += 1
        self.spawned = 0
        self.next_spawn = 0.0
        self.wave_ready = False

    def spawn_enemy(self):
        wave = WAVES[self.wave_index]
        enemy_type = "ground"
        if self.wave_index >= 8 and (self.spawned == 0 or (self.spawned + 1) % 6 == 0):
            enemy_type = "medic"
        elif self.wave_index >= 7 and (self.spawned + 1) % 2 == 0:
            enemy_type = "flyer"
        elif self.wave_index >= 6 and (self.spawned == 0 or (self.spawned + 1) % 5 == 0):
            enemy_type = "ghost"
        elif self.wave_index >= 5 and (self.spawned + 1) % 6 == 0:
            enemy_type = "shielder"
        elif self.wave_index >= 5 and (self.spawned == 0 or (self.spawned + 1) % 4 == 0):
            enemy_type = "lightning"
        elif self.wave_index >= 1 and (self.spawned + 1) % 6 == 0:
            enemy_type = "flyer"
        elif self.wave_index >= 2 and (self.spawned + 1) % 5 == 0:
            enemy_type = "shooter"
        present_box = None
        seasonal_map = SEASONAL_MAPS.get(self.map_name)
        if (
            seasonal_map
            and "present_spawn_chance" in seasonal_map
            and random.random() < seasonal_map["present_spawn_chance"]
        ):
            enemy_type = "present"
            present_box = random.choice(seasonal_map["present_boxes"])
        speed = wave["speed"]
        if enemy_type == "flyer":
            speed *= 1.2
        elif enemy_type == "lightning":
            speed *= 3.0
        elif enemy_type == "shielder":
            speed *= 0.9
        hp = int(wave["hp"] * (0.9 if enemy_type == "flyer" else 1.2 if enemy_type == "shielder" else 1.0))
        reward = wave["reward"] + (8 if enemy_type == "flyer" else 0) + (10 if enemy_type == "shooter" else 0) + (15 if enemy_type == "lightning" else 0) + (18 if enemy_type == "shielder" else 0) + (20 if enemy_type == "ghost" else 0) + (25 if enemy_type == "medic" else 0)
        enemy = Enemy(self.path_points, speed=speed, hp=hp, reward=reward, enemy_type=enemy_type)
        if present_box is not None:
            closest_distance = float("inf")
            for segment, (start, end) in enumerate(zip(self.path_points, self.path_points[1:])):
                start_x, start_y = start
                end_x, end_y = end
                dx = end_x - start_x
                dy = end_y - start_y
                length_squared = dx * dx + dy * dy
                progress = 0.0 if length_squared == 0 else (
                    (present_box[0] - start_x) * dx + (present_box[1] - start_y) * dy
                ) / length_squared
                progress = max(0.0, min(1.0, progress))
                spawn_x = start_x + progress * dx
                spawn_y = start_y + progress * dy
                distance = math.hypot(present_box[0] - spawn_x, present_box[1] - spawn_y)
                if distance < closest_distance:
                    closest_distance = distance
                    enemy.segment = segment
                    enemy.x = spawn_x
                    enemy.y = spawn_y
        self.enemies.append(enemy)
        self.spawned += 1

    def spawn_cake_enemy(self):
        if not SEASONAL_MAPS.get(self.map_name, {}).get("cake_spawn_interval"):
            return
        segment = random.randrange(len(self.path_points) - 1)
        start_x, start_y = self.path_points[segment]
        end_x, end_y = self.path_points[segment + 1]
        progress = random.uniform(0.15, 0.85)
        landing_x = start_x + (end_x - start_x) * progress
        landing_y = start_y + (end_y - start_y) * progress
        wave = WAVES[min(self.wave_index, len(WAVES) - 1)]
        cake = Enemy(
            self.path_points,
            speed=wave["speed"],
            hp=wave["hp"],
            reward=wave["reward"] + 10,
            enemy_type="cake",
        )
        cake.segment = segment
        cake.x = landing_x
        cake.y = -random.uniform(100, 220)
        cake.fall_target = (landing_x, landing_y)
        cake.falling = True
        self.enemies.append(cake)

    def update_easter_bunny(self, dt):
        if self.easter_bunny is None:
            return

        self.easter_bunny.update(dt, self.easter_eggs, self.path_points)
        for egg in list(self.easter_eggs):
            if not egg.update(dt):
                continue
            wave = WAVES[min(self.wave_index, len(WAVES) - 1)]
            monster = Enemy(
                self.path_points,
                speed=wave["speed"],
                hp=wave["hp"],
                reward=wave["reward"] + 10,
                enemy_type="chocolate",
            )
            monster.segment = egg.segment
            monster.x, monster.y = egg.target_x, egg.target_y
            self.enemies.append(monster)
            self.easter_eggs.remove(egg)

    def random_pi_day_enemy_type(self):
        available_types = ["ground"]
        if self.wave_index >= 1:
            available_types.append("flyer")
        if self.wave_index >= 2:
            available_types.append("shooter")
        if self.wave_index >= 5:
            available_types.extend(("lightning", "shielder"))
        if self.wave_index >= 6:
            available_types.append("ghost")
        if self.wave_index >= 8:
            available_types.append("medic")
        return random.choice(available_types)

    def spawn_pi_day_enemy(self, fish, enemy_type):
        segment = random.randrange(len(self.path_points) - 1)
        start_x, start_y = self.path_points[segment]
        end_x, end_y = self.path_points[segment + 1]
        progress = random.uniform(0.15, 0.85)
        target_x = start_x + (end_x - start_x) * progress
        target_y = start_y + (end_y - start_y) * progress

        wave = WAVES[min(self.wave_index, len(WAVES) - 1)]
        speed = wave["speed"]
        if enemy_type == "flyer":
            speed *= 1.2
        elif enemy_type == "lightning":
            speed *= 3.0
        elif enemy_type == "shielder":
            speed *= 0.9
        hp = int(wave["hp"] * (0.9 if enemy_type == "flyer" else 1.2 if enemy_type == "shielder" else 1.0))
        reward = (
            wave["reward"]
            + (8 if enemy_type == "flyer" else 0)
            + (10 if enemy_type == "shooter" else 0)
            + (15 if enemy_type == "lightning" else 0)
            + (18 if enemy_type == "shielder" else 0)
            + (20 if enemy_type == "ghost" else 0)
            + (25 if enemy_type == "medic" else 0)
        )
        enemy = Enemy(
            self.path_points,
            speed=speed,
            hp=hp,
            reward=reward,
            enemy_type=enemy_type,
        )
        enemy.segment = segment
        enemy.x, enemy.y = fish.x, fish.y
        enemy.fall_target = (target_x, target_y)
        enemy.falling = True
        self.enemies.append(enemy)
        return enemy

    def update_pi_day_fish(self, dt):
        drop_interval = SEASONAL_MAPS.get(self.map_name, {}).get("pi_day_drop_interval")
        if drop_interval is None:
            return

        for fish in self.pi_day_fish:
            fish.update(dt)
            fish.drop_timer -= dt
            if fish.drop_timer > 0:
                continue
            special_type = fish.SPECIAL_ENEMY_TYPES[fish.fish_index]
            for _ in range(fish.DROP_COUNTS[fish.fish_index]):
                enemy_type = special_type or self.random_pi_day_enemy_type()
                self.spawn_pi_day_enemy(fish, enemy_type)
            fish.drop_timer = random.uniform(*drop_interval)

    def update_boom_boom_fireworks(self, dt):
        interval = SEASONAL_MAPS.get(self.map_name, {}).get("boom_boom_firework_interval")
        if interval is None:
            return

        self.boom_boom_timer -= dt
        if self.boom_boom_timer <= 0:
            targets = [
                enemy for enemy in self.enemies
                if not enemy.is_dead() and not enemy.reached_goal()
            ]
            if targets:
                target = random.choice(targets)
                start_x = random.uniform(35, WIDTH - 35)
                self.boom_boom_fireworks.append(
                    SeasonalFirework(start_x, -24, target.x, target.y, damage=80)
                )
            self.boom_boom_timer = interval

        for firework in list(self.boom_boom_fireworks):
            (start_x, start_y), (end_x, end_y) = firework.update(dt)
            targets = self.towers if firework.glitchy else self.enemies
            for target in list(targets):
                if target in firework.hit_targets:
                    continue
                if firework.glitchy:
                    if target.health <= 0:
                        continue
                elif target.is_dead() or target.reached_goal():
                    continue

                collision_radius = firework.radius + (16 if firework.glitchy else 14)
                if self._distance_to_segment(
                    target.x, target.y, start_x, start_y, end_x, end_y
                ) > collision_radius:
                    continue

                firework.hit_targets.add(target)
                if firework.glitchy:
                    target.health -= firework.damage
                    explosion_color = (130, 75, 255)
                else:
                    target.hp -= firework.damage
                    explosion_color = firework.color
                    if target.is_dead():
                        towers = [tower for tower in self.towers if tower.health > 0]
                        if towers:
                            tower = random.choice(towers)
                            self.boom_boom_fireworks.append(
                                SeasonalFirework(
                                    target.x,
                                    target.y,
                                    tower.x,
                                    tower.y,
                                    damage=35,
                                    glitchy=True,
                                )
                            )
                self.explosions.append(Explosion(
                    target.x,
                    target.y,
                    radius=26,
                    color=explosion_color,
                    duration=0.25,
                ))

            if not firework.active:
                self.boom_boom_fireworks.remove(firework)

    def update_independence_shooters(self, dt):
        seasonal_map = SEASONAL_MAPS.get(self.map_name, {})
        interval = seasonal_map.get("independence_shooter_interval")
        if interval is None or self.enemies_paused:
            return

        duration = seasonal_map["independence_shooter_duration"]
        for enemy in list(self.enemies):
            if enemy.independence_ally_timer <= 0:
                continue
            enemy.independence_ally_timer = max(0.0, enemy.independence_ally_timer - dt)
            if enemy.independence_ally_timer == 0:
                self.enemies.remove(enemy)

        self.independence_shooter_timer -= dt
        if self.independence_shooter_timer > 0:
            return

        shooters = [
            enemy for enemy in self.enemies
            if enemy.type == "shooter"
            and enemy.independence_ally_timer <= 0
            and not enemy.is_dead()
            and not enemy.reached_goal()
        ]
        if shooters:
            shooter = random.choice(shooters)
            shooter.independence_ally_timer = duration
            shooter.projectiles.clear()
            shooter.time_since_shot = 0.0
        self.independence_shooter_timer = interval

    def spawn_earth_enemy(self):
        if not SEASONAL_MAPS.get(self.map_name, {}).get("earth_spawn_interval"):
            return

        spawn_x, spawn_y = WIDTH / 2, HEIGHT / 2
        for _ in range(32):
            spawn_x = random.uniform(35, WIDTH - 35)
            spawn_y = random.uniform(35, HEIGHT - 35)
            nearest_path_distance = min(
                self._distance_to_segment(spawn_x, spawn_y, *start, *end)
                for start, end in zip(self.path_points, self.path_points[1:])
            )
            if nearest_path_distance >= PATH_WIDTH / 2 + 20:
                break

        nearest_distance = float("inf")
        merge_segment = 0
        merge_point = self.path_points[0]
        for segment, (start, end) in enumerate(zip(self.path_points, self.path_points[1:])):
            start_x, start_y = start
            end_x, end_y = end
            dx, dy = end_x - start_x, end_y - start_y
            length_squared = dx * dx + dy * dy
            progress = 0.0 if length_squared == 0 else (
                (spawn_x - start_x) * dx + (spawn_y - start_y) * dy
            ) / length_squared
            progress = clamp(progress, 0.0, 1.0)
            projected_x = start_x + progress * dx
            projected_y = start_y + progress * dy
            distance = math.hypot(spawn_x - projected_x, spawn_y - projected_y)
            if distance < nearest_distance:
                nearest_distance = distance
                merge_segment = segment
                merge_point = (projected_x, projected_y)

        wave = WAVES[min(self.wave_index, len(WAVES) - 1)]
        earth = Enemy(
            self.path_points,
            speed=wave["speed"],
            hp=wave["hp"],
            reward=wave["reward"] + 10,
            enemy_type="earth",
        )
        earth.segment = merge_segment
        earth.x, earth.y = spawn_x, spawn_y
        earth.earth_join_target = merge_point
        earth.earth_rumble_timer = 0.8
        self.enemies.append(earth)

    def update_homework_effect(self, dt):
        seasonal_map = SEASONAL_MAPS.get(self.map_name, {})
        interval = seasonal_map.get("homework_freeze_interval")
        if interval is None or self.enemies_paused:
            return

        self.homework_timer -= dt
        if self.homework_timer > 0:
            return

        self.homework_timer += interval
        candidates = [
            enemy for enemy in self.enemies
            if not enemy.is_dead()
            and not enemy.reached_goal()
            and enemy.homework_frozen_timer <= 0
        ]
        freeze_count = min(seasonal_map["homework_freeze_count"], len(candidates))
        for enemy in random.sample(candidates, freeze_count):
            enemy.homework_frozen_timer = seasonal_map["homework_freeze_duration"]

    def separate_enemies(self):
        alive_enemies = [enemy for enemy in self.enemies if not enemy.is_dead() and not enemy.reached_goal()]
        for index, enemy_a in enumerate(alive_enemies):
            for enemy_b in alive_enemies[index + 1 :]:
                enemy_a_frozen = enemy_a.homework_frozen_timer > 0
                enemy_b_frozen = enemy_b.homework_frozen_timer > 0
                if enemy_a_frozen and enemy_b_frozen:
                    continue
                dx = enemy_a.x - enemy_b.x
                dy = enemy_a.y - enemy_b.y
                distance = math.hypot(dx, dy)
                if distance == 0:
                    dx, dy = 1.0, 0.0
                    distance = 1.0
                min_distance = 20.0
                if distance < min_distance:
                    push_amount = (min_distance - distance) / min_distance * 14.0
                    push_x = (dx / distance) * push_amount
                    push_y = (dy / distance) * push_amount
                    if not enemy_a_frozen:
                        enemy_a.x = clamp(enemy_a.x + push_x, 0, WIDTH)
                        enemy_a.y = clamp(enemy_a.y + push_y, 0, HEIGHT)
                    if not enemy_b_frozen:
                        enemy_b.x = clamp(enemy_b.x - push_x, 0, WIDTH)
                        enemy_b.y = clamp(enemy_b.y - push_y, 0, HEIGHT)

    def update(self, dt):
        if self.game_over:
            return

        self.update_developer_stickman(dt)
        self.unlock_towers()
        cake_spawn_interval = SEASONAL_MAPS.get(self.map_name, {}).get("cake_spawn_interval")
        if cake_spawn_interval:
            self.cake_spawn_timer -= dt
            if self.cake_spawn_timer <= 0:
                self.spawn_cake_enemy()
                self.cake_spawn_timer = random.uniform(*cake_spawn_interval)
        earth_spawn_interval = SEASONAL_MAPS.get(self.map_name, {}).get("earth_spawn_interval")
        if earth_spawn_interval:
            self.earth_spawn_timer -= dt
            if self.earth_spawn_timer <= 0:
                self.spawn_earth_enemy()
                self.earth_spawn_timer = random.uniform(*earth_spawn_interval)
        self.update_pi_day_fish(dt)

        if self.wave_index < len(WAVES) and not self.enemies_paused:
            wave = WAVES[self.wave_index]
            if not self.wave_ready:
                self.wave_timer += dt
                self.next_spawn -= dt
                if self.spawned < wave["count"] and self.next_spawn <= 0:
                    self.spawn_enemy()
                    self.next_spawn = 0.8
                if self.spawned >= wave["count"] and all(e.is_dead() or e.reached_goal() for e in self.enemies):
                    self.complete_wave_unlocks()
                    if self.wave_index + 1 < len(WAVES):
                        self.wave_ready = True
                    else:
                        self.wave_index += 1
                        self.next_spawn = 0.0

        if not self.enemies_paused:
            self.separate_enemies()

        self.update_homework_effect(dt)
        self.update_boom_boom_fireworks(dt)
        self.update_independence_shooters(dt)
        self.update_easter_bunny(dt)
        if self.diwali_lamps:
            for tower in self.towers:
                if tower.burning_timer > 0:
                    tower.burning_animation_time += dt
                    tower.burning_timer = max(0.0, tower.burning_timer - dt)
                    if tower.burning_timer == 0:
                        tower.health = 0
            for lamp in self.diwali_lamps:
                lamp.update(dt, self.towers)
        if self.leprechaun is not None:
            self.leprechaun.update(dt, self.enemies, self.leprechaun_coin_bursts, self.explosions)
            self.leprechaun_coin_bursts = [
                burst for burst in self.leprechaun_coin_bursts
                if burst.update(dt)
            ]

        if not self.enemies_paused:
            for enemy in list(self.enemies):
                enemy.update(dt, self.towers, self.enemies)
                if enemy.dodged_tower:
                    enemy.dodged_tower = False
                    if not self.sandbox:
                        self.unlock_achievement("matrix_dodge")
                if enemy.reached_goal() and not enemy.is_dead():
                    self.lives -= 1
                    self.enemies.remove(enemy)
                elif enemy.is_dead():
                    self.money += enemy.reward
                    self.enemy_kills[enemy.type] = self.enemy_kills.get(enemy.type, 0) + 1
                    save_unlocks(
                        self.unlocked_towers,
                        self.win_coins,
                        load_unlocked_maps(),
                        highest_cleared_wave=self.highest_cleared_wave,
                        achievements=self.achievements,
                        enemy_kills=self.enemy_kills,
                    )
                    self.enemies.remove(enemy)

            for medic in self.enemies:
                medic.heal_touching_allies(self.enemies, dt)

            for enemy in self.enemies:
                if enemy.type == "shooter":
                    for projectile in list(enemy.projectiles):
                        if not projectile.update(dt):
                            enemy.projectiles.remove(projectile)

            self.tag_touched_enemies()

        for tower in list(self.towers):
            if tower.health <= 0:
                self.towers.remove(tower)

        for tower in self.towers:
            shot = tower.update(dt, self.enemies)
            if shot == "spawn_walker":
                self.walkers.append(Walker(tower.x, tower.y, self.path_points))
            elif shot:
                self.projectiles.append(shot)
        for mine in list(self.mines):
            if mine.update(self.enemies):
                self.mines.remove(mine)

        for walker in list(self.walkers):
            previous_position = (walker.x, walker.y)
            walker_active = walker.update(dt, self.enemies)
            self.unlock_cactus_from_walker(walker, previous_position)
            if not walker_active:
                self.walkers.remove(walker)

        for projectile in list(self.projectiles):
            if not projectile.update(dt):
                if getattr(projectile, "explosion", None) is not None:
                    self.explosions.append(projectile.explosion)
                self.projectiles.remove(projectile)

        for explosion in list(self.explosions):
            if not explosion.update(dt):
                self.explosions.remove(explosion)

        if self.turkey is not None:
            self.turkey.update(dt, self.towers, self.enemies)

        if self.paint_dash is not None:
            self.paint_dash.update(dt, self.enemies, self.projectiles)

        if self.pumpkin_spotlights is not None:
            self.pumpkin_spotlights.update(dt)

        if self.lives <= 0:
            if self.sandbox:
                self.lives = max(self.lives, 1)
            else:
                self.game_over = True
        elif self.wave_index >= len(WAVES) and not self.enemies:
            if not self.victory_coins_awarded:
                self.win_coins += 5
                self.victory_coins_awarded = True
            self.victory = True
            self.game_over = True

        if not self.sandbox:
            save_unlocks(self.unlocked_towers, self.win_coins, highest_cleared_wave=self.highest_cleared_wave)
        if self.game_over:
            check_achievements(self)

    def place_tower(self, mouse_pos):
        grid_x = clamp(round(mouse_pos[0] / GRID_SIZE) * GRID_SIZE, GRID_SIZE // 2, WIDTH - GRID_SIZE // 2)
        grid_y = clamp(round(mouse_pos[1] / GRID_SIZE) * GRID_SIZE, GRID_SIZE // 2, HEIGHT - GRID_SIZE // 2)
        if self.selected_tower == "mine":
            if not self.is_tower_unlocked("mine"):
                return
            if not self.can_afford_cash(MINE_COST):
                return
            if not self.can_place_mine(grid_x, grid_y):
                return
            self.mines.append(Mine(grid_x, grid_y))
            self.used_tower_types.add("mine")
            self.record_tower_placement()
            self.spend_cash(MINE_COST)
            return
        if self.selected_tower == "walker":
            if not self.is_tower_unlocked("walker"):
                return
            if not self.can_afford_cash(WALKER_COST):
                return
            if not self.can_place_mine(grid_x, grid_y):
                return
            self.walkers.append(Walker(grid_x, grid_y, self.path_points))
            self.used_tower_types.add("walker")
            self.record_tower_placement()
            self.spend_cash(WALKER_COST)
            return
        if self.selected_tower == "gunner":
            if not self.is_tower_unlocked("gunner"):
                return
            gunner_cost = TOWER_TYPES["gunner"]["cost"]
            if not self.can_afford_cash(gunner_cost):
                return
            if not self.can_place_mine(grid_x, grid_y):
                return
            self.towers.append(Tower(grid_x, grid_y, "gunner", self.path_points))
            self.used_tower_types.add("gunner")
            self.record_tower_placement()
            self.spend_cash(gunner_cost)
            return
        if self.selected_tower in TOWER_TYPES and TOWER_TYPES[self.selected_tower].get("win_cost"):
            if not self.can_buy_win_tower(self.selected_tower):
                return
            if not self.can_place(grid_x, grid_y):
                return
            self.towers.append(Tower(grid_x, grid_y, self.selected_tower))
            self.used_tower_types.add(self.selected_tower)
            self.record_tower_placement()
            self.spend_win_coins(TOWER_TYPES[self.selected_tower]["win_cost"])
            if self.selected_tower == "basic":
                self.unlock_mine_tower_if_ready()
            if not self.sandbox:
                save_unlocks(self.unlocked_towers, self.win_coins, highest_cleared_wave=self.highest_cleared_wave)
            return
        if not self.is_tower_unlocked(self.selected_tower):
            return
        if not self.can_place(grid_x, grid_y):
            return
        tower_info = TOWER_TYPES[self.selected_tower]
        if not self.can_afford_cash(tower_info["cost"]):
            return
        self.towers.append(Tower(grid_x, grid_y, self.selected_tower))
        self.used_tower_types.add(self.selected_tower)
        self.record_tower_placement()
        self.spend_cash(tower_info["cost"])
        if self.selected_tower == "basic":
            self.unlock_mine_tower_if_ready()

    def record_tower_placement(self):
        if not self.sandbox:
            self.unlock_achievement("the_beginning")

    def can_place(self, x, y):
        if self.map_name != "Roundabout":
            for px, py in self.path_points:
                if abs(px - x) < GRID_SIZE and abs(py - y) < GRID_SIZE:
                    return False
        for tower in self.towers:
            if abs(tower.x - x) < GRID_SIZE and abs(tower.y - y) < GRID_SIZE:
                return False
        return True

    def can_place_mine(self, x, y):
        path_half = PATH_WIDTH / 2 + 8
        on_path = False
        for i in range(len(self.path_points) - 1):
            x1, y1 = self.path_points[i]
            x2, y2 = self.path_points[i + 1]
            if self._distance_to_segment(x, y, x1, y1, x2, y2) <= path_half:
                on_path = True
                break
        if not on_path:
            return False
        for tower in self.towers:
            if abs(tower.x - x) < GRID_SIZE and abs(tower.y - y) < GRID_SIZE:
                return False
        for mine in self.mines:
            if abs(mine.x - x) < GRID_SIZE and abs(mine.y - y) < GRID_SIZE:
                return False
        for walker in self.walkers:
            if abs(walker.x - x) < GRID_SIZE and abs(walker.y - y) < GRID_SIZE:
                return False
        return True

    def _distance_to_segment(self, px, py, x1, y1, x2, y2):
        dx = x2 - x1
        dy = y2 - y1
        if dx == 0 and dy == 0:
            return math.hypot(px - x1, py - y1)
        t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
        t = max(0, min(1, t))
        proj_x = x1 + t * dx
        proj_y = y1 + t * dy
        return math.hypot(px - proj_x, py - proj_y)

    def draw_path(self, surface):
        road_color = (75, 79, 83) if self.map_name == "Roundabout" else (180, 140, 80)
        arrow_color = (235, 238, 230) if self.map_name == "Roundabout" else (90, 65, 40)
        arrow_highlight = (255, 255, 245) if self.map_name == "Roundabout" else (245, 210, 125)
        for i in range(len(self.path_points) - 1):
            start_x, start_y = self.path_points[i]
            end_x, end_y = self.path_points[i + 1]
            path_width = 44 if self.map_name == "Roundabout" else PATH_WIDTH
            pygame.draw.line(surface, road_color, (start_x, start_y), (end_x, end_y), path_width)

            dx = end_x - start_x
            dy = end_y - start_y
            segment_length = math.hypot(dx, dy)
            if segment_length == 0:
                continue
            direction_x = dx / segment_length
            direction_y = dy / segment_length
            perpendicular_x = -direction_y
            perpendicular_y = direction_x
            for distance in range(48, int(segment_length), 72):
                center_x = start_x + direction_x * distance
                center_y = start_y + direction_y * distance
                tip = (center_x + direction_x * 12, center_y + direction_y * 12)
                left = (
                    center_x - direction_x * 8 + perpendicular_x * 8,
                    center_y - direction_y * 8 + perpendicular_y * 8,
                )
                right = (
                    center_x - direction_x * 8 - perpendicular_x * 8,
                    center_y - direction_y * 8 - perpendicular_y * 8,
                )
                pygame.draw.polygon(surface, arrow_color, [tip, left, right])
                inner_tip = (center_x + direction_x * 9, center_y + direction_y * 9)
                inner_left = (
                    center_x - direction_x * 6 + perpendicular_x * 5,
                    center_y - direction_y * 6 + perpendicular_y * 5,
                )
                inner_right = (
                    center_x - direction_x * 6 - perpendicular_x * 5,
                    center_y - direction_y * 6 - perpendicular_y * 5,
                )
                pygame.draw.polygon(surface, arrow_highlight, [inner_tip, inner_left, inner_right])

    def draw_roundabout_base(self, surface):
        center = (420, 320)
        pygame.draw.circle(surface, (45, 49, 51), center, 132)
        pygame.draw.circle(surface, (75, 79, 83), center, 127)
        for start_angle in range(0, 360, 45):
            pygame.draw.arc(
                surface,
                (205, 207, 198),
                (center[0] - 124, center[1] - 124, 248, 248),
                math.radians(start_angle + 4),
                math.radians(start_angle + 29),
                2,
            )
        pygame.draw.line(surface, (45, 49, 51), (0, center[1]), (center[0] - 126, center[1]), 52)
        pygame.draw.line(surface, (75, 79, 83), (0, center[1]), (center[0] - 126, center[1]), 44)
        pygame.draw.line(surface, (45, 49, 51), (center[0] + 126, center[1]), (WIDTH, center[1]), 52)
        pygame.draw.line(surface, (75, 79, 83), (center[0] + 126, center[1]), (WIDTH, center[1]), 44)

        pygame.draw.circle(surface, (165, 169, 159), center, 78)
        pygame.draw.circle(surface, (67, 129, 75), center, 70)
        pygame.draw.circle(surface, (80, 145, 83), (center[0] - 20, center[1] - 14), 13)
        pygame.draw.circle(surface, (80, 145, 83), (center[0] + 18, center[1] + 17), 11)
        pygame.draw.rect(surface, (102, 75, 47), (center[0] - 3, center[1] - 8, 6, 25))
        pygame.draw.circle(surface, (49, 105, 57), (center[0], center[1] - 11), 18)

    def draw_grid(self, surface):
        if self.map_name == "Spiral" or SEASONAL_MAPS.get(self.map_name, {}).get("no_grid", False):
            return
        for x in range(0, WIDTH, GRID_SIZE):
            pygame.draw.line(surface, (40, 40, 40), (x, 0), (x, HEIGHT))
        for y in range(0, HEIGHT, GRID_SIZE):
            pygame.draw.line(surface, (40, 40, 40), (0, y), (WIDTH, y))

    def draw_grass_texture(self, surface):
        if self.map_name != "Spiral":
            return
        for x in range(16, WIDTH, 34):
            for y in range(12, HEIGHT, 32):
                if (x + y * 3) % 9 == 0:
                    continue
                offset_x = ((x * 13 + y * 7) % 17) - 8
                offset_y = ((x * 9 + y * 11) % 15) - 7
                plant_x = x + offset_x
                plant_y = y + offset_y
                if any(
                    self._distance_to_segment(plant_x, plant_y, start_x, start_y, end_x, end_y)
                    < PATH_WIDTH / 2 + 16
                    for (start_x, start_y), (end_x, end_y) in zip(
                        self.path_points, self.path_points[1:]
                    )
                ):
                    continue
                stem_len = 10 + ((x * 5 + y * 3) % 14)
                stem_color = (35, 90, 45)
                pygame.draw.line(surface, stem_color, (plant_x, plant_y + 8), (plant_x, plant_y - stem_len), 2)
                for leaf_index in range(4):
                    leaf_angle = (leaf_index / 4) * math.tau + ((x * 7 + y) % 7) * 0.3
                    leaf_x = plant_x + math.cos(leaf_angle) * (5 + (x % 5))
                    leaf_y = plant_y - stem_len * 0.6 + math.sin(leaf_angle) * (5 + (y % 5))
                    leaf_len = 10 + ((x * 3 + y * 5) % 12)
                    pygame.draw.ellipse(surface, (65, 145, 80), (leaf_x, leaf_y, leaf_len, 5))
                flower_size = 5 + ((x + y) % 4)
                pygame.draw.circle(surface, (190, 210, 110), (plant_x, plant_y - stem_len - 3), flower_size)
                pygame.draw.circle(surface, (120, 170, 90), (plant_x, plant_y - stem_len - 3), max(2, flower_size // 2))

    def draw_present_boxes(self, surface):
        seasonal_map = SEASONAL_MAPS.get(self.map_name)
        if seasonal_map is None or "present_boxes" not in seasonal_map:
            return
        for box_x, box_y in seasonal_map["present_boxes"]:
            pygame.draw.ellipse(surface, (18, 30, 42), (box_x - 17, box_y + 10, 34, 9))
            pygame.draw.rect(surface, (155, 40, 50), (box_x - 14, box_y - 8, 28, 22), border_radius=3)
            pygame.draw.rect(surface, (205, 55, 60), (box_x - 17, box_y - 13, 34, 8), border_radius=3)
            pygame.draw.rect(surface, (245, 205, 85), (box_x - 3, box_y - 12, 6, 25))
            pygame.draw.rect(surface, (245, 205, 85), (box_x - 14, box_y - 2, 28, 4))
            pygame.draw.ellipse(surface, (245, 205, 85), (box_x - 10, box_y - 19, 10, 7), 2)
            pygame.draw.ellipse(surface, (245, 205, 85), (box_x, box_y - 19, 10, 7), 2)

    def draw_paint_dash_decorations(self, surface):
        if not SEASONAL_MAPS.get(self.map_name, {}).get("paint_dash"):
            return

        rangoli_centers = (
            (75, 82), (200, 80), (420, 82), (650, 220), (765, 82),
            (105, 550), (420, 565), (520, 550), (735, 455),
        )
        colors = (
            (255, 75, 145),
            (255, 195, 55),
            (70, 210, 170),
            (135, 105, 255),
            (255, 110, 75),
            (95, 175, 255),
        )
        for rangoli_index, (center_x, center_y) in enumerate(rangoli_centers):
            pygame.draw.circle(surface, (245, 220, 205), (center_x, center_y), 19)
            for petal_index, color in enumerate(colors):
                angle = petal_index * math.tau / len(colors) + rangoli_index * 0.18
                petal_x = round(center_x + math.cos(angle) * 11)
                petal_y = round(center_y + math.sin(angle) * 11)
                pygame.draw.circle(surface, color, (petal_x, petal_y), 6)
                pygame.draw.circle(surface, (255, 245, 220), (petal_x, petal_y), 2)
            pygame.draw.circle(surface, (255, 220, 85), (center_x, center_y), 5)

        powder_splashes = (
            (145, 105, (255, 75, 145)),
            (355, 90, (75, 205, 180)),
            (485, 565, (255, 185, 55)),
            (720, 340, (145, 105, 255)),
            (180, 560, (255, 125, 75)),
            (380, 95, (95, 170, 255)),
            (670, 550, (255, 75, 145)),
        )
        for splash_index, (center_x, center_y, color) in enumerate(powder_splashes):
            for dot_index in range(9):
                angle = dot_index * math.tau / 9 + splash_index * 0.31
                radius = 8 + (dot_index % 3) * 4
                dot_x = round(center_x + math.cos(angle) * radius)
                dot_y = round(center_y + math.sin(angle) * radius)
                dot_radius = 2 + dot_index % 3
                pygame.draw.circle(surface, color, (dot_x, dot_y), dot_radius)
            pygame.draw.circle(surface, color, (center_x, center_y), 5)

    @staticmethod
    def draw_home_seasonal_decorations(
        surface,
        today=None,
        turkey_speech_visible=False,
        christmas_lights_on=True,
        birthday_balloons_visible=None,
        birthday_balloon_pop_animations=None,
        seasonal_click_animations=None,
    ):
        today = today or date.today()
        themes = tuple(
            seasonal_map["decoration_theme"]
            for map_name, seasonal_map in SEASONAL_MAPS.items()
            if seasonal_map.get("decoration_theme")
            and is_seasonal_map_available(map_name, today)
        )
        if not themes:
            return

        decoration_layouts = {
            "christmas": ((90, 92), (750, 92), (790, 570), (652, 604)),
            "thanksgiving": ((420, 84), (420, 166), (420, 248), (420, 330), (420, 412), (420, 494)),
            "holi": ((698, 116), (790, 224), (690, 403), (785, 530)),
            "birthday": HOME_BIRTHDAY_SMALL_BALLOON_POINTS,
            "halloween": ((710, 84), (790, 162), (700, 248), (790, 340), (710, 454), (790, 535)),
            "earth_day": ((785, 105), (700, 188), (785, 275), (700, 475), (785, 560)),
            "back_to_school": ((785, 110), (700, 208), (785, 307), (700, 480), (785, 565)),
            "pi_day": ((700, 112), (785, 220), (700, 340), (785, 470)),
            "st_patricks_day": ((780, 105), (700, 195), (785, 292), (700, 395), (785, 500)),
            "diwali": ((570, 592), (628, 592), (686, 592), (744, 592), (802, 592)),
            "lunar_new_year": ((690, 115), (755, 115), (820, 115), (722, 210), (790, 210)),
            "independence_day": ((790, 100), (720, 166), (790, 232), (720, 298), (790, 364)),
            "easter": ((670, 568), (730, 568), (790, 568), (700, 495), (770, 495)),
        }
        if "christmas" in themes:
            light_colors = (
                (255, 74, 74),
                (255, 210, 72),
                (91, 220, 137),
                (104, 184, 255),
                (255, 126, 220),
            )
            light_points = christmas_light_positions()
            pygame.draw.lines(surface, (28, 48, 65), False, light_points, 4)
            pygame.draw.lines(surface, (128, 158, 171), False, light_points, 2)
            for index, (x, y) in enumerate(light_points):
                light_is_on = (
                    christmas_lights_on
                    if isinstance(christmas_lights_on, bool)
                    else index in christmas_lights_on
                )
                bulb_color = (
                    light_colors[index % len(light_colors)]
                    if light_is_on
                    else (64, 70, 78)
                )
                pygame.draw.line(surface, (52, 72, 81), (x, y), (x, y + 6), 2)
                pygame.draw.ellipse(
                    surface,
                    (35, 44, 54),
                    pygame.Rect(x - 9, y + 5, 18, 23),
                )
                pygame.draw.ellipse(
                    surface,
                    bulb_color,
                    pygame.Rect(x - 6, y + 6, 12, 17),
                )
                if light_is_on:
                    pygame.draw.ellipse(
                        surface,
                        (255, 255, 240),
                        pygame.Rect(x - 3, y + 8, 4, 6),
                    )

        for theme in themes:
            if theme == "thanksgiving":
                garland_points = []
                for y in range(84, 520, 12):
                    x = 420 + round(18 * math.sin(y / 34))
                    garland_points.append((x, y))
                pygame.draw.lines(surface, (112, 73, 42), False, garland_points, 5)
                leaf_colors = ((207, 87, 43), (224, 153, 49), (156, 63, 47), (235, 190, 83))
                for index, (x, y) in enumerate(garland_points[::3]):
                    color = leaf_colors[index % len(leaf_colors)]
                    pygame.draw.ellipse(surface, color, (x - 18, y - 10, 20, 12))
                    pygame.draw.ellipse(surface, color, (x + 1, y - 2, 20, 12))
                turkey_surface = pygame.Surface((80, 80), pygame.SRCALPHA)
                draw_turkey_sprite(turkey_surface, 40, 40, facing=-1)
                turkey_surface = pygame.transform.scale(turkey_surface, (160, 160))
                surface.blit(turkey_surface, (WIDTH - 165, HEIGHT - 170))
                if turkey_speech_visible:
                    speech_tail = ((720, 461), (756, 461), (744, 500))
                    pygame.draw.polygon(surface, (255, 246, 220), speech_tail)
                    pygame.draw.lines(
                        surface,
                        (95, 55, 35),
                        False,
                        (speech_tail[0], speech_tail[2], speech_tail[1]),
                        2,
                    )
                    pygame.draw.rect(
                        surface,
                        (255, 246, 220),
                        HOME_TURKEY_SPEECH_RECT,
                        border_radius=10,
                    )
                    pygame.draw.rect(
                        surface,
                        (95, 55, 35),
                        HOME_TURKEY_SPEECH_RECT,
                        2,
                        border_radius=10,
                    )
                    speech = FONT.render("please don't eat me!", True, (70, 45, 34))
                    surface.blit(speech, speech.get_rect(center=HOME_TURKEY_SPEECH_RECT.center))
            elif theme == "holi":
                powder_colors = ((255, 70, 145), (255, 195, 55), (65, 210, 170), (135, 105, 255))
                for burst_index, center in enumerate(((685, 120), (790, 267), (690, 428), (790, 530))):
                    cx, cy = center
                    for dot_index in range(28):
                        angle = dot_index * math.tau / 28
                        radius = 14 + (dot_index % 4) * 7
                        dot = (round(cx + math.cos(angle) * radius), round(cy + math.sin(angle) * radius))
                        pygame.draw.circle(
                            surface,
                            powder_colors[(dot_index + burst_index) % len(powder_colors)],
                            dot,
                            3 + dot_index % 4,
                        )
            elif theme == "birthday":
                balloon_colors = ((244, 79, 112), (76, 174, 231), (255, 190, 63), (162, 107, 218))
                for index, (x, y) in enumerate(HOME_BIRTHDAY_BALLOON_POINTS):
                    if (
                        birthday_balloons_visible is not None
                        and index not in birthday_balloons_visible
                    ):
                        continue
                    color = balloon_colors[index % len(balloon_colors)]
                    pygame.draw.line(surface, (215, 205, 190), (x, y + 19), (x - 16 + index * 6, y + 92), 2)
                    pygame.draw.ellipse(surface, color, (x - 17, y - 23, 34, 45))
                    pygame.draw.ellipse(surface, (255, 235, 215), (x - 9, y - 16, 7, 12))
                    pygame.draw.polygon(surface, color, ((x - 4, y + 20), (x + 4, y + 20), (x, y + 27)))
                pygame.draw.lines(surface, (244, 212, 125), False, ((640, 185), (690, 205), (740, 183), (790, 205), (825, 188)), 3)
                for index, time_left in (birthday_balloon_pop_animations or {}).items():
                    is_small_balloon = index >= len(HOME_BIRTHDAY_BALLOON_POINTS)
                    if is_small_balloon:
                        x, y = HOME_BIRTHDAY_SMALL_BALLOON_POINTS[
                            index - len(HOME_BIRTHDAY_BALLOON_POINTS)
                        ]
                    else:
                        x, y = HOME_BIRTHDAY_BALLOON_POINTS[index]
                    progress = clamp(
                        1 - time_left / HOME_BIRTHDAY_BALLOON_POP_DURATION,
                        0,
                        1,
                    )
                    burst_color = (
                        (245, 83, 115)
                        if is_small_balloon
                        else balloon_colors[index % len(balloon_colors)]
                    )
                    burst_radius = 14 if is_small_balloon else 22
                    ring_radius = round(4 + burst_radius * progress)
                    pygame.draw.circle(
                        surface,
                        (255, 245, 220),
                        (x, y),
                        ring_radius,
                        2,
                    )
                    for shard_index in range(8):
                        angle = shard_index * math.tau / 8
                        distance = round(progress * (18 if is_small_balloon else 28))
                        shard_x = round(x + math.cos(angle) * distance)
                        shard_y = round(y + math.sin(angle) * distance)
                        pygame.draw.line(
                            surface,
                            burst_color,
                            (x, y),
                            (shard_x, shard_y),
                            2,
                        )
                        pygame.draw.circle(
                            surface,
                            burst_color if shard_index % 2 == 0 else (255, 245, 220),
                            (shard_x, shard_y),
                            max(1, round(4 * (1 - progress))),
                        )
            elif theme == "halloween":
                for index, (x, y) in enumerate(((710, 128), (790, 252), (710, 382), (790, 512))):
                    pumpkin_color = (239, 112 + index * 8, 33)
                    pygame.draw.ellipse(surface, (63, 38, 42), (x - 27, y - 19, 54, 43))
                    for rib_x in (-17, -7, 7, 17):
                        pygame.draw.ellipse(surface, pumpkin_color, (x + rib_x - 8, y - 17, 18, 38))
                    pygame.draw.line(surface, (81, 144, 60), (x, y - 17), (x + 4, y - 27), 6)
                    pygame.draw.polygon(surface, (45, 28, 35), ((x - 17, y - 3), (x - 7, y + 1), (x - 14, y + 8)))
                    pygame.draw.polygon(surface, (45, 28, 35), ((x + 17, y - 3), (x + 7, y + 1), (x + 14, y + 8)))
                    pygame.draw.polygon(surface, (45, 28, 35), ((x - 11, y + 14), (x, y + 8), (x + 11, y + 14)))
            elif theme == "earth_day":
                pygame.draw.ellipse(surface, (35, 92, 48), (688, 514, 116, 22))
                pygame.draw.rect(surface, (111, 73, 43), (740, 415, 19, 104), border_radius=8)
                for cx, cy, radius, color in (
                    (748, 397, 48, (54, 139, 69)),
                    (711, 421, 35, (68, 160, 74)),
                    (781, 427, 37, (79, 174, 78)),
                    (742, 366, 34, (85, 186, 83)),
                ):
                    pygame.draw.circle(surface, color, (cx, cy), radius)
                pygame.draw.circle(surface, (246, 202, 89), (692, 348), 22)
                pygame.draw.circle(surface, (255, 223, 125), (692, 348), 15)
            elif theme == "back_to_school":
                pygame.draw.polygon(surface, (84, 110, 150), ((660, 474), (750, 448), (817, 478), (727, 507)))
                pygame.draw.polygon(surface, (232, 237, 245), ((665, 469), (727, 488), (727, 528), (665, 507)))
                pygame.draw.polygon(surface, (250, 247, 232), ((727, 488), (812, 464), (812, 504), (727, 528)))
                pygame.draw.line(surface, (117, 132, 155), (727, 488), (727, 528), 3)
                for line_y in (485, 496, 507):
                    pygame.draw.line(surface, (147, 161, 181), (674, line_y), (713, line_y + 12), 2)
                    pygame.draw.line(surface, (147, 161, 181), (740, line_y + 9), (797, line_y - 7), 2)
                pygame.draw.line(surface, (220, 95, 78), (802, 535), (748, 444), 8)
                pygame.draw.polygon(surface, (238, 210, 154), ((748, 444), (740, 429), (756, 440)))
            elif theme == "pi_day":
                pygame.draw.circle(surface, (119, 70, 43), (744, 470), 53)
                pygame.draw.circle(surface, (220, 159, 83), (744, 470), 46)
                pygame.draw.circle(surface, (249, 218, 160), (744, 470), 37)
                pygame.draw.circle(surface, (197, 119, 58), (744, 470), 29)
                pygame.draw.line(surface, (245, 220, 176), (744, 470), (787, 470), 4)
                pygame.draw.line(surface, (245, 220, 176), (744, 470), (723, 433), 4)
                pygame.draw.line(surface, (245, 220, 176), (744, 470), (723, 507), 4)
                pi_mark = BACKSTORY_TITLE_FONT.render("π", True, (255, 240, 197))
                surface.blit(pi_mark, pi_mark.get_rect(center=(744, 470)))
            elif theme == "st_patricks_day":
                pygame.draw.ellipse(surface, (25, 82, 44), (704, 470, 120, 35))
                pygame.draw.rect(surface, (35, 132, 64), (738, 390, 58, 76), border_radius=10)
                pygame.draw.rect(surface, (19, 68, 38), (738, 390, 58, 76), 4, border_radius=10)
                pygame.draw.rect(surface, (228, 185, 71), (731, 445, 72, 13))
                pygame.draw.rect(surface, (240, 210, 115), (755, 445, 22, 13), 3)
                pygame.draw.ellipse(surface, (35, 132, 64), (722, 375, 90, 35))
                pygame.draw.ellipse(surface, (19, 68, 38), (722, 375, 90, 35), 4)
                for cx, cy in ((690, 420), (815, 355), (690, 520), (812, 540)):
                    for dx, dy in ((0, -10), (-10, 0), (10, 0), (0, 10)):
                        pygame.draw.circle(surface, (91, 183, 83), (cx + dx, cy + dy), 9)
                    pygame.draw.circle(surface, (235, 206, 117), (cx, cy), 4)
            elif theme == "diwali":
                for index, x in enumerate((570, 625, 680, 735, 790)):
                    y = 588 - (index % 2) * 10
                    pygame.draw.line(surface, (116, 74, 42), (x, 552), (x, y - 6), 2)
                    pygame.draw.ellipse(surface, (204, 105, 40), (x - 22, y - 8, 44, 22))
                    pygame.draw.arc(surface, (255, 205, 105), (x - 22, y - 17, 44, 29), math.pi, math.tau, 3)
                    pygame.draw.polygon(surface, (255, 228, 123), ((x, y - 39), (x - 10, y - 8), (x + 10, y - 8)))
                    pygame.draw.polygon(surface, (255, 248, 204), ((x, y - 29), (x - 4, y - 9), (x + 4, y - 9)))
                pygame.draw.lines(surface, (235, 178, 80), False, ((540, 550), (650, 525), (760, 550), (820, 530)), 3)
            elif theme == "lunar_new_year":
                pygame.draw.lines(surface, (105, 51, 42), False, ((665, 80), (710, 114), (758, 82), (805, 114), (835, 92)), 4)
                for index, (x, y) in enumerate(((690, 125), (750, 148), (810, 127))):
                    pygame.draw.line(surface, (111, 69, 45), (x, y - 10), (x, y - 51), 3)
                    pygame.draw.ellipse(surface, (143, 28, 37), (x - 24, y - 8, 48, 62))
                    pygame.draw.ellipse(surface, (199, 48, 49), (x - 18, y - 3, 36, 51))
                    pygame.draw.arc(surface, (246, 197, 93), (x - 18, y + 3, 36, 35), 0, math.tau, 2)
                    pygame.draw.rect(surface, (248, 203, 101), (x - 7, y + 12, 14, 14), border_radius=4)
                    pygame.draw.line(surface, (248, 203, 101), (x, y + 54), (x, y + 75), 3)
                    pygame.draw.circle(surface, (248, 203, 101), (x, y + 77), 4)
            elif theme == "independence_day":
                pygame.draw.line(surface, (235, 235, 230), (720, 390), (720, 530), 7)
                pygame.draw.polygon(surface, (190, 48, 57), ((724, 394), (824, 412), (724, 430)))
                pygame.draw.polygon(surface, (240, 240, 230), ((724, 405), (808, 420), (724, 437)))
                pygame.draw.polygon(surface, (55, 80, 145), ((724, 394), (764, 401), (764, 419), (724, 412)))
                for star_x, star_y in ((734, 402), (750, 407), (734, 414), (750, 415)):
                    pygame.draw.circle(surface, (255, 255, 240), (star_x, star_y), 2)
                for cx, cy, radius, color in (
                    (680, 140, 27, (255, 210, 88)),
                    (790, 280, 34, (247, 95, 90)),
                    (690, 330, 22, (122, 184, 255)),
                    (800, 470, 28, (255, 210, 88)),
                ):
                    for ray in range(12):
                        angle = ray * math.tau / 12
                        pygame.draw.line(
                            surface,
                            color,
                            (round(cx + math.cos(angle) * (radius * 0.4)), round(cy + math.sin(angle) * (radius * 0.4))),
                            (round(cx + math.cos(angle) * radius), round(cy + math.sin(angle) * radius)),
                            3,
                        )
                    pygame.draw.circle(surface, color, (cx, cy), 5)
            elif theme == "easter":
                pygame.draw.arc(surface, (95, 139, 71), (650, 435, 175, 140), math.pi, math.tau, 8)
                for index, (x, y, color) in enumerate((
                    (668, 548, (239, 159, 189)),
                    (712, 535, (117, 184, 226)),
                    (760, 548, (246, 207, 104)),
                    (802, 535, (170, 135, 211)),
                )):
                    pygame.draw.ellipse(surface, (84, 105, 76), (x - 17, y + 17, 34, 9))
                    pygame.draw.ellipse(surface, color, (x - 15, y - 22, 30, 42))
                    pygame.draw.arc(surface, (250, 241, 220), (x - 11, y - 13, 22, 12), 0, math.pi, 3)
                    pygame.draw.arc(surface, (250, 241, 220), (x - 11, y - 2, 22, 12), math.pi, math.tau, 3)
                    pygame.draw.circle(surface, (255, 247, 220), (x - 5, y - 10), 3)
        decorations = [
            (theme, index, center)
            for theme in themes
            for index, center in enumerate(decoration_layouts.get(theme, ()))
        ]
        for theme, decoration_index, (center_x, center_y) in decorations:
            if (
                theme == "birthday"
                and birthday_balloons_visible is not None
                and len(HOME_BIRTHDAY_BALLOON_POINTS) + decoration_index
                not in birthday_balloons_visible
            ):
                continue
            if theme == "christmas":
                for angle in (0, math.pi / 3, 2 * math.pi / 3):
                    dx = math.cos(angle) * 16
                    dy = math.sin(angle) * 16
                    pygame.draw.line(
                        surface,
                        (215, 240, 255),
                        (round(center_x - dx), round(center_y - dy)),
                        (round(center_x + dx), round(center_y + dy)),
                        4,
                    )
                pygame.draw.circle(surface, (145, 210, 245), (center_x, center_y), 6)
            elif theme == "thanksgiving":
                leaf = [
                    (center_x, center_y - 13),
                    (center_x + 10, center_y - 5),
                    (center_x + 7, center_y + 7),
                    (center_x, center_y + 11),
                    (center_x - 8, center_y + 6),
                    (center_x - 10, center_y - 5),
                ]
                pygame.draw.polygon(surface, (210, 103, 39), leaf)
                pygame.draw.line(
                    surface, (245, 180, 75), (center_x, center_y - 9), (center_x, center_y + 10), 2
                )
            elif theme == "holi":
                colors = (
                    (255, 75, 145),
                    (255, 195, 55),
                    (70, 210, 170),
                    (135, 105, 255),
                    (255, 110, 75),
                    (95, 175, 255),
                )
                for index, color in enumerate(colors):
                    angle = index * math.tau / len(colors)
                    petal = (
                        round(center_x + math.cos(angle) * 13),
                        round(center_y + math.sin(angle) * 13),
                    )
                    pygame.draw.circle(surface, color, petal, 9)
                pygame.draw.circle(surface, (255, 245, 220), (center_x, center_y), 5)
            elif theme == "birthday":
                pygame.draw.ellipse(surface, (245, 83, 115), (center_x - 8, center_y - 12, 16, 20))
                pygame.draw.polygon(
                    surface,
                    (245, 83, 115),
                    ((center_x - 3, center_y + 7), (center_x + 3, center_y + 7), (center_x, center_y + 12)),
                )
                pygame.draw.line(surface, (245, 235, 205), (center_x, center_y + 11), (center_x + 4, center_y + 19), 1)
            elif theme == "halloween":
                pygame.draw.ellipse(surface, (231, 105, 28), (center_x - 12, center_y - 9, 24, 19))
                pygame.draw.line(surface, (89, 143, 57), (center_x, center_y - 10), (center_x + 2, center_y - 15), 4)
                pygame.draw.circle(surface, (45, 28, 35), (center_x - 5, center_y - 1), 2)
                pygame.draw.circle(surface, (45, 28, 35), (center_x + 5, center_y - 1), 2)
                pygame.draw.line(surface, (45, 28, 35), (center_x - 4, center_y + 5), (center_x + 4, center_y + 5), 2)
            elif theme == "earth_day":
                pygame.draw.line(surface, (102, 75, 47), (center_x, center_y + 13), (center_x, center_y - 11), 3)
                pygame.draw.ellipse(surface, (88, 177, 82), (center_x - 12, center_y - 10, 12, 8))
                pygame.draw.ellipse(surface, (105, 198, 93), (center_x + 1, center_y - 5, 12, 8))
                pygame.draw.circle(surface, (225, 195, 88), (center_x, center_y - 13), 4)
            elif theme == "back_to_school":
                pygame.draw.polygon(
                    surface,
                    (207, 220, 244),
                    ((center_x - 13, center_y - 8), (center_x - 2, center_y - 5),
                     (center_x - 2, center_y + 10), (center_x - 13, center_y + 7)),
                )
                pygame.draw.polygon(
                    surface,
                    (235, 240, 250),
                    ((center_x + 13, center_y - 8), (center_x + 2, center_y - 5),
                     (center_x + 2, center_y + 10), (center_x + 13, center_y + 7)),
                )
                pygame.draw.line(surface, (93, 112, 145), (center_x, center_y - 5), (center_x, center_y + 10), 2)
            elif theme == "pi_day":
                pygame.draw.line(surface, (180, 225, 240), (center_x - 10, center_y - 9), (center_x + 10, center_y - 9), 3)
                pygame.draw.line(surface, (180, 225, 240), (center_x - 6, center_y - 9), (center_x - 6, center_y + 9), 3)
                pygame.draw.line(surface, (180, 225, 240), (center_x + 6, center_y - 9), (center_x + 6, center_y + 9), 3)
            elif theme == "st_patricks_day":
                for dx, dy in ((0, -7), (-7, 0), (7, 0), (0, 7)):
                    pygame.draw.circle(surface, (102, 190, 83), (center_x + dx, center_y + dy), 5)
                pygame.draw.line(surface, (102, 190, 83), (center_x + 1, center_y + 7), (center_x + 7, center_y + 15), 3)
            elif theme == "diwali":
                pygame.draw.ellipse(surface, (229, 153, 57), (center_x - 13, center_y - 2, 26, 13))
                pygame.draw.arc(surface, (255, 205, 103), (center_x - 13, center_y - 7, 26, 20), math.pi, math.tau, 2)
                pygame.draw.polygon(
                    surface,
                    (255, 221, 110),
                    ((center_x, center_y - 17), (center_x - 5, center_y - 3), (center_x + 5, center_y - 3)),
                )
            elif theme == "lunar_new_year":
                pygame.draw.rect(surface, (194, 44, 49), (center_x - 9, center_y - 12, 18, 24), border_radius=5)
                pygame.draw.line(surface, (248, 202, 97), (center_x - 8, center_y - 4), (center_x + 8, center_y - 4), 2)
                pygame.draw.line(surface, (248, 202, 97), (center_x - 8, center_y + 4), (center_x + 8, center_y + 4), 2)
                pygame.draw.line(surface, (248, 202, 97), (center_x, center_y + 12), (center_x, center_y + 17), 2)
            elif theme == "independence_day":
                pygame.draw.line(surface, (235, 235, 230), (center_x - 10, center_y - 13), (center_x - 10, center_y + 13), 2)
                for stripe in range(3):
                    pygame.draw.rect(
                        surface,
                        (190, 48, 57) if stripe % 2 == 0 else (240, 240, 230),
                        (center_x - 8, center_y - 11 + stripe * 7, 18, 7),
                    )
                pygame.draw.rect(surface, (55, 80, 145), (center_x - 8, center_y - 11, 8, 11))
            elif theme == "easter":
                pygame.draw.ellipse(surface, (238, 193, 224), (center_x - 9, center_y - 13, 18, 26))
                pygame.draw.arc(surface, (125, 185, 225), (center_x - 8, center_y - 6, 16, 9), 0, math.pi, 2)
                pygame.draw.arc(surface, (245, 218, 112), (center_x - 8, center_y + 1, 16, 9), math.pi, math.tau, 2)
        for theme, center, color, time_left in seasonal_click_animations or ():
            if theme not in themes:
                continue
            progress = clamp(
                1 - time_left / HOME_SEASONAL_CLICK_ANIMATION_DURATION,
                0,
                1,
            )
            draw_home_seasonal_click_animation(surface, theme, center, color, progress)

    def draw_placement_preview(self, surface, mouse_pos):
        if self.game_over:
            return False

        grid_x = clamp(round(mouse_pos[0] / GRID_SIZE) * GRID_SIZE, GRID_SIZE // 2, WIDTH - GRID_SIZE // 2)
        grid_y = clamp(round(mouse_pos[1] / GRID_SIZE) * GRID_SIZE, GRID_SIZE // 2, HEIGHT - GRID_SIZE // 2)
        selected = self.selected_tower
        if selected == "mine":
            valid = self.is_tower_unlocked(selected) and self.can_afford_cash(MINE_COST) and self.can_place_mine(grid_x, grid_y)
        elif selected == "walker":
            valid = self.is_tower_unlocked(selected) and self.can_afford_cash(WALKER_COST) and self.can_place_mine(grid_x, grid_y)
        elif selected == "gunner":
            valid = self.is_tower_unlocked(selected) and self.can_afford_cash(TOWER_TYPES[selected]["cost"]) and self.can_place_mine(grid_x, grid_y)
        elif selected in TOWER_TYPES and TOWER_TYPES[selected].get("win_cost"):
            valid = self.can_buy_win_tower(selected) and self.can_place(grid_x, grid_y)
        elif selected in TOWER_TYPES:
            valid = (
                self.is_tower_unlocked(selected)
                and self.can_afford_cash(TOWER_TYPES[selected]["cost"])
                and self.can_place(grid_x, grid_y)
            )
        else:
            return False

        preview = pygame.Surface((64, 64), pygame.SRCALPHA)
        preview_center = (32, 32)
        if selected == "mine":
            Mine(*preview_center).draw(preview)
        elif selected == "walker":
            Walker(*preview_center, self.path_points).draw(preview)
        else:
            Tower(*preview_center, selected).draw(preview, show_range=False)
        preview.set_alpha(135 if valid else 170)
        surface.blit(preview, (grid_x - 32, grid_y - 32))

        outline_color = (100, 245, 165) if valid else (255, 90, 90)
        pygame.draw.rect(surface, outline_color, (grid_x - 20, grid_y - 20, GRID_SIZE, GRID_SIZE), 2)
        return valid

    def draw(self, surface):
        surface.fill(self.background_color)
        self.draw_grid(surface)
        self.draw_paint_dash_decorations(surface)
        if self.map_name == "Roundabout":
            self.draw_roundabout_base(surface)
        self.draw_path(surface)
        if self.map_name == "Spiral":
            self.draw_grass_texture(surface)
        elif self.map_name in SEASONAL_MAPS:
            self.draw_present_boxes(surface)

        for tower in self.towers:
            tower.draw(surface)

        for lamp in self.diwali_lamps:
            lamp.draw(surface)

        for mine in self.mines:
            mine.draw(surface)

        for walker in self.walkers:
            walker.draw(surface)

        for projectile in self.projectiles:
            projectile.draw(surface)

        for explosion in self.explosions:
            explosion.draw(surface)

        for firework in self.boom_boom_fireworks:
            firework.draw(surface)

        for enemy in self.enemies:
            enemy.draw(surface)

        if self.turkey is not None:
            self.turkey.draw(surface)

        for coin_burst in self.leprechaun_coin_bursts:
            coin_burst.draw(surface)
        if self.leprechaun is not None:
            self.leprechaun.draw(surface)

        for egg in self.easter_eggs:
            egg.draw(surface)
        if self.easter_bunny is not None:
            self.easter_bunny.draw(surface)

        for fish in self.pi_day_fish:
            fish.draw(surface)

        if self.paint_dash is not None:
            self.paint_dash.draw(surface)

        if self.map_name == "Spiral":
            self.draw_grass_texture(surface)

        self.draw_developer_stickman(surface)
        self.draw_placement_preview(surface, pygame.mouse.get_pos())
        if self.pumpkin_spotlights is not None:
            self.pumpkin_spotlights.draw(surface)

        tower_info = TOWER_TYPES.get(self.selected_tower)
        if self.selected_tower == "mine":
            selected_label = "Hidden" if not self.is_tower_unlocked("mine") else f"Mine (${MINE_COST})"
        elif self.selected_tower == "walker":
            selected_label = "Hidden" if not self.is_tower_unlocked("walker") else f"Walker (${WALKER_COST})"
        elif self.selected_tower in TOWER_TYPES:
            if "win_cost" in tower_info:
                selected_label = f"{tower_info['name']} ({tower_info['win_cost']} win)"
            elif self.selected_tower == "mine_tower":
                selected_label = f"Mine Tower (${TOWER_TYPES[self.selected_tower]['cost']})"
            else:
                selected_label = "Hidden" if not self.is_tower_unlocked(self.selected_tower) else f"{tower_info['name']} (${tower_info['cost']})"
        else:
            selected_label = "Unknown"
        status = [
            f"Money: {'INFINITE' if self.insta_cash else self.money}",
            f"Win coins: {'INFINITE' if self.insta_cash else self.win_coins}{' (sandbox run)' if self.sandbox else ''}",
            f"Lives: {self.lives}",
            f"Wave: {min(self.wave_index + 1, len(WAVES))}/{len(WAVES)}",
            f"Selected: {selected_label}",
            "Tower directory: press T",
            "Sandbox mode" if self.sandbox else "Basic unlocked. New towers unlock by wave.",
            "Click tower to upgrade (+$80)",
        ]
        if self.developer_mode:
            developer_text = FONT.render("DEVELOPER MODE", True, (255, 220, 110))
            surface.blit(developer_text, (20, 12))
        for i, line in enumerate(status):
            text = FONT.render(line, True, (240, 240, 240))
            surface.blit(text, (WIDTH - 20 - text.get_width(), 12 + i * 20))

        button_color = (70, 130, 190) if self.wave_index + 1 < len(WAVES) else (90, 90, 90)
        border_color = (170, 210, 255) if self.wave_index + 1 < len(WAVES) else (130, 130, 130)
        pygame.draw.rect(surface, button_color, self.wave_button_rect, border_radius=8)
        pygame.draw.rect(surface, border_color, self.wave_button_rect, 2, border_radius=8)
        if self.wave_index + 1 < len(WAVES):
            button_label = f"Send Wave {self.wave_index + 2}"
        else:
            button_label = "No more waves"
        button_text = FONT.render(button_label, True, (255, 255, 255))
        surface.blit(
            button_text,
            (
                self.wave_button_rect.x + (self.wave_button_rect.width - button_text.get_width()) // 2,
                self.wave_button_rect.y + (self.wave_button_rect.height - button_text.get_height()) // 2,
            ),
        )
        if self.wave_index + 1 < len(WAVES):
            hint_text = FONT.render("Click to launch the next wave", True, (200, 230, 255))
            surface.blit(hint_text, (self.wave_button_rect.x + 10, self.wave_button_rect.y + self.wave_button_rect.height + 8))

        if self.game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            surface.blit(overlay, (0, 0))
            if self.victory:
                message = "VICTORY! All waves defeated."
            else:
                message = "GAME OVER! You have been overwhelmed."
            msg_surface = FONT.render(message, True, (255, 255, 255))
            surface.blit(msg_surface, (WIDTH // 2 - msg_surface.get_width() // 2, HEIGHT // 2 - 10))
            restart_surface = FONT.render("Press R to restart.", True, (255, 255, 255))
            surface.blit(restart_surface, (WIDTH // 2 - restart_surface.get_width() // 2, HEIGHT // 2 + 20))
            pygame.draw.rect(surface, (65, 125, 90), HOME_BUTTON_RECT, border_radius=6)
            pygame.draw.rect(surface, (165, 220, 175), HOME_BUTTON_RECT, 2, border_radius=6)
            home_label = FONT.render("Return to Home", True, (255, 255, 255))
            surface.blit(home_label, home_label.get_rect(center=HOME_BUTTON_RECT.center))


def draw_achievement_icon_art(surface, achievement_id, center, elapsed_seconds):
    center_x, center_y = center
    if achievement_id == "developer_mode":
        arm_swing = round(math.sin(elapsed_seconds * 4.2) * 4)
        pygame.draw.rect(surface, (45, 55, 65), (center_x - 10, center_y - 13, 20, 5))
        pygame.draw.rect(surface, (210, 75, 65), (center_x - 7, center_y - 19, 14, 7))
        pygame.draw.circle(surface, (245, 205, 155), (center_x, center_y - 3), 6)
        pygame.draw.line(surface, (240, 240, 240), (center_x, center_y + 3), (center_x, center_y + 13), 3)
        pygame.draw.line(surface, (240, 240, 240), (center_x, center_y + 6), (center_x - 8, center_y + 11 - arm_swing), 3)
        pygame.draw.line(surface, (240, 240, 240), (center_x, center_y + 6), (center_x + 8, center_y + 11 + arm_swing), 3)
    elif achievement_id == "first_wave":
        flag_wave = round(math.sin(elapsed_seconds * 4.5) * 3)
        pygame.draw.line(surface, (225, 225, 220), (center_x - 8, center_y - 14), (center_x - 8, center_y + 14), 3)
        pygame.draw.polygon(surface, (80, 205, 125), [(center_x - 6, center_y - 13), (center_x + 11, center_y - 8 + flag_wave), (center_x - 6, center_y - 2)])
        pygame.draw.circle(surface, (255, 220, 90), (center_x + 1, center_y - 8 + flag_wave), 2)
    elif achievement_id == "the_beginning":
        spark_x = center_x + round(math.sin(elapsed_seconds * 4.0) * 4)
        for offset in (-10, 0, 10):
            pygame.draw.line(surface, (255, 220, 115), (center_x + offset, center_y - 14), (center_x + offset, center_y - 10), 2)
        pygame.draw.circle(surface, (255, 195, 70), (center_x, center_y), 8)
        pygame.draw.rect(surface, (57, 105, 77), (center_x - 10, center_y + 2, 20, 10))
        pygame.draw.line(surface, (235, 240, 215), (center_x - 12, center_y + 3), (center_x + 12, center_y + 3), 2)
        pygame.draw.circle(surface, (255, 245, 170), (spark_x, center_y - 13), 2)
    elif achievement_id == "code_rain":
        glyph_streams = ("アイウ0", "カキク1", "サシスA")
        fall_step = int(elapsed_seconds * 14)
        for column, glyph_stream in enumerate(glyph_streams):
            head_y = center_y - 16 + (fall_step * 2 + column * 11) % 36
            x = center_x - 14 + column * 13
            for trail in range(4):
                glyph_y = head_y - trail * 8
                while glyph_y < center_y - 16:
                    glyph_y += 36
                if glyph_y > center_y + 16:
                    continue
                glyph_index = (fall_step // 2 + column + trail) % len(glyph_stream)
                color = (170, 255, 190) if trail == 0 else (90, 235 - trail * 30, 130)
                glyph = MATRIX_RAIN_FONT.render(glyph_stream[glyph_index], True, color)
                surface.blit(glyph, (x, glyph_y))
    elif achievement_id == "bullet_time":
        hand_angle = -math.pi / 2 + elapsed_seconds * 1.8
        hand_tip = (center_x + round(math.cos(hand_angle) * 9), center_y + round(math.sin(hand_angle) * 9))
        pygame.draw.circle(surface, (100, 235, 160), center, 12, 2)
        pygame.draw.line(surface, (245, 245, 225), center, hand_tip, 3)
        pygame.draw.circle(surface, (255, 215, 90), hand_tip, 3)
        pygame.draw.line(surface, (80, 215, 140), (center_x - 14, center_y - 8), (center_x - 10, center_y - 8), 2)
        pygame.draw.line(surface, (80, 215, 140), (center_x - 14, center_y), (center_x - 10, center_y), 2)
    elif achievement_id == "matrix_dodge":
        dodge = round(math.sin(elapsed_seconds * 4.0) * 4)
        pygame.draw.line(surface, (80, 245, 145), (center_x - 15, center_y - 10), (center_x - 3, center_y - 10), 2)
        pygame.draw.line(surface, (80, 245, 145), (center_x - 15, center_y), (center_x - 7, center_y), 2)
        pygame.draw.circle(surface, (240, 245, 225), (center_x + 5 + dodge, center_y - 8), 4)
        pygame.draw.line(surface, (240, 245, 225), (center_x + 3 + dodge, center_y - 3), (center_x - 4 + dodge, center_y + 5), 3)
        pygame.draw.line(surface, (240, 245, 225), (center_x + dodge, center_y), (center_x + 10 + dodge, center_y + 4), 2)
        pygame.draw.line(surface, (240, 245, 225), (center_x - 3 + dodge, center_y + 4), (center_x - 9 + dodge, center_y + 11), 2)
        pygame.draw.line(surface, (240, 245, 225), (center_x - 3 + dodge, center_y + 4), (center_x + 3 + dodge, center_y + 12), 2)
    elif achievement_id == "exit_construct":
        door_open = round((math.sin(elapsed_seconds * 2.0) + 1) * 3)
        pygame.draw.rect(surface, (80, 235, 145), (center_x - 10, center_y - 14, 20, 28), 2)
        pygame.draw.polygon(surface, (190, 255, 215), [(center_x - 4, center_y - 8), (center_x + 4 - door_open, center_y - 6), (center_x + 4 - door_open, center_y + 14), (center_x - 4, center_y + 14)])
        pygame.draw.circle(surface, (255, 225, 100), (center_x + 1 - door_open, center_y + 3), 1)
        pygame.draw.line(surface, (255, 225, 100), (center_x + 4, center_y + 3), (center_x + 8, center_y + 3), 2)
        pygame.draw.polygon(surface, (255, 225, 100), [(center_x + 8, center_y), (center_x + 12, center_y + 3), (center_x + 8, center_y + 6)])
    elif achievement_id == "wave_six":
        ribbon_wave = round(math.sin(elapsed_seconds * 3.5) * 3)
        pygame.draw.polygon(surface, (90, 165, 240), [(center_x - 10, center_y - 12 + ribbon_wave), (center_x - 3, center_y - 8), (center_x - 6, center_y + 3), (center_x - 11, center_y - 2 + ribbon_wave)])
        pygame.draw.polygon(surface, (90, 165, 240), [(center_x + 10, center_y - 12 - ribbon_wave), (center_x + 3, center_y - 8), (center_x + 6, center_y + 3), (center_x + 11, center_y - 2 - ribbon_wave)])
        pygame.draw.circle(surface, (255, 205, 70), center, 10)
        pygame.draw.circle(surface, (255, 240, 170), center, 7, 2)
        number = FONT.render("6", True, (90, 65, 30))
        surface.blit(number, (center_x - number.get_width() // 2, center_y - number.get_height() // 2))
    elif achievement_id == "spiral_map":
        points = []
        for step in range(48):
            angle = step * math.tau / 24 + elapsed_seconds * 1.5
            radius = 1 + step * 0.25
            points.append((round(center_x + math.cos(angle) * radius), round(center_y + math.sin(angle) * radius)))
        pygame.draw.lines(surface, (100, 225, 145), False, points, 3)
        pygame.draw.circle(surface, (245, 220, 115), points[-1], 3)
    elif achievement_id == "first_costume":
        fabric_wave = round(math.sin(elapsed_seconds * 4.0) * 2)
        pygame.draw.polygon(surface, (110, 190, 245), [(center_x - 8, center_y - 8), (center_x - 14, center_y - 2), (center_x - 10, center_y + 3), (center_x - 7, center_y + 1), (center_x - 7, center_y + 13), (center_x + 7, center_y + 13), (center_x + 7, center_y + 1), (center_x + 10, center_y + 3), (center_x + 14, center_y - 2), (center_x + 8, center_y - 8 + fabric_wave)])
        pygame.draw.circle(surface, (255, 225, 100), (center_x, center_y - 3 + fabric_wave), 2)
        pygame.draw.circle(surface, (255, 225, 100), (center_x, center_y + 4 + fabric_wave), 2)
    elif achievement_id == "slaver":
        chain_rattle = round(math.sin(elapsed_seconds * 4.0) * 2)
        pygame.draw.rect(surface, (48, 58, 66), (center_x - 10, center_y + 7, 20, 11))
        pygame.draw.polygon(surface, (110, 125, 125), [
            (center_x - 9, center_y + 7),
            (center_x - 9, center_y - 8),
            (center_x - 5, center_y - 8),
            (center_x - 5, center_y - 12),
            (center_x - 1, center_y - 12),
            (center_x - 1, center_y - 8),
            (center_x + 3, center_y - 8),
            (center_x + 3, center_y - 12),
            (center_x + 7, center_y - 12),
            (center_x + 7, center_y - 8),
            (center_x + 9, center_y - 8),
            (center_x + 9, center_y + 7),
        ])
        pygame.draw.rect(surface, (45, 55, 62), (center_x - 3, center_y - 1, 6, 8))
        chain_color = (220, 190, 105)
        for start, end in (
            ((center_x - 9, center_y - 5), (center_x + 9, center_y + 5 + chain_rattle)),
            ((center_x + 9, center_y - 5), (center_x - 9, center_y + 5 - chain_rattle)),
        ):
            pygame.draw.line(surface, chain_color, start, end, 2)
            for link_index in range(5):
                progress = link_index / 4
                link_x = round(start[0] + (end[0] - start[0]) * progress)
                link_y = round(start[1] + (end[1] - start[1]) * progress)
                pygame.draw.circle(surface, (245, 220, 150), (link_x, link_y), 2, 1)
    elif achievement_id == "poor_choice":
        slash_sway = round(math.sin(elapsed_seconds * 3.0) * 2)
        pygame.draw.rect(surface, (90, 115, 90), (center_x - 8, center_y - 2, 16, 15), border_radius=2)
        pygame.draw.rect(surface, (155, 190, 125), (center_x - 6, center_y, 12, 11), border_radius=2)
        pygame.draw.line(surface, (110, 235, 150), (center_x, center_y - 12), (center_x, center_y - 4), 3)
        pygame.draw.polygon(surface, (110, 235, 150), [(center_x - 5, center_y - 8), (center_x, center_y - 14), (center_x + 5, center_y - 8)])
        pygame.draw.line(surface, (235, 85, 75), (center_x - 13, center_y - 9), (center_x + 13, center_y + 8 + slash_sway), 3)


def draw_achievement_icon(surface, achievement_id, center, elapsed_seconds=0.0):
    icon_surface = pygame.Surface((40, 40), pygame.SRCALPHA)
    draw_achievement_icon_art(icon_surface, achievement_id, (20, 20), elapsed_seconds)
    surface.blit(icon_surface, icon_surface.get_rect(center=center))


def draw_achievement_popups(surface, elapsed_seconds=0.0):
    for index, popup in enumerate(ACHIEVEMENT_POPUPS):
        achievement_id = popup["achievement_id"]
        info = ACHIEVEMENTS[achievement_id]
        rect = pygame.Rect(WIDTH - 310, HEIGHT - 76 - index * 64, 290, 58)
        pygame.draw.rect(surface, (27, 36, 43), rect, border_radius=6)
        pygame.draw.rect(surface, (245, 200, 95), rect, 2, border_radius=6)
        draw_achievement_icon(surface, achievement_id, (rect.x + 27, rect.centery), elapsed_seconds)
        heading = FONT.render("Achievement unlocked!", True, (255, 220, 130))
        name = FONT.render(info["name"], True, (255, 255, 255))
        surface.blit(heading, (rect.x + 54, rect.y + 5))
        surface.blit(name, (rect.x + 54, rect.y + 29))


def achievements_scroll_limit(surface_height):
    content_bottom = 92 + (len(ACHIEVEMENTS) - 1) * 45 + 40
    return max(0, content_bottom - (surface_height - 14))


def draw_achievements_window(surface, achievements, elapsed_seconds=0.0, scroll_offset=0):
    surface.fill((18, 24, 36))
    title = FONT.render("Achievements", True, (255, 225, 145))
    surface.blit(title, (32, 24))
    unlocked_count = len(achievements & ACHIEVEMENTS.keys())
    progress = FONT.render(f"Unlocked: {unlocked_count}/{len(ACHIEVEMENTS)}", True, (190, 210, 225))
    surface.blit(progress, (32, 58))
    scroll_offset = max(0, min(int(scroll_offset), achievements_scroll_limit(surface.get_height())))
    viewport = pygame.Rect(20, 88, surface.get_width() - 40, surface.get_height() - 102)
    previous_clip = surface.get_clip()
    surface.set_clip(viewport)
    for index, (achievement_id, info) in enumerate(ACHIEVEMENTS.items()):
        unlocked = achievement_id in achievements
        rect = pygame.Rect(32, 92 + index * 45 - scroll_offset, 536, 40)
        pygame.draw.rect(surface, (57, 105, 77) if unlocked else (48, 58, 72), rect, border_radius=5)
        pygame.draw.rect(surface, (145, 185, 160) if unlocked else (105, 120, 140), rect, 1, border_radius=5)
        name = FONT.render(info["name"], True, (255, 255, 255))
        description = FONT.render(info["description"], True, (205, 215, 225))
        if unlocked:
            draw_achievement_icon(surface, achievement_id, (rect.x + 26, rect.centery), elapsed_seconds)
        surface.blit(name, (rect.x + 58, rect.y + 1))
        surface.blit(description, (rect.x + 58, rect.y + 20))
        status = FONT.render("Unlocked" if unlocked else "Locked", True, (185, 245, 195) if unlocked else (165, 175, 190))
        surface.blit(status, (rect.right - status.get_width() - 12, rect.y + 14))
    surface.set_clip(previous_clip)

    max_scroll = achievements_scroll_limit(surface.get_height())
    if max_scroll > 0:
        track = pygame.Rect(surface.get_width() - 14, viewport.top, 4, viewport.height)
        content_height = 40 + (len(ACHIEVEMENTS) - 1) * 45
        thumb_height = max(24, int(track.height * viewport.height / content_height))
        thumb_travel = track.height - thumb_height
        thumb_y = track.top + int(thumb_travel * scroll_offset / max_scroll)
        pygame.draw.rect(surface, (65, 78, 91), track, border_radius=2)
        pygame.draw.rect(surface, (170, 205, 180), (track.x, thumb_y, track.width, thumb_height), border_radius=2)
    return scroll_offset


def run_achievements_window():
    surface = pygame.display.set_mode((600, 560))
    pygame.display.set_icon(APP_ICON)
    pygame.display.set_caption("Achievements")
    clock = pygame.time.Clock()
    running = True
    elapsed_seconds = 0.0
    scroll_offset = 0
    while running:
        elapsed_seconds += clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT or event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.MOUSEWHEEL:
                scroll_offset -= event.y * 45
                scroll_offset = max(0, min(scroll_offset, achievements_scroll_limit(surface.get_height())))
        scroll_offset = draw_achievements_window(surface, load_achievements(), elapsed_seconds, scroll_offset)
        pygame.display.flip()
    pygame.quit()


def open_achievements_window():
    return subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "--achievements"],
        cwd=os.path.dirname(os.path.abspath(__file__)),
    )


def tower_directory_scroll_limit(surface_height, entry_count):
    if entry_count <= 0:
        return 0
    content_bottom = 82 + (entry_count - 1) * 45 + 41
    return max(0, content_bottom - (surface_height - 18))


def draw_tower_directory_window(surface, entries, scroll_offset=0):
    surface.fill((18, 24, 36))
    title = FONT.render("Tower Directory", True, (255, 225, 145))
    surface.blit(title, (28, 20))
    subtitle = FONT.render("Select a tower in-game with its listed key", True, (190, 210, 225))
    surface.blit(subtitle, (28, 50))
    scroll_offset = max(0, min(int(scroll_offset), tower_directory_scroll_limit(surface.get_height(), len(entries))))
    viewport = pygame.Rect(20, 82, surface.get_width() - 40, surface.get_height() - 100)
    previous_clip = surface.get_clip()
    surface.set_clip(viewport)

    for index, entry in enumerate(entries):
        rect = pygame.Rect(20, 82 + index * 45 - scroll_offset, surface.get_width() - 40, 41)
        pygame.draw.rect(surface, (48, 70, 60), rect, border_radius=5)
        pygame.draw.rect(surface, (110, 170, 125), rect, 1, border_radius=5)
        shortcut_rect = pygame.Rect(rect.x + 8, rect.y + 6, 36, 29)
        pygame.draw.rect(surface, (90, 125, 90), shortcut_rect, border_radius=4)
        shortcut = FONT.render(entry["shortcut"], True, (255, 255, 255))
        surface.blit(shortcut, shortcut.get_rect(center=shortcut_rect.center))

        name = FONT.render(entry["name"], True, (245, 247, 250))
        details = FONT.render(entry["details"], True, (195, 208, 220))
        state = FONT.render(entry["unlock_hint"], True, (155, 235, 170))
        surface.blit(name, (rect.x + 56, rect.y + 3))
        surface.blit(details, (rect.x + 210, rect.y + 12))
        surface.blit(state, (rect.right - state.get_width() - 12, rect.y + 12))
    surface.set_clip(previous_clip)

    max_scroll = tower_directory_scroll_limit(surface.get_height(), len(entries))
    if max_scroll > 0:
        track = pygame.Rect(surface.get_width() - 14, viewport.top, 4, viewport.height)
        content_height = 41 + (len(entries) - 1) * 45
        thumb_height = max(24, int(track.height * viewport.height / content_height))
        thumb_travel = track.height - thumb_height
        thumb_y = track.top + int(thumb_travel * scroll_offset / max_scroll)
        pygame.draw.rect(surface, (65, 78, 91), track, border_radius=2)
        pygame.draw.rect(surface, (170, 205, 180), (track.x, thumb_y, track.width, thumb_height), border_radius=2)
    return scroll_offset


def run_tower_directory_window(sandbox=False):
    surface = pygame.display.set_mode((760, 680))
    pygame.display.set_icon(APP_ICON)
    pygame.display.set_caption("Tower Directory")
    clock = pygame.time.Clock()
    running = True
    refresh_timer = 0.0
    scroll_offset = 0
    entries = []
    while running:
        dt = clock.tick(FPS) / 1000.0
        refresh_timer += dt
        if refresh_timer >= 0.5 or not entries:
            unlocked_towers, win_coins = load_progress()
            entries = get_tower_directory_entries(
                unlocked_towers,
                load_highest_cleared_wave(),
                win_coins,
                sandbox=sandbox,
                unlocked_only=True,
            )
            scroll_offset = min(scroll_offset, tower_directory_scroll_limit(surface.get_height(), len(entries)))
            refresh_timer = 0.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT or event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.MOUSEWHEEL:
                scroll_offset -= event.y * 45
                scroll_offset = max(
                    0,
                    min(scroll_offset, tower_directory_scroll_limit(surface.get_height(), len(entries))),
                )
        scroll_offset = draw_tower_directory_window(surface, entries, scroll_offset)
        pygame.display.flip()
    pygame.quit()


def open_tower_directory_window(sandbox=False):
    command = [sys.executable, os.path.abspath(__file__), "--towers"]
    if sandbox:
        command.append("--tower-sandbox")
    return subprocess.Popen(command, cwd=os.path.dirname(os.path.abspath(__file__)))


def ensure_tower_directory_window(process, sandbox=False):
    if process is not None and process.poll() is None:
        return process
    return open_tower_directory_window(sandbox)


def draw_achievements_button(surface):
    pygame.draw.rect(surface, (85, 105, 145), ACHIEVEMENTS_BUTTON_RECT, border_radius=7)
    pygame.draw.rect(surface, (180, 205, 245), ACHIEVEMENTS_BUTTON_RECT, 2, border_radius=7)
    label = FONT.render("Achievements", True, (255, 255, 255))
    surface.blit(
        label,
        (
            ACHIEVEMENTS_BUTTON_RECT.centerx - label.get_width() // 2,
            ACHIEVEMENTS_BUTTON_RECT.centery - label.get_height() // 2,
        ),
    )


def draw_bestiary_button(surface):
    pygame.draw.rect(surface, (92, 118, 82), BESTIARY_BUTTON_RECT, border_radius=7)
    pygame.draw.rect(surface, (170, 225, 170), BESTIARY_BUTTON_RECT, 2, border_radius=7)
    label = FONT.render("Bestiary", True, (255, 255, 255))
    surface.blit(
        label,
        (
            BESTIARY_BUTTON_RECT.centerx - label.get_width() // 2,
            BESTIARY_BUTTON_RECT.centery - label.get_height() // 2,
        ),
    )


def draw_wiki_button(surface, rect=WIKI_BUTTON_RECT):
    pygame.draw.rect(surface, (78, 108, 112), rect, border_radius=7)
    pygame.draw.rect(surface, (165, 215, 215), rect, 2, border_radius=7)
    label = FONT.render("Wiki", True, (255, 255, 255))
    surface.blit(label, label.get_rect(center=rect.center))


def draw_seasonal_maps_button(surface):
    pygame.draw.rect(surface, (105, 78, 125), SEASONAL_MAPS_BUTTON_RECT, border_radius=7)
    pygame.draw.rect(surface, (210, 175, 235), SEASONAL_MAPS_BUTTON_RECT, 2, border_radius=7)
    label = FONT.render("Seasonal Maps", True, (255, 255, 255))
    surface.blit(
        label,
        (
            SEASONAL_MAPS_BUTTON_RECT.centerx - label.get_width() // 2,
            SEASONAL_MAPS_BUTTON_RECT.centery - label.get_height() // 2,
        ),
    )


def draw_minigames_button(surface):
    pygame.draw.rect(surface, (95, 105, 75), MINIGAMES_BUTTON_RECT, border_radius=7)
    pygame.draw.rect(surface, (195, 220, 155), MINIGAMES_BUTTON_RECT, 2, border_radius=7)
    label = FONT.render("Minigames", True, (255, 255, 255))
    surface.blit(label, label.get_rect(center=MINIGAMES_BUTTON_RECT.center))


def update_background_music(current_track, backstory_active, gameplay_active):
    target_track = (
        BACKSTORY_MUSIC_PATH
        if backstory_active
        else GAMEPLAY_MUSIC_PATH if gameplay_active else None
    )
    if target_track == current_track:
        return current_track
    if target_track is None:
        pygame.mixer.music.stop()
        return None
    pygame.mixer.music.load(target_track)
    pygame.mixer.music.play(-1)
    return target_track


def save_minigame_balance(win_coins, unlocked_maps):
    save_unlocks(
        load_unlocks(),
        win_coins,
        unlocked_maps,
        highest_cleared_wave=load_highest_cleared_wave(),
    )


def start_slot_machine(win_coins, unlocked_maps, rng=None):
    if win_coins < 10:
        return win_coins, (None, None, None), "You need 10 win coins to play.", False
    rng = rng or random
    symbols = tuple(rng.choice(SLOT_MACHINE_ENEMIES) for _ in range(3))
    win_coins -= 10
    save_minigame_balance(win_coins, unlocked_maps)
    return win_coins, symbols, "Stop slot 1, then stop slots 2 and 3.", True


def advance_slot_machine_reels(symbols, stopped_count, rng=None):
    rng = rng or random
    symbols = list(symbols)
    for index in range(stopped_count, 3):
        symbols[index] = rng.choice(SLOT_MACHINE_ENEMIES)
    return tuple(symbols)


def stop_slot_machine(symbols, stopped_count, win_coins, unlocked_maps):
    if stopped_count >= 3:
        return win_coins, stopped_count, "Spin again for 10 win coins.", False
    stopped_count += 1
    if stopped_count < 3:
        return win_coins, stopped_count, f"Now stop slot {stopped_count + 1}.", False

    if symbols[0] == symbols[1] == symbols[2]:
        payout = 20
        message = "Three matching! You won 20 win coins!"
    elif len(set(symbols)) == 2:
        payout = 10
        message = "Two matching! You won 10 win coins!"
    else:
        payout = 0
        message = "No match. Try again!"
    win_coins += payout
    if payout:
        save_minigame_balance(win_coins, unlocked_maps)
    return win_coins, stopped_count, message, True


def start_whack_a_mole(win_coins, unlocked_maps, rng=None):
    if win_coins < WHACK_A_MOLE_ENTRY_COST:
        return (
            win_coins,
            False,
            0.0,
            0,
            None,
            None,
            None,
            0,
            0,
            f"You need {WHACK_A_MOLE_ENTRY_COST} win coins to play.",
        )
    rng = rng or random
    win_coins -= WHACK_A_MOLE_ENTRY_COST
    save_minigame_balance(win_coins, unlocked_maps)
    mole_index = rng.randrange(len(WHACK_A_MOLE_HOLE_RECTS))
    entity_kind = "monster"
    entity_type = rng.choice(WHACK_A_MOLE_MONSTERS)
    return (
        win_coins,
        True,
        WHACK_A_MOLE_DURATION,
        0,
        mole_index,
        entity_kind,
        entity_type,
        1,
        1,
        "Hit monsters and avoid towers! Each monster earns 1 win coin.",
    )


def choose_whack_a_mole_entity(entities_appeared, rng=None):
    rng = rng or random
    if entities_appeared >= WHACK_A_MOLE_MONSTER_COUNT * 2:
        entity_kind = "tower"
    else:
        entity_kind = "tower" if entities_appeared % 2 else "monster"
    entity_types = WHACK_A_MOLE_MONSTERS if entity_kind == "monster" else WHACK_A_MOLE_TOWERS
    return entity_kind, rng.choice(entity_types)


def move_whack_a_mole(mole_index, rng=None):
    rng = rng or random
    available_holes = [
        index for index in range(len(WHACK_A_MOLE_HOLE_RECTS))
        if index != mole_index
    ]
    return rng.choice(available_holes)


def whack_a_mole_hit(
    position,
    mole_index,
    entity_kind,
    entity_type,
    entities_appeared,
    monsters_appeared,
    score,
    win_coins,
    unlocked_maps,
    rng=None,
):
    if (
        mole_index is None
        or not WHACK_A_MOLE_HOLE_RECTS[mole_index].collidepoint(position)
    ):
        return (
            score,
            win_coins,
            mole_index,
            entity_kind,
            entity_type,
            entities_appeared,
            monsters_appeared,
            False,
            0,
            "",
        )

    if entity_kind == "monster":
        score += 1
        coin_delta = WHACK_A_MOLE_REWARD_PER_HIT
        win_coins += coin_delta
        save_minigame_balance(win_coins, unlocked_maps)
        message = "+1 point and 1 win coin!"
    else:
        score -= 1
        coin_delta = 0
        if score < 0:
            coin_delta = -min(
                WHACK_A_MOLE_PENALTY_PER_NEGATIVE_POINT,
                win_coins,
            )
            win_coins += coin_delta
            if coin_delta:
                save_minigame_balance(win_coins, unlocked_maps)
                message = "-1 point and lost 1 win coin! Avoid towers!"
            else:
                message = "-1 point! No win coins left to lose."
        else:
            message = "-1 point! Avoid towers!"

    next_index = move_whack_a_mole(mole_index, rng)
    next_kind, next_type = choose_whack_a_mole_entity(entities_appeared, rng)
    entities_appeared += 1
    if next_kind == "monster":
        monsters_appeared += 1
    return (
        score,
        win_coins,
        next_index,
        next_kind,
        next_type,
        entities_appeared,
        monsters_appeared,
        True,
        coin_delta,
        message,
    )


def update_whack_a_mole_round(
    time_left,
    change_timer,
    mole_index,
    entity_kind,
    entity_type,
    entities_appeared,
    monsters_appeared,
    dt,
    rng=None,
):
    time_left = max(0.0, time_left - dt)
    if time_left == 0:
        return (
            time_left,
            0.0,
            None,
            None,
            None,
            entities_appeared,
            monsters_appeared,
            True,
        )
    change_timer += dt
    if change_timer >= WHACK_A_MOLE_TARGET_INTERVAL:
        next_index = move_whack_a_mole(mole_index, rng)
        next_kind, next_type = choose_whack_a_mole_entity(entities_appeared, rng)
        entities_appeared += 1
        if next_kind == "monster":
            monsters_appeared += 1
        return (
            time_left,
            0.0,
            next_index,
            next_kind,
            next_type,
            entities_appeared,
            monsters_appeared,
            False,
        )
    return (
        time_left,
        change_timer,
        mole_index,
        entity_kind,
        entity_type,
        entities_appeared,
        monsters_appeared,
        False,
    )


def draw_minigames_menu(
    surface,
    win_coins=0,
    symbols=(None, None, None),
    message="",
    spinning=False,
    stopped_count=0,
    spin_phase=0,
    selected_minigame="slots",
    mole_playing=False,
    mole_time_left=0.0,
    mole_score=0,
    mole_monsters_appeared=0,
    mole_target_index=None,
    mole_entity_kind=None,
    mole_entity_type=None,
    cursor_position=None,
):
    surface.fill((18, 24, 36))
    title = BACKSTORY_TITLE_FONT.render("Minigames", True, (255, 225, 145))
    surface.blit(title, title.get_rect(center=(WIDTH // 2, 100)))
    for tab_rect, label, active in (
        (SLOT_MACHINE_TAB_RECT, "Slot Machine", selected_minigame == "slots"),
        (WHACK_A_MOLE_TAB_RECT, "Monster Whack", selected_minigame == "whack_a_mole"),
    ):
        fill = (105, 78, 125) if active else (48, 60, 78)
        pygame.draw.rect(surface, fill, tab_rect, border_radius=6)
        pygame.draw.rect(surface, (210, 175, 235), tab_rect, 2, border_radius=6)
        tab_label = FONT.render(label, True, (255, 255, 255))
        surface.blit(tab_label, tab_label.get_rect(center=tab_rect.center))

    balance = FONT.render(f"Win coins: {win_coins}", True, (255, 220, 120))
    surface.blit(balance, balance.get_rect(center=(WIDTH // 2, 205)))
    if selected_minigame == "slots":
        slot_title = FONT.render("Enemy Slot Machine - 10 win coins per play", True, (205, 215, 230))
        surface.blit(slot_title, slot_title.get_rect(center=(WIDTH // 2, 175)))

        slot_width, slot_height = 112, 90
        slot_gap = 22
        first_slot_x = (WIDTH - (3 * slot_width + 2 * slot_gap)) // 2
        for index, enemy_type in enumerate(symbols):
            rect = pygame.Rect(
                first_slot_x + index * (slot_width + slot_gap),
                245,
                slot_width,
                slot_height,
            )
            is_rolling = spinning and index >= stopped_count
            border_color = (255, 230, 120) if is_rolling and spin_phase % 2 else (205, 190, 130)
            pygame.draw.rect(surface, (45, 54, 72), rect, border_radius=8)
            pygame.draw.rect(surface, border_color, rect, 3, border_radius=8)
            if enemy_type in SLOT_MACHINE_ENEMIES:
                draw_slot_machine_enemy(surface, enemy_type, rect)
            else:
                question = BACKSTORY_TITLE_FONT.render("?", True, (200, 210, 225))
                surface.blit(question, question.get_rect(center=rect.center))
            if spinning:
                reel_label = "STOPPED" if index < stopped_count else "SPINNING"
            else:
                reel_label = f"SLOT {index + 1}"
            label = FONT.render(reel_label, True, (200, 210, 225))
            surface.blit(label, label.get_rect(center=(rect.centerx, 355)))

        spin_label_text = f"STOP SLOT {stopped_count + 1}" if spinning else "SPIN - 10 WIN COINS"
        pygame.draw.rect(surface, (105, 78, 125), SLOT_MACHINE_SPIN_RECT, border_radius=7)
        pygame.draw.rect(surface, (210, 175, 235), SLOT_MACHINE_SPIN_RECT, 2, border_radius=7)
        spin_label = FONT.render(spin_label_text, True, (255, 255, 255))
        surface.blit(spin_label, spin_label.get_rect(center=SLOT_MACHINE_SPIN_RECT.center))
    else:
        mole_title = FONT.render(
            f"Monster Whack - {WHACK_A_MOLE_ENTRY_COST} win coins for {int(WHACK_A_MOLE_DURATION)} seconds",
            True,
            (205, 215, 230),
        )
        surface.blit(mole_title, mole_title.get_rect(center=(WIDTH // 2, 175)))
        round_status = (
            f"Time: {max(0, math.ceil(mole_time_left))}    Points: {mole_score}"
            if mole_playing
            else "Hit monsters and avoid towers!"
        )
        status_text = FONT.render(round_status, True, (220, 230, 240))
        surface.blit(status_text, status_text.get_rect(center=(WIDTH // 2, 230)))

        for index, rect in enumerate(WHACK_A_MOLE_HOLE_RECTS):
            pygame.draw.rect(surface, (73, 52, 39), rect, border_radius=14)
            pygame.draw.ellipse(surface, (28, 22, 20), rect.inflate(-20, -14))
            if mole_playing and index == mole_target_index:
                if mole_entity_kind == "monster":
                    draw_slot_machine_enemy(surface, mole_entity_type, rect)
                elif mole_entity_kind == "tower":
                    Tower(rect.centerx, rect.centery, mole_entity_type).draw(
                        surface,
                        show_range=False,
                    )

        play_label = "Round in progress" if mole_playing else "PLAY - 20 WIN COINS"
        pygame.draw.rect(surface, (105, 78, 125), WHACK_A_MOLE_PLAY_RECT, border_radius=7)
        pygame.draw.rect(surface, (210, 175, 235), WHACK_A_MOLE_PLAY_RECT, 2, border_radius=7)
        play_text = FONT.render(play_label, True, (255, 255, 255))
        surface.blit(play_text, play_text.get_rect(center=WHACK_A_MOLE_PLAY_RECT.center))

    if message:
        result = FONT.render(message, True, (255, 225, 145))
        surface.blit(result, result.get_rect(center=(WIDTH // 2, 530)))

    pygame.draw.rect(surface, (85, 105, 145), MINIGAMES_BACK_RECT, border_radius=7)
    pygame.draw.rect(surface, (180, 205, 245), MINIGAMES_BACK_RECT, 2, border_radius=7)
    back_label = FONT.render("Back", True, (255, 255, 255))
    surface.blit(back_label, back_label.get_rect(center=MINIGAMES_BACK_RECT.center))
    if selected_minigame == "whack_a_mole" and mole_playing:
        draw_whack_a_mole_hammer(
            surface,
            pygame.mouse.get_pos() if cursor_position is None else cursor_position,
        )


def draw_whack_a_mole_hammer(surface, cursor_position):
    x, y = cursor_position
    pygame.draw.line(
        surface,
        (93, 58, 35),
        (x + 18, y + 20),
        (x + 39, y + 42),
        10,
    )
    pygame.draw.line(
        surface,
        (174, 116, 62),
        (x + 18, y + 20),
        (x + 39, y + 42),
        5,
    )
    hammer_head = [
        (x + 4, y + 3),
        (x + 12, y - 5),
        (x + 31, y + 2),
        (x + 28, y + 15),
        (x + 9, y + 13),
    ]
    pygame.draw.polygon(surface, (72, 83, 101), hammer_head)
    pygame.draw.polygon(surface, (166, 183, 205), hammer_head, 2)


def draw_slot_machine_enemy(surface, enemy_type, rect):
    icon = pygame.Surface((64, 64), pygame.SRCALPHA)
    enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=0, enemy_type=enemy_type)
    enemy.x, enemy.y = 32, 34
    enemy.draw(icon)
    surface.blit(icon, icon.get_rect(center=rect.center))


def bestiary_scroll_limit(surface_height):
    content_bottom = 92 + (len(BESTIARY) - 1) * 90 + 76
    return max(0, content_bottom - (surface_height - 14))


def draw_bestiary_window(surface, scroll_offset=0):
    surface.fill((18, 24, 36))
    title = FONT.render("Bestiary", True, (255, 225, 145))
    surface.blit(title, (32, 24))
    subtitle = FONT.render("Enemy intel", True, (190, 210, 225))
    surface.blit(subtitle, (32, 58))
    scroll_offset = max(0, min(int(scroll_offset), bestiary_scroll_limit(surface.get_height())))

    def wrap_text(message, max_chars):
        words = message.split()
        lines = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if len(candidate) <= max_chars or not current:
                current = candidate
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines or [message]

    enemy_kills = load_enemy_kills()
    viewport = pygame.Rect(20, 88, surface.get_width() - 40, surface.get_height() - 102)
    previous_clip = surface.get_clip()
    surface.set_clip(viewport)
    for index, (enemy_id, info) in enumerate(BESTIARY.items()):
        rect = pygame.Rect(32, 92 + index * 90 - scroll_offset, 536, 76)
        pygame.draw.rect(surface, (48, 58, 72), rect, border_radius=5)
        pygame.draw.rect(surface, (145, 185, 160), rect, 1, border_radius=5)
        center_x = rect.x + 28
        center_y = rect.centery - 4
        if enemy_id == "ground":
            pygame.draw.polygon(surface, (125, 35, 45), [(center_x - 14, center_y - 5), (center_x - 11, center_y - 18), (center_x - 4, center_y - 12), (center_x, center_y - 22), (center_x + 5, center_y - 12), (center_x + 13, center_y - 18), (center_x + 14, center_y + 8), (center_x + 5, center_y + 17), (center_x - 7, center_y + 15)])
            pygame.draw.circle(surface, (215, 55, 65), (center_x, center_y), 12)
        elif enemy_id == "flyer":
            pygame.draw.polygon(surface, (70, 150, 155), [(center_x - 8, center_y), (center_x - 25, center_y - 10), (center_x - 18, center_y + 8)])
            pygame.draw.polygon(surface, (70, 150, 155), [(center_x + 8, center_y), (center_x + 25, center_y - 10), (center_x + 18, center_y + 8)])
            pygame.draw.circle(surface, (115, 205, 210), (center_x, center_y), 13)
        elif enemy_id == "shooter":
            pygame.draw.polygon(surface, (105, 55, 35), [(center_x - 14, center_y - 8), (center_x - 8, center_y - 17), (center_x, center_y - 12), (center_x + 8, center_y - 17), (center_x + 14, center_y - 8), (center_x + 11, center_y + 12), (center_x, center_y + 18), (center_x - 11, center_y + 12)])
            pygame.draw.circle(surface, (190, 105, 55), (center_x, center_y), 12)
        elif enemy_id == "lightning":
            pygame.draw.polygon(surface, (220, 220, 80), [(center_x - 12, center_y - 8), (center_x - 2, center_y - 10), (center_x - 7, center_y - 22), (center_x + 12, center_y - 9), (center_x + 3, center_y - 7), (center_x + 9, center_y + 10), (center_x - 5, center_y + 8), (center_x - 1, center_y + 18), (center_x - 12, center_y + 6)])
            pygame.draw.circle(surface, (255, 245, 120), (center_x, center_y), 11)
        elif enemy_id == "shielder":
            pygame.draw.circle(surface, (110, 150, 210), (center_x, center_y), 12)
            pygame.draw.circle(surface, (130, 180, 255), (center_x, center_y), 18, 2)
            pygame.draw.rect(surface, (120, 180, 255), (center_x + 12, center_y - 4, 12, 8), border_radius=2)
            pygame.draw.rect(surface, (200, 230, 255), (center_x + 15, center_y - 2, 6, 4), border_radius=1)
        elif enemy_id == "ghost":
            pygame.draw.circle(surface, (220, 230, 255), (center_x, center_y), 12)
            pygame.draw.circle(surface, (150, 170, 210), (center_x, center_y), 8)
            pygame.draw.polygon(surface, (220, 230, 255), [(center_x - 9, center_y + 10), (center_x - 2, center_y + 18), (center_x + 5, center_y + 10), (center_x + 11, center_y + 18), (center_x + 3, center_y + 23), (center_x - 5, center_y + 23)])
        elif enemy_id == "medic":
            pygame.draw.polygon(surface, (225, 235, 240), [
                (center_x - 10, center_y - 1),
                (center_x - 14, center_y + 15),
                (center_x + 14, center_y + 15),
                (center_x + 10, center_y - 1),
                (center_x, center_y + 4),
            ])
            pygame.draw.polygon(surface, (105, 165, 185), [
                (center_x - 4, center_y - 1),
                (center_x, center_y + 5),
                (center_x + 4, center_y - 1),
                (center_x + 3, center_y + 12),
                (center_x - 3, center_y + 12),
            ])
            pygame.draw.circle(surface, (230, 180, 140), (center_x, center_y - 7), 9)
            pygame.draw.arc(surface, (95, 65, 50), (center_x - 9, center_y - 17, 18, 16), math.pi, math.tau, 4)
            pygame.draw.circle(surface, (220, 235, 245), (center_x, center_y - 14), 3, 1)
            pygame.draw.line(surface, (65, 105, 120), (center_x - 8, center_y + 2), (center_x - 5, center_y + 12), 2)
            pygame.draw.arc(surface, (65, 105, 120), (center_x - 7, center_y + 7, 14, 12), 0, math.pi, 2)
            pygame.draw.circle(surface, (65, 105, 120), (center_x + 5, center_y + 15), 2)
        elif enemy_id == "present":
            pygame.draw.rect(surface, (170, 45, 50), (center_x - 13, center_y - 9, 26, 22), border_radius=3)
            pygame.draw.rect(surface, (225, 75, 65), (center_x - 15, center_y - 12, 30, 7), border_radius=2)
            pygame.draw.rect(surface, (245, 205, 85), (center_x - 3, center_y - 11, 6, 24))
            pygame.draw.rect(surface, (245, 205, 85), (center_x - 13, center_y - 3, 26, 4))
            pygame.draw.ellipse(surface, (245, 205, 85), (center_x - 8, center_y - 17, 8, 6), 2)
            pygame.draw.ellipse(surface, (245, 205, 85), (center_x, center_y - 17, 8, 6), 2)
        elif enemy_id == "cake":
            pygame.draw.rect(surface, (235, 155, 95), (center_x - 14, center_y - 5, 28, 17), border_radius=4)
            pygame.draw.rect(surface, (255, 230, 205), (center_x - 14, center_y - 8, 28, 6), border_radius=3)
            pygame.draw.rect(surface, (245, 185, 125), (center_x - 10, center_y - 15, 20, 9), border_radius=3)
            pygame.draw.rect(surface, (255, 240, 220), (center_x - 10, center_y - 17, 20, 5), border_radius=2)
            for candle_x, candle_color in zip(
                (center_x - 5, center_x, center_x + 5),
                ((255, 95, 125), (90, 180, 255), (130, 220, 125)),
            ):
                pygame.draw.line(surface, candle_color, (candle_x, center_y - 17), (candle_x, center_y - 23), 2)
                pygame.draw.circle(surface, (255, 220, 90), (candle_x, center_y - 25), 2)
        elif enemy_id == "chocolate":
            pygame.draw.polygon(surface, (83, 43, 35), [
                (center_x - 15, center_y - 8),
                (center_x - 9, center_y - 17),
                (center_x, center_y - 12),
                (center_x + 9, center_y - 17),
                (center_x + 15, center_y - 6),
                (center_x + 12, center_y + 11),
                (center_x, center_y + 18),
                (center_x - 12, center_y + 11),
            ])
            pygame.draw.circle(surface, (133, 72, 48), (center_x, center_y), 12)
            pygame.draw.circle(surface, (205, 143, 88), (center_x - 5, center_y - 5), 3)
            pygame.draw.circle(surface, (205, 143, 88), (center_x + 5, center_y + 5), 3)
        elif enemy_id == "earth":
            pygame.draw.ellipse(surface, (67, 45, 28), (center_x - 17, center_y - 1, 34, 22))
            pygame.draw.ellipse(surface, (112, 78, 42), (center_x - 14, center_y - 5, 28, 17))
            pygame.draw.circle(surface, (137, 101, 55), (center_x - 7, center_y - 2), 4)
            pygame.draw.circle(surface, (137, 101, 55), (center_x + 7, center_y - 2), 4)
        elif enemy_id == "pi":
            pygame.draw.circle(surface, (82, 54, 132), (center_x, center_y), 19)
            pygame.draw.circle(surface, (175, 143, 225), (center_x, center_y), 19, 2)
            pygame.draw.rect(surface, (255, 242, 211), (center_x - 14, center_y - 10, 28, 5), border_radius=2)
            pygame.draw.rect(surface, (255, 242, 211), (center_x - 10, center_y - 6, 5, 19), border_radius=2)
            pygame.draw.rect(surface, (255, 242, 211), (center_x + 5, center_y - 6, 5, 19), border_radius=2)
        elif enemy_id == "pie":
            pygame.draw.circle(surface, (190, 105, 48), (center_x, center_y), 15)
            pygame.draw.circle(surface, (245, 195, 115), (center_x, center_y), 12)
            pygame.draw.polygon(surface, (170, 75, 45), [
                (center_x - 12, center_y - 8),
                (center_x + 14, center_y - 3),
                (center_x + 1, center_y + 13),
            ])
            pygame.draw.polygon(surface, (240, 175, 95), [
                (center_x - 8, center_y - 5),
                (center_x + 9, center_y - 2),
                (center_x + 1, center_y + 8),
            ])
            pygame.draw.line(surface, (255, 225, 160), (center_x - 5, center_y - 4), (center_x + 5, center_y - 2), 2)
            pygame.draw.line(surface, (255, 225, 160), (center_x - 1, center_y - 1), (center_x + 4, center_y + 4), 2)
        else:
            pygame.draw.polygon(surface, (220, 220, 80), [(center_x - 12, center_y - 8), (center_x - 2, center_y - 10), (center_x - 7, center_y - 22), (center_x + 12, center_y - 9), (center_x + 3, center_y - 7), (center_x + 9, center_y + 10), (center_x - 5, center_y + 8), (center_x - 1, center_y + 18), (center_x - 12, center_y + 6)])
            pygame.draw.circle(surface, (255, 245, 120), (center_x, center_y), 11)

        face_colors = {
            "ground": (255, 235, 120),
            "flyer": (255, 245, 150),
            "shooter": (255, 220, 100),
            "lightning": (255, 255, 255),
            "shielder": (230, 245, 255),
            "ghost": (240, 255, 255),
            "medic": (255, 255, 220),
            "present": (255, 245, 180),
            "cake": (255, 255, 235),
            "chocolate": (255, 230, 160),
            "earth": (245, 235, 190),
            "pi": (255, 255, 230),
            "pie": (255, 255, 225),
        }
        face_color = face_colors.get(enemy_id, (255, 235, 120))
        pygame.draw.circle(surface, face_color, (center_x - 5, center_y - 3), 3)
        pygame.draw.circle(surface, face_color, (center_x + 5, center_y - 3), 3)
        pygame.draw.circle(surface, (35, 25, 25), (center_x - 5, center_y - 3), 1)
        pygame.draw.circle(surface, (35, 25, 25), (center_x + 5, center_y - 3), 1)
        pygame.draw.arc(surface, (45, 20, 20), (center_x - 7, center_y + 1, 14, 9), 0.2, math.pi - 0.2, 2)

        name = FONT.render(info["name"], True, (255, 255, 255))
        speed = FONT.render(f"Speed: {info['speed']}", True, (205, 215, 225))
        surface.blit(name, (rect.x + 54, rect.y + 8))
        surface.blit(speed, (rect.x + 54, rect.y + 30))
        note_lines = wrap_text(info["notes"], 42)
        for offset, line in enumerate(note_lines[:2]):
            notes = FONT.render(line, True, (200, 220, 235))
            surface.blit(notes, (rect.x + 54, rect.y + 48 + offset * 14))
        kill_count = FONT.render(f"Killed: {enemy_kills.get(enemy_id, 0)}", True, (255, 220, 120))
        surface.blit(kill_count, (rect.right - kill_count.get_width() - 12, rect.y + 12))
    surface.set_clip(previous_clip)

    max_scroll = bestiary_scroll_limit(surface.get_height())
    if max_scroll > 0:
        track = pygame.Rect(surface.get_width() - 14, viewport.top, 4, viewport.height)
        content_height = 92 + (len(BESTIARY) - 1) * 90 + 76 - 92
        thumb_height = max(24, int(track.height * viewport.height / content_height))
        thumb_travel = track.height - thumb_height
        thumb_y = track.top + int(thumb_travel * scroll_offset / max_scroll)
        pygame.draw.rect(surface, (65, 78, 91), track, border_radius=2)
        pygame.draw.rect(surface, (170, 205, 180), (track.x, thumb_y, track.width, thumb_height), border_radius=2)
    return scroll_offset


def run_bestiary_window():
    surface = pygame.display.set_mode((600, 560))
    pygame.display.set_icon(APP_ICON)
    pygame.display.set_caption("Bestiary")
    clock = pygame.time.Clock()
    running = True
    scroll_offset = 0
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.MOUSEWHEEL:
                scroll_offset -= event.y * 45
                scroll_offset = max(0, min(scroll_offset, bestiary_scroll_limit(surface.get_height())))
        scroll_offset = draw_bestiary_window(surface, scroll_offset)
        pygame.display.flip()
        clock.tick(FPS)
    pygame.quit()


def open_bestiary_window():
    return subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "--bestiary"],
        cwd=os.path.dirname(os.path.abspath(__file__)),
    )


def get_wiki_pages(surface_width=760):
    unlocked_towers, win_coins = load_progress()
    tower_entries = get_tower_directory_entries(
        unlocked_towers,
        load_highest_cleared_wave(),
        win_coins,
    )
    seasonal_map_notes = {
        "present maze": "Presents can hide enemies along the Spiral route.",
        "Gobble Gobble": "A roaming turkey can eat towers or enemies.",
        "paint dash": "A paintball shooter periodically attacks enemies.",
        "birthday rush": "Cake enemies periodically fall onto the Spiral route.",
        "ThRiLlErO": "Pumpkin spotlights sweep across the map.",
        "muddy mud": "Earth enemies periodically erupt from the ground.",
        "homework": "Every 10 seconds, up to three enemies are frozen for three seconds.",
        "1 fish, 2 fish, pi fish, pie fish": "Four fish periodically drop enemies, including Pi and Pie.",
        "hat's away!": "A roaming leprechaun throws hats at enemies.",
        "circle of lamps": "Moving lamps can set nearby towers on fire for 10 seconds.",
        "boom boom": "Fireworks attack enemies and can chain toward towers.",
        "Independence!": "Every 10 seconds, a Shooter can become an ally for 20 seconds.",
        "That's the easter bunny!": "The bunny tosses eggs onto the path that hatch into Chocolate enemies.",
    }
    seasonal_map_entries = [
        (
            f"{map_name} ({seasonal_map['holiday']}) - Available: "
            f"{seasonal_map['availability_label']}. "
            f"{seasonal_map_notes.get(map_name, 'A holiday-themed map with special gameplay.')}"
        )
        for map_name, seasonal_map in SEASONAL_MAPS.items()
    ]
    page_sections = [
        ("Basics", [
            ("Playing", [
                "Place towers beside the path, then launch each wave with the Send Wave button.",
                "Enemies that reach the end cost you a life. Defeat all enemies to clear a wave.",
                "Click an existing tower to buy its one-time $80 upgrade against Shooter projectiles.",
                "Press T to reopen the Tower Directory; choose tower types with the listed keys.",
            ]),
            ("Controls", [
                "Use the number and letter shortcuts shown in the Tower Directory to select a tower.",
                "Press Space to pause or resume enemies in Developer Mode.",
                "Press Escape to close a Wiki page window.",
            ]),
        ]),
        ("Towers", [
            ("Tower reference", [
                f"{entry['shortcut']}  {entry['name']}: {entry['details']}. {entry['unlock_hint']}."
                for entry in tower_entries
            ]),
        ]),
        ("Enemies", [
            ("Enemy reference", [
                f"{info['name']} ({info['speed']}): {info['notes']}"
                for info in BESTIARY.values()
            ]),
        ]),
        ("Waves", [
            ("Wave guide", [
                f"Wave {index + 1}: {wave['count']} enemies; standard speed {wave['speed']}."
                for index, wave in enumerate(WAVES)
            ]),
        ]),
        ("Seasonal Maps", [
            ("Seasonal map guide", seasonal_map_entries),
        ]),
        ("Extras", [
            ("Special notes", [
                "Wave 6 introduces Lightning enemies at triple speed and Shielder enemies with orbiting projectile-blocking shields.",
                "Wave 7 introduces Ghost enemies that turn invisible for five seconds; only Phantom towers can target them while hidden.",
                "Wave 8 sends a large Flyer force: every second enemy in the wave is a Flyer.",
                "Wave 9 introduces Medic enemies that heal nearby allies they touch.",
                "The Present Maze is a Christmas map available December 24-26; some enemies emerge from its present boxes.",
                "Sandbox gives unlimited funds and lives, but does not record campaign progression.",
                "sickman_stickman is not just something in the lore!"
            ]),
        ]),
    ]
    text_width = max(100, surface_width - 76)
    pages = []
    for page_title, sections in page_sections:
        rows = []
        for heading, paragraphs in sections:
            rows.append((heading, True))
            for paragraph in paragraphs:
                current = ""
                for word in paragraph.split():
                    candidate = f"{current} {word}".strip()
                    if current and FONT.size(candidate)[0] > text_width:
                        rows.append((current, False))
                        current = word
                    else:
                        current = candidate
                if current:
                    rows.append((current, False))
            rows.append(("", False))
        pages.append((page_title, rows))
    return pages


def get_wiki_rows(surface_width=760):
    return [row for _, rows in get_wiki_pages(surface_width) for row in rows]


def get_default_wiki_documents(surface_width=760):
    return {
        title: "\n".join(f"## {text}" if is_heading else text for text, is_heading in rows if text)
        for title, rows in get_wiki_pages(surface_width)
    }


def wiki_document_rows(content, surface_width):
    text_width = max(100, surface_width - 76)
    rows = []
    for source_line in str(content).splitlines():
        heading = source_line.startswith("## ")
        line = source_line[3:] if heading else source_line
        if not line:
            rows.append(("", False))
            continue
        current = ""
        heading_pending = heading
        for word in line.split():
            candidate = f"{current} {word}".strip()
            if current and FONT.size(candidate)[0] > text_width:
                rows.append((current, heading_pending))
                heading_pending = False
                current = word
            else:
                current = candidate
        if current:
            rows.append((current, heading_pending))
    return rows


def get_wiki_page_titles(documents=None, surface_width=760):
    titles = [title for title, _ in get_wiki_pages(surface_width)]
    for title in (documents or {}):
        if title not in titles and wiki_sync.is_valid_wiki_page_id(title):
            titles.append(title)
    return titles


def wiki_page_tab_rects(surface, page_titles=None, current_page=0):
    page_titles = page_titles or get_wiki_page_titles(surface_width=surface.get_width())
    visible_count = min(5, len(page_titles))
    first_index = max(0, min(current_page - visible_count + 1, len(page_titles) - visible_count))
    if len(page_titles) > 5:
        left = 58
        right = surface.get_width() - 58
    else:
        left = 20
        right = surface.get_width() - 20
    tab_width = (right - left) // visible_count
    return [
        (index, pygame.Rect(left + offset * tab_width, surface.get_height() - 42, tab_width, 30))
        for offset, index in enumerate(range(first_index, first_index + visible_count))
    ]


def wiki_page_nav_rects(surface, page_count):
    if page_count <= 5:
        return {}
    return {
        "previous": pygame.Rect(20, surface.get_height() - 42, 30, 30),
        "next": pygame.Rect(surface.get_width() - 50, surface.get_height() - 42, 30, 30),
    }


def wiki_scroll_limit(surface_height, surface_width=760, page=0, documents=None):
    pages = get_wiki_pages(surface_width)
    page_titles = get_wiki_page_titles(documents, surface_width)
    page = max(0, min(int(page), len(page_titles) - 1))
    if documents is None:
        rows = pages[page][1]
    else:
        rows = wiki_document_rows(documents.get(page_titles[page], ""), surface_width)
    content_height = sum(29 if is_heading else 9 if not text else 23 for text, is_heading in rows)
    viewport_height = surface_height - 140
    return max(0, content_height - viewport_height)


def wiki_action_button_rects(surface, editing, creating_page=False):
    if creating_page:
        return {
            "create": pygame.Rect(surface.get_width() - 172, 18, 72, 30),
            "cancel": pygame.Rect(surface.get_width() - 92, 18, 72, 30),
        }
    if editing:
        return {
            "save": pygame.Rect(surface.get_width() - 172, 18, 72, 30),
            "cancel": pygame.Rect(surface.get_width() - 92, 18, 72, 30),
        }
    return {
        "new_page": pygame.Rect(surface.get_width() - 218, 18, 108, 30),
        "edit": pygame.Rect(surface.get_width() - 100, 18, 80, 30),
    }


def draw_wiki_window(
    surface,
    scroll_offset=0,
    page=0,
    documents=None,
    editing=False,
    edit_text="",
    sync_status="Local only",
    creating_page=False,
    new_page_title="",
):
    surface.fill((18, 24, 36))
    pages = get_wiki_pages(surface.get_width())
    page_titles = get_wiki_page_titles(documents, surface.get_width())
    page = max(0, min(int(page), len(page_titles) - 1))
    page_title = page_titles[page]
    title_text = "Create Wiki Page" if creating_page else f"Game Wiki / {page_title}"
    title = FONT.render(title_text, True, (255, 225, 145))
    surface.blit(title, (28, 20))
    if creating_page:
        rows = []
    elif documents is None:
        rows = pages[page][1]
    elif page_title in documents:
        current_text = edit_text if editing else documents.get(page_title, "")
        if editing:
            current_text += "_"
        rows = wiki_document_rows(current_text, surface.get_width())
    else:
        rows = []
    current_documents = documents
    if editing:
        current_documents = {**(documents or {}), page_title: edit_text}
    scroll_offset = max(
        0,
        min(
            int(scroll_offset),
            wiki_scroll_limit(surface.get_height(), surface.get_width(), page, current_documents),
        ),
    )
    subtitle = FONT.render(
        f"Title: {new_page_title or '...'}_ | Enter to create | {sync_status}" if creating_page
        else f"Enter text, Return for a new line, Ctrl+S to save | {sync_status}" if editing
        else f"Page {page + 1} of {len(page_titles)} | {sync_status}",
        True,
        (190, 210, 225),
    )
    surface.blit(subtitle, (28, 50))
    for action, rect in wiki_action_button_rects(surface, editing, creating_page).items():
        pygame.draw.rect(surface, (75, 120, 85) if action in {"save", "create"} else (70, 85, 100), rect, border_radius=5)
        label_text = {"new_page": "New Page"}.get(action, action.title())
        label = FONT.render(label_text, True, (255, 255, 255))
        surface.blit(label, label.get_rect(center=rect.center))

    viewport = pygame.Rect(20, 88, surface.get_width() - 40, surface.get_height() - 140)
    previous_clip = surface.get_clip()
    surface.set_clip(viewport)
    y = viewport.top - scroll_offset
    for text, is_heading in rows:
        if is_heading:
            y += 5
            color = (255, 220, 135)
            font = FONT
            line_height = 29
        else:
            color = (200, 215, 230)
            font = FONT
            line_height = 9 if not text else 23
        if text:
            surface.blit(font.render(text, True, color), (32, y))
        y += line_height
    surface.set_clip(previous_clip)

    max_scroll = wiki_scroll_limit(surface.get_height(), surface.get_width(), page, current_documents)
    if max_scroll > 0:
        track = pygame.Rect(surface.get_width() - 14, viewport.top, 4, viewport.height)
        content_height = sum(29 if is_heading else 9 if not text else 23 for text, is_heading in rows)
        thumb_height = max(24, int(track.height * viewport.height / content_height))
        thumb_travel = track.height - thumb_height
        thumb_y = track.top + int(thumb_travel * scroll_offset / max_scroll)
        pygame.draw.rect(surface, (65, 78, 91), track, border_radius=2)
        pygame.draw.rect(surface, (170, 205, 180), (track.x, thumb_y, track.width, thumb_height), border_radius=2)
    for tab_index, tab_rect in wiki_page_tab_rects(surface, page_titles, page):
        tab_title = page_titles[tab_index]
        selected = tab_index == page
        pygame.draw.rect(surface, (68, 105, 83) if selected else (44, 55, 68), tab_rect, border_radius=4)
        pygame.draw.rect(surface, (170, 210, 170) if selected else (95, 110, 125), tab_rect, 1, border_radius=4)
        display_title = tab_title
        while display_title and FONT.size(display_title)[0] > tab_rect.width - 10:
            display_title = display_title[:-1]
        if display_title != tab_title:
            display_title = display_title[:-3] + "..." if len(display_title) > 3 else "..."
        label = FONT.render(display_title, True, (255, 255, 255))
        surface.blit(label, label.get_rect(center=tab_rect.center))
    for direction, nav_rect in wiki_page_nav_rects(surface, len(page_titles)).items():
        pygame.draw.rect(surface, (54, 68, 80), nav_rect, border_radius=4)
        glyph = "<" if direction == "previous" else ">"
        label = FONT.render(glyph, True, (235, 240, 245))
        surface.blit(label, label.get_rect(center=nav_rect.center))
    return scroll_offset


def run_wiki_window():
    surface = pygame.display.set_mode((760, 680))
    pygame.display.set_icon(APP_ICON)
    pygame.display.set_caption("Game Wiki")
    clock = pygame.time.Clock()
    running = True
    scroll_offset = 0
    current_page = 0
    defaults = get_default_wiki_documents(surface.get_width())
    page_documents, sync_status = wiki_sync.load_wiki_pages(defaults)
    editing = False
    creating_page = False
    edit_text = ""
    new_page_title = ""
    refresh_elapsed = 0.0

    def save_current_page():
        nonlocal editing, sync_status
        page_title = get_wiki_page_titles(page_documents, surface.get_width())[current_page]
        saved, sync_status = wiki_sync.save_wiki_page(page_title, edit_text, page_documents)
        if saved:
            page_documents[page_title] = edit_text
            editing = False
            pygame.key.stop_text_input()

    def create_new_page():
        nonlocal current_page, creating_page, editing, edit_text, sync_status, scroll_offset
        page_title = new_page_title.strip()
        existing_titles = get_wiki_page_titles(page_documents, surface.get_width())
        if not wiki_sync.is_valid_wiki_page_id(page_title):
            sync_status = f"Titles must be 1-{wiki_sync.MAX_WIKI_PAGE_ID_LENGTH} characters"
            return
        if any(title.casefold() == page_title.casefold() for title in existing_titles):
            sync_status = "That page already exists"
            return

        page_documents[page_title] = ""
        saved, sync_status = wiki_sync.save_wiki_page(page_title, "", page_documents)
        if saved:
            current_page = get_wiki_page_titles(page_documents, surface.get_width()).index(page_title)
            creating_page = False
            editing = True
            edit_text = ""
            scroll_offset = 0

    while running:
        dt = clock.tick(FPS) / 1000.0
        refresh_elapsed += dt
        if refresh_elapsed >= 2.0 and not editing and not creating_page:
            previous_titles = get_wiki_page_titles(page_documents, surface.get_width())
            selected_title = previous_titles[current_page]
            refreshed_pages, sync_status = wiki_sync.load_wiki_pages(defaults)
            if refreshed_pages != page_documents:
                page_documents = refreshed_pages
                refreshed_titles = get_wiki_page_titles(page_documents, surface.get_width())
                if selected_title in refreshed_titles:
                    current_page = refreshed_titles.index(selected_title)
                else:
                    current_page = min(current_page, len(refreshed_titles) - 1)
                scroll_offset = 0
            refresh_elapsed = 0.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and creating_page:
                if event.key == pygame.K_ESCAPE:
                    creating_page = False
                    pygame.key.stop_text_input()
                elif event.key == pygame.K_RETURN:
                    create_new_page()
                elif event.key == pygame.K_BACKSPACE:
                    new_page_title = new_page_title[:-1]
            elif event.type == pygame.KEYDOWN and editing:
                if event.key == pygame.K_ESCAPE:
                    editing = False
                    pygame.key.stop_text_input()
                elif event.key == pygame.K_s and event.mod & pygame.KMOD_CTRL:
                    save_current_page()
                elif event.key == pygame.K_BACKSPACE:
                    edit_text = edit_text[:-1]
                elif event.key == pygame.K_RETURN:
                    if len(edit_text) < wiki_sync.MAX_WIKI_PAGE_LENGTH:
                        edit_text += "\n"
            elif event.type == pygame.TEXTINPUT and editing:
                if len(edit_text) + len(event.text) <= wiki_sync.MAX_WIKI_PAGE_LENGTH:
                    edit_text += event.text
            elif event.type == pygame.TEXTINPUT and creating_page:
                if len(new_page_title) + len(event.text) <= wiki_sync.MAX_WIKI_PAGE_ID_LENGTH:
                    new_page_title += event.text
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_e:
                    page_title = get_wiki_page_titles(page_documents, surface.get_width())[current_page]
                    edit_text = page_documents.get(page_title, "")
                    editing = True
                    pygame.key.start_text_input()
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    direction = 1 if event.key == pygame.K_RIGHT else -1
                    current_page = (current_page + direction) % len(get_wiki_page_titles(page_documents, surface.get_width()))
                    scroll_offset = 0
            elif event.type == pygame.MOUSEWHEEL and not editing and not creating_page:
                scroll_offset -= event.y * 45
                scroll_offset = max(
                    0,
                    min(
                        scroll_offset,
                        wiki_scroll_limit(surface.get_height(), surface.get_width(), current_page, page_documents),
                    ),
                )
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and creating_page:
                action_rects = wiki_action_button_rects(surface, False, True)
                if action_rects["create"].collidepoint(event.pos):
                    create_new_page()
                elif action_rects["cancel"].collidepoint(event.pos):
                    creating_page = False
                    pygame.key.stop_text_input()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and editing:
                action_rects = wiki_action_button_rects(surface, True)
                if action_rects["save"].collidepoint(event.pos):
                    save_current_page()
                elif action_rects["cancel"].collidepoint(event.pos):
                    editing = False
                    pygame.key.stop_text_input()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                action_rects = wiki_action_button_rects(surface, False)
                if action_rects["new_page"].collidepoint(event.pos):
                    creating_page = True
                    new_page_title = ""
                    pygame.key.start_text_input()
                    continue
                if action_rects["edit"].collidepoint(event.pos):
                    page_title = get_wiki_page_titles(page_documents, surface.get_width())[current_page]
                    edit_text = page_documents.get(page_title, "")
                    editing = True
                    pygame.key.start_text_input()
                    continue
                page_titles = get_wiki_page_titles(page_documents, surface.get_width())
                for direction, nav_rect in wiki_page_nav_rects(surface, len(page_titles)).items():
                    if nav_rect.collidepoint(event.pos):
                        offset = 1 if direction == "next" else -1
                        current_page = (current_page + offset) % len(page_titles)
                        scroll_offset = 0
                        break
                for index, tab_rect in wiki_page_tab_rects(surface, page_titles, current_page):
                    if tab_rect.collidepoint(event.pos):
                        current_page = index
                        scroll_offset = 0
                        break
        scroll_offset = draw_wiki_window(
            surface,
            scroll_offset,
            current_page,
            page_documents,
            editing,
            edit_text,
            sync_status,
            creating_page,
            new_page_title,
        )
        pygame.display.flip()
    if editing or creating_page:
        pygame.key.stop_text_input()
    pygame.quit()


def open_wiki_window():
    return subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "--wiki"],
        cwd=os.path.dirname(os.path.abspath(__file__)),
    )


def draw_map_selection(
    surface,
    selected_map,
    sandbox_mode,
    unlocked_maps,
    win_coins,
    unlocked_costumes,
    equipped_costume,
    developer_mode_opened=False,
    costume_window_open=False,
    preview_costume=None,
    hat_text_value="sick-man",
    hat_text_editing=False,
    hat_text_input="sick-man",
    hat_id="classic",
    unlocked_hats=None,
    leg_id="classic",
    unlocked_legs=None,
    suit_id="classic",
    unlocked_suits=None,
    object_id="none",
    unlocked_objects=None,
    achievements=None,
    phone_mode=False,
    seasonal_date=None,
    turkey_speech_visible=False,
    christmas_lights_on=True,
    birthday_balloons_visible=None,
    birthday_balloon_pop_animations=None,
    seasonal_click_animations=None,
):
    unlocked_hats = set(unlocked_hats or {"classic"})
    surface.fill((18, 24, 36))
    Game.draw_home_seasonal_decorations(
        surface,
        seasonal_date,
        turkey_speech_visible=turkey_speech_visible,
        christmas_lights_on=christmas_lights_on,
        birthday_balloons_visible=birthday_balloons_visible,
        birthday_balloon_pop_animations=birthday_balloon_pop_animations,
        seasonal_click_animations=seasonal_click_animations,
    )
    title = FONT.render("Select a map before starting:", True, (255, 255, 255))
    surface.blit(title, (40, 40))
    costume_buttons = {}
    for index, map_name in enumerate(MAPS.keys(), start=1):
        prefix = "> " if map_name == selected_map else "  "
        if map_name in unlocked_maps:
            map_label = map_name
        else:
            map_cost = MAP_UNLOCK_COSTS.get(map_name, MAP_UNLOCK_COST)
            map_label = f"{map_name} ({map_cost} win coins)"
        label = FONT.render(f"{prefix}{index}. {map_label}", True, (220, 220, 220))
        surface.blit(label, (60, 80 + index * 30))
        buy_rect = MAP_BUY_RECTS.get(map_name)
        if buy_rect is not None and map_name not in unlocked_maps:
            pygame.draw.rect(surface, (80, 150, 95), buy_rect, border_radius=5)
            pygame.draw.rect(surface, (160, 230, 170), buy_rect, 2, border_radius=5)
            buy_text = FONT.render("BUY", True, (255, 255, 255))
            surface.blit(
                buy_text,
                (
                    buy_rect.x + (buy_rect.width - buy_text.get_width()) // 2,
                    buy_rect.y + (buy_rect.height - buy_text.get_height()) // 2,
                ),
            )

    sandbox_text = FONT.render(f"Sandbox mode: {'ON' if sandbox_mode else 'OFF'} (Press S)", True, (180, 255, 180) if sandbox_mode else (220, 220, 220))
    surface.blit(sandbox_text, (40, 260))

    unlock_title = FONT.render("Tower unlocks:", True, (255, 255, 255))
    surface.blit(unlock_title, (440, 40))
    unlock_rules = [
        "Basic: start",
        "Rapid: wave 2",
        "Mine: wave 2",
        "Sniper: wave 3",
        "Freeze: wave 4",
        "Boinger: wave 5",
        "Walker: wave 6",
        "Runny Pew-Pew: wave 6",
        "  Mine Tower: ???",
        "   cactus: ???"

    ]
    for index, rule in enumerate(unlock_rules):
        text = FONT.render(rule, True, (220, 220, 220))
        surface.blit(text, (440, 70 + index * 22))

    if developer_mode_opened:
        pygame.draw.rect(surface, (85, 105, 145), HOME_COSTUMES_RECT, border_radius=7)
        pygame.draw.rect(surface, (180, 205, 245), HOME_COSTUMES_RECT, 2, border_radius=7)
        costumes_text = FONT.render("COSTUMES", True, (255, 255, 255))
        surface.blit(
            costumes_text,
            (
                HOME_COSTUMES_RECT.x + (HOME_COSTUMES_RECT.width - costumes_text.get_width()) // 2,
                HOME_COSTUMES_RECT.y + (HOME_COSTUMES_RECT.height - costumes_text.get_height()) // 2,
            ),
        )
        if costume_window_open:
            pygame.draw.rect(surface, (20, 27, 42), HOME_COSTUME_WINDOW_RECT, border_radius=10)
            pygame.draw.rect(surface, (185, 210, 245), HOME_COSTUME_WINDOW_RECT, 2, border_radius=10)
            title = FONT.render("Stickman costumes", True, (255, 255, 255))
            surface.blit(title, (HOME_COSTUME_WINDOW_RECT.x + 24, HOME_COSTUME_WINDOW_RECT.y + 18))
            pygame.draw.rect(surface, (115, 82, 82), HOME_COSTUME_CLOSE_RECT, border_radius=5)
            pygame.draw.rect(surface, (210, 160, 160), HOME_COSTUME_CLOSE_RECT, 2, border_radius=5)
            close_text = FONT.render("Close", True, (255, 255, 255))
            surface.blit(close_text, (HOME_COSTUME_CLOSE_RECT.x + 8, HOME_COSTUME_CLOSE_RECT.y + 3))
            preview_id = preview_costume or equipped_costume
            preview_name = FONT.render(STICKMAN_COSTUMES[preview_id]["name"], True, (255, 225, 145))
            surface.blit(preview_name, (HOME_COSTUME_WINDOW_RECT.x + 330, HOME_COSTUME_WINDOW_RECT.y + 62))
            draw_stickman_preview(
                surface,
                HOME_COSTUME_WINDOW_RECT.x + 430,
                HOME_COSTUME_WINDOW_RECT.y + 165,
                preview_id,
                hat_id=hat_id,
                hat_text=hat_text_value,
                leg_id=leg_id,
                suit_id=suit_id,
                object_id=object_id,
            )
            costumes_section = FONT.render("Costumes", True, (170, 200, 235))
            surface.blit(costumes_section, (HOME_COSTUME_WINDOW_RECT.x + 24, HOME_COSTUME_WINDOW_RECT.y + 42))
            rect = pygame.Rect(HOME_COSTUME_WINDOW_RECT.x + 24, HOME_COSTUME_WINDOW_RECT.y + 62, 250, 28)
            costume_buttons["classic"] = rect
            color = (75, 110, 85) if preview_id == "classic" else (70, 90, 100)
            pygame.draw.rect(surface, color, rect, border_radius=5)
            pygame.draw.rect(surface, (200, 220, 240), rect, 1, border_radius=5)
            label = "Classic (equipped)" if equipped_costume == "classic" else "Classic"
            text = FONT.render(label, True, (240, 240, 240))
            surface.blit(text, (rect.x + 8, rect.y + 5))
            hats_section = FONT.render("Hats", True, (240, 210, 150))
            surface.blit(hats_section, (HOME_COSTUME_WINDOW_RECT.x + 24, HOME_COSTUME_WINDOW_RECT.y + 102))
            hat_text_rect = pygame.Rect(HOME_COSTUME_WINDOW_RECT.x + 24, HOME_COSTUME_WINDOW_RECT.y + 126, 250, 28)
            costume_buttons["hat_text"] = hat_text_rect
            fill_color = (120, 100, 80) if hat_text_editing else (95, 86, 62)
            pygame.draw.rect(surface, fill_color, hat_text_rect, border_radius=5)
            pygame.draw.rect(surface, (240, 216, 180), hat_text_rect, 1, border_radius=5)
            button_label = "Press Enter to save" if hat_text_editing else "Edit hat text (5 win)"
            hat_label = FONT.render(button_label, True, (255, 255, 255))
            surface.blit(hat_label, (hat_text_rect.x + 8, hat_text_rect.y + 5))
            hat_options = [
                "classic",
                "loser",
                "war",
                "wizard",
                "headphones",
                "graduation",
                "bicycle",
                "cardboard",
                "powder",
            ]
            for index, option_id in enumerate(hat_options):
                option_rect = pygame.Rect(
                    HOME_COSTUME_WINDOW_RECT.x + 24,
                    HOME_COSTUME_WINDOW_RECT.y + 160 + index * 34,
                    250,
                    28,
                )
                button_id = f"hat_{option_id}"
                costume_buttons[button_id] = option_rect
                is_equipped = hat_id == option_id
                is_unlocked = option_id in unlocked_hats
                pygame.draw.rect(
                    surface,
                    (75, 110, 85) if is_equipped else (70, 90, 100) if is_unlocked else (95, 86, 62),
                    option_rect,
                    border_radius=5,
                )
                pygame.draw.rect(surface, (200, 220, 240), option_rect, 1, border_radius=5)
                hat_info = STICKMAN_HATS[option_id]
                if is_equipped:
                    option_label = f"{hat_info['name']} (equipped)"
                elif is_unlocked:
                    option_label = hat_info["name"]
                elif hat_info["price"]:
                    option_label = f"{hat_info['name']} ({hat_info['price']} win)"
                else:
                    option_label = hat_info["name"]
                option_surface = FONT.render(option_label, True, (255, 255, 255))
                surface.blit(option_surface, (option_rect.x + 8, option_rect.y + 5))
            hat_text_value_surface = FONT.render(f"Current text: {hat_text_value}", True, (255, 245, 180))
            surface.blit(hat_text_value_surface, (HOME_COSTUME_WINDOW_RECT.x + 330, HOME_COSTUME_WINDOW_RECT.y + 210))
            if hat_text_editing:
                input_rect = pygame.Rect(HOME_COSTUME_WINDOW_RECT.x + 330, HOME_COSTUME_WINDOW_RECT.y + 236, 220, 28)
                pygame.draw.rect(surface, (70, 90, 105), input_rect, border_radius=5)
                pygame.draw.rect(surface, (200, 220, 245), input_rect, 1, border_radius=5)
                input_surface = FONT.render(hat_text_input, True, (255, 255, 255))
                surface.blit(input_surface, (input_rect.x + 8, input_rect.y + 5))
            legs_section = FONT.render("Legs", True, (180, 245, 200))
            surface.blit(legs_section, (HOME_COSTUME_WINDOW_RECT.x + 330, HOME_COSTUME_WINDOW_RECT.y + 240))
            leg_options = ["classic", "hermes", "boots"]
            for index, option_id in enumerate(leg_options):
                leg_rect = pygame.Rect(HOME_COSTUME_WINDOW_RECT.x + 330, HOME_COSTUME_WINDOW_RECT.y + 262 + index * 34, 180, 28)
                option_key = f"leg_{option_id}"
                costume_buttons[option_key] = leg_rect
                is_equipped = leg_id == option_id
                is_unlocked = unlocked_legs is not None and option_id in unlocked_legs
                pygame.draw.rect(surface, (75, 110, 85) if is_equipped else (70, 90, 100) if is_unlocked else (95, 86, 62), leg_rect, border_radius=5)
                pygame.draw.rect(surface, (200, 220, 240), leg_rect, 1, border_radius=5)
                info_name = STICKMAN_LEGS[option_id]["name"]
                label_text = f"{info_name} (equipped)" if is_equipped else info_name if is_unlocked else f"{info_name} ({STICKMAN_LEGS[option_id]['price']} win)"
                leg_label = FONT.render(label_text, True, (255, 255, 255))
                surface.blit(leg_label, (leg_rect.x + 8, leg_rect.y + 5))
            suits_section = FONT.render("Suits", True, (200, 175, 255))
            surface.blit(suits_section, (HOME_COSTUME_WINDOW_RECT.x + 330, HOME_COSTUME_WINDOW_RECT.y + 350))
            suit_options = ["classic", "fish", "cactus", "jetpack"]
            for index, option_id in enumerate(suit_options):
                suit_rect = pygame.Rect(HOME_COSTUME_WINDOW_RECT.x + 330, HOME_COSTUME_WINDOW_RECT.y + 372 + index * 34, 180, 28)
                option_key = f"suit_{option_id}"
                costume_buttons[option_key] = suit_rect
                is_equipped = suit_id == option_id
                is_unlocked = unlocked_suits is not None and option_id in unlocked_suits
                pygame.draw.rect(surface, (75, 110, 85) if is_equipped else (70, 90, 100) if is_unlocked else (95, 86, 62), suit_rect, border_radius=5)
                pygame.draw.rect(surface, (200, 220, 240), suit_rect, 1, border_radius=5)
                info_name = STICKMAN_SUITS[option_id]["name"]
                label_text = f"{info_name} (equipped)" if is_equipped else info_name if is_unlocked else f"{info_name} ({STICKMAN_SUITS[option_id]['price']} win)"
                suit_label = FONT.render(label_text, True, (255, 255, 255))
                surface.blit(suit_label, (suit_rect.x + 8, suit_rect.y + 5))
            objects_section = FONT.render("Objects", True, (255, 185, 220))
            surface.blit(objects_section, (HOME_COSTUME_WINDOW_RECT.x + 470, HOME_COSTUME_WINDOW_RECT.y + 442))
            object_options = ["none", "magic_hat", "sword"]
            for index, option_id in enumerate(object_options):
                object_rect = pygame.Rect(HOME_COSTUME_WINDOW_RECT.x + 470, HOME_COSTUME_WINDOW_RECT.y + 462 + index * 24, 180, 22)
                option_key = f"object_{option_id}"
                costume_buttons[option_key] = object_rect
                is_equipped = object_id == option_id
                is_unlocked = unlocked_objects is not None and option_id in unlocked_objects
                pygame.draw.rect(surface, (75, 110, 85) if is_equipped else (70, 90, 100) if is_unlocked else (95, 86, 62), object_rect, border_radius=5)
                pygame.draw.rect(surface, (200, 220, 240), object_rect, 1, border_radius=5)
                info_name = STICKMAN_OBJECTS[option_id]["name"]
                label_text = f"{info_name} (equipped)" if is_equipped else info_name if is_unlocked else f"{info_name} ({STICKMAN_OBJECTS[option_id]['price']} win)"
                object_label = FONT.render(label_text, True, (255, 255, 255))
                surface.blit(object_label, (object_rect.x + 6, object_rect.y + 3))

    if not costume_window_open:
        info = FONT.render("Press Enter to start. Keys 1-5 or click to select unlocked maps.", True, (180, 180, 180))
        surface.blit(info, (40, 300))
        note = FONT.render("You can change tower types after the game starts.", True, (180, 180, 180))
        surface.blit(note, (40, 330))
        coins = FONT.render(f"Win coins: {win_coins}", True, (255, 220, 120))
        surface.blit(coins, (40, 360))

        pygame.draw.rect(surface, (85, 105, 145), BACKSTORY_RECT, border_radius=7)
        pygame.draw.rect(surface, (180, 205, 245), BACKSTORY_RECT, 2, border_radius=7)
        backstory_text = FONT.render("VIEW BACKSTORY", True, (255, 255, 255))
        surface.blit(
            backstory_text,
            (
                BACKSTORY_RECT.x + (BACKSTORY_RECT.width - backstory_text.get_width()) // 2,
                BACKSTORY_RECT.y + (BACKSTORY_RECT.height - backstory_text.get_height()) // 2,
            ),
        )
        draw_achievements_button(surface)
        draw_bestiary_button(surface)
        draw_wiki_button(surface)
        draw_seasonal_maps_button(surface)
        draw_minigames_button(surface)
        if phone_mode:
            pygame.draw.rect(surface, (63, 128, 88), PHONE_START_BUTTON_RECT, border_radius=7)
            pygame.draw.rect(surface, (165, 230, 180), PHONE_START_BUTTON_RECT, 2, border_radius=7)
            start_text = FONT.render("START GAME", True, (255, 255, 255))
            surface.blit(start_text, start_text.get_rect(center=PHONE_START_BUTTON_RECT.center))

        phone_button_color = (73, 132, 88) if phone_mode else (72, 82, 102)
        pygame.draw.rect(surface, phone_button_color, PHONE_MODE_BUTTON_RECT, border_radius=7)
        pygame.draw.rect(surface, (185, 210, 220), PHONE_MODE_BUTTON_RECT, 2, border_radius=7)
        phone_text = FONT.render(
            f"Phone Mode: {'ON' if phone_mode else 'OFF'}",
            True,
            (255, 255, 255),
        )
        surface.blit(phone_text, phone_text.get_rect(center=PHONE_MODE_BUTTON_RECT.center))
    return costume_buttons


def draw_backstory(surface, elapsed=0.0):
    scene_index = min(max(int(max(0.0, elapsed) / BACKSTORY_SCENE_DURATION), 0), BACKSTORY_SCENE_COUNT - 1)
    scene_time = (max(0.0, elapsed) % BACKSTORY_SCENE_DURATION) / BACKSTORY_SCENE_DURATION
    background_colors = ((18, 24, 40), (36, 20, 28), (18, 33, 46), (20, 28, 39))
    surface.fill(background_colors[scene_index])

    pygame.draw.rect(surface, (6, 8, 15), (0, 0, WIDTH, 44))
    pygame.draw.rect(surface, (6, 8, 15), (0, HEIGHT - 44, WIDTH, 44))
    pygame.draw.rect(surface, (44, 49, 58), (0, 410, WIDTH, 186))

    def draw_stickman(x, ground_y, color, bob=0, sick=False):
        y = int(ground_y + bob)
        if sick:
            ink = (250, 250, 250)
            pygame.draw.circle(surface, (255, 220, 90), (x, y - 58), 19)
            pygame.draw.circle(surface, ink, (x, y - 58), 19, 3)
            pygame.draw.circle(surface, (35, 35, 48), (x, y - 19), 12)
            pygame.draw.line(surface, ink, (x, y - 39), (x, y + 20), 8)
            pygame.draw.line(surface, ink, (x, y - 19), (x - 27, y + 2), 7)
            pygame.draw.line(surface, ink, (x, y - 19), (x + 30, y - 4), 7)
            pygame.draw.line(surface, ink, (x, y + 20), (x - 21, y + 54), 7)
            pygame.draw.line(surface, ink, (x, y + 20), (x + 25, y + 54), 7)
            pygame.draw.ellipse(surface, (25, 25, 35), (x - 27, y - 86, 54, 11))
            pygame.draw.rect(surface, (35, 35, 48), (x - 22, y - 105, 44, 21), border_radius=4)
            pygame.draw.rect(surface, (205, 65, 65), (x - 22, y - 91, 44, 7))
            hat_label = pygame.font.SysFont("arial", 8, bold=True).render("sick-man", True, (255, 240, 180))
            surface.blit(hat_label, hat_label.get_rect(center=(x, y - 97)))
            pygame.draw.circle(surface, (255, 220, 90), (x - 5, y - 59), 2)
            pygame.draw.circle(surface, (255, 220, 90), (x + 5, y - 59), 2)
        else:
            pygame.draw.circle(surface, color, (x, y - 58), 19)
            pygame.draw.line(surface, color, (x, y - 39), (x, y + 20), 8)
            pygame.draw.line(surface, color, (x, y - 19), (x - 27, y + 2), 7)
            pygame.draw.line(surface, color, (x, y - 19), (x + 30, y - 4), 7)
            pygame.draw.line(surface, color, (x, y + 20), (x - 21, y + 54), 7)
            pygame.draw.line(surface, color, (x, y + 20), (x + 25, y + 54), 7)

    def draw_enemy(x, y, size, color=(123, 66, 79)):
        pygame.draw.circle(surface, color, (x, y), size)
        pygame.draw.circle(surface, (255, 105, 78), (x - size // 3, y - 2), max(2, size // 6))
        pygame.draw.circle(surface, (255, 105, 78), (x + size // 3, y - 2), max(2, size // 6))

    if scene_index == 0:
        pygame.draw.circle(surface, (115, 69, 57), (WIDTH // 2, 305), 67)
        pygame.draw.circle(surface, (82, 57, 55), (WIDTH // 2, 315), 48)
        for tower_x, height in ((105, 110), (250, 168), (585, 137), (760, 92)):
            pygame.draw.rect(surface, (35, 38, 48), (tower_x - 27, 410 - height, 54, height))
            pygame.draw.polygon(
                surface,
                (29, 33, 44),
                [(tower_x - 35, 410 - height), (tower_x, 382 - height), (tower_x + 35, 410 - height)],
            )
            pygame.draw.line(
                surface,
                (112, 57, 53),
                (tower_x, 410 - height - 20),
                (tower_x, 410 - height + 12),
                3,
            )
            pygame.draw.line(
                surface,
                (112, 57, 53),
                (tower_x, 410 - height - 18),
                (tower_x + 22, 410 - height - 9),
                3,
            )
        for index in range(5):
            smoke_x = 185 + index * 112
            smoke_y = int(292 - ((scene_time * 34 + index * 25) % 70))
            smoke_radius = 15 + index % 3 * 5
            pygame.draw.circle(surface, (57, 60, 69), (smoke_x, smoke_y), smoke_radius)
        for debris_x, debris_y, debris_size in ((305, 390, 18), (520, 378, 25), (670, 397, 15)):
            pygame.draw.line(
                surface,
                (139, 103, 75),
                (debris_x - debris_size, debris_y - debris_size // 2),
                (debris_x + debris_size, debris_y + debris_size // 2),
                6,
            )
            pygame.draw.line(
                surface,
                (139, 103, 75),
                (debris_x - debris_size // 2, debris_y + debris_size),
                (debris_x + debris_size // 2, debris_y - debris_size),
                6,
            )
    elif scene_index == 1:
        pygame.draw.circle(surface, (232, 179, 110), (WIDTH - 110, 178), 40)
        pygame.draw.polygon(surface, (73, 62, 53), [(365, 250), (475, 250), (WIDTH, 410), (0, 410)])
        draw_stickman(WIDTH // 2 - 54, 350, (205, 211, 199), math.sin(scene_time * math.tau) * 3)
        sick_bob = math.sin(scene_time * math.tau + 1.4) * 5
        draw_stickman(WIDTH // 2 + 60, 350, (255, 220, 90), sick_bob, sick=True)
        for index in range(3):
            sweat_y = int(250 + ((scene_time * 60 + index * 26) % 54))
            pygame.draw.circle(surface, (131, 215, 236), (WIDTH // 2 + 82 + index * 9, sweat_y), 4)
    elif scene_index == 2:
        pygame.draw.polygon(surface, (80, 68, 58), [(340, 220), (500, 220), (WIDTH, 410), (0, 410)])
        pygame.draw.polygon(surface, (117, 91, 64), [(407, 220), (433, 220), (WIDTH // 2 + 100, 410), (WIDTH // 2 - 100, 410)])
        for index in range(9):
            progress = (scene_time * 0.75 + index / 9) % 1
            enemy_x = int(WIDTH // 2 + math.sin(index * 2.4) * (12 + progress * 175))
            enemy_y = int(242 + progress * 154)
            size = int(7 + progress * 13)
            draw_enemy(enemy_x, enemy_y, size)
            if index % 3 == 0:
                pygame.draw.line(surface, (112, 76, 57), (enemy_x, enemy_y + size), (enemy_x - 7, enemy_y + size + 12), 3)
                pygame.draw.line(surface, (112, 76, 57), (enemy_x, enemy_y + size), (enemy_x + 7, enemy_y + size + 12), 3)
        draw_stickman(95, 355, (205, 211, 199), math.sin(scene_time * math.tau) * 2)
        draw_stickman(155, 355, (255, 220, 90), math.sin(scene_time * math.tau + 1.4) * 4, sick=True)
    else:
        shield_glow = pygame.Surface((WIDTH, 360), pygame.SRCALPHA)
        shield_radius = int(95 + 12 * math.sin(scene_time * math.tau))
        pygame.draw.circle(shield_glow, (102, 215, 139, 30), (WIDTH // 2 + 28, 223), shield_radius)
        surface.blit(shield_glow, (0, 100))
        pygame.draw.arc(surface, (125, 232, 151), (WIDTH // 2 - 82, 189, 220, 220), -1.35, 1.35, 5)
        draw_stickman(WIDTH // 2 - 50, 365, (205, 211, 199), math.sin(scene_time * math.tau) * 2)
        draw_stickman(WIDTH // 2 + 31, 365, (255, 220, 90), math.sin(scene_time * math.tau + 1.4) * 4, sick=True)
        for index in range(6):
            enemy_x = int(120 + index * 47 + math.sin(scene_time * math.tau + index) * 4)
            enemy_y = 295 + index % 2 * 35
            draw_enemy(enemy_x, enemy_y, 14, (106, 58, 73))
        for index in range(5):
            mote_angle = scene_time * math.tau + index * math.tau / 5
            mote_x = int(WIDTH // 2 + 28 + math.cos(mote_angle) * 92)
            mote_y = int(289 + math.sin(mote_angle) * 68)
            pygame.draw.circle(surface, (166, 255, 178), (mote_x, mote_y), 5)
        pygame.draw.circle(surface, (119, 231, 153), (WIDTH // 2 - 94, 286), 13)

    title = BACKSTORY_TITLE_FONT.render("The Monster Roads", True, (255, 224, 155))
    surface.blit(title, title.get_rect(center=(WIDTH // 2, 105)))
    subtitle = FONT.render(BACKSTORY_STORY_LINES[scene_index], True, (230, 233, 239))
    surface.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 510)))

    progress_width = int((elapsed % BACKSTORY_DURATION) / BACKSTORY_DURATION * (WIDTH - 80))
    pygame.draw.rect(surface, (75, 79, 91), (40, HEIGHT - 18, WIDTH - 80, 4), border_radius=2)
    pygame.draw.rect(surface, (230, 190, 105), (40, HEIGHT - 18, progress_width, 4), border_radius=2)
    controls = FONT.render("Click or press Esc to skip", True, (180, 192, 208))
    surface.blit(controls, controls.get_rect(center=(WIDTH // 2, HEIGHT - 29)))
    return scene_index


DEVELOPER_CONTROL_ENEMIES = (
    ("ground", "Ground"),
    ("flyer", "Flyer"),
    ("shooter", "Shooter"),
    ("lightning", "Lightning"),
    ("shielder", "Shielder"),
    ("ghost", "Ghost"),
    ("medic", "Medic"),
)
DEVELOPER_CONTROLS_SIZE = (460, 555)


def draw_developer_controls(
    surface,
    selected_enemy_type="ground",
    enemies_paused=False,
    insta_cash=False,
):
    surface.fill((20, 27, 40))
    title = BACKSTORY_TITLE_FONT.render("Developer Controls", True, (255, 220, 110))
    surface.blit(title, (20, 16))
    subtitle = FONT.render("Select an enemy to spawn into the running game.", True, (190, 205, 220))
    surface.blit(subtitle, (20, 56))

    buttons = {}
    for index, (enemy_type, label) in enumerate(DEVELOPER_CONTROL_ENEMIES):
        column = index % 2
        row = index // 2
        rect = pygame.Rect(20 + column * 210, 92 + row * 42, 195, 34)
        buttons[enemy_type] = rect
        fill = (110, 150, 88) if enemy_type == selected_enemy_type else (62, 76, 96)
        pygame.draw.rect(surface, fill, rect, border_radius=6)
        pygame.draw.rect(surface, (180, 205, 220), rect, 1, border_radius=6)
        label_surface = FONT.render(label, True, (255, 255, 255))
        surface.blit(label_surface, label_surface.get_rect(center=rect.center))

    buttons["spawn"] = pygame.Rect(20, 260, 420, 42)
    pygame.draw.rect(surface, (140, 90, 60), buttons["spawn"], border_radius=6)
    pygame.draw.rect(surface, (250, 200, 180), buttons["spawn"], 2, border_radius=6)
    spawn_label = FONT.render(f"Spawn {selected_enemy_type.title()}", True, (255, 255, 255))
    surface.blit(spawn_label, spawn_label.get_rect(center=buttons["spawn"].center))

    buttons["toggle_pause"] = pygame.Rect(20, 314, 420, 38)
    pause_color = (130, 75, 65) if not enemies_paused else (75, 125, 85)
    pygame.draw.rect(surface, pause_color, buttons["toggle_pause"], border_radius=6)
    pygame.draw.rect(surface, (225, 210, 195), buttons["toggle_pause"], 1, border_radius=6)
    pause_label = "Resume enemies" if enemies_paused else "Pause enemies"
    pause_surface = FONT.render(pause_label, True, (255, 255, 255))
    surface.blit(pause_surface, pause_surface.get_rect(center=buttons["toggle_pause"].center))

    buttons["toggle_insta_cash"] = pygame.Rect(20, 360, 420, 38)
    insta_cash_color = (75, 125, 85) if insta_cash else (62, 76, 96)
    pygame.draw.rect(surface, insta_cash_color, buttons["toggle_insta_cash"], border_radius=6)
    pygame.draw.rect(surface, (180, 205, 220), buttons["toggle_insta_cash"], 1, border_radius=6)
    insta_cash_label = f"Insta Cash: {'ON' if insta_cash else 'OFF'}"
    insta_cash_surface = FONT.render(insta_cash_label, True, (255, 255, 255))
    surface.blit(insta_cash_surface, insta_cash_surface.get_rect(center=buttons["toggle_insta_cash"].center))

    buttons["move_up"] = pygame.Rect(198, 408, 64, 34)
    buttons["move_left"] = pygame.Rect(128, 448, 64, 34)
    buttons["move_down"] = pygame.Rect(198, 448, 64, 34)
    buttons["move_right"] = pygame.Rect(268, 448, 64, 34)
    for action, label in (
        ("move_up", "Up"),
        ("move_left", "Left"),
        ("move_down", "Down"),
        ("move_right", "Right"),
    ):
        rect = buttons[action]
        pygame.draw.rect(surface, (62, 76, 96), rect, border_radius=5)
        pygame.draw.rect(surface, (180, 205, 220), rect, 1, border_radius=5)
        text = FONT.render(label, True, (255, 255, 255))
        surface.blit(text, text.get_rect(center=rect.center))
    move_hint = FONT.render("Move all living enemies", True, (190, 205, 220))
    surface.blit(move_hint, move_hint.get_rect(center=(230, 493)))
    drag_hint = FONT.render("You can also drag enemies in the game window.", True, (190, 205, 220))
    surface.blit(drag_hint, drag_hint.get_rect(center=(230, 530)))
    return buttons


def apply_developer_control_command(game, command):
    if not game or not game.developer_mode or not isinstance(command, dict):
        return command.get("action") != "close" if isinstance(command, dict) else True
    action = command.get("action")
    if action == "close":
        return False
    if action == "select_enemy":
        game.set_developer_spawn_type(command.get("enemy_type"))
    elif action == "spawn":
        game.developer_spawn_enemy()
    elif action == "toggle_pause":
        game.toggle_enemy_pause()
    elif action == "toggle_insta_cash":
        game.insta_cash = not game.insta_cash
    elif action == "move":
        movement = {
            "up": (0, -20),
            "left": (-20, 0),
            "down": (0, 20),
            "right": (20, 0),
        }.get(command.get("direction"))
        if movement is not None:
            game.move_enemies(*movement)
    return True


def run_developer_controls_window(connection):
    pygame.display.set_mode(DEVELOPER_CONTROLS_SIZE)
    pygame.display.set_icon(APP_ICON)
    pygame.display.set_caption("Tower Defense - Developer Controls")
    clock = pygame.time.Clock()
    selected_enemy_type = "ground"
    enemies_paused = False
    insta_cash = False
    running = True
    while running:
        clock.tick(30)
        while connection.poll():
            state = connection.recv()
            if state is None:
                running = False
                break
            if state.get("type") == "state":
                selected_enemy_type = state["selected_enemy_type"]
                enemies_paused = state["enemies_paused"]
                insta_cash = state["insta_cash"]

        buttons = draw_developer_controls(
            pygame.display.get_surface(),
            selected_enemy_type,
            enemies_paused,
            insta_cash,
        )
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                connection.send({"action": "close"})
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for enemy_type, _ in DEVELOPER_CONTROL_ENEMIES:
                    if buttons[enemy_type].collidepoint(event.pos):
                        connection.send({"action": "select_enemy", "enemy_type": enemy_type})
                        selected_enemy_type = enemy_type
                        break
                else:
                    if buttons["spawn"].collidepoint(event.pos):
                        connection.send({"action": "spawn"})
                    elif buttons["toggle_pause"].collidepoint(event.pos):
                        connection.send({"action": "toggle_pause"})
                    elif buttons["toggle_insta_cash"].collidepoint(event.pos):
                        connection.send({"action": "toggle_insta_cash"})
                        insta_cash = not insta_cash
                    else:
                        for direction in ("up", "left", "down", "right"):
                            if buttons[f"move_{direction}"].collidepoint(event.pos):
                                connection.send({"action": "move", "direction": direction})
                                break
        pygame.display.flip()
    connection.close()
    pygame.quit()


def open_developer_controls_window():
    process_context = multiprocessing.get_context("spawn")
    parent_connection, child_connection = process_context.Pipe()
    process = process_context.Process(
        target=run_developer_controls_window,
        args=(child_connection,),
        name="tower-defense-developer-controls",
        daemon=True,
    )
    process.start()
    child_connection.close()
    return process, parent_connection


def close_developer_controls_window(process, connection):
    if process is not None and process.is_alive():
        if connection is not None:
            try:
                connection.send(None)
                process.join(timeout=1)
            except (BrokenPipeError, EOFError, OSError):
                pass
        if process.is_alive():
            process.terminate()
            process.join()
    if connection is not None:
        connection.close()


def phone_tower_button_rects(game):
    available_towers = [
        tower_type
        for tower_type in PHONE_TOWER_CHOICES
        if game.is_tower_unlocked(tower_type)
        and not (
            TOWER_TYPES.get(tower_type, {}).get("win_cost")
            and not game.can_buy_win_tower(tower_type)
        )
    ]
    button_width = 220
    button_height = 62
    horizontal_gap = 12
    vertical_gap = 12
    start_x = PHONE_TOWER_PANEL_RECT.x + 22
    start_y = PHONE_TOWER_PANEL_RECT.y + 76
    return {
        tower_type: pygame.Rect(
            start_x + (index % 3) * (button_width + horizontal_gap),
            start_y + (index // 3) * (button_height + vertical_gap),
            button_width,
            button_height,
        )
        for index, tower_type in enumerate(available_towers)
    }


def select_phone_tower(game, tower_type):
    if tower_type not in PHONE_TOWER_CHOICES or not game.is_tower_unlocked(tower_type):
        return False
    if TOWER_TYPES.get(tower_type, {}).get("win_cost") and not game.can_buy_win_tower(tower_type):
        return False
    game.selected_tower = tower_type
    return True


def draw_phone_mode_controls(surface, game, tower_menu_open=False):
    controls = {"tower_button": PHONE_TOWER_BUTTON_RECT}
    pygame.draw.rect(surface, (52, 77, 104), PHONE_TOWER_BUTTON_RECT, border_radius=7)
    pygame.draw.rect(surface, (180, 215, 245), PHONE_TOWER_BUTTON_RECT, 2, border_radius=7)
    selected_info = TOWER_TYPES.get(game.selected_tower, {})
    selected_name = selected_info.get("name", game.selected_tower.title())
    tower_button_text = FONT.render(f"Towers: {selected_name}", True, (255, 255, 255))
    surface.blit(tower_button_text, tower_button_text.get_rect(center=PHONE_TOWER_BUTTON_RECT.center))

    if not tower_menu_open:
        return controls

    panel = pygame.Surface(PHONE_TOWER_PANEL_RECT.size, pygame.SRCALPHA)
    panel.fill((12, 19, 31, 245))
    surface.blit(panel, PHONE_TOWER_PANEL_RECT.topleft)
    pygame.draw.rect(surface, (170, 205, 235), PHONE_TOWER_PANEL_RECT, 2, border_radius=10)
    title = BACKSTORY_TITLE_FONT.render("Choose a tower", True, (255, 230, 160))
    surface.blit(title, (PHONE_TOWER_PANEL_RECT.x + 22, PHONE_TOWER_PANEL_RECT.y + 18))
    pygame.draw.rect(surface, (105, 72, 72), PHONE_TOWER_CLOSE_RECT, border_radius=6)
    pygame.draw.rect(surface, (220, 175, 175), PHONE_TOWER_CLOSE_RECT, 2, border_radius=6)
    close_text = FONT.render("Close", True, (255, 255, 255))
    surface.blit(close_text, close_text.get_rect(center=PHONE_TOWER_CLOSE_RECT.center))
    controls["close"] = PHONE_TOWER_CLOSE_RECT

    for tower_type, rect in phone_tower_button_rects(game).items():
        controls[tower_type] = rect
        tower_info = TOWER_TYPES.get(tower_type, {})
        if tower_type == "mine":
            label = "Mine"
            cost_label = f"${MINE_COST}"
        elif tower_type == "walker":
            label = "Walker"
            cost_label = f"${WALKER_COST}"
        else:
            label = tower_info["name"]
            cost_label = (
                f"{tower_info['win_cost']} win coins"
                if tower_info.get("win_cost")
                else f"${tower_info['cost']}"
            )
        is_selected = game.selected_tower == tower_type
        fill_color = (65, 112, 80) if is_selected else (47, 62, 82)
        border_color = (175, 235, 170) if is_selected else (130, 165, 195)
        pygame.draw.rect(surface, fill_color, rect, border_radius=7)
        pygame.draw.rect(surface, border_color, rect, 2, border_radius=7)
        name_text = FONT.render(label, True, (255, 255, 255))
        cost_text = FONT.render(cost_label, True, (205, 220, 235))
        surface.blit(name_text, name_text.get_rect(center=(rect.centerx, rect.y + 21)))
        surface.blit(cost_text, cost_text.get_rect(center=(rect.centerx, rect.y + 45)))
    return controls


def phone_touch_to_mouse_event(event):
    if event.type in (pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION):
        position = (round(event.x * WIDTH), round(event.y * HEIGHT))
        if event.type == pygame.FINGERDOWN:
            return pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"pos": position, "button": 1},
            )
        if event.type == pygame.FINGERUP:
            return pygame.event.Event(
                pygame.MOUSEBUTTONUP,
                {"pos": position, "button": 1},
            )
        return pygame.event.Event(
            pygame.MOUSEMOTION,
            {
                "pos": position,
                "rel": (round(event.dx * WIDTH), round(event.dy * HEIGHT)),
                "buttons": (1, 0, 0),
            },
        )
    if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP) and getattr(event, "touch", False):
        return None
    return event


def main():
    check_achievements()
    selected_map = DEFAULT_MAP
    sandbox_mode = False
    phone_mode = False
    phone_tower_menu_open = False
    phone_tower_controls = {}
    unlocked_maps = load_unlocked_maps()
    _, menu_win_coins = load_progress()
    menu_developer_mode_opened = load_developer_mode_state()
    menu_stickman_costumes, menu_equipped_costume = load_stickman_costumes()
    menu_stickman_hat_text = load_stickman_hat_text()
    menu_stickman_hat = load_stickman_hat()
    menu_stickman_hats = load_stickman_hats()
    menu_stickman_legs = load_stickman_legs_unlocked()
    menu_stickman_leg = load_stickman_legs()
    menu_stickman_suits = load_stickman_suits()
    menu_stickman_suit = load_stickman_suit()
    menu_stickman_objects = load_stickman_objects()
    menu_stickman_object = "none"
    menu_hat_text_editing = False
    menu_hat_text_input = menu_stickman_hat_text
    game = None
    in_menu = True
    show_backstory = False
    backstory_time = 0.0
    show_costume_window = False
    show_seasonal_menu = False
    show_minigames_menu = False
    seasonal_date = date.today()
    seasonal_calendar_month = seasonal_date.replace(day=1)
    seasonal_maps_scroll_offset = 0
    seasonal_code_buffer = ""
    seasonal_date_panel_open = False
    seasonal_date_buttons = {}
    selected_minigame = "slots"
    minigames_symbols = (None, None, None)
    minigames_message = ""
    minigames_spinning = False
    minigames_stopped_count = 0
    minigames_spin_timer = 0.0
    minigames_spin_phase = 0
    mole_playing = False
    mole_time_left = 0.0
    mole_score = 0
    mole_entities_appeared = 0
    mole_monsters_appeared = 0
    mole_coins_earned = 0
    mole_coins_lost = 0
    mole_target_index = None
    mole_entity_kind = None
    mole_entity_type = None
    mole_change_timer = 0.0
    turkey_speech_timer = 0.0
    christmas_lights_on = set(range(len(christmas_light_positions())))
    birthday_balloons_visible = set(
        range(
            len(HOME_BIRTHDAY_BALLOON_POINTS)
            + len(HOME_BIRTHDAY_SMALL_BALLOON_POINTS)
        )
    )
    birthday_balloon_pop_animations = {}
    seasonal_click_animations = []
    preview_costume = menu_equipped_costume
    running = True
    menu_costume_buttons = {}
    menu_seasonal_map_buttons = {}
    achievements_process = None
    wiki_process = None
    tower_directory_process = None
    developer_controls_process = None
    developer_controls_connection = None
    developer_controls_game = None
    developer_controls_dismissed = False
    developer_controls_last_state = None
    achievement_check_timer = 0.0
    achievement_animation_time = 0.0
    current_music_track = None

    while running:
        dt = CLOCK.tick(FPS) / 1000.0
        turkey_speech_timer = max(0.0, turkey_speech_timer - dt)
        for balloon_index in tuple(birthday_balloon_pop_animations):
            time_left = birthday_balloon_pop_animations[balloon_index] - dt
            if time_left <= 0:
                del birthday_balloon_pop_animations[balloon_index]
            else:
                birthday_balloon_pop_animations[balloon_index] = time_left
        seasonal_click_animations = [
            (theme, center, color, time_left - dt)
            for theme, center, color, time_left in seasonal_click_animations
            if time_left > dt
        ]
        if in_menu and show_backstory:
            backstory_time += dt
            if backstory_time >= BACKSTORY_DURATION:
                show_backstory = False
                backstory_time = 0.0
        current_music_track = update_background_music(
            current_music_track,
            in_menu and show_backstory,
            not in_menu and game is not None and not game.game_over,
        )
        achievement_animation_time += dt
        achievement_check_timer = update_achievement_check_timer(achievement_check_timer, dt, game)
        update_achievement_popups(dt)
        if in_menu:
            menu_developer_mode_opened = load_developer_mode_state()
            menu_stickman_costumes, menu_equipped_costume = load_stickman_costumes()
            menu_stickman_hat_text = load_stickman_hat_text()
            menu_stickman_hat = load_stickman_hat()
            menu_stickman_hats = load_stickman_hats()
            menu_stickman_legs = load_stickman_legs_unlocked()
            menu_stickman_leg = load_stickman_legs()
            menu_stickman_suit = load_stickman_suit()
            menu_stickman_object = load_stickman_object()
            preview_costume = menu_equipped_costume
            if not menu_hat_text_editing:
                menu_hat_text_input = menu_stickman_hat_text

        for event in pygame.event.get():
            if phone_mode or in_menu:
                event = phone_touch_to_mouse_event(event)
                if event is None:
                    continue
            if (
                event.type == pygame.KEYDOWN
                and event.unicode
                and event.unicode.isprintable()
                and not in_menu
                and game is not None
                and not seasonal_date_panel_open
            ):
                game.register_cheat_key(event.unicode)
            if (
                event.type == pygame.KEYDOWN
                and event.unicode
                and event.unicode.isprintable()
                and not (in_menu and show_costume_window and menu_hat_text_editing)
                and not seasonal_date_panel_open
            ):
                seasonal_code = "seasonal_bob"
                code_candidate = seasonal_code_buffer + event.unicode.lower()
                if seasonal_code.startswith(code_candidate):
                    seasonal_code_buffer = code_candidate
                else:
                    seasonal_code_buffer = event.unicode.lower() if seasonal_code.startswith(event.unicode.lower()) else ""
                if seasonal_code_buffer == "seasonal_bob":
                    seasonal_date_panel_open = True
                    seasonal_calendar_month = seasonal_date.replace(day=1)
                    seasonal_code_buffer = ""
                    continue
                if seasonal_code_buffer:
                    continue
            if event.type == pygame.QUIT:
                running = False
            elif seasonal_date_panel_open:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        seasonal_date_panel_open = False
                    elif event.key == pygame.K_LEFT:
                        seasonal_calendar_month = shift_calendar_month(seasonal_calendar_month, -1)
                    elif event.key == pygame.K_RIGHT:
                        seasonal_calendar_month = shift_calendar_month(seasonal_calendar_month, 1)
                    elif event.key == pygame.K_PAGEUP:
                        seasonal_calendar_month = shift_calendar_month(seasonal_calendar_month, -12)
                    elif event.key == pygame.K_PAGEDOWN:
                        seasonal_calendar_month = shift_calendar_month(seasonal_calendar_month, 12)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if seasonal_date_buttons["previous_month"].collidepoint(event.pos):
                        seasonal_calendar_month = shift_calendar_month(seasonal_calendar_month, -1)
                    elif seasonal_date_buttons["next_month"].collidepoint(event.pos):
                        seasonal_calendar_month = shift_calendar_month(seasonal_calendar_month, 1)
                    elif seasonal_date_buttons["close"].collidepoint(event.pos):
                        seasonal_date_panel_open = False
                    else:
                        for day, rect in seasonal_date_buttons["days"].items():
                            if rect.collidepoint(event.pos):
                                seasonal_date = date(
                                    seasonal_calendar_month.year,
                                    seasonal_calendar_month.month,
                                    day,
                                )
                                seasonal_date_panel_open = False
                                break
                continue
            elif event.type == pygame.MOUSEWHEEL and in_menu and show_seasonal_menu:
                seasonal_maps_scroll_offset = clamp(
                    seasonal_maps_scroll_offset - event.y * 45,
                    0,
                    seasonal_maps_scroll_limit(len(SEASONAL_MAPS)),
                )
            elif event.type == pygame.KEYDOWN:
                if in_menu:
                    if show_backstory:
                        if event.key in (pygame.K_ESCAPE, pygame.K_SPACE):
                            show_backstory = False
                            backstory_time = 0.0
                        continue
                    if show_seasonal_menu:
                        if event.key == pygame.K_ESCAPE:
                            show_seasonal_menu = False
                        elif event.key == pygame.K_HOME:
                            seasonal_maps_scroll_offset = 0
                        elif event.key == pygame.K_END:
                            seasonal_maps_scroll_offset = seasonal_maps_scroll_limit(len(SEASONAL_MAPS))
                        elif event.key in (pygame.K_UP, pygame.K_PAGEUP):
                            scroll_step = (
                                SEASONAL_MAPS_VIEWPORT_RECT.height
                                if event.key == pygame.K_PAGEUP
                                else 64
                            )
                            seasonal_maps_scroll_offset = max(
                                0,
                                seasonal_maps_scroll_offset - scroll_step,
                            )
                        elif event.key in (pygame.K_DOWN, pygame.K_PAGEDOWN):
                            scroll_step = (
                                SEASONAL_MAPS_VIEWPORT_RECT.height
                                if event.key == pygame.K_PAGEDOWN
                                else 64
                            )
                            seasonal_maps_scroll_offset = min(
                                seasonal_maps_scroll_limit(len(SEASONAL_MAPS)),
                                seasonal_maps_scroll_offset + scroll_step,
                            )
                        continue
                    if show_minigames_menu:
                        if event.key == pygame.K_ESCAPE:
                            show_minigames_menu = False
                        elif event.key == pygame.K_RETURN:
                            if selected_minigame == "slots" and minigames_spinning:
                                (
                                    menu_win_coins,
                                    minigames_stopped_count,
                                    minigames_message,
                                    round_complete,
                                ) = stop_slot_machine(
                                    minigames_symbols,
                                    minigames_stopped_count,
                                    menu_win_coins,
                                    unlocked_maps,
                                )
                                minigames_spinning = not round_complete
                            elif selected_minigame == "slots" and not mole_playing:
                                (
                                    menu_win_coins,
                                    minigames_symbols,
                                    minigames_message,
                                    minigames_spinning,
                                ) = start_slot_machine(menu_win_coins, unlocked_maps)
                                minigames_stopped_count = 0
                                minigames_spin_timer = 0.0
                                minigames_spin_phase = 0
                            elif selected_minigame == "whack_a_mole" and not mole_playing:
                                if minigames_spinning:
                                    minigames_message = "Finish the slot-machine round first."
                                else:
                                    (
                                        menu_win_coins,
                                        mole_playing,
                                        mole_time_left,
                                        mole_score,
                                        mole_target_index,
                                        mole_entity_kind,
                                        mole_entity_type,
                                        mole_entities_appeared,
                                        mole_monsters_appeared,
                                        minigames_message,
                                    ) = start_whack_a_mole(menu_win_coins, unlocked_maps)
                                    if mole_playing:
                                        mole_coins_earned = 0
                                        mole_coins_lost = 0
                                    mole_change_timer = 0.0
                        continue
                    if show_costume_window and menu_hat_text_editing:
                        if event.key == pygame.K_ESCAPE:
                            menu_hat_text_editing = False
                            menu_hat_text_input = menu_stickman_hat_text
                        elif event.key == pygame.K_RETURN:
                            candidate = menu_hat_text_input.strip()[:16]
                            if candidate:
                                if sandbox_mode:
                                    menu_stickman_hat_text = candidate
                                elif menu_win_coins >= 5:
                                    menu_win_coins -= 5
                                    menu_stickman_hat_text = candidate
                                    save_unlocks(
                                        load_unlocks(),
                                        menu_win_coins,
                                        unlocked_maps,
                                        highest_cleared_wave=load_highest_cleared_wave(),
                                        stickman_costumes=menu_stickman_costumes,
                                        equipped_stickman_costume=menu_equipped_costume,
                                        developer_mode_opened=menu_developer_mode_opened,
                                        stickman_hat_text=menu_stickman_hat_text,
                                    )
                                else:
                                    candidate = menu_stickman_hat_text
                            menu_hat_text_input = menu_stickman_hat_text
                            menu_hat_text_editing = False
                        elif event.key == pygame.K_BACKSPACE:
                            menu_hat_text_input = menu_hat_text_input[:-1]
                        elif event.unicode and event.unicode.isprintable():
                            if len(menu_hat_text_input) < 16:
                                menu_hat_text_input += event.unicode
                        continue
                    if show_costume_window and event.key == pygame.K_ESCAPE:
                        show_costume_window = False
                        continue
                    if event.unicode and event.unicode.isprintable():
                        if game is not None:
                            game.register_key(event.unicode)
                    if event.key == pygame.K_RETURN:
                        if not is_map_available_for_play(selected_map, seasonal_date):
                            continue
                        game = Game(get_map_path(selected_map), sandbox=sandbox_mode, map_name=selected_map)
                        in_menu = False
                        tower_directory_process = ensure_tower_directory_window(
                            tower_directory_process, game.sandbox
                        )
                    elif event.key == pygame.K_s:
                        sandbox_mode = not sandbox_mode
                    elif event.key in MAP_SELECTION_HOTKEYS:
                        map_name = map_selection_for_hotkey(event.key, unlocked_maps)
                        if map_name is not None:
                            selected_map = map_name
                else:
                    if event.key == pygame.K_r and game.game_over and is_map_available_for_play(selected_map, seasonal_date):
                        game = Game(get_map_path(selected_map), sandbox=game.sandbox, map_name=selected_map)
                    elif event.key == pygame.K_SPACE:
                        game.toggle_enemy_pause()
                    elif event.key == pygame.K_UP:
                        game.move_enemies(0, -20)
                    elif event.key == pygame.K_DOWN:
                        game.move_enemies(0, 20)
                    elif event.key == pygame.K_LEFT:
                        game.move_enemies(-20, 0)
                    elif event.key == pygame.K_RIGHT:
                        game.move_enemies(20, 0)
                    elif event.key == pygame.K_1:
                        game.selected_tower = "basic"
                    elif event.key == pygame.K_2:
                        if game.is_tower_unlocked("rapid"):
                            game.selected_tower = "rapid"
                    elif event.key == pygame.K_3:
                        if game.is_tower_unlocked("sniper"):
                            game.selected_tower = "sniper"
                    elif event.key == pygame.K_4:
                        if game.is_tower_unlocked("mine"):
                            game.selected_tower = "mine"
                    elif event.key == pygame.K_5:
                        if game.is_tower_unlocked("freeze"):
                            game.selected_tower = "freeze"
                    elif event.key == pygame.K_6:
                        if game.is_tower_unlocked("boinger"):
                            game.selected_tower = "boinger"
                    elif event.key == pygame.K_7:
                        if game.is_tower_unlocked("walker"):
                            game.selected_tower = "walker"
                    elif event.key == pygame.K_8:
                        if game.is_tower_unlocked("mine_tower"):
                            game.selected_tower = "mine_tower"
                    elif event.key == pygame.K_9:
                        if game.can_buy_win_tower("warden"):
                            game.selected_tower = "warden"
                    elif event.key == pygame.K_0:
                        if game.can_buy_win_tower("nova"):
                            game.selected_tower = "nova"
                    elif event.key == pygame.K_a:
                        if game.can_buy_win_tower("spawner"):
                            game.selected_tower = "spawner"
                    elif event.key == pygame.K_b:
                        if game.is_tower_unlocked("gunner"):
                            game.selected_tower = "gunner"
                    elif event.key == pygame.K_c:
                        if game.is_tower_unlocked("cactus"):
                            game.selected_tower = "cactus"
                    elif event.key == pygame.K_d:
                        if game.is_tower_unlocked("phantom"):
                            game.selected_tower = "phantom"
                    elif event.key == pygame.K_e:
                        if game.is_tower_unlocked("milk_bob"):
                            game.selected_tower = "milk_bob"
                    elif event.key == pygame.K_t:
                        if tower_directory_process is None or tower_directory_process.poll() is not None:
                            tower_directory_process = open_tower_directory_window(game.sandbox)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if in_menu:
                    balloon_index = home_birthday_balloon_index_at(event.pos, seasonal_date)
                    seasonal_target = home_seasonal_decoration_at(event.pos, seasonal_date)
                    if (
                        not show_backstory
                        and not show_seasonal_menu
                        and not show_minigames_menu
                        and not show_costume_window
                        and seasonal_target is not None
                    ):
                        theme, center, color = seasonal_target
                        seasonal_click_animations.append(
                            (
                                theme,
                                center,
                                color,
                                HOME_SEASONAL_CLICK_ANIMATION_DURATION,
                            )
                        )
                    elif (
                        not show_backstory
                        and not show_seasonal_menu
                        and not show_minigames_menu
                        and not show_costume_window
                        and balloon_index is not None
                        and balloon_index in birthday_balloons_visible
                    ):
                        birthday_balloons_visible.remove(balloon_index)
                        birthday_balloon_pop_animations[balloon_index] = (
                            HOME_BIRTHDAY_BALLOON_POP_DURATION
                        )
                    elif (
                        not show_backstory
                        and not show_seasonal_menu
                        and not show_minigames_menu
                        and not show_costume_window
                        and home_christmas_light_clicked(event.pos, seasonal_date)
                    ):
                        light_index = home_christmas_light_index_at(event.pos, seasonal_date)
                        if light_index is not None:
                            if light_index in christmas_lights_on:
                                christmas_lights_on.remove(light_index)
                            else:
                                christmas_lights_on.add(light_index)
                    elif (
                        not show_backstory
                        and not show_seasonal_menu
                        and not show_minigames_menu
                        and not show_costume_window
                        and home_turkey_clicked(event.pos, seasonal_date)
                    ):
                        turkey_speech_timer = HOME_TURKEY_SPEECH_DURATION
                    elif show_backstory:
                        show_backstory = False
                        backstory_time = 0.0
                    elif show_seasonal_menu:
                        if SEASONAL_MAPS_BACK_RECT.collidepoint(event.pos):
                            show_seasonal_menu = False
                        elif SEASONAL_MAPS_DATE_RECT.collidepoint(event.pos):
                            seasonal_date_panel_open = True
                            seasonal_calendar_month = seasonal_date.replace(day=1)
                        else:
                            for map_name, rect in menu_seasonal_map_buttons.items():
                                if rect.collidepoint(event.pos) and is_seasonal_map_available(map_name, seasonal_date):
                                    selected_map = map_name
                                    game = Game(get_map_path(map_name), sandbox=sandbox_mode, map_name=map_name)
                                    in_menu = False
                                    show_seasonal_menu = False
                                    tower_directory_process = ensure_tower_directory_window(
                                        tower_directory_process, game.sandbox
                                    )
                                    break
                    elif show_minigames_menu:
                        if SLOT_MACHINE_TAB_RECT.collidepoint(event.pos):
                            selected_minigame = "slots"
                            minigames_message = ""
                        elif WHACK_A_MOLE_TAB_RECT.collidepoint(event.pos):
                            selected_minigame = "whack_a_mole"
                            minigames_message = ""
                        elif MINIGAMES_BACK_RECT.collidepoint(event.pos):
                            show_minigames_menu = False
                        elif (
                            selected_minigame == "slots"
                            and SLOT_MACHINE_SPIN_RECT.collidepoint(event.pos)
                        ):
                            if minigames_spinning:
                                (
                                    menu_win_coins,
                                    minigames_stopped_count,
                                    minigames_message,
                                    round_complete,
                                ) = stop_slot_machine(
                                    minigames_symbols,
                                    minigames_stopped_count,
                                    menu_win_coins,
                                    unlocked_maps,
                                )
                                minigames_spinning = not round_complete
                            elif not mole_playing:
                                (
                                    menu_win_coins,
                                    minigames_symbols,
                                    minigames_message,
                                    minigames_spinning,
                                ) = start_slot_machine(menu_win_coins, unlocked_maps)
                                minigames_stopped_count = 0
                                minigames_spin_timer = 0.0
                                minigames_spin_phase = 0
                        elif (
                            selected_minigame == "whack_a_mole"
                            and mole_playing
                            and mole_target_index is not None
                        ):
                            (
                                mole_score,
                                menu_win_coins,
                                mole_target_index,
                                mole_entity_kind,
                                mole_entity_type,
                                mole_entities_appeared,
                                mole_monsters_appeared,
                                hit_mole,
                                coin_delta,
                                minigames_message,
                            ) = whack_a_mole_hit(
                                event.pos,
                                mole_target_index,
                                mole_entity_kind,
                                mole_entity_type,
                                mole_entities_appeared,
                                mole_monsters_appeared,
                                mole_score,
                                menu_win_coins,
                                unlocked_maps,
                            )
                            if hit_mole:
                                mole_change_timer = 0.0
                                mole_coins_earned += max(0, coin_delta)
                                mole_coins_lost += max(0, -coin_delta)
                        elif (
                            selected_minigame == "whack_a_mole"
                            and WHACK_A_MOLE_PLAY_RECT.collidepoint(event.pos)
                            and not mole_playing
                        ):
                            if minigames_spinning:
                                minigames_message = "Finish the slot-machine round first."
                            else:
                                (
                                    menu_win_coins,
                                    mole_playing,
                                    mole_time_left,
                                    mole_score,
                                    mole_target_index,
                                    mole_entity_kind,
                                    mole_entity_type,
                                    mole_entities_appeared,
                                    mole_monsters_appeared,
                                    minigames_message,
                                ) = start_whack_a_mole(menu_win_coins, unlocked_maps)
                                if mole_playing:
                                    mole_coins_earned = 0
                                    mole_coins_lost = 0
                                mole_change_timer = 0.0
                    elif show_costume_window:
                        if HOME_COSTUME_CLOSE_RECT.collidepoint(event.pos):
                            show_costume_window = False
                        else:
                            for costume_id, rect in menu_costume_buttons.items():
                                if rect.collidepoint(event.pos):
                                    if costume_id == "hat_text":
                                        menu_hat_text_editing = True
                                        menu_hat_text_input = menu_stickman_hat_text
                                        break
                                    if costume_id.startswith("hat_"):
                                        selected_hat = costume_id[4:]
                                        if selected_hat not in menu_stickman_hats:
                                            hat_price = STICKMAN_HATS[selected_hat]["price"]
                                            if not sandbox_mode and menu_win_coins < hat_price:
                                                break
                                            if not sandbox_mode:
                                                menu_win_coins -= hat_price
                                            menu_stickman_hats.add(selected_hat)
                                        menu_stickman_hat = selected_hat
                                        if selected_hat != "classic":
                                            achievements = load_achievements()
                                            if not sandbox_mode:
                                                award_achievement(achievements, "first_costume")
                                                save_unlocks(
                                                    load_unlocks(),
                                                    menu_win_coins,
                                                    unlocked_maps,
                                                    stickman_costumes=menu_stickman_costumes,
                                                    equipped_stickman_costume=menu_equipped_costume,
                                                    developer_mode_opened=menu_developer_mode_opened,
                                                    stickman_hat_text=menu_stickman_hat_text,
                                                    stickman_hat=menu_stickman_hat,
                                                    stickman_hats=menu_stickman_hats,
                                                    stickman_legs=menu_stickman_leg,
                                                    stickman_legs_unlocked=menu_stickman_legs,
                                                    stickman_suit=menu_stickman_suit,
                                                    stickman_suits=menu_stickman_suits,
                                                    stickman_object=menu_stickman_object,
                                                    stickman_objects=menu_stickman_objects,
                                                    achievements=achievements,
                                                )
                                    elif costume_id.startswith("leg_"):
                                        selected_leg = costume_id[4:]
                                        if selected_leg not in menu_stickman_legs:
                                            leg_price = STICKMAN_LEGS[selected_leg]["price"]
                                            if not sandbox_mode and menu_win_coins < leg_price:
                                                break
                                            if not sandbox_mode:
                                                menu_win_coins -= leg_price
                                            menu_stickman_legs.add(selected_leg)
                                        menu_stickman_leg = selected_leg
                                        if selected_leg != "classic":
                                            achievements = load_achievements()
                                            if not sandbox_mode:
                                                award_achievement(achievements, "first_costume")
                                                save_unlocks(
                                                    load_unlocks(),
                                                    menu_win_coins,
                                                    unlocked_maps,
                                                    stickman_costumes=menu_stickman_costumes,
                                                    equipped_stickman_costume=menu_equipped_costume,
                                                    developer_mode_opened=menu_developer_mode_opened,
                                                    stickman_hat_text=menu_stickman_hat_text,
                                                    stickman_hat=menu_stickman_hat,
                                                    stickman_hats=menu_stickman_hats,
                                                    stickman_legs=menu_stickman_leg,
                                                    stickman_legs_unlocked=menu_stickman_legs,
                                                    stickman_suit=menu_stickman_suit,
                                                    stickman_suits=menu_stickman_suits,
                                                    stickman_object=menu_stickman_object,
                                                    stickman_objects=menu_stickman_objects,
                                                    achievements=achievements,
                                                )
                                    elif costume_id.startswith("suit_"):
                                        selected_suit = costume_id[5:]
                                        if selected_suit not in menu_stickman_suits:
                                            suit_price = STICKMAN_SUITS[selected_suit]["price"]
                                            if not sandbox_mode and menu_win_coins < suit_price:
                                                break
                                            if not sandbox_mode:
                                                menu_win_coins -= suit_price
                                            menu_stickman_suits.add(selected_suit)
                                        menu_stickman_suit = selected_suit
                                        if selected_suit != "classic":
                                            achievements = load_achievements()
                                            if not sandbox_mode:
                                                award_achievement(achievements, "first_costume")
                                                save_unlocks(
                                                    load_unlocks(),
                                                    menu_win_coins,
                                                    unlocked_maps,
                                                    stickman_costumes=menu_stickman_costumes,
                                                    equipped_stickman_costume=menu_equipped_costume,
                                                    developer_mode_opened=menu_developer_mode_opened,
                                                    stickman_hat_text=menu_stickman_hat_text,
                                                    stickman_hat=menu_stickman_hat,
                                                    stickman_hats=menu_stickman_hats,
                                                    stickman_legs=menu_stickman_leg,
                                                    stickman_legs_unlocked=menu_stickman_legs,
                                                    stickman_suit=menu_stickman_suit,
                                                    stickman_suits=menu_stickman_suits,
                                                    stickman_object=menu_stickman_object,
                                                    stickman_objects=menu_stickman_objects,
                                                    achievements=achievements,
                                                )
                                    elif costume_id.startswith("object_"):
                                        selected_object = costume_id[7:]
                                        if selected_object not in menu_stickman_objects:
                                            object_price = STICKMAN_OBJECTS[selected_object]["price"]
                                            if not sandbox_mode and menu_win_coins < object_price:
                                                break
                                            if not sandbox_mode:
                                                menu_win_coins -= object_price
                                            menu_stickman_objects.add(selected_object)
                                        menu_stickman_object = selected_object
                                        if selected_object != "none":
                                            achievements = load_achievements()
                                            if not sandbox_mode:
                                                award_achievement(achievements, "first_costume")
                                                save_unlocks(
                                                    load_unlocks(),
                                                    menu_win_coins,
                                                    unlocked_maps,
                                                    stickman_costumes=menu_stickman_costumes,
                                                    equipped_stickman_costume=menu_equipped_costume,
                                                    developer_mode_opened=menu_developer_mode_opened,
                                                    stickman_hat_text=menu_stickman_hat_text,
                                                    stickman_hat=menu_stickman_hat,
                                                    stickman_hats=menu_stickman_hats,
                                                    stickman_legs=menu_stickman_leg,
                                                    stickman_legs_unlocked=menu_stickman_legs,
                                                    stickman_suit=menu_stickman_suit,
                                                    stickman_suits=menu_stickman_suits,
                                                    stickman_object=menu_stickman_object,
                                                    stickman_objects=menu_stickman_objects,
                                                    achievements=achievements,
                                                )
                                    else:
                                        preview_costume = costume_id
                                        menu_equipped_costume = costume_id
                                    if not sandbox_mode:
                                        save_unlocks(
                                            load_unlocks(),
                                            menu_win_coins,
                                            unlocked_maps,
                                            stickman_costumes=menu_stickman_costumes,
                                            equipped_stickman_costume=menu_equipped_costume,
                                            developer_mode_opened=menu_developer_mode_opened,
                                            stickman_hat_text=menu_stickman_hat_text,
                                            stickman_hat=menu_stickman_hat,
                                            stickman_hats=menu_stickman_hats,
                                            stickman_legs=menu_stickman_leg,
                                            stickman_legs_unlocked=menu_stickman_legs,
                                            stickman_suit=menu_stickman_suit,
                                            stickman_suits=menu_stickman_suits,
                                            stickman_object=menu_stickman_object,
                                            stickman_objects=menu_stickman_objects,
                                        )
                                    break
                    elif phone_mode and PHONE_START_BUTTON_RECT.collidepoint(event.pos):
                        if is_map_available_for_play(selected_map, seasonal_date):
                            game = Game(
                                get_map_path(selected_map),
                                sandbox=sandbox_mode,
                                map_name=selected_map,
                            )
                            in_menu = False
                            phone_tower_menu_open = False
                            tower_directory_process = ensure_tower_directory_window(
                                tower_directory_process, game.sandbox
                            )
                    elif BACKSTORY_RECT.collidepoint(event.pos):
                        show_backstory = True
                        backstory_time = 0.0
                    elif SEASONAL_MAPS_BUTTON_RECT.collidepoint(event.pos):
                        show_seasonal_menu = True
                    elif MINIGAMES_BUTTON_RECT.collidepoint(event.pos):
                        show_minigames_menu = True
                        if not minigames_spinning:
                            minigames_symbols = (None, None, None)
                            minigames_stopped_count = 0
                            minigames_message = "Match 2: +10 win coins | Match 3: +20 win coins"
                    elif ACHIEVEMENTS_BUTTON_RECT.collidepoint(event.pos):
                        if achievements_process is None or achievements_process.poll() is not None:
                            achievements_process = open_achievements_window()
                    elif BESTIARY_BUTTON_RECT.collidepoint(event.pos):
                        open_bestiary_window()
                    elif WIKI_BUTTON_RECT.collidepoint(event.pos):
                        if wiki_process is None or wiki_process.poll() is not None:
                            wiki_process = open_wiki_window()
                    elif PHONE_MODE_BUTTON_RECT.collidepoint(event.pos):
                        phone_mode = not phone_mode
                        phone_tower_menu_open = False
                    elif menu_developer_mode_opened and HOME_COSTUMES_RECT.collidepoint(event.pos):
                        show_costume_window = True
                    elif any(
                        map_name not in unlocked_maps and rect.collidepoint(event.pos)
                        for map_name, rect in MAP_BUY_RECTS.items()
                    ):
                        for map_name, rect in MAP_BUY_RECTS.items():
                            if rect.collidepoint(event.pos):
                                menu_win_coins, purchased = purchase_map(
                                    map_name, menu_win_coins, unlocked_maps
                                )
                                if purchased:
                                    selected_map = map_name
                                    if not sandbox_mode:
                                        achievements = load_achievements()
                                        if map_name == "Spiral":
                                            award_achievement(achievements, "spiral_map")
                                        save_unlocks(
                                            load_unlocks(),
                                            menu_win_coins,
                                            unlocked_maps,
                                            achievements=achievements,
                                        )
                                break
                    elif not show_costume_window:
                        for map_index, map_name in enumerate(MAPS, start=1):
                            map_row = pygame.Rect(40, 80 + map_index * 30, 350, 26)
                            if map_row.collidepoint(event.pos) and map_name in unlocked_maps:
                                selected_map = map_name
                                break
                elif game.game_over and HOME_BUTTON_RECT.collidepoint(event.pos):
                    in_menu = True
                    game = None
                    show_backstory = False
                    show_costume_window = False
                    phone_tower_menu_open = False
                elif not game.game_over:
                    if phone_mode and phone_tower_menu_open:
                        if PHONE_TOWER_CLOSE_RECT.collidepoint(event.pos):
                            phone_tower_menu_open = False
                        else:
                            for tower_type, rect in phone_tower_controls.items():
                                if tower_type in PHONE_TOWER_CHOICES and rect.collidepoint(event.pos):
                                    if select_phone_tower(game, tower_type):
                                        phone_tower_menu_open = False
                                    break
                    elif phone_mode and PHONE_TOWER_BUTTON_RECT.collidepoint(event.pos):
                        phone_tower_menu_open = True
                    elif game.begin_enemy_drag(event.pos):
                        pass
                    elif game.wave_index + 1 < len(WAVES) and game.wave_button_rect.collidepoint(event.pos):
                        game.start_next_wave()
                    elif not game.upgrade_tower(event.pos):
                        game.place_tower(event.pos)
            elif event.type == pygame.MOUSEMOTION and not in_menu:
                game.drag_enemy(event.pos)
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and not in_menu:
                game.end_enemy_drag()

        if in_menu and show_minigames_menu and minigames_spinning:
            minigames_spin_timer += dt
            if minigames_spin_timer >= 0.08:
                minigames_spin_timer %= 0.08
                minigames_symbols = advance_slot_machine_reels(
                    minigames_symbols,
                    minigames_stopped_count,
                )
                minigames_spin_phase += 1
        if mole_playing:
            (
                mole_time_left,
                mole_change_timer,
                mole_target_index,
                mole_entity_kind,
                mole_entity_type,
                mole_entities_appeared,
                mole_monsters_appeared,
                round_complete,
            ) = update_whack_a_mole_round(
                mole_time_left,
                mole_change_timer,
                mole_target_index,
                mole_entity_kind,
                mole_entity_type,
                mole_entities_appeared,
                mole_monsters_appeared,
                dt,
            )
            if round_complete:
                mole_playing = False
                minigames_message = (
                    f"Time! {mole_monsters_appeared} monsters appeared. "
                    f"You scored {mole_score} points and earned "
                    f"{mole_coins_earned} win coins, losing {mole_coins_lost}."
                )

        if game is not developer_controls_game:
            close_developer_controls_window(
                developer_controls_process,
                developer_controls_connection,
            )
            developer_controls_process = None
            developer_controls_connection = None
            developer_controls_last_state = None
            developer_controls_game = game
            developer_controls_dismissed = False

        if (
            game is not None
            and not in_menu
            and not game.game_over
            and game.developer_mode
            and not developer_controls_dismissed
            and developer_controls_process is None
        ):
            developer_controls_process, developer_controls_connection = open_developer_controls_window()

        if developer_controls_process is not None and (
            game is None or game.game_over or in_menu
        ):
            close_developer_controls_window(
                developer_controls_process,
                developer_controls_connection,
            )
            developer_controls_process = None
            developer_controls_connection = None
            developer_controls_last_state = None
            developer_controls_dismissed = True

        if developer_controls_process is not None:
            if not developer_controls_process.is_alive():
                close_developer_controls_window(
                    developer_controls_process,
                    developer_controls_connection,
                )
                developer_controls_process = None
                developer_controls_connection = None
                developer_controls_last_state = None
                developer_controls_dismissed = True
            else:
                controls_open = True
                while developer_controls_connection.poll():
                    command = developer_controls_connection.recv()
                    if not apply_developer_control_command(game, command):
                        controls_open = False
                        break
                if not controls_open:
                    close_developer_controls_window(
                        developer_controls_process,
                        developer_controls_connection,
                    )
                    developer_controls_process = None
                    developer_controls_connection = None
                    developer_controls_last_state = None
                    developer_controls_dismissed = True

        if in_menu:
            if show_backstory:
                draw_backstory(SCREEN, backstory_time)
            elif show_seasonal_menu:
                menu_seasonal_map_buttons = draw_seasonal_maps_menu(
                    SCREEN,
                    seasonal_date,
                    seasonal_maps_scroll_offset,
                )
            elif show_minigames_menu:
                menu_seasonal_map_buttons = {}
                menu_costume_buttons = {}
                draw_minigames_menu(
                    SCREEN,
                    win_coins=menu_win_coins,
                    symbols=minigames_symbols,
                    message=minigames_message,
                    spinning=minigames_spinning,
                    stopped_count=minigames_stopped_count,
                    spin_phase=minigames_spin_phase,
                    selected_minigame=selected_minigame,
                    mole_playing=mole_playing,
                    mole_time_left=mole_time_left,
                    mole_score=mole_score,
                    mole_monsters_appeared=mole_monsters_appeared,
                    mole_target_index=mole_target_index,
                    mole_entity_kind=mole_entity_kind,
                    mole_entity_type=mole_entity_type,
                    cursor_position=pygame.mouse.get_pos(),
                )
            else:
                menu_seasonal_map_buttons = {}
                menu_costume_buttons = draw_map_selection(
                    SCREEN,
                    selected_map,
                    sandbox_mode,
                    unlocked_maps,
                    menu_win_coins,
                    menu_stickman_costumes,
                    menu_equipped_costume,
                    menu_developer_mode_opened,
                    show_costume_window,
                    preview_costume,
                    menu_stickman_hat_text,
                    menu_hat_text_editing,
                    menu_hat_text_input,
                    menu_stickman_hat,
                    menu_stickman_hats,
                    menu_stickman_leg,
                    menu_stickman_legs,
                    menu_stickman_suit,
                    menu_stickman_suits,
                    menu_stickman_object,
                    menu_stickman_objects,
                    load_achievements(),
                    phone_mode=phone_mode,
                    seasonal_date=seasonal_date,
                    turkey_speech_visible=turkey_speech_timer > 0,
                    christmas_lights_on=christmas_lights_on,
                    birthday_balloons_visible=birthday_balloons_visible,
                    birthday_balloon_pop_animations=birthday_balloon_pop_animations,
                    seasonal_click_animations=seasonal_click_animations,
                )
        else:
            if not seasonal_date_panel_open:
                game.update(dt)
            if (
                developer_controls_process is not None
                and developer_controls_connection is not None
                and developer_controls_process.is_alive()
            ):
                controls_state = (
                    game.developer_spawn_type,
                    game.enemies_paused,
                    game.insta_cash,
                )
                if controls_state != developer_controls_last_state:
                    developer_controls_connection.send({
                        "type": "state",
                        "selected_enemy_type": controls_state[0],
                        "enemies_paused": controls_state[1],
                        "insta_cash": controls_state[2],
                    })
                    developer_controls_last_state = controls_state
            game.draw(SCREEN)
            if phone_mode and not game.game_over:
                phone_tower_controls = draw_phone_mode_controls(
                    SCREEN,
                    game,
                    phone_tower_menu_open,
                )
            else:
                phone_tower_controls = {}

        if seasonal_date_panel_open:
            seasonal_date_buttons = draw_seasonal_date_panel(
                SCREEN, seasonal_date, seasonal_calendar_month
            )
        draw_achievement_popups(SCREEN, achievement_animation_time)
        pygame.display.flip()

    close_developer_controls_window(
        developer_controls_process,
        developer_controls_connection,
    )
    if tower_directory_process is not None and tower_directory_process.poll() is None:
        tower_directory_process.terminate()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    if "--achievements" in sys.argv:
        run_achievements_window()
    elif "--bestiary" in sys.argv:
        run_bestiary_window()
    elif "--wiki" in sys.argv:
        run_wiki_window()
    elif "--towers" in sys.argv:
        run_tower_directory_window(sandbox="--tower-sandbox" in sys.argv)
    else:
        main()

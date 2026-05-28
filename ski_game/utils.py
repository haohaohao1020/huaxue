import json
import os
import math
import random

import pygame

SCREEN_WIDTH = 900
SCREEN_HEIGHT = 600
FPS = 60

COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_SNOW = (235, 240, 248)
COLOR_SNOW_HIGHLIGHT = (245, 248, 255)
COLOR_SNOW_SHADOW = (210, 220, 235)
COLOR_ICE_BLUE = (170, 210, 245)
COLOR_ICE_DARK = (120, 170, 210)
COLOR_ROCK = (140, 130, 120)
COLOR_ROCK_DARK = (100, 90, 80)
COLOR_ROCK_LIGHT = (180, 170, 160)
COLOR_TREE_GREEN = (30, 110, 45)
COLOR_TREE_DARK = (20, 80, 30)
COLOR_TREE_TRUNK = (101, 67, 33)
COLOR_LOG = (120, 70, 30)
COLOR_LOG_DARK = (80, 45, 20)
COLOR_LOG_LIGHT = (150, 90, 50)
COLOR_LOG_RING = (200, 150, 100)
COLOR_PIT = (90, 150, 210)
COLOR_PIT_DARK = (60, 110, 170)
COLOR_RED = (220, 50, 50)
COLOR_AVALANCHE = (200, 70, 70)
COLOR_AVALANCHE_LIGHT = (230, 120, 120)
COLOR_AVALANCHE_DARK = (170, 40, 40)
COLOR_SKY = (140, 190, 235)
COLOR_SKY_TOP = (100, 150, 210)
COLOR_MOUNTAIN_FAR = (170, 190, 215)
COLOR_MOUNTAIN_MID = (150, 175, 200)
COLOR_MOUNTAIN_NEAR = (130, 160, 190)
COLOR_TREE_BG = (60, 100, 70)
COLOR_HUD_BG = (0, 0, 0, 150)
COLOR_SCORE = (255, 255, 255)
COLOR_BUTTON = (70, 130, 200)
COLOR_BUTTON_HOVER = (90, 150, 220)
COLOR_BUTTON_TEXT = (255, 255, 255)
COLOR_TITLE = (50, 100, 180)
COLOR_PLAYER_JACKET = (30, 80, 180)
COLOR_PLAYER_JACKET_DARK = (20, 60, 140)
COLOR_PLAYER_HAT = (220, 80, 30)
COLOR_PLAYER_SKIN = (255, 210, 170)
COLOR_PLAYER_SUIT = (40, 40, 60)
COLOR_PLAYER_SKI = (100, 60, 30)

GRAVITY = 0.45
BASE_SPEED = 4.5
MAX_SPEED = 15.0
MIN_SPEED = 2.0
JUMP_BASE_VY = -9.0
JUMP_SPEED_FACTOR = 0.6
FLIP_SPEED = 7.0
FLIP_BOOST = 1.5
FLIP_TOLERANCE = 45
SLOPE_ACCEL_FACTOR = 0.012
FRICTION = 0.002
HARDSTOP_DURATION = 20
HARDSTOP_SPEED = 1.5
SLOWDOWN_FACTOR = 0.5
FALL_TIMEOUT = 300
RISE_CLICKS = 3

TERRAIN_POINT_SPACING = 60
GROUND_BASE_Y = 380
MAX_SLOPE_CHANGE = 18
TERRAIN_SMOOTH_FACTOR = 0.3

AVALANCHE_START_OFFSET = 700
AVALANCHE_BASE_SPEED = 2.0
AVALANCHE_SCORE_FACTOR = 0.00015
AVALANCHE_CATCHUP_SPEED = 0.002

OBSTACLE_MIN_GAP = 220
OBSTACLE_MAX_GAP = 480
OBSTACLE_STONE_PROB = 0.35
OBSTACLE_LOG_PROB = 0.40
OBSTACLE_PIT_PROB = 0.25

SCORE_RATE = 0.15
HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'highscore.json')

PARALLAX_FAR = 0.1
PARALLAX_MID = 0.3
PARALLAX_NEAR = 1.0

CAMERA_X_OFFSET = 0.3
CAMERA_Y_OFFSET = 0.55
CAMERA_SMOOTH = 0.08

PARTICLE_MAX = 50

PLAYER_WIDTH = 28
PLAYER_HEIGHT = 38
PLAYER_CROUCH_HEIGHT = 22
PLAYER_FALL_WIDTH = 44

VEHICLE_PENGUIN_PROB = 0.40
VEHICLE_YETI_PROB = 0.35
VEHICLE_EAGLE_PROB = 0.25

VEHICLE_SPAWN_MIN_DIST = 800
VEHICLE_SPAWN_MAX_DIST = 1500

COLOR_PENGUIN_BODY = (255, 255, 255)
COLOR_PENGUIN_BELLY = (230, 240, 255)
COLOR_PENGUIN_FEET = (255, 150, 50)
COLOR_PENGUIN_BEAK = (255, 180, 50)

COLOR_YETI_BODY = (245, 245, 255)
COLOR_YETI_FUR = (220, 225, 240)
COLOR_YETI_EYE = (200, 50, 50)
COLOR_YETI_CLAW = (180, 180, 200)

COLOR_EAGLE_BODY = (250, 250, 255)
COLOR_EAGLE_WING = (230, 235, 250)
COLOR_EAGLE_BEAK = (255, 200, 80)
COLOR_EAGLE_TALON = (200, 150, 80)

COLOR_ROCKET_FLAME = (255, 100, 0)
COLOR_ROCKET_FLAME_LIGHT = (255, 200, 50)
COLOR_SPEED_TRAIL = (255, 255, 255)


def load_high_score():
    try:
        if os.path.exists(HIGHSCORE_FILE):
            with open(HIGHSCORE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return int(data.get('high_score', 0))
    except Exception:
        pass
    return 0


def save_high_score(score):
    try:
        with open(HIGHSCORE_FILE, 'w', encoding='utf-8') as f:
            json.dump({'high_score': int(score)}, f)
    except Exception:
        pass


_font_cache = {}


def get_font(size, bold=False):
    key = (size, bold)
    if key in _font_cache:
        return _font_cache[key]
    font_names = ['simhei', 'microsoftyahei', 'simsun', 'dengxian',
                  'pingfangsc', 'hiraginosansgb', 'notosanssc',
                  'wenquanyimicrohei', 'arial']
    font = None
    for name in font_names:
        try:
            test_font = pygame.font.SysFont(name, size, bold=bold)
            test_surface = test_font.render('\u6d4b', True, COLOR_BLACK)
            if test_surface.get_width() > size * 0.3:
                font = test_font
                break
        except Exception:
            continue
    if font is None:
        font = pygame.font.Font(None, size)
    _font_cache[key] = font
    return font


def clamp(value, min_val, max_val):
    return max(min_val, min(max_val, value))


def lerp(a, b, t):
    return a + (b - a) * t


def angle_between(x1, y1, x2, y2):
    return math.atan2(y2 - y1, x2 - x1)


def distance(x1, y1, x2, y2):
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


def random_range(min_val, max_val):
    return random.uniform(min_val, max_val)

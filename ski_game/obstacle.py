import random
import math

import pygame

from .utils import (
    SCREEN_WIDTH,
    COLOR_ROCK, COLOR_ROCK_DARK, COLOR_ROCK_LIGHT,
    COLOR_LOG, COLOR_LOG_DARK, COLOR_LOG_LIGHT, COLOR_LOG_RING,
    COLOR_PIT, COLOR_PIT_DARK, COLOR_SNOW, COLOR_ICE_BLUE,
    OBSTACLE_MIN_GAP, OBSTACLE_MAX_GAP,
    OBSTACLE_STONE_PROB, OBSTACLE_LOG_PROB, OBSTACLE_PIT_PROB,
    TERRAIN_POINT_SPACING
)


class Obstacle:
    STONE = 0
    LOG = 1
    ICE_PIT = 2

    def __init__(self, x, obstacle_type, terrain_y, terrain_slope=0.0):
        self.x = x
        self.type = obstacle_type
        self.terrain_y = terrain_y
        self.slope = terrain_slope
        self.active = True
        self.hit = False
        self._setup_dimensions()

    def _setup_dimensions(self):
        if self.type == Obstacle.STONE:
            self.width = random.randint(28, 42)
            self.height = random.randint(20, 32)
            self.y = self.terrain_y - self.height
        elif self.type == Obstacle.LOG:
            self.width = random.randint(55, 80)
            self.height = random.randint(16, 22)
            self.y = self.terrain_y - self.height
        elif self.type == Obstacle.ICE_PIT:
            self.width = random.randint(50, 80)
            self.height = 15
            self.y = self.terrain_y

    def get_rect(self):
        if self.type == Obstacle.ICE_PIT:
            return pygame.Rect(self.x - self.width // 2, self.y,
                               self.width, self.height)
        return pygame.Rect(self.x - self.width // 2, self.y,
                           self.width, self.height)

    def draw(self, surface, camera_x, camera_y):
        sx = self.x - camera_x
        sy = self.y - camera_y
        if sx < -100 or sx > 900 + 100:
            return
        if not self.active:
            return
        if self.type == Obstacle.STONE:
            self._draw_stone(surface, int(sx), int(sy))
        elif self.type == Obstacle.LOG:
            self._draw_log(surface, int(sx), int(sy))
        elif self.type == Obstacle.ICE_PIT:
            self._draw_ice_pit(surface, int(sx), int(sy))

    def _draw_stone(self, surface, sx, sy):
        cx = sx
        cy = sy + self.height // 2
        hw = self.width // 2
        hh = self.height // 2
        pts = [
            (cx - hw, cy + hh),
            (cx - hw + 4, cy - hh + 2),
            (cx - hw // 3, cy - hh),
            (cx + hw // 3, cy - hh + 1),
            (cx + hw, cy - hh + 4),
            (cx + hw, cy + hh),
        ]
        pygame.draw.polygon(surface, COLOR_ROCK, pts)
        pygame.draw.polygon(surface, COLOR_ROCK_DARK, pts, 2)
        highlight = [
            (cx - hw + 6, cy - hh + 4),
            (cx - hw // 4, cy - hh + 2),
            (cx + hw // 4, cy - hh + 3),
        ]
        if len(highlight) >= 2:
            pygame.draw.lines(surface, COLOR_ROCK_LIGHT, False, highlight, 2)

    def _draw_log(self, surface, sx, sy):
        hw = self.width // 2
        hh = self.height // 2
        cx = sx
        cy = sy + hh
        log_rect = pygame.Rect(sx - hw, sy, self.width, self.height)
        pygame.draw.ellipse(surface, COLOR_LOG, log_rect)
        pygame.draw.ellipse(surface, COLOR_LOG_DARK, log_rect, 2)
        ring_spacing = self.width // 6
        for i in range(1, 6):
            rx = sx - hw + ring_spacing * i
            ring_h = hh * 0.6
            ring_w = 3
            ring_rect = pygame.Rect(rx - ring_w // 2, cy - ring_h, ring_w, ring_h * 2)
            if ring_rect.width > 0 and ring_rect.height > 0:
                pygame.draw.ellipse(surface, COLOR_LOG_RING, ring_rect)
        highlight_rect = pygame.Rect(sx - hw + 4, sy + 2, self.width - 8, 4)
        if highlight_rect.width > 0 and highlight_rect.height > 0:
            pygame.draw.ellipse(surface, COLOR_LOG_LIGHT, highlight_rect)
        left_cap = pygame.Rect(sx - hw - 3, sy + 2, 6, self.height - 4)
        if left_cap.width > 0 and left_cap.height > 0:
            pygame.draw.ellipse(surface, COLOR_LOG_RING, left_cap)
            inner_cap = pygame.Rect(sx - hw - 1, sy + 4, 4, self.height - 8)
            if inner_cap.width > 0 and inner_cap.height > 0:
                pygame.draw.ellipse(surface, COLOR_LOG_DARK, inner_cap)

    def _draw_ice_pit(self, surface, sx, sy):
        hw = self.width // 2
        pit_rect = pygame.Rect(sx - hw, sy, self.width, self.height)
        pygame.draw.ellipse(surface, COLOR_PIT, pit_rect)
        inner_rect = pygame.Rect(sx - hw + 4, sy + 2, self.width - 8, self.height - 4)
        if inner_rect.width > 0 and inner_rect.height > 0:
            pygame.draw.ellipse(surface, COLOR_PIT_DARK, inner_rect)
        highlight_rect = pygame.Rect(sx - hw // 2, sy + 1, self.width // 2, 4)
        if highlight_rect.width > 0 and highlight_rect.height > 0:
            pygame.draw.ellipse(surface, (140, 190, 230), highlight_rect)
        pygame.draw.ellipse(surface, COLOR_SNOW, pit_rect, 2)


class ObstacleManager:
    def __init__(self):
        self.obstacles = []
        self._last_obstacle_x = 0
        self._min_gap = OBSTACLE_MIN_GAP
        self._max_gap = OBSTACLE_MAX_GAP

    def reset(self):
        self.obstacles = []
        self._last_obstacle_x = 0

    def generate(self, camera_x, terrain):
        ahead = camera_x + SCREEN_WIDTH * 2.5
        if self._last_obstacle_x < camera_x:
            self._last_obstacle_x = camera_x + 300
        while self._last_obstacle_x < ahead:
            gap = random.randint(self._min_gap, self._max_gap)
            self._last_obstacle_x += gap
            obs_type = self._pick_type()
            ty = terrain.get_height_at(self._last_obstacle_x)
            slope = terrain.get_slope_at(self._last_obstacle_x)
            obs = Obstacle(self._last_obstacle_x, obs_type, ty, slope)
            self.obstacles.append(obs)

    def _pick_type(self):
        r = random.random()
        if r < OBSTACLE_STONE_PROB:
            return Obstacle.STONE
        elif r < OBSTACLE_STONE_PROB + OBSTACLE_LOG_PROB:
            return Obstacle.LOG
        else:
            return Obstacle.ICE_PIT

    def cleanup(self, camera_x):
        cutoff = camera_x - SCREEN_WIDTH
        self.obstacles = [o for o in self.obstacles if o.x > cutoff]

    def check_collision(self, player_rect):
        for obs in self.obstacles:
            if not obs.active or obs.hit:
                continue
            obs_rect = obs.get_rect()
            if player_rect.colliderect(obs_rect):
                obs.hit = True
                return obs
        return None

    def draw(self, surface, camera_x, camera_y):
        for obs in self.obstacles:
            obs.draw(surface, camera_x, camera_y)

import random
import math

import pygame

from .utils import (
    SCREEN_WIDTH,
    COLOR_ROCK, COLOR_ROCK_DARK, COLOR_ROCK_LIGHT,
    COLOR_TREE_GREEN, COLOR_TREE_DARK, COLOR_TREE_TRUNK,
    COLOR_PIT, COLOR_PIT_DARK, COLOR_SNOW, COLOR_ICE_BLUE,
    OBSTACLE_MIN_GAP, OBSTACLE_MAX_GAP,
    OBSTACLE_STONE_PROB, OBSTACLE_TREE_PROB, OBSTACLE_PIT_PROB,
    TERRAIN_POINT_SPACING
)


class Obstacle:
    STONE = 0
    TREE = 1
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
        elif self.type == Obstacle.TREE:
            self.width = random.randint(22, 32)
            self.height = random.randint(50, 70)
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
        elif self.type == Obstacle.TREE:
            self._draw_tree(surface, int(sx), int(sy))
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

    def _draw_tree(self, surface, sx, sy):
        trunk_w = 6
        trunk_h = self.height // 3
        trunk_x = sx - trunk_w // 2
        trunk_y = sy + self.height - trunk_h
        pygame.draw.rect(surface, COLOR_TREE_TRUNK,
                         (trunk_x, trunk_y, trunk_w, trunk_h))
        layers = 3
        base_y = trunk_y
        for i in range(layers):
            layer_w = self.width - i * 4
            layer_h = self.height // (layers + 1)
            top_y = base_y - layer_h
            pts = [
                (sx - layer_w // 2, base_y),
                (sx, top_y),
                (sx + layer_w // 2, base_y),
            ]
            color = COLOR_TREE_GREEN if i % 2 == 0 else COLOR_TREE_DARK
            pygame.draw.polygon(surface, color, pts)
            pygame.draw.polygon(surface, COLOR_TREE_DARK, pts, 1)
            base_y = top_y + 3
        top_pts = [
            (sx - 3, base_y),
            (sx, base_y - 8),
            (sx + 3, base_y),
        ]
        pygame.draw.polygon(surface, COLOR_TREE_GREEN, top_pts)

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
        elif r < OBSTACLE_STONE_PROB + OBSTACLE_TREE_PROB:
            return Obstacle.TREE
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

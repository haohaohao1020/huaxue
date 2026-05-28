import random
import math

import pygame

from .utils import (
    SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_SNOW, COLOR_SNOW_HIGHLIGHT,
    COLOR_SNOW_SHADOW, COLOR_ICE_BLUE, COLOR_SKY, COLOR_SKY_TOP,
    COLOR_MOUNTAIN_FAR, COLOR_MOUNTAIN_MID, COLOR_MOUNTAIN_NEAR,
    COLOR_TREE_BG, COLOR_TREE_TRUNK, COLOR_TREE_GREEN, COLOR_TREE_DARK,
    TERRAIN_POINT_SPACING, GROUND_BASE_Y, MAX_SLOPE_CHANGE,
    PARALLAX_FAR, PARALLAX_MID, CAMERA_SMOOTH
)


class Terrain:
    def __init__(self):
        self.points = []
        self._last_dy = 0.0
        self._slope_bias = 0.0
        self._generate_initial()
        self._mountains = self._generate_mountains(40)
        self._bg_trees = self._generate_bg_trees(60)

    def _generate_initial(self):
        self.points = []
        x = -TERRAIN_POINT_SPACING * 2
        y = GROUND_BASE_Y
        self.points.append((x, y))
        total = int((SCREEN_WIDTH * 3) / TERRAIN_POINT_SPACING) + 10
        for _ in range(total):
            x += TERRAIN_POINT_SPACING
            dy = self._random_dy()
            y += dy
            y = self._clamp_y(y)
            self.points.append((x, y))

    def _random_dy(self):
        base = random.uniform(-MAX_SLOPE_CHANGE, MAX_SLOPE_CHANGE)
        self._slope_bias = self._slope_bias * 0.7 + base * 0.3
        dy = self._slope_bias
        if random.random() < 0.3:
            self._slope_bias *= 0.5
        self._last_dy = dy
        return dy

    def _clamp_y(self, y):
        min_y = GROUND_BASE_Y - 120
        max_y = GROUND_BASE_Y + 100
        if y < min_y:
            y = min_y
            self._slope_bias = abs(self._slope_bias) * 0.5
        elif y > max_y:
            y = max_y
            self._slope_bias = -abs(self._slope_bias) * 0.5
        return y

    def generate_ahead(self, camera_x):
        if not self.points:
            return
        last_x, last_y = self.points[-1]
        ahead = camera_x + SCREEN_WIDTH * 2
        while last_x < ahead:
            last_x += TERRAIN_POINT_SPACING
            dy = self._random_dy()
            last_y += dy
            last_y = self._clamp_y(last_y)
            self.points.append((last_x, last_y))

    def cleanup_behind(self, camera_x):
        cutoff = camera_x - SCREEN_WIDTH * 2
        while len(self.points) > 5 and self.points[0][0] < cutoff:
            self.points.pop(0)

    def get_height_at(self, x):
        if not self.points:
            return GROUND_BASE_Y
        if x <= self.points[0][0]:
            return self.points[0][1]
        if x >= self.points[-1][0]:
            return self.points[-1][1]
        lo = 0
        hi = len(self.points) - 1
        while lo < hi - 1:
            mid = (lo + hi) // 2
            if self.points[mid][0] <= x:
                lo = mid
            else:
                hi = mid
        x1, y1 = self.points[lo]
        x2, y2 = self.points[hi]
        if x2 == x1:
            return y1
        t = (x - x1) / (x2 - x1)
        return y1 + (y2 - y1) * t

    def get_slope_at(self, x):
        delta = TERRAIN_POINT_SPACING * 0.5
        h1 = self.get_height_at(x - delta)
        h2 = self.get_height_at(x + delta)
        return math.atan2(h2 - h1, delta * 2)

    def _generate_mountains(self, count):
        mountains = []
        x = 0
        for _ in range(count):
            w = random.randint(120, 280)
            h = random.randint(80, 200)
            snow_h = random.randint(15, 40)
            x += random.randint(w // 2, w)
            mountains.append((x, w, h, snow_h))
        return mountains

    def _generate_bg_trees(self, count):
        trees = []
        x = 0
        for _ in range(count):
            x += random.randint(40, 120)
            h = random.randint(30, 60)
            w = random.randint(15, 25)
            trees.append((x, h, w))
        return trees

    def draw_sky(self, surface):
        for y in range(SCREEN_HEIGHT):
            t = y / SCREEN_HEIGHT
            r = int(COLOR_SKY_TOP[0] + (COLOR_SKY[0] - COLOR_SKY_TOP[0]) * t)
            g = int(COLOR_SKY_TOP[1] + (COLOR_SKY[1] - COLOR_SKY_TOP[1]) * t)
            b = int(COLOR_SKY_TOP[2] + (COLOR_SKY[2] - COLOR_SKY_TOP[2]) * t)
            pygame.draw.line(surface, (r, g, b), (0, y), (SCREEN_WIDTH, y))

    def draw_mountains_far(self, surface, camera_x):
        offset = camera_x * PARALLAX_FAR
        spacing = 400
        for mx, mw, mh, msh in self._mountains:
            sx = mx - (offset % (spacing * len(self._mountains)))
            while sx < -mw:
                sx += spacing * len(self._mountains)
            if sx > SCREEN_WIDTH + mw:
                continue
            pts = [
                (sx - mw // 2, GROUND_BASE_Y - 20),
                (sx, GROUND_BASE_Y - 20 - mh),
                (sx + mw // 2, GROUND_BASE_Y - 20),
            ]
            pygame.draw.polygon(surface, COLOR_MOUNTAIN_FAR, pts)
            snow_pts = [
                (sx - mw // 6, GROUND_BASE_Y - 20 - mh + msh + 20),
                (sx, GROUND_BASE_Y - 20 - mh),
                (sx + mw // 6, GROUND_BASE_Y - 20 - mh + msh + 20),
            ]
            pygame.draw.polygon(surface, (230, 235, 245), snow_pts)

    def draw_mountains_near(self, surface, camera_x):
        offset = camera_x * PARALLAX_MID
        spacing = 300
        for i, (mx, mw, mh, msh) in enumerate(self._mountains):
            sx = mx + 150 - (offset % (spacing * len(self._mountains)))
            while sx < -mw:
                sx += spacing * len(self._mountains)
            if sx > SCREEN_WIDTH + mw:
                continue
            h = int(mh * 0.6)
            w = int(mw * 0.7)
            pts = [
                (sx - w // 2, GROUND_BASE_Y - 10),
                (sx, GROUND_BASE_Y - 10 - h),
                (sx + w // 2, GROUND_BASE_Y - 10),
            ]
            pygame.draw.polygon(surface, COLOR_MOUNTAIN_MID, pts)
            snow_pts = [
                (sx - w // 5, GROUND_BASE_Y - 10 - h + msh),
                (sx, GROUND_BASE_Y - 10 - h),
                (sx + w // 5, GROUND_BASE_Y - 10 - h + msh),
            ]
            pygame.draw.polygon(surface, (220, 228, 240), snow_pts)

    def draw_bg_trees(self, surface, camera_x):
        offset = camera_x * PARALLAX_MID
        base_screen_y = GROUND_BASE_Y - 5
        for tx, th, tw in self._bg_trees:
            sx = tx - (offset % 3000)
            if sx < -tw:
                sx += 3000
            if sx > SCREEN_WIDTH + tw:
                continue
            trunk_h = th // 3
            pygame.draw.rect(surface, COLOR_TREE_TRUNK,
                             (int(sx) - 2, int(base_screen_y - trunk_h), 4, trunk_h))
            for j in range(3):
                layer_w = tw - j * 3
                layer_y = base_screen_y - trunk_h - j * (th // 4)
                pts = [
                    (int(sx - layer_w // 2), int(layer_y)),
                    (int(sx), int(layer_y - th // 4)),
                    (int(sx + layer_w // 2), int(layer_y)),
                ]
                pygame.draw.polygon(surface, COLOR_TREE_BG, pts)

    def draw_terrain(self, surface, camera_x, camera_y):
        visible_points = []
        for px, py in self.points:
            sx = px - camera_x
            sy = py - camera_y
            if -TERRAIN_POINT_SPACING - 20 <= sx <= SCREEN_WIDTH + TERRAIN_POINT_SPACING + 20:
                visible_points.append((int(sx), int(sy)))
        if len(visible_points) < 2:
            return
        polygon = list(visible_points)
        polygon.append((visible_points[-1][0] + 20, SCREEN_HEIGHT + 10))
        polygon.append((visible_points[0][0] - 20, SCREEN_HEIGHT + 10))
        pygame.draw.polygon(surface, COLOR_SNOW, polygon)
        ice_polygon = list(visible_points)
        ice_bottom = [(p[0], p[1] + 8) for p in visible_points]
        ice_polygon_bottom = list(reversed(ice_bottom))
        ice_shape = visible_points + ice_polygon_bottom
        if len(ice_shape) >= 3:
            pygame.draw.polygon(surface, COLOR_ICE_BLUE, ice_shape)
        if len(visible_points) >= 2:
            pygame.draw.lines(surface, COLOR_SNOW_HIGHLIGHT, False, visible_points, 2)

    def draw(self, surface, camera_x, camera_y):
        self.draw_terrain(surface, camera_x, camera_y)

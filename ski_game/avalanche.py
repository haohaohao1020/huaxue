import random
import math

import pygame

from .utils import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    COLOR_AVALANCHE, COLOR_AVALANCHE_LIGHT, COLOR_AVALANCHE_DARK,
    COLOR_WHITE, COLOR_SNOW,
    AVALANCHE_START_OFFSET, AVALANCHE_BASE_SPEED,
    AVALANCHE_SCORE_FACTOR, AVALANCHE_CATCHUP_SPEED
)


class Avalanche:
    def __init__(self):
        self.x = 0.0
        self.speed = AVALANCHE_BASE_SPEED
        self._particles = []
        self._particle_timer = 0
        self._cloud_surfs = []
        self._init_cloud_surfaces()
        self.chance_penalty = 0.0
        self.penalty_recovery_rate = 0.15

    def _init_cloud_surfaces(self):
        for i in range(5):
            r = 20 + i * 5
            surf = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, (*COLOR_WHITE, 80), (r, r), r)
            self._cloud_surfs.append((surf, r))

    def reset(self, player_x):
        self.x = player_x - AVALANCHE_START_OFFSET
        self.speed = AVALANCHE_BASE_SPEED
        self._particles = []
        self.chance_penalty = 0.0

    def update(self, player_x, player_vx, score):
        base = AVALANCHE_BASE_SPEED + score * AVALANCHE_SCORE_FACTOR
        catchup = AVALANCHE_CATCHUP_SPEED * (player_x - self.x - self.chance_penalty)
        self.speed = base + max(0, catchup)
        self.speed = min(self.speed, player_vx * 0.95 + 0.5)
        if player_vx < AVALANCHE_BASE_SPEED * 0.5:
            self.speed = max(self.speed, AVALANCHE_BASE_SPEED)
        self.x += self.speed
        if self.chance_penalty > 0:
            self.chance_penalty = max(0, self.chance_penalty - self.penalty_recovery_rate)
        self._particle_timer += 1
        if self._particle_timer % 3 == 0:
            self._add_particle()
        self._update_particles()

    def apply_mistake_penalty(self, penalty_amount):
        self.chance_penalty += penalty_amount

    def check_caught(self, player_x, instant_catch=False):
        if instant_catch:
            return self.x >= player_x - 20
        return self.x + self.chance_penalty >= player_x - 5

    def get_progress(self, player_x):
        max_dist = AVALANCHE_START_OFFSET
        dist = player_x - self.x - self.chance_penalty
        progress = 1.0 - (dist / max_dist)
        return max(0.0, min(1.0, progress))

    def _add_particle(self):
        if len(self._particles) > 25:
            return
        px = self.x + random.uniform(-10, 30)
        py = random.uniform(50, SCREEN_HEIGHT - 50)
        vx = random.uniform(1, 3)
        vy = random.uniform(-1, 1)
        life = random.randint(12, 25)
        size = random.randint(2, 5)
        self._particles.append([px, py, vx, vy, life, size])

    def _update_particles(self):
        alive = []
        for p in self._particles:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.03
            p[4] -= 1
            if p[4] > 0:
                alive.append(p)
        self._particles = alive

    def draw(self, surface, camera_x, camera_y):
        sx = self.x - camera_x
        if sx > SCREEN_WIDTH + 50:
            return
        self._draw_main_mass(surface, sx)
        self._draw_particles(surface, camera_x, camera_y)
        self._draw_cloud_top(surface, sx)

    def _draw_main_mass(self, surface, sx):
        edge_x = max(-20, sx)
        ticks = pygame.time.get_ticks() * 0.003
        edge_points = []
        for y in range(0, SCREEN_HEIGHT + 10, 6):
            wave = math.sin(y * 0.04 + ticks) * 18
            wave2 = math.cos(y * 0.02 + ticks * 0.7) * 10
            ex = edge_x + wave + wave2
            edge_points.append((int(ex), y))
        if len(edge_points) < 2:
            return
        fill_points = list(edge_points)
        fill_points.append((-5, SCREEN_HEIGHT))
        fill_points.append((-5, 0))
        pygame.draw.polygon(surface, COLOR_AVALANCHE, fill_points)
        darker_points = []
        for x, y in edge_points:
            darker_points.append((x - 8, y))
        darker_fill = darker_points + [(-5, SCREEN_HEIGHT), (-5, 0)]
        pygame.draw.polygon(surface, COLOR_AVALANCHE_DARK, darker_fill)
        pygame.draw.lines(surface, COLOR_AVALANCHE_LIGHT, False, edge_points, 2)

    def _draw_cloud_top(self, surface, sx):
        ticks = pygame.time.get_ticks() * 0.002
        for i, (cloud_surf, r) in enumerate(self._cloud_surfs):
            cx = sx - 20 + math.sin(ticks + i * 1.5) * 30
            cy = 30 + i * 15 + math.cos(ticks + i) * 10
            surface.blit(cloud_surf, (int(cx - r), int(cy - r)))

    def _draw_particles(self, surface, camera_x, camera_y):
        for p in self._particles:
            px = int(p[0] - camera_x)
            py = int(p[1] - camera_y)
            size = p[5]
            if 0 <= px <= SCREEN_WIDTH and 0 <= py <= SCREEN_HEIGHT:
                pygame.draw.circle(surface, COLOR_WHITE, (px, py), size)

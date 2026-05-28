import math
import random

import pygame

from .utils import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS,
    COLOR_WHITE, COLOR_BLACK,
    COLOR_PENGUIN_BODY, COLOR_PENGUIN_BELLY, COLOR_PENGUIN_FEET, COLOR_PENGUIN_BEAK,
    COLOR_YETI_BODY, COLOR_YETI_FUR, COLOR_YETI_EYE, COLOR_YETI_CLAW,
    COLOR_EAGLE_BODY, COLOR_EAGLE_WING, COLOR_EAGLE_BEAK, COLOR_EAGLE_TALON,
    COLOR_ROCKET_FLAME, COLOR_ROCKET_FLAME_LIGHT, COLOR_SPEED_TRAIL,
    COLOR_ICE_BLUE,
    VEHICLE_PENGUIN_PROB, VEHICLE_YETI_PROB, VEHICLE_EAGLE_PROB,
    VEHICLE_SPAWN_MIN_DIST, VEHICLE_SPAWN_MAX_DIST,
    BASE_SPEED, MAX_SPEED, GRAVITY,
    PLAYER_WIDTH, PLAYER_HEIGHT,
    clamp
)


class Vehicle:
    TYPE_PENGUIN = 'penguin'
    TYPE_YETI = 'yeti'
    TYPE_EAGLE = 'eagle'

    def __init__(self, x, y, vehicle_type):
        self.x = x
        self.y = y
        self.type = vehicle_type
        self.active = True
        self.collected = False
        self.width = 40
        self.height = 40
        self._anim_timer = 0
        self._bounce_offset = 0
        self._setup_vehicle_properties()

    def _setup_vehicle_properties(self):
        if self.type == self.TYPE_PENGUIN:
            self.duration = 15 * FPS
            self.speed_multiplier = 1.3
            self.collision_remaining = 1
            self.jump_modifier = 1.0
            self.can_flip = True
            self.is_flying = False
            self.can_crash_small_obstacles = False
            self.flip_score_multiplier = 1.0
        elif self.type == self.TYPE_YETI:
            self.duration = 18 * FPS
            self.speed_multiplier = 1.5
            self.collision_remaining = 2
            self.jump_modifier = 0.6
            self.can_flip = False
            self.is_flying = False
            self.can_crash_small_obstacles = True
            self.flip_score_multiplier = 1.0
        elif self.type == self.TYPE_EAGLE:
            self.duration = 12 * FPS
            self.speed_multiplier = 1.4
            self.collision_remaining = 999
            self.jump_modifier = 1.0
            self.can_flip = True
            self.is_flying = True
            self.can_crash_small_obstacles = True
            self.flip_score_multiplier = 2.0

    def update(self, camera_x):
        self._anim_timer += 1
        self._bounce_offset = math.sin(self._anim_timer * 0.1) * 3
        if self.x < camera_x - SCREEN_WIDTH:
            self.active = False

    def get_rect(self):
        return pygame.Rect(
            self.x - self.width // 2,
            self.y - self.height + self._bounce_offset,
            self.width,
            self.height
        )

    def draw(self, surface, camera_x, camera_y):
        if not self.active or self.collected:
            return
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y + self._bounce_offset)
        
        if sx < -100 or sx > SCREEN_WIDTH + 100:
            return
        
        if self.type == self.TYPE_PENGUIN:
            self._draw_penguin(surface, sx, sy)
        elif self.type == self.TYPE_YETI:
            self._draw_yeti(surface, sx, sy)
        elif self.type == self.TYPE_EAGLE:
            self._draw_eagle(surface, sx, sy)
        
        self._draw_glow(surface, sx, sy)

    def _draw_glow(self, surface, sx, sy):
        glow_radius = int(30 + math.sin(self._anim_timer * 0.15) * 5)
        glow_surf = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        for i in range(glow_radius, 0, -2):
            alpha = int(30 * (1 - i / glow_radius))
            pygame.draw.circle(glow_surf, (255, 255, 200, alpha),
                             (glow_radius, glow_radius), i)
        surface.blit(glow_surf, (sx - glow_radius, sy - glow_radius - 10))

    def _draw_penguin(self, surface, sx, sy):
        body_y = sy - 25
        pygame.draw.ellipse(surface, COLOR_BLACK, (sx - 16, body_y, 32, 38))
        pygame.draw.ellipse(surface, COLOR_PENGUIN_BODY, (sx - 12, body_y + 8, 24, 26))
        pygame.draw.ellipse(surface, COLOR_PENGUIN_BELLY, (sx - 8, body_y + 14, 16, 18))
        
        wing_flap = int(math.sin(self._anim_timer * 0.2) * 5)
        pygame.draw.ellipse(surface, COLOR_BLACK, (sx - 22, body_y + 10 + wing_flap, 10, 20))
        pygame.draw.ellipse(surface, COLOR_BLACK, (sx + 12, body_y + 10 - wing_flap, 10, 20))
        
        pygame.draw.ellipse(surface, COLOR_PENGUIN_FEET, (sx - 10, body_y + 34, 8, 5))
        pygame.draw.ellipse(surface, COLOR_PENGUIN_FEET, (sx + 2, body_y + 34, 8, 5))
        
        pygame.draw.circle(surface, COLOR_WHITE, (sx - 5, body_y + 8), 5)
        pygame.draw.circle(surface, COLOR_WHITE, (sx + 5, body_y + 8), 5)
        pygame.draw.circle(surface, COLOR_BLACK, (sx - 4, body_y + 8), 2)
        pygame.draw.circle(surface, COLOR_BLACK, (sx + 6, body_y + 8), 2)
        
        beak_points = [(sx - 3, body_y + 14), (sx + 3, body_y + 14), (sx, body_y + 20)]
        pygame.draw.polygon(surface, COLOR_PENGUIN_BEAK, beak_points)

    def _draw_yeti(self, surface, sx, sy):
        body_y = sy - 40
        
        pygame.draw.ellipse(surface, COLOR_YETI_FUR, (sx - 28, body_y + 10, 56, 45))
        pygame.draw.ellipse(surface, COLOR_YETI_BODY, (sx - 24, body_y + 14, 48, 38))
        
        pygame.draw.circle(surface, COLOR_YETI_FUR, (sx, body_y + 5), 18)
        pygame.draw.circle(surface, COLOR_YETI_BODY, (sx, body_y + 6), 15)
        
        pygame.draw.circle(surface, COLOR_WHITE, (sx - 6, body_y + 3), 5)
        pygame.draw.circle(surface, COLOR_WHITE, (sx + 6, body_y + 3), 5)
        pygame.draw.circle(surface, COLOR_YETI_EYE, (sx - 5, body_y + 4), 2)
        pygame.draw.circle(surface, COLOR_YETI_EYE, (sx + 7, body_y + 4), 2)
        
        nose_points = [(sx - 3, body_y + 10), (sx + 3, body_y + 10), (sx, body_y + 15)]
        pygame.draw.polygon(surface, (100, 100, 120), nose_points)
        
        teeth_y = body_y + 16
        pygame.draw.rect(surface, COLOR_WHITE, (sx - 5, teeth_y, 3, 5))
        pygame.draw.rect(surface, COLOR_WHITE, (sx + 2, teeth_y, 3, 5))
        
        arm_swing = int(math.sin(self._anim_timer * 0.15) * 8)
        pygame.draw.ellipse(surface, COLOR_YETI_FUR, (sx - 38, body_y + 18 + arm_swing, 16, 30))
        pygame.draw.ellipse(surface, COLOR_YETI_FUR, (sx + 22, body_y + 18 - arm_swing, 16, 30))
        
        pygame.draw.ellipse(surface, COLOR_YETI_CLAW, (sx - 42, body_y + 42 + arm_swing, 12, 8))
        pygame.draw.ellipse(surface, COLOR_YETI_CLAW, (sx + 30, body_y + 42 - arm_swing, 12, 8))
        
        pygame.draw.ellipse(surface, COLOR_YETI_FUR, (sx - 18, body_y + 48, 14, 12))
        pygame.draw.ellipse(surface, COLOR_YETI_FUR, (sx + 4, body_y + 48, 14, 12))

    def _draw_eagle(self, surface, sx, sy):
        body_y = sy - 25
        wing_flap = int(math.sin(self._anim_timer * 0.3) * 15)
        
        left_wing_pts = [
            (sx - 5, body_y + 5),
            (sx - 45, body_y - 10 + wing_flap),
            (sx - 50, body_y + wing_flap),
            (sx - 5, body_y + 15)
        ]
        pygame.draw.polygon(surface, COLOR_EAGLE_WING, left_wing_pts)
        pygame.draw.polygon(surface, COLOR_EAGLE_BODY, left_wing_pts, 2)
        
        right_wing_pts = [
            (sx + 5, body_y + 5),
            (sx + 45, body_y - 10 - wing_flap),
            (sx + 50, body_y - wing_flap),
            (sx + 5, body_y + 15)
        ]
        pygame.draw.polygon(surface, COLOR_EAGLE_WING, right_wing_pts)
        pygame.draw.polygon(surface, COLOR_EAGLE_BODY, right_wing_pts, 2)
        
        pygame.draw.ellipse(surface, COLOR_EAGLE_BODY, (sx - 10, body_y, 20, 30))
        pygame.draw.ellipse(surface, COLOR_EAGLE_WING, (sx - 10, body_y, 20, 30), 2)
        
        pygame.draw.circle(surface, COLOR_EAGLE_BODY, (sx, body_y - 8), 10)
        
        beak_points = [(sx, body_y - 8), (sx + 12, body_y - 5), (sx, body_y - 2)]
        pygame.draw.polygon(surface, COLOR_EAGLE_BEAK, beak_points)
        
        pygame.draw.circle(surface, COLOR_WHITE, (sx - 3, body_y - 10), 3)
        pygame.draw.circle(surface, COLOR_BLACK, (sx - 2, body_y - 10), 1)
        
        tail_pts = [
            (sx - 8, body_y + 28),
            (sx, body_y + 40),
            (sx + 8, body_y + 28)
        ]
        pygame.draw.polygon(surface, COLOR_EAGLE_WING, tail_pts)
        
        talon_y = body_y + 25
        pygame.draw.line(surface, COLOR_EAGLE_TALON, (sx - 5, talon_y), (sx - 8, talon_y + 8), 2)
        pygame.draw.line(surface, COLOR_EAGLE_TALON, (sx - 5, talon_y), (sx - 2, talon_y + 8), 2)
        pygame.draw.line(surface, COLOR_EAGLE_TALON, (sx + 5, talon_y), (sx + 2, talon_y + 8), 2)
        pygame.draw.line(surface, COLOR_EAGLE_TALON, (sx + 5, talon_y), (sx + 8, talon_y + 8), 2)


class VehicleRidden:
    def __init__(self, vehicle_type):
        self.type = vehicle_type
        self.remaining_time = 0
        self.collision_remaining = 0
        self.speed_multiplier = 1.0
        self.jump_modifier = 1.0
        self.can_flip = True
        self.is_flying = False
        self.can_crash_small_obstacles = False
        self.flip_score_multiplier = 1.0
        self.boost_timer = 0
        self.rocket_timer = 0
        self._anim_timer = 0
        self._ice_trails = []
        self._flight_trails = []
        self._stun_timer = 0
        self._disappear_animation = 0
        self.is_disappearing = False
        self._setup_from_type()

    def _setup_from_type(self):
        if self.type == Vehicle.TYPE_PENGUIN:
            self.remaining_time = 15 * FPS
            self.speed_multiplier = 1.3
            self.collision_remaining = 1
            self.jump_modifier = 1.0
            self.can_flip = True
            self.is_flying = False
            self.can_crash_small_obstacles = False
            self.flip_score_multiplier = 1.0
            self.width = 36
            self.height = 38
        elif self.type == Vehicle.TYPE_YETI:
            self.remaining_time = 18 * FPS
            self.speed_multiplier = 2.0
            self.collision_remaining = 2
            self.jump_modifier = 0.85
            self.can_flip = False
            self.is_flying = False
            self.can_crash_small_obstacles = True
            self.flip_score_multiplier = 1.0
            self.width = 60
            self.height = 60
        elif self.type == Vehicle.TYPE_EAGLE:
            self.remaining_time = 12 * FPS
            self.speed_multiplier = 1.4
            self.collision_remaining = 999
            self.jump_modifier = 1.0
            self.can_flip = True
            self.is_flying = True
            self.can_crash_small_obstacles = True
            self.flip_score_multiplier = 2.0
            self.width = 50
            self.height = 40

    def update(self, player_vx, is_on_ground):
        self._anim_timer += 1
        self.remaining_time -= 1
        
        if self.boost_timer > 0:
            self.boost_timer -= 1
        if self.rocket_timer > 0:
            self.rocket_timer -= 1
        if self._stun_timer > 0:
            self._stun_timer -= 1
        if self.is_disappearing:
            self._disappear_animation += 1
        
        if self.type == Vehicle.TYPE_PENGUIN and is_on_ground:
            if random.random() < 0.4:
                self._ice_trails.append([
                    player_vx, 
                    0,
                    random.randint(20, 40)
                ])
        
        if self.type == Vehicle.TYPE_EAGLE:
            if random.random() < 0.6:
                self._flight_trails.append([
                    random.uniform(-30, -10),
                    random.uniform(-10, 10),
                    random.randint(15, 30)
                ])
        
        alive_trails = []
        for t in self._ice_trails:
            t[2] -= 1
            if t[2] > 0:
                alive_trails.append(t)
        self._ice_trails = alive_trails
        
        alive_trails = []
        for t in self._flight_trails:
            t[2] -= 1
            if t[2] > 0:
                alive_trails.append(t)
        self._flight_trails = alive_trails

    def apply_flip_boost(self, flip_count):
        boost = 1.5 * flip_count
        self.boost_timer = 60
        self.rocket_timer = 90
        return boost

    def handle_collision(self, obstacle_type):
        if self.type == Vehicle.TYPE_EAGLE:
            return False, False
        
        if self._stun_timer > 0:
            return False, False
        
        self.collision_remaining -= 1
        
        if self.type == Vehicle.TYPE_YETI:
            self._stun_timer = 12
            if self.collision_remaining <= 0:
                return True, False
            return False, True
        
        elif self.type == Vehicle.TYPE_PENGUIN:
            if self.collision_remaining <= 0:
                return True, False
            return False, True
        
        if self.collision_remaining <= 0:
            return True, False
        return False, True

    def start_disappear(self):
        self.is_disappearing = True
        self._disappear_animation = 0

    def should_remove(self):
        return self.remaining_time <= 0 or self.collision_remaining <= 0

    def get_rect(self, x, y):
        if self.type == Vehicle.TYPE_YETI:
            return pygame.Rect(x - 30, y - 55, 60, 55)
        elif self.type == Vehicle.TYPE_EAGLE:
            return pygame.Rect(x - 25, y - 35, 50, 35)
        else:
            return pygame.Rect(x - 18, y - 35, 36, 35)

    def draw(self, surface, x, y, camera_x, camera_y, rotation=0, on_ground=True, state='sliding'):
        sx = int(x - camera_x)
        sy = int(y - camera_y)
        
        if self.is_disappearing:
            alpha = int(255 * (1 - self._disappear_animation / 30))
            if alpha <= 0:
                return
            temp_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            self._draw_vehicle(temp_surf, sx, sy, rotation, on_ground, state)
            temp_surf.set_alpha(alpha)
            surface.blit(temp_surf, (0, 0))
        else:
            self._draw_vehicle(surface, sx, sy, rotation, on_ground, state)
        
        self._draw_effects(surface, sx, sy)

    def _draw_vehicle(self, surface, sx, sy, rotation, on_ground, state):
        if self.type == Vehicle.TYPE_PENGUIN:
            self._draw_ridden_penguin(surface, sx, sy, rotation, on_ground, state)
        elif self.type == Vehicle.TYPE_YETI:
            self._draw_ridden_yeti(surface, sx, sy, rotation, on_ground, state)
        elif self.type == Vehicle.TYPE_EAGLE:
            self._draw_ridden_eagle(surface, sx, sy, rotation, on_ground, state)

    def _draw_effects(self, surface, sx, sy):
        for t in self._ice_trails:
            alpha = int(150 * (t[2] / 40))
            end_x = int(sx - 20 - t[2] // 2)
            pygame.draw.line(surface, (*COLOR_ICE_BLUE, alpha),
                           (sx - 20, sy - 2), (end_x, sy - 2), 4)
        
        for t in self._flight_trails:
            alpha = int(100 * (t[2] / 30))
            radius = int(t[2] // 6)
            if radius < 1:
                radius = 1
            fx = int(sx + t[0])
            fy = int(sy + t[1])
            pygame.draw.circle(surface, (255, 255, 255, alpha),
                             (fx, fy), radius)
        
        if self.rocket_timer > 0:
            self._draw_rocket_flame(surface, sx, sy)
        
        if self.boost_timer > 0:
            self._draw_speed_lines(surface, sx, sy)

    def _draw_rocket_flame(self, surface, sx, sy):
        flame_length = 25 + random.randint(0, 10)
        for i in range(flame_length):
            alpha = int(200 * (1 - i / flame_length))
            width = 12 - int(i * 0.4)
            if width < 2:
                width = 2
            flame_x = int(sx - 20 - i)
            flame_y = int(sy - width // 2 - 5)
            color = COLOR_ROCKET_FLAME if i < flame_length // 2 else COLOR_ROCKET_FLAME_LIGHT
            pygame.draw.ellipse(surface, (*color, alpha),
                              (flame_x, flame_y, width, width))
        
        for _ in range(3):
            spark_x = int(sx - 25 - random.randint(0, flame_length))
            spark_y = int(sy - 8 + random.randint(-5, 5))
            spark_size = random.randint(2, 4)
            pygame.draw.circle(surface, COLOR_ROCKET_FLAME_LIGHT,
                             (spark_x, spark_y), spark_size)

    def _draw_speed_lines(self, surface, sx, sy):
        for _ in range(5):
            line_x = int(sx - random.randint(30, 80))
            line_y = int(sy - random.randint(15, 25))
            line_length = random.randint(20, 50)
            alpha = random.randint(100, 200)
            pygame.draw.line(surface, (255, 255, 255, alpha),
                           (line_x, line_y), (line_x - line_length, line_y), 2)

    def _draw_ridden_penguin(self, surface, sx, sy, rotation, on_ground, state):
        if state == 'jumping' or not on_ground:
            char_surf = pygame.Surface((80, 80), pygame.SRCALPHA)
            cx, cy = 40, 60
            self._draw_penguin_on_surface(char_surf, cx, cy, on_ground)
            rotated = pygame.transform.rotate(char_surf, -rotation)
            rect = rotated.get_rect(center=(sx, sy - 15))
            surface.blit(rotated, rect)
        else:
            self._draw_penguin_standing(surface, sx, sy, on_ground)

    def _draw_penguin_on_surface(self, surf, cx, cy, on_ground):
        body_y = cy - 30
        pygame.draw.ellipse(surf, COLOR_BLACK, (cx - 14, body_y, 28, 34))
        pygame.draw.ellipse(surf, COLOR_PENGUIN_BODY, (cx - 10, body_y + 6, 20, 24))
        pygame.draw.ellipse(surf, COLOR_PENGUIN_BELLY, (cx - 7, body_y + 10, 14, 16))
        
        wing_flap = int(math.sin(self._anim_timer * 0.3) * 4)
        pygame.draw.ellipse(surf, COLOR_BLACK, (cx - 20, body_y + 8 + wing_flap, 8, 18))
        pygame.draw.ellipse(surf, COLOR_BLACK, (cx + 12, body_y + 8 - wing_flap, 8, 18))
        
        pygame.draw.ellipse(surf, COLOR_PENGUIN_FEET, (cx - 9, body_y + 32, 7, 4))
        pygame.draw.ellipse(surf, COLOR_PENGUIN_FEET, (cx + 2, body_y + 32, 7, 4))
        
        pygame.draw.circle(surf, COLOR_WHITE, (cx - 4, body_y + 6), 4)
        pygame.draw.circle(surf, COLOR_WHITE, (cx + 4, body_y + 6), 4)
        pygame.draw.circle(surf, COLOR_BLACK, (cx - 3, body_y + 6), 2)
        pygame.draw.circle(surf, COLOR_BLACK, (cx + 5, body_y + 6), 2)
        
        beak_points = [(cx - 2, body_y + 12), (cx + 2, body_y + 12), (cx, body_y + 17)]
        pygame.draw.polygon(surf, COLOR_PENGUIN_BEAK, beak_points)

    def _draw_penguin_standing(self, surface, sx, sy, on_ground):
        body_y = sy - 32
        slide_anim = int(math.sin(self._anim_timer * 0.4) * 2)
        
        pygame.draw.ellipse(surface, COLOR_BLACK, (sx - 14, body_y, 28, 34))
        pygame.draw.ellipse(surface, COLOR_PENGUIN_BODY, (sx - 10, body_y + 6, 20, 24))
        pygame.draw.ellipse(surface, COLOR_PENGUIN_BELLY, (sx - 7, body_y + 10, 14, 16))
        
        wing_flap = int(math.sin(self._anim_timer * 0.3) * 4)
        pygame.draw.ellipse(surface, COLOR_BLACK, (sx - 20, body_y + 8 + wing_flap, 8, 18))
        pygame.draw.ellipse(surface, COLOR_BLACK, (sx + 12, body_y + 8 - wing_flap, 8, 18))
        
        pygame.draw.ellipse(surface, COLOR_PENGUIN_FEET, (sx - 9 + slide_anim, body_y + 32, 7, 4))
        pygame.draw.ellipse(surface, COLOR_PENGUIN_FEET, (sx + 2 - slide_anim, body_y + 32, 7, 4))
        
        pygame.draw.circle(surface, COLOR_WHITE, (sx - 4, body_y + 6), 4)
        pygame.draw.circle(surface, COLOR_WHITE, (sx + 4, body_y + 6), 4)
        pygame.draw.circle(surface, COLOR_BLACK, (sx - 3, body_y + 6), 2)
        pygame.draw.circle(surface, COLOR_BLACK, (sx + 5, body_y + 6), 2)
        
        beak_points = [(sx - 2, body_y + 12), (sx + 2, body_y + 12), (sx, body_y + 17)]
        pygame.draw.polygon(surface, COLOR_PENGUIN_BEAK, beak_points)

    def _draw_ridden_yeti(self, surface, sx, sy, rotation, on_ground, state):
        if state == 'jumping' or not on_ground:
            char_surf = pygame.Surface((120, 120), pygame.SRCALPHA)
            cx, cy = 60, 90
            self._draw_yeti_on_surface(char_surf, cx, cy, on_ground)
            rotated = pygame.transform.rotate(char_surf, -rotation * 0.3)
            rect = rotated.get_rect(center=(sx, sy - 25))
            surface.blit(rotated, rect)
        else:
            self._draw_yeti_standing(surface, sx, sy, on_ground)

    def _draw_yeti_on_surface(self, surf, cx, cy, on_ground):
        body_y = cy - 55
        
        pygame.draw.ellipse(surf, COLOR_YETI_FUR, (cx - 25, body_y + 12, 50, 42))
        pygame.draw.ellipse(surf, COLOR_YETI_BODY, (cx - 21, body_y + 16, 42, 34))
        
        pygame.draw.circle(surf, COLOR_YETI_FUR, (cx, body_y + 6), 16)
        pygame.draw.circle(surf, COLOR_YETI_BODY, (cx, body_y + 7), 13)
        
        pygame.draw.circle(surf, COLOR_WHITE, (cx - 5, body_y + 4), 4)
        pygame.draw.circle(surf, COLOR_WHITE, (cx + 5, body_y + 4), 4)
        pygame.draw.circle(surf, COLOR_YETI_EYE, (cx - 4, body_y + 5), 2)
        pygame.draw.circle(surf, COLOR_YETI_EYE, (cx + 6, body_y + 5), 2)
        
        nose_points = [(cx - 2, body_y + 11), (cx + 2, body_y + 11), (cx, body_y + 15)]
        pygame.draw.polygon(surf, (100, 100, 120), nose_points)
        
        arm_swing = int(math.sin(self._anim_timer * 0.12) * 6)
        pygame.draw.ellipse(surf, COLOR_YETI_FUR, (cx - 35, body_y + 20 + arm_swing, 14, 26))
        pygame.draw.ellipse(surf, COLOR_YETI_FUR, (cx + 21, body_y + 20 - arm_swing, 14, 26))
        
        pygame.draw.ellipse(surf, COLOR_YETI_CLAW, (cx - 38, body_y + 42 + arm_swing, 10, 7))
        pygame.draw.ellipse(surf, COLOR_YETI_CLAW, (cx + 28, body_y + 42 - arm_swing, 10, 7))
        
        pygame.draw.ellipse(surf, COLOR_YETI_FUR, (cx - 16, body_y + 50, 12, 10))
        pygame.draw.ellipse(surf, COLOR_YETI_FUR, (cx + 4, body_y + 50, 12, 10))

    def _draw_yeti_standing(self, surface, sx, sy, on_ground):
        body_y = sy - 55
        step_anim = int(math.sin(self._anim_timer * 0.2) * 3)
        
        pygame.draw.ellipse(surface, COLOR_YETI_FUR, (sx - 25, body_y + 12, 50, 42))
        pygame.draw.ellipse(surface, COLOR_YETI_BODY, (sx - 21, body_y + 16, 42, 34))
        
        pygame.draw.circle(surface, COLOR_YETI_FUR, (sx, body_y + 6), 16)
        pygame.draw.circle(surface, COLOR_YETI_BODY, (sx, body_y + 7), 13)
        
        pygame.draw.circle(surface, COLOR_WHITE, (sx - 5, body_y + 4), 4)
        pygame.draw.circle(surface, COLOR_WHITE, (sx + 5, body_y + 4), 4)
        pygame.draw.circle(surface, COLOR_YETI_EYE, (sx - 4, body_y + 5), 2)
        pygame.draw.circle(surface, COLOR_YETI_EYE, (sx + 6, body_y + 5), 2)
        
        nose_points = [(sx - 2, body_y + 11), (sx + 2, body_y + 11), (sx, body_y + 15)]
        pygame.draw.polygon(surface, (100, 100, 120), nose_points)
        
        arm_swing = int(math.sin(self._anim_timer * 0.12) * 6)
        pygame.draw.ellipse(surface, COLOR_YETI_FUR, (sx - 35, body_y + 20 + arm_swing, 14, 26))
        pygame.draw.ellipse(surface, COLOR_YETI_FUR, (sx + 21, body_y + 20 - arm_swing, 14, 26))
        
        pygame.draw.ellipse(surface, COLOR_YETI_CLAW, (sx - 38, body_y + 42 + arm_swing, 10, 7))
        pygame.draw.ellipse(surface, COLOR_YETI_CLAW, (sx + 28, body_y + 42 - arm_swing, 10, 7))
        
        pygame.draw.ellipse(surface, COLOR_YETI_FUR, (sx - 16, body_y + 50 + step_anim, 12, 10))
        pygame.draw.ellipse(surface, COLOR_YETI_FUR, (sx + 4, body_y + 50 - step_anim, 12, 10))

    def _draw_ridden_eagle(self, surface, sx, sy, rotation, on_ground, state):
        char_surf = pygame.Surface((120, 100), pygame.SRCALPHA)
        cx, cy = 60, 60
        self._draw_eagle_on_surface(char_surf, cx, cy)
        rotated = pygame.transform.rotate(char_surf, -rotation * 0.5)
        rect = rotated.get_rect(center=(sx, sy - 20))
        surface.blit(rotated, rect)

    def _draw_eagle_on_surface(self, surf, cx, cy):
        body_y = cy - 25
        wing_flap = int(math.sin(self._anim_timer * 0.4) * 18)
        
        left_wing_pts = [
            (cx - 5, body_y + 5),
            (cx - 50, body_y - 15 + wing_flap),
            (cx - 55, body_y - 5 + wing_flap),
            (cx - 5, body_y + 15)
        ]
        pygame.draw.polygon(surf, COLOR_EAGLE_WING, left_wing_pts)
        pygame.draw.polygon(surf, COLOR_EAGLE_BODY, left_wing_pts, 2)
        
        right_wing_pts = [
            (cx + 5, body_y + 5),
            (cx + 50, body_y - 15 - wing_flap),
            (cx + 55, body_y - 5 - wing_flap),
            (cx + 5, body_y + 15)
        ]
        pygame.draw.polygon(surf, COLOR_EAGLE_WING, right_wing_pts)
        pygame.draw.polygon(surf, COLOR_EAGLE_BODY, right_wing_pts, 2)
        
        pygame.draw.ellipse(surf, COLOR_EAGLE_BODY, (cx - 9, body_y, 18, 28))
        pygame.draw.ellipse(surf, COLOR_EAGLE_WING, (cx - 9, body_y, 18, 28), 2)
        
        pygame.draw.circle(surf, COLOR_EAGLE_BODY, (cx, body_y - 7), 9)
        
        beak_points = [(cx, body_y - 7), (cx + 11, body_y - 4), (cx, body_y - 1)]
        pygame.draw.polygon(surf, COLOR_EAGLE_BEAK, beak_points)
        
        pygame.draw.circle(surf, COLOR_WHITE, (cx - 3, body_y - 9), 3)
        pygame.draw.circle(surf, COLOR_BLACK, (cx - 2, body_y - 9), 1)
        
        tail_pts = [
            (cx - 7, body_y + 26),
            (cx, body_y + 38),
            (cx + 7, body_y + 26)
        ]
        pygame.draw.polygon(surf, COLOR_EAGLE_WING, tail_pts)
        
        talon_y = body_y + 23
        pygame.draw.line(surf, COLOR_EAGLE_TALON, (cx - 5, talon_y), (cx - 8, talon_y + 7), 2)
        pygame.draw.line(surf, COLOR_EAGLE_TALON, (cx - 5, talon_y), (cx - 2, talon_y + 7), 2)
        pygame.draw.line(surf, COLOR_EAGLE_TALON, (cx + 5, talon_y), (cx + 2, talon_y + 7), 2)
        pygame.draw.line(surf, COLOR_EAGLE_TALON, (cx + 5, talon_y), (cx + 8, talon_y + 7), 2)


class VehicleManager:
    def __init__(self):
        self.vehicles = []
        self._last_spawn_x = 0
        self._next_spawn_dist = 0
        self._reset_spawn()

    def _reset_spawn(self):
        self.vehicles = []
        self._last_spawn_x = 300
        self._next_spawn_dist = random.randint(VEHICLE_SPAWN_MIN_DIST, VEHICLE_SPAWN_MAX_DIST)

    def reset(self):
        self._reset_spawn()

    def generate(self, camera_x, terrain, obstacle_manager):
        ahead = camera_x + SCREEN_WIDTH * 2
        if self._last_spawn_x < camera_x:
            self._last_spawn_x = camera_x + 500
        
        while self._last_spawn_x + self._next_spawn_dist < ahead:
            spawn_x = self._last_spawn_x + self._next_spawn_dist
            
            if self._is_valid_spawn(spawn_x, terrain, obstacle_manager):
                terrain_y = terrain.get_height_at(spawn_x)
                vehicle_type = self._pick_vehicle_type()
                vehicle = Vehicle(spawn_x, terrain_y, vehicle_type)
                self.vehicles.append(vehicle)
            
            self._last_spawn_x = spawn_x
            self._next_spawn_dist = random.randint(VEHICLE_SPAWN_MIN_DIST, VEHICLE_SPAWN_MAX_DIST)

    def _is_valid_spawn(self, x, terrain, obstacle_manager):
        terrain_y = terrain.get_height_at(x)
        slope = terrain.get_slope_at(x)
        
        if abs(slope) > 0.5:
            return False
        
        test_rect = pygame.Rect(x - 30, terrain_y - 50, 60, 50)
        for obs in obstacle_manager.obstacles:
            if not obs.active:
                continue
            if obs.type == 2:
                pit_rect = obs.get_rect()
                if test_rect.colliderect(pit_rect):
                    return False
            else:
                obs_rect = obs.get_rect()
                if test_rect.colliderect(obs_rect):
                    return False
                if abs(obs.x - x) < 80:
                    return False
        
        return True

    def _pick_vehicle_type(self):
        r = random.random()
        if r < VEHICLE_PENGUIN_PROB:
            return Vehicle.TYPE_PENGUIN
        elif r < VEHICLE_PENGUIN_PROB + VEHICLE_YETI_PROB:
            return Vehicle.TYPE_YETI
        else:
            return Vehicle.TYPE_EAGLE

    def cleanup(self, camera_x):
        cutoff = camera_x - SCREEN_WIDTH
        self.vehicles = [v for v in self.vehicles if v.x > cutoff and v.active and not v.collected]

    def check_pickup(self, player_rect):
        for vehicle in self.vehicles:
            if not vehicle.active or vehicle.collected:
                continue
            vehicle_rect = vehicle.get_rect()
            if player_rect.colliderect(vehicle_rect):
                vehicle.collected = True
                return vehicle
        return None

    def draw(self, surface, camera_x, camera_y):
        for vehicle in self.vehicles:
            vehicle.draw(surface, camera_x, camera_y)

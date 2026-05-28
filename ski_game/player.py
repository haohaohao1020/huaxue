import math
import random

import pygame

from .utils import (
    GRAVITY, BASE_SPEED, MAX_SPEED, MIN_SPEED,
    JUMP_BASE_VY, JUMP_SPEED_FACTOR, FLIP_SPEED, FLIP_BOOST,
    FLIP_TOLERANCE, SLOPE_ACCEL_FACTOR, FRICTION,
    HARDSTOP_DURATION, HARDSTOP_SPEED, SLOWDOWN_FACTOR,
    FALL_TIMEOUT, RISE_CLICKS,
    PLAYER_WIDTH, PLAYER_HEIGHT, PLAYER_CROUCH_HEIGHT, PLAYER_FALL_WIDTH,
    COLOR_PLAYER_JACKET, COLOR_PLAYER_JACKET_DARK, COLOR_PLAYER_HAT,
    COLOR_PLAYER_SKIN, COLOR_PLAYER_SUIT, COLOR_PLAYER_SKI,
    COLOR_BLACK, COLOR_WHITE, clamp
)
from .vehicle import Vehicle, VehicleRidden


class Player:
    STATE_STANDING = 'standing'
    STATE_SLIDING = 'sliding'
    STATE_JUMPING = 'jumping'
    STATE_CROUCHING = 'crouching'
    STATE_FALLEN = 'fallen'
    STATE_FLYING = 'flying'

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = BASE_SPEED
        self.vy = 0.0
        self.on_ground = True
        self.state = self.STATE_STANDING
        self.rotation = 0.0
        self.flip_rotation = 0.0
        self.flip_count = 0
        self.is_holding_jump = False
        self.is_holding_up = False
        self.is_holding_down = False
        self.crouching = False
        self.hardstop_timer = 0
        self.fall_timer = 0
        self.rise_clicks = 0
        self.invincible_timer = 0
        self._prev_y = y
        self._slide_anim = 0
        self._snow_particles = []
        self.successful_flips = 0
        self.just_landed = False
        self._boost_particles = []
        self._boost_timer = 0
        self._speed_lines = []
        self.vehicle = None
        self.shield_vehicle = None
        self._vehicle_flip_boost = 0
        self._rocket_boost_timer = 0
        self._environment_speed_factor = 1.0
        self._yeti_land_shake = 0

    def mount_vehicle(self, vehicle_type):
        if vehicle_type == Vehicle.TYPE_PENGUIN and self.vehicle and not self.vehicle.is_flying:
            if self.shield_vehicle is None:
                self.shield_vehicle = VehicleRidden(vehicle_type)
                self.shield_vehicle.collision_remaining = 1
                self.invincible_timer = 30
                return True
        
        if self.vehicle and not self.vehicle.is_flying:
            self._remove_vehicle()
        
        self.vehicle = VehicleRidden(vehicle_type)
        self.invincible_timer = 30
        if self.vehicle.is_flying:
            self.state = self.STATE_FLYING
            self.on_ground = False
            self.vy = 0
            self.shield_vehicle = None
        return True

    def dismount_vehicle(self):
        if self.vehicle:
            self.vehicle.start_disappear()
        self._vehicle_flip_boost = 0
        self._rocket_boost_timer = 0
        self._environment_speed_factor = 1.0

    def _remove_vehicle(self):
        self.vehicle = None
        if self.state == self.STATE_FLYING:
            self.state = self.STATE_SLIDING

    def remove_shield(self):
        self.shield_vehicle = None

    def has_shield(self):
        return self.shield_vehicle is not None

    def consume_shield(self):
        if self.shield_vehicle:
            self.shield_vehicle = None
            self.invincible_timer = 15
            return True
        return False

    def jump(self):
        if self.state == self.STATE_FALLEN:
            self.try_rise()
            return
        
        if self.vehicle and self.vehicle.is_flying:
            self.is_holding_up = True
            return
        
        if self.on_ground and self.state != self.STATE_FALLEN:
            jump_vy = JUMP_BASE_VY
            if self.vehicle:
                jump_vy *= self.vehicle.jump_modifier
            speed_factor = max(0, self.vx - MIN_SPEED) * JUMP_SPEED_FACTOR
            self.vy = jump_vy - speed_factor
            self.on_ground = False
            self.state = self.STATE_JUMPING
            self.rotation = 0.0
            self.flip_rotation = 0.0
            self.flip_count = 0
            self.is_holding_jump = True
            self.crouching = False

    def release_jump(self):
        self.is_holding_jump = False
        self.is_holding_up = False

    def set_crouch(self, crouching):
        if self.state == self.STATE_FALLEN:
            return
        if self.vehicle and self.vehicle.is_flying:
            self.is_holding_down = crouching
            return
        self.crouching = crouching
        if self.on_ground and not crouching:
            self.state = self.STATE_SLIDING
        elif self.on_ground and crouching:
            self.state = self.STATE_CROUCHING

    def try_rise(self):
        if self.state == self.STATE_FALLEN:
            self.rise_clicks += 1
            if self.rise_clicks >= RISE_CLICKS:
                self._do_rise()

    def _do_rise(self):
        self.state = self.STATE_SLIDING
        self.fall_timer = 0
        self.rise_clicks = 0
        self.vx = BASE_SPEED
        self.invincible_timer = 30

    def hit_obstacle(self, obstacle_type):
        if self.invincible_timer > 0:
            return False, False
        
        if self.shield_vehicle:
            self.consume_shield()
            self._apply_hardstop()
            return False, True
        
        if self.vehicle:
            should_dismount, was_stun = self.vehicle.handle_collision(obstacle_type)
            if should_dismount:
                self.dismount_vehicle()
                return False, True
            if was_stun:
                self._apply_hardstop()
                return False, True
            return False, False
        
        if obstacle_type == 2:
            self.fall()
            return True, False
        elif self.vx > 4.0:
            self.fall()
            return True, False
        else:
            self._apply_hardstop()
            return False, False

    def _apply_hardstop(self):
        self.hardstop_timer = HARDSTOP_DURATION
        self.vx = HARDSTOP_SPEED
        self.invincible_timer = 15

    def fall(self):
        self.state = self.STATE_FALLEN
        self.fall_timer = FALL_TIMEOUT
        self.rise_clicks = 0
        self.vx = 0.5
        self.vy = 0
        self.on_ground = True
        self.crouching = False
        if self.vehicle:
            self._remove_vehicle()

    def update(self, terrain):
        self._prev_y = self.y
        
        if self.invincible_timer > 0:
            self.invincible_timer -= 1
        if self._boost_timer > 0:
            self._boost_timer -= 1
        if self._rocket_boost_timer > 0:
            self._rocket_boost_timer -= 1
            if self._rocket_boost_timer <= 0:
                self._environment_speed_factor = 1.0
        if self._yeti_land_shake > 0:
            self._yeti_land_shake -= 1
        
        if self.vehicle:
            self.vehicle.update(self.vx, self.on_ground)
            if not self.vehicle.is_disappearing and self.vehicle.should_remove():
                self.dismount_vehicle()
            if self.vehicle.is_disappearing and self.vehicle._disappear_animation >= 30:
                self._remove_vehicle()
        
        if self.shield_vehicle:
            self.shield_vehicle._anim_timer += 1
            self.shield_vehicle.remaining_time -= 1
            if self.shield_vehicle.remaining_time <= 0:
                self.shield_vehicle = None
        
        if self.state == self.STATE_FALLEN:
            self._update_fallen(terrain)
            self._update_boost_effects()
            return
        
        if self.hardstop_timer > 0:
            self.hardstop_timer -= 1
            if self.hardstop_timer <= 0:
                self.vx = BASE_SPEED
        
        if self.vehicle and self.vehicle.is_flying:
            self._update_flying(terrain)
        elif not self.on_ground:
            self._update_air(terrain)
        else:
            self._update_ground(terrain)
        
        self._update_snow_particles()
        self._update_boost_effects()

    def _update_flying(self, terrain):
        base_speed = BASE_SPEED
        if self.vehicle:
            base_speed *= self.vehicle.speed_multiplier
        
        self.vx += (base_speed - self.vx) * 0.1
        self.vx = clamp(self.vx, MIN_SPEED, MAX_SPEED)
        
        if self.is_holding_up:
            self.vy -= 0.3
            self.vy = clamp(self.vy, -8, 8)
        elif self.is_holding_down:
            self.vy += 0.3
            self.vy = clamp(self.vy, -8, 8)
        else:
            self.vy *= 0.95
        
        if self.is_holding_jump and self.vehicle.can_flip:
            self.rotation += FLIP_SPEED
            self.flip_rotation += FLIP_SPEED
            new_flip_count = int(self.flip_rotation / 360.0)
            if new_flip_count > self.flip_count:
                self.flip_count = new_flip_count
        
        self.x += self.vx
        self.y += self.vy
        
        min_height = terrain.get_height_at(self.x) - 200
        max_height = terrain.get_height_at(self.x) - 30
        self.y = clamp(self.y, min_height, max_height)
        
        if self.y >= terrain.get_height_at(self.x) - 20:
            self.y = terrain.get_height_at(self.x) - 20
            if self.vy > 0:
                self.vy = 0

    def _update_boost_effects(self):
        alive_boost = []
        for p in self._boost_particles:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.05
            p[4] -= 1
            if p[4] > 0:
                alive_boost.append(p)
        self._boost_particles = alive_boost

        alive_lines = []
        for l in self._speed_lines:
            l[0] -= l[4]
            l[3] -= 1
            if l[3] > 0 and l[0] + l[2] > 0:
                alive_lines.append(l)
        self._speed_lines = alive_lines

    def _update_ground(self, terrain):
        slope = terrain.get_slope_at(self.x)
        slope_accel = math.sin(slope) * SLOPE_ACCEL_FACTOR * 60
        
        effective_speed = self.vx
        if self.vehicle:
            effective_speed /= self.vehicle.speed_multiplier
        
        effective_speed += slope_accel
        effective_speed *= (1.0 - FRICTION)
        
        target_speed = BASE_SPEED
        if self.vehicle:
            target_speed *= self.vehicle.speed_multiplier
        target_speed = min(target_speed, MAX_SPEED)
        
        if self._vehicle_flip_boost > 0:
            effective_speed += self._vehicle_flip_boost
            self._vehicle_flip_boost *= 0.95
            if self._vehicle_flip_boost < 0.1:
                self._vehicle_flip_boost = 0
        
        effective_speed = clamp(effective_speed, MIN_SPEED, MAX_SPEED)
        
        if self.vehicle:
            self.vx = effective_speed
        else:
            self.vx = effective_speed
        
        self.x += self.vx
        self.y = terrain.get_height_at(self.x)
        
        if self.state not in (self.STATE_JUMPING, self.STATE_FALLEN, self.STATE_FLYING):
            if self.crouching:
                self.state = self.STATE_CROUCHING
            else:
                self.state = self.STATE_SLIDING
        
        if random.random() < 0.3:
            self._add_snow_particle()

    def _update_air(self, terrain):
        self.vy += GRAVITY
        self.y += self.vy
        self.x += self.vx
        
        if self.is_holding_jump and (not self.vehicle or self.vehicle.can_flip):
            self.rotation += FLIP_SPEED
            self.flip_rotation += FLIP_SPEED
            new_flip_count = int(self.flip_rotation / 360.0)
            if new_flip_count > self.flip_count:
                self.flip_count = new_flip_count
        
        terrain_y = terrain.get_height_at(self.x)
        if self.y >= terrain_y:
            self.y = terrain_y
            self._on_land()

    def _on_land(self):
        self.on_ground = True
        self.vy = 0
        remaining = self.flip_rotation % 360.0
        self.successful_flips = 0
        self.just_landed = True
        
        if self.vehicle and self.vehicle.type == Vehicle.TYPE_YETI:
            self._yeti_land_shake = 15
        
        if self.flip_count > 0 and remaining < FLIP_TOLERANCE:
            self.successful_flips = self.flip_count
            
            if self.vehicle:
                boost_amount = self.vehicle.apply_flip_boost(self.flip_count)
                self._vehicle_flip_boost = boost_amount
                self._rocket_boost_timer = 90
                self._environment_speed_factor = 1.5
            else:
                boost_amount = FLIP_BOOST * self.flip_count
                self.vx = min(self.vx + boost_amount, MAX_SPEED)
                self._trigger_boost_effect(boost_amount)
            
            self.state = self.STATE_SLIDING
        elif self.flip_rotation > 0 and (remaining > 180 - FLIP_TOLERANCE and
                                          remaining < 180 + FLIP_TOLERANCE):
            if not self.vehicle or not self.vehicle.is_flying:
                self.fall()
        elif self.flip_rotation > 0 and remaining > FLIP_TOLERANCE and remaining < 360 - FLIP_TOLERANCE:
            self.state = self.STATE_SLIDING
        else:
            self.state = self.STATE_SLIDING
        
        self.rotation = 0
        self.flip_rotation = 0
        self.flip_count = 0

    def _trigger_boost_effect(self, boost_amount):
        self._boost_timer = 60
        for _ in range(20):
            px = self.x - random.uniform(10, 40)
            py = self.y - random.uniform(5, 25)
            vx = -random.uniform(2, 6)
            vy = random.uniform(-1, 1)
            life = random.randint(15, 35)
            size = random.randint(2, 5)
            self._boost_particles.append([px, py, vx, vy, life, size])
        for _ in range(8):
            px = self.x - random.uniform(20, 100)
            py = self.y - random.uniform(0, 20)
            length = random.randint(30, 70)
            life = random.randint(10, 25)
            speed = random.uniform(8, 15)
            self._speed_lines.append([px, py, length, life, speed])

    def _update_fallen(self, terrain):
        self.fall_timer -= 1
        if self.fall_timer <= 0:
            pass
        self.x += self.vx
        self.y = terrain.get_height_at(self.x)

    def is_fallen_timeout(self):
        return self.state == self.STATE_FALLEN and self.fall_timer <= 0

    def _add_snow_particle(self):
        if len(self._snow_particles) >= 20:
            return
        px = self.x - self.vx * 2 + random.uniform(-5, 5)
        py = self.y + random.uniform(-3, 3)
        vx = -random.uniform(0.5, 2.0)
        vy = -random.uniform(0.3, 1.0)
        life = random.randint(10, 25)
        self._snow_particles.append([px, py, vx, vy, life])

    def _update_snow_particles(self):
        alive = []
        for p in self._snow_particles:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.05
            p[4] -= 1
            if p[4] > 0:
                alive.append(p)
        self._snow_particles = alive

    def get_rect(self):
        if self.vehicle and not self.vehicle.is_disappearing:
            return self.vehicle.get_rect(self.x, self.y)
        if self.state == self.STATE_CROUCHING:
            return pygame.Rect(self.x - PLAYER_WIDTH // 2,
                               self.y - PLAYER_CROUCH_HEIGHT,
                               PLAYER_WIDTH, PLAYER_CROUCH_HEIGHT)
        elif self.state == self.STATE_FALLEN:
            return pygame.Rect(self.x - PLAYER_FALL_WIDTH // 2,
                               self.y - 12,
                               PLAYER_FALL_WIDTH, 12)
        elif self.state == self.STATE_FLYING:
            return pygame.Rect(self.x - 25, self.y - 35, 50, 35)
        return pygame.Rect(self.x - PLAYER_WIDTH // 2,
                           self.y - PLAYER_HEIGHT,
                           PLAYER_WIDTH, PLAYER_HEIGHT)

    def get_flip_score_multiplier(self):
        if self.vehicle:
            return self.vehicle.flip_score_multiplier
        return 1.0

    def get_yeti_shake(self):
        return self._yeti_land_shake

    def draw(self, surface, camera_x, camera_y):
        sx = self.x - camera_x
        sy = self.y - camera_y
        
        if self.vehicle and not self.vehicle.is_disappearing:
            state = self.state
            if state == self.STATE_FLYING:
                state = 'jumping'
            self.vehicle.draw(surface, self.x, self.y, camera_x, camera_y,
                            self.rotation, self.on_ground, state)
            
            if self.shield_vehicle and self.vehicle.type == Vehicle.TYPE_YETI:
                self._draw_penguin_on_yeti(surface, int(sx), int(sy), self.on_ground)
        else:
            self._draw_boost_effects(surface, camera_x, camera_y)
            self._draw_snow_particles(surface, camera_x, camera_y)
            
            if not self.vehicle or self.vehicle.is_disappearing:
                if self.state == self.STATE_STANDING:
                    self._draw_standing(surface, int(sx), int(sy))
                elif self.state == self.STATE_SLIDING:
                    self._draw_sliding(surface, int(sx), int(sy))
                elif self.state == self.STATE_JUMPING:
                    self._draw_jumping(surface, int(sx), int(sy))
                elif self.state == self.STATE_CROUCHING:
                    self._draw_crouching(surface, int(sx), int(sy))
                elif self.state == self.STATE_FALLEN:
                    self._draw_fallen(surface, int(sx), int(sy))
                elif self.state == self.STATE_FLYING:
                    self._draw_jumping(surface, int(sx), int(sy))

    def _draw_penguin_on_yeti(self, surface, sx, sy, on_ground):
        penguin_y = sy - 70
        scale = 0.6
        bounce = int(math.sin(pygame.time.get_ticks() * 0.008) * 2)
        
        body_y = penguin_y + bounce
        pygame.draw.ellipse(surface, COLOR_BLACK, (sx - 8, body_y, 16, 20))
        pygame.draw.ellipse(surface, COLOR_PENGUIN_BODY, (sx - 6, body_y + 4, 12, 14))
        pygame.draw.ellipse(surface, COLOR_PENGUIN_BELLY, (sx - 4, body_y + 6, 8, 10))
        
        pygame.draw.ellipse(surface, COLOR_BLACK, (sx - 12, body_y + 5, 5, 10))
        pygame.draw.ellipse(surface, COLOR_BLACK, (sx + 7, body_y + 5, 5, 10))
        
        pygame.draw.ellipse(surface, COLOR_PENGUIN_FEET, (sx - 6, body_y + 19, 4, 3))
        pygame.draw.ellipse(surface, COLOR_PENGUIN_FEET, (sx + 2, body_y + 19, 4, 3))
        
        pygame.draw.circle(surface, COLOR_WHITE, (sx - 2, body_y + 3), 2)
        pygame.draw.circle(surface, COLOR_WHITE, (sx + 2, body_y + 3), 2)
        pygame.draw.circle(surface, COLOR_BLACK, (sx - 1, body_y + 3), 1)
        pygame.draw.circle(surface, COLOR_BLACK, (sx + 3, body_y + 3), 1)
        
        beak_points = [(sx - 1, body_y + 7), (sx + 1, body_y + 7), (sx, body_y + 10)]
        pygame.draw.polygon(surface, COLOR_PENGUIN_BEAK, beak_points)
        
        pygame.draw.circle(surface, (100, 255, 100, 80), (sx, penguin_y + 10), 18, 2)

    def _draw_boost_effects(self, surface, camera_x, camera_y):
        for l in self._speed_lines:
            px = int(l[0] - camera_x)
            py = int(l[1] - camera_y)
            length = int(l[2])
            alpha = min(255, l[3] * 15)
            color = (255, 255, 255, alpha)
            end_x = px - length
            if end_x >= 0:
                pygame.draw.line(surface, (255, 255, 255), (end_x, py), (px, py), 2)
        for p in self._boost_particles:
            px = int(p[0] - camera_x)
            py = int(p[1] - camera_y)
            size = p[5]
            alpha = min(255, p[4] * 12)
            pygame.draw.circle(surface, (255, 255, 200), (px, py), size)

    def _draw_snow_particles(self, surface, camera_x, camera_y):
        for p in self._snow_particles:
            px = int(p[0] - camera_x)
            py = int(p[1] - camera_y)
            alpha = min(255, p[4] * 15)
            color = (220, 230, 245)
            pygame.draw.circle(surface, color, (px, py), 2)

    def _draw_standing(self, surface, sx, sy):
        self._draw_character(surface, sx, sy, 0, upright=True)

    def _draw_sliding(self, surface, sx, sy):
        self._slide_anim = (self._slide_anim + 1) % 20
        self._draw_character(surface, sx, sy, 0, upright=True, sliding=True)

    def _draw_jumping(self, surface, sx, sy):
        char_surf = pygame.Surface((60, 60), pygame.SRCALPHA)
        cx, cy = 30, 50
        self._draw_character_on_surface(char_surf, cx, cy, jumping=True)
        rotated = pygame.transform.rotate(char_surf, -self.rotation)
        rect = rotated.get_rect(center=(sx, sy - PLAYER_HEIGHT // 2))
        surface.blit(rotated, rect)

    def _draw_crouching(self, surface, sx, sy):
        self._draw_character(surface, sx, sy, 0, upright=True, crouching=True)

    def _draw_fallen(self, surface, sx, sy):
        self._draw_character(surface, sx, sy, 0, fallen=True)

    def _draw_character(self, surface, sx, sy, angle, upright=True,
                        sliding=False, crouching=False, fallen=False):
        if fallen:
            pygame.draw.ellipse(surface, COLOR_PLAYER_JACKET,
                                (sx - 18, sy - 10, 36, 12))
            pygame.draw.ellipse(surface, COLOR_PLAYER_JACKET_DARK,
                                (sx - 18, sy - 10, 36, 12), 2)
            pygame.draw.circle(surface, COLOR_PLAYER_SKIN,
                               (sx + 16, sy - 10), 6)
            pygame.draw.circle(surface, COLOR_BLACK,
                               (sx + 18, sy - 11), 2)
            for i in range(3):
                star_x = sx - 10 + i * 12
                star_y = sy - 18 + (i % 2) * 5
                pygame.draw.circle(surface, (255, 220, 50), (star_x, star_y), 3)
            return
        if crouching:
            pygame.draw.ellipse(surface, COLOR_PLAYER_JACKET,
                                (sx - 12, sy - 18, 24, 16))
            pygame.draw.ellipse(surface, COLOR_PLAYER_JACKET_DARK,
                                (sx - 12, sy - 18, 24, 16), 2)
            pygame.draw.circle(surface, COLOR_PLAYER_SKIN,
                               (sx + 8, sy - 20), 7)
            pygame.draw.circle(surface, COLOR_PLAYER_HAT,
                               (sx + 8, sy - 26), 5)
            pygame.draw.circle(surface, COLOR_BLACK,
                               (sx + 10, sy - 21), 2)
            ski_y = sy
            pygame.draw.line(surface, COLOR_PLAYER_SKI,
                             (sx - 14, ski_y), (sx + 18, ski_y), 3)
            return
        if sliding:
            body_y = sy - PLAYER_HEIGHT + 8
            pygame.draw.rect(surface, COLOR_PLAYER_JACKET,
                             (sx - 10, body_y, 20, 22), border_radius=4)
            pygame.draw.rect(surface, COLOR_PLAYER_JACKET_DARK,
                             (sx - 10, body_y, 20, 22), 2, border_radius=4)
            pygame.draw.circle(surface, COLOR_PLAYER_SKIN,
                               (sx + 2, body_y - 2), 8)
            pygame.draw.circle(surface, COLOR_PLAYER_HAT,
                               (sx + 2, body_y - 9), 6)
            pygame.draw.circle(surface, COLOR_PLAYER_HAT,
                               (sx + 6, body_y - 12), 3)
            pygame.draw.circle(surface, COLOR_BLACK,
                               (sx + 5, body_y - 3), 2)
            pygame.draw.line(surface, COLOR_PLAYER_SUIT,
                             (sx - 4, body_y + 22), (sx - 6, body_y + 28), 3)
            pygame.draw.line(surface, COLOR_PLAYER_SUIT,
                             (sx + 4, body_y + 22), (sx + 6, body_y + 28), 3)
            ski_y = sy
            pygame.draw.line(surface, COLOR_PLAYER_SKI,
                             (sx - 16, ski_y), (sx + 18, ski_y), 3)
            return
        body_y = sy - PLAYER_HEIGHT + 6
        pygame.draw.rect(surface, COLOR_PLAYER_JACKET,
                         (sx - 10, body_y, 20, 24), border_radius=4)
        pygame.draw.rect(surface, COLOR_PLAYER_JACKET_DARK,
                         (sx - 10, body_y, 20, 24), 2, border_radius=4)
        pygame.draw.circle(surface, COLOR_PLAYER_SKIN,
                           (sx, body_y - 4), 8)
        pygame.draw.circle(surface, COLOR_PLAYER_HAT,
                           (sx, body_y - 11), 6)
        pygame.draw.circle(surface, COLOR_PLAYER_HAT,
                           (sx + 4, body_y - 14), 3)
        pygame.draw.circle(surface, COLOR_BLACK,
                           (sx + 3, body_y - 5), 2)
        pygame.draw.line(surface, COLOR_PLAYER_SUIT,
                         (sx - 4, body_y + 24), (sx - 6, body_y + 32), 3)
        pygame.draw.line(surface, COLOR_PLAYER_SUIT,
                         (sx + 4, body_y + 24), (sx + 6, body_y + 32), 3)
        ski_y = sy
        pygame.draw.line(surface, COLOR_PLAYER_SKI,
                         (sx - 14, ski_y), (sx + 16, ski_y), 3)

    def _draw_character_on_surface(self, surf, cx, cy, jumping=False):
        if jumping:
            body_y = cy - 16
            pygame.draw.rect(surf, COLOR_PLAYER_JACKET,
                             (cx - 9, body_y, 18, 18), border_radius=3)
            pygame.draw.rect(surf, COLOR_PLAYER_JACKET_DARK,
                             (cx - 9, body_y, 18, 18), 2, border_radius=3)
            pygame.draw.circle(surf, COLOR_PLAYER_SKIN,
                               (cx, body_y - 4), 7)
            pygame.draw.circle(surf, COLOR_PLAYER_HAT,
                               (cx, body_y - 10), 5)
            pygame.draw.circle(surf, COLOR_BLACK,
                               (cx + 2, body_y - 5), 2)
            pygame.draw.line(surf, COLOR_PLAYER_SUIT,
                             (cx - 3, body_y + 18), (cx - 5, body_y + 22), 3)
            pygame.draw.line(surf, COLOR_PLAYER_SUIT,
                             (cx + 3, body_y + 18), (cx + 5, body_y + 22), 3)
            pygame.draw.line(surf, COLOR_PLAYER_SKI,
                             (cx - 14, cy + 6), (cx + 14, cy + 6), 3)

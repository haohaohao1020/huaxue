import sys
import math
import random

import pygame

from .utils import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS,
    COLOR_SKY, COLOR_BLACK, COLOR_WHITE,
    BASE_SPEED, SCORE_RATE, CAMERA_X_OFFSET, CAMERA_Y_OFFSET,
    CAMERA_SMOOTH, GROUND_BASE_Y, AVALANCHE_START_OFFSET,
    load_high_score, save_high_score, clamp
)
from .terrain import Terrain
from .obstacle import Obstacle, ObstacleManager
from .player import Player
from .avalanche import Avalanche
from .sound_manager import SoundManager
from .ui import UI
from .vehicle import VehicleManager, Vehicle


class Game:
    STATE_START = 'start'
    STATE_PLAYING = 'playing'
    STATE_PAUSED = 'paused'
    STATE_GAME_OVER = 'game_over'

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption('\u6ed1\u96ea\u5927\u5192\u9669 - Ski Adventure')
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = self.STATE_START
        self.high_score = load_high_score()
        self.score = 0.0
        self.new_record = False
        self.camera_x = 0.0
        self.camera_y = 0.0
        self._sky_surface = None
        self.terrain = Terrain()
        self.player = Player(200, GROUND_BASE_Y)
        self.avalanche = Avalanche()
        self.obstacle_mgr = ObstacleManager()
        self.vehicle_mgr = VehicleManager()
        self.sound = SoundManager()
        self.ui = UI()
        self._was_on_ground = True
        self._slide_sound_playing = False
        self._prev_collision_x = -9999
        self._mistakes_used = 0
        self._game_time = 0
        self._penalty_per_mistake = 300
        self._screen_shake = 0
        self._shake_intensity = 0
        self._avalanche_surge = 0
        self._drowning_animation = 0
        self._drowning_active = False
        self._env_speed_factor = 1.0
        self._init_sky()

    def _init_sky(self):
        self._sky_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        for y in range(SCREEN_HEIGHT):
            t = y / SCREEN_HEIGHT
            r = int(100 + (140 - 100) * t)
            g = int(150 + (190 - 150) * t)
            b = int(210 + (235 - 210) * t)
            pygame.draw.line(self._sky_surface, (r, g, b),
                             (0, y), (SCREEN_WIDTH, y))

    def reset(self):
        self.terrain = Terrain()
        self.player = Player(200, GROUND_BASE_Y)
        self.player.state = Player.STATE_SLIDING
        self.avalanche = Avalanche()
        self.avalanche.reset(self.player.x)
        self.obstacle_mgr = ObstacleManager()
        self.vehicle_mgr = VehicleManager()
        self.score = 0.0
        self.new_record = False
        self.camera_x = 0.0
        self.camera_y = 0.0
        self._was_on_ground = True
        self._slide_sound_playing = False
        self._prev_collision_x = -9999
        self.sound.stop_all()
        self._mistakes_used = 0
        self._game_time = 0
        self._penalty_per_mistake = 300
        self._screen_shake = 0
        self._shake_intensity = 0
        self._avalanche_surge = 0
        self._drowning_animation = 0
        self._drowning_active = False
        self._env_speed_factor = 1.0

    def run(self):
        while self.running:
            self._handle_events()
            if self.state == self.STATE_PLAYING:
                self._update()
            self._draw()
            self.clock.tick(FPS)
        self.sound.stop_all()
        pygame.quit()

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if self.state == self.STATE_START:
                self._handle_start_event(event)
            elif self.state == self.STATE_PLAYING:
                self._handle_play_event(event)
            elif self.state == self.STATE_PAUSED:
                self._handle_pause_event(event)
            elif self.state == self.STATE_GAME_OVER:
                self._handle_over_event(event)

    def _handle_start_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.ui.check_start_click(pos):
                self.reset()
                self.state = self.STATE_PLAYING
                self.sound.play_loop('slide')
                self._slide_sound_playing = True
            elif self.ui.check_exit_click(pos):
                self.running = False
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.reset()
                self.state = self.STATE_PLAYING
                self.sound.play_loop('slide')
                self._slide_sound_playing = True

    def _handle_play_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.state = self.STATE_PAUSED
                self.sound.stop('slide')
                self._slide_sound_playing = False
                return
            if event.key in (pygame.K_UP, pygame.K_SPACE, pygame.K_w):
                self.player.jump()
            if event.key == pygame.K_DOWN:
                self.player.set_crouch(True)
            if self.player.state == Player.STATE_FALLEN:
                if event.key in (pygame.K_UP, pygame.K_SPACE, pygame.K_w,
                                 pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                                 pygame.K_a, pygame.K_d, pygame.K_s):
                    self.player.try_rise()
                    self.sound.play('rise')
        if event.type == pygame.KEYUP:
            if event.key in (pygame.K_UP, pygame.K_SPACE, pygame.K_w):
                self.player.release_jump()
            if event.key == pygame.K_DOWN:
                self.player.set_crouch(False)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.player.state == Player.STATE_FALLEN:
                self.player.try_rise()
                self.sound.play('rise')
            else:
                self.player.jump()
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.player.release_jump()

    def _handle_pause_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.state = self.STATE_PLAYING
            self.sound.play_loop('slide')
            self._slide_sound_playing = True
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.state = self.STATE_PLAYING
            self.sound.play_loop('slide')
            self._slide_sound_playing = True

    def _handle_over_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.ui.check_restart_click(pos):
                self.reset()
                self.state = self.STATE_PLAYING
                self.sound.play_loop('slide')
                self._slide_sound_playing = True
            elif self.ui.check_exit2_click(pos):
                self.running = False
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.reset()
                self.state = self.STATE_PLAYING
                self.sound.play_loop('slide')
                self._slide_sound_playing = True
            elif event.key == pygame.K_ESCAPE:
                self.running = False

    def _update(self):
        self._game_time += 1
        self.player.update(self.terrain)
        
        if self.player.state != Player.STATE_FALLEN:
            score_increment = self.player.vx * SCORE_RATE
            if self.player.successful_flips > 0:
                score_increment *= self.player.get_flip_score_multiplier()
            self.score += score_increment
        
        self._check_vehicle_pickup()
        self._check_collisions()
        
        yeti_shake = self.player.get_yeti_shake()
        if yeti_shake > 0:
            self._screen_shake = max(self._screen_shake, yeti_shake)
            self._shake_intensity = max(self._shake_intensity, 5)
        
        if self.player._rocket_boost_timer > 0:
            self._env_speed_factor = 1.5
        else:
            self._env_speed_factor = 1.0
        
        self.avalanche.update(self.player.x, self.player.vx, self.score)
        if self._avalanche_surge > 0:
            self._avalanche_surge -= 1
        if self._screen_shake > 0:
            self._screen_shake -= 1
        if self._drowning_active:
            self._drowning_animation += 1
            if self._drowning_animation > 180:
                self.state = self.STATE_GAME_OVER
                return
        mistakes_allowed = self._get_allowed_mistakes()
        no_chance_left = self._mistakes_used > mistakes_allowed
        instant_catch = no_chance_left and self.player.state == Player.STATE_FALLEN
        if self.avalanche.check_caught(self.player.x, instant_catch):
            if not self._drowning_active:
                self._start_drowning()
            return
        if self.player.is_fallen_timeout():
            if not self._drowning_active:
                self._start_drowning()
            return
        self._update_camera()
        self.terrain.generate_ahead(self.camera_x)
        self.terrain.cleanup_behind(self.camera_x)
        self.obstacle_mgr.generate(self.camera_x, self.terrain)
        self.obstacle_mgr.cleanup(self.camera_x)
        self.vehicle_mgr.generate(self.camera_x, self.terrain, self.obstacle_mgr)
        self.vehicle_mgr.cleanup(self.camera_x)
        self._update_sounds()

    def _check_vehicle_pickup(self):
        if not self.player.on_ground or self.player.state == Player.STATE_FALLEN:
            return
        player_rect = self.player.get_rect()
        vehicle = self.vehicle_mgr.check_pickup(player_rect)
        if not vehicle:
            return
        if self.player.vehicle:
            if self.player.vehicle.is_flying:
                vehicle.collected = False
                return
            if self.player.shield_vehicle is not None:
                vehicle.collected = False
                return
            if vehicle.type == Vehicle.TYPE_EAGLE:
                vehicle.collected = False
                return
        self.player.mount_vehicle(vehicle.type)
        self.sound.play('flip')

    def _start_drowning(self):
        self._drowning_active = True
        self._drowning_animation = 0
        self._screen_shake = 120
        self._shake_intensity = 20
        self.avalanche.apply_mistake_penalty(800)

    def _check_collisions(self):
        if self.player.vehicle and self.player.vehicle.is_flying:
            return
        
        player_rect = self.player.get_rect()
        obs = self.obstacle_mgr.check_collision(player_rect)
        if obs and abs(obs.x - self._prev_collision_x) > 30:
            self._prev_collision_x = obs.x
            
            had_vehicle_before = self.player.vehicle is not None
            had_shield_before = self.player.shield_vehicle is not None
            
            if self.player.vehicle and self.player.vehicle.can_crash_small_obstacles:
                if obs.type == Obstacle.STONE:
                    if had_shield_before:
                        pass
                    else:
                        obs.active = False
                        self.sound.play('hit')
                        self._screen_shake = 10
                        self._shake_intensity = 3
            
            fell, was_stun = self.player.hit_obstacle(obs.type)
            if fell:
                self.sound.play('fall')
                if not had_vehicle_before and not had_shield_before:
                    self._handle_mistake()
            elif was_stun:
                self.sound.play('hit')
            else:
                self.sound.play('hit')

    def _handle_mistake(self):
        mistakes_allowed = self._get_allowed_mistakes()
        self._mistakes_used += 1
        if self._mistakes_used > mistakes_allowed:
            self.avalanche.apply_mistake_penalty(self._penalty_per_mistake * 3)
            self._avalanche_surge = 90
            self._screen_shake = 60
            self._shake_intensity = 12
        else:
            self.avalanche.apply_mistake_penalty(self._penalty_per_mistake)
            self._avalanche_surge = 60
            self._screen_shake = 30
            self._shake_intensity = 6

    def _get_allowed_mistakes(self):
        score_thresholds = [
            (0, 3),
            (500, 2),
            (1500, 1),
            (3000, 0),
        ]
        for threshold, count in reversed(score_thresholds):
            if self.score >= threshold:
                return count
        return 3

    def _update_sounds(self):
        if self.player.just_landed:
            self.sound.play('land')
            if self.player.successful_flips > 0:
                self.sound.play('flip')
            self.player.just_landed = False
        self._was_on_ground = self.player.on_ground
        if self.player.state == Player.STATE_FALLEN:
            if self._slide_sound_playing:
                self.sound.stop('slide')
                self._slide_sound_playing = False
        elif not self._slide_sound_playing:
            self.sound.play_loop('slide')
            self._slide_sound_playing = True

    def _update_camera(self):
        target_x = self.player.x - SCREEN_WIDTH * CAMERA_X_OFFSET
        target_y = self.player.y - SCREEN_HEIGHT * CAMERA_Y_OFFSET
        self.camera_x += (target_x - self.camera_x) * CAMERA_SMOOTH
        self.camera_y += (target_y - self.camera_y) * CAMERA_SMOOTH
        self.camera_y = clamp(self.camera_y, -200, GROUND_BASE_Y + 100)

    def _game_over(self):
        self.state = self.STATE_GAME_OVER
        self.sound.stop_all()
        self.sound.play('game_over')
        if self.score > self.high_score:
            self.high_score = int(self.score)
            self.new_record = True
            save_high_score(self.high_score)

    def _draw(self):
        shake_x = 0
        shake_y = 0
        if self._screen_shake > 0:
            intensity = self._shake_intensity * (self._screen_shake / 60)
            shake_x = random.uniform(-intensity, intensity)
            shake_y = random.uniform(-intensity, intensity)

        if self.state == self.STATE_START:
            self.ui.draw_start_screen(self.screen, self.high_score)
        elif self.state in (self.STATE_PLAYING, self.STATE_PAUSED) or self._drowning_active:
            self._draw_game(shake_x, shake_y)
            progress = self.avalanche.get_progress(self.player.x)
            self.ui.draw_game_hud(self.screen, self.score, self.high_score, progress, self.player.vehicle, self.player.shield_vehicle)
            if self._drowning_active:
                self._draw_drowning_overlay()
            elif self.player.state == Player.STATE_FALLEN:
                self.ui.draw_fall_prompt(self.screen, self.player.rise_clicks,
                                         self.player.fall_timer)
            if self.state == self.STATE_PAUSED:
                self.ui.draw_pause_overlay(self.screen)
        elif self.state == self.STATE_GAME_OVER:
            self._draw_game(0, 0)
            progress = self.avalanche.get_progress(self.player.x)
            self.ui.draw_game_hud(self.screen, self.score, self.high_score, progress, self.player.vehicle, self.player.shield_vehicle)
            self.ui.draw_end_screen(self.screen, self.score,
                                    self.high_score, self.new_record)
        pygame.display.flip()

    def _draw_drowning_overlay(self):
        progress = min(1.0, self._drowning_animation / 180)
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        alpha = int(120 * progress)
        overlay.fill((200, 70, 70, alpha))
        self.screen.blit(overlay, (0, 0))
        if progress > 0.5:
            wave_h = int(SCREEN_HEIGHT * (progress - 0.5) * 2)
            wave_surf = pygame.Surface((SCREEN_WIDTH, wave_h), pygame.SRCALPHA)
            for y in range(wave_h):
                alpha = int(min(255, 100 + (y / wave_h) * 155))
                pygame.draw.line(wave_surf, (200, 70, 70, alpha),
                                 (0, y), (SCREEN_WIDTH, y))
            self.screen.blit(wave_surf, (0, 0))

    def _draw_game(self, shake_x=0, shake_y=0):
        speed_factor = self._env_speed_factor
        
        sky_offset = 0
        mountain_far_offset = 0
        mountain_near_offset = 0
        bg_trees_offset = 0
        
        if speed_factor > 1.0:
            offset_amount = (speed_factor - 1.0) * 50
            sky_offset = random.uniform(-offset_amount * 0.1, offset_amount * 0.1)
            mountain_far_offset = random.uniform(-offset_amount * 0.3, offset_amount * 0.3)
            mountain_near_offset = random.uniform(-offset_amount * 0.5, offset_amount * 0.5)
            bg_trees_offset = random.uniform(-offset_amount * 0.7, offset_amount * 0.7)
        
        self.screen.blit(self._sky_surface, (shake_x + sky_offset, shake_y))
        cx, cy = self.camera_x - shake_x, self.camera_y - shake_y
        self.terrain.draw_mountains_far(self.screen, cx + mountain_far_offset)
        self.terrain.draw_mountains_near(self.screen, cx + mountain_near_offset)
        self.terrain.draw_bg_trees(self.screen, cx + bg_trees_offset)
        self.terrain.draw(self.screen, cx, cy)
        self.obstacle_mgr.draw(self.screen, cx, cy)
        self.vehicle_mgr.draw(self.screen, cx, cy)
        if not self._drowning_active or self._drowning_animation < 60:
            self.player.draw(self.screen, cx, cy)
        self.avalanche.draw(self.screen, cx, cy)

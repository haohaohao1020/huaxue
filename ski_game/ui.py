import pygame

from .utils import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    COLOR_WHITE, COLOR_BLACK, COLOR_SCORE,
    COLOR_BUTTON, COLOR_BUTTON_HOVER, COLOR_BUTTON_TEXT,
    COLOR_TITLE, COLOR_AVALANCHE, COLOR_AVALANCHE_LIGHT,
    COLOR_RED, COLOR_SNOW, COLOR_SKY,
    get_font, clamp
)


class Button:
    def __init__(self, x, y, width, height, text, font_size=28):
        self.rect = pygame.Rect(x - width // 2, y - height // 2, width, height)
        self.text = text
        self.font_size = font_size
        self.hovered = False

    def update(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)

    def is_clicked(self, mouse_pos):
        return self.rect.collidepoint(mouse_pos)

    def draw(self, surface):
        color = COLOR_BUTTON_HOVER if self.hovered else COLOR_BUTTON
        pygame.draw.rect(surface, color, self.rect, border_radius=10)
        pygame.draw.rect(surface, COLOR_WHITE, self.rect, 2, border_radius=10)
        font = get_font(self.font_size, bold=True)
        text_surf = font.render(self.text, True, COLOR_BUTTON_TEXT)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)


class UI:
    def __init__(self):
        self._title_font = None
        self._score_font = None
        self._small_font = None
        self._big_font = None
        self._init_buttons()

    def _init_buttons(self):
        cx = SCREEN_WIDTH // 2
        self.start_button = Button(cx, 360, 200, 50, '\u5f00\u59cb\u6e38\u620f', 28)
        self.exit_button = Button(cx, 430, 200, 50, '\u9000\u51fa\u6e38\u620f', 28)
        self.restart_button = Button(cx, 380, 200, 50, '\u91cd\u65b0\u5f00\u59cb', 28)
        self.exit_button2 = Button(cx, 450, 200, 50, '\u9000\u51fa\u6e38\u620f', 28)

    def draw_start_screen(self, surface, high_score):
        surface.fill(COLOR_SKY)
        self._draw_snow_ground(surface)
        self._draw_decorative_mountains(surface)
        title_font = get_font(52, bold=True)
        shadow = title_font.render('\u6ed1\u96ea\u5927\u5192\u9669', True, (30, 60, 120))
        title = title_font.render('\u6ed1\u96ea\u5927\u5192\u9669', True, COLOR_TITLE)
        cx = SCREEN_WIDTH // 2
        surface.blit(shadow, (cx - shadow.get_width() // 2 + 2, 102))
        surface.blit(title, (cx - title.get_width() // 2, 100))
        sub_font = get_font(22)
        sub = sub_font.render('Ski Adventure', True, (80, 130, 190))
        surface.blit(sub, (cx - sub.get_width() // 2, 165))
        self._draw_ski_icon(surface, cx, 230)
        hs_font = get_font(24)
        hs_text = hs_font.render(f'\u6700\u9ad8\u5206: {int(high_score)}', True, COLOR_WHITE)
        hs_bg = pygame.Rect(cx - hs_text.get_width() // 2 - 15, 280,
                            hs_text.get_width() + 30, 36)
        pygame.draw.rect(surface, (0, 0, 0, 100), hs_bg, border_radius=8)
        surface.blit(hs_text, (cx - hs_text.get_width() // 2, 284))
        mouse_pos = pygame.mouse.get_pos()
        self.start_button.update(mouse_pos)
        self.exit_button.update(mouse_pos)
        self.start_button.draw(surface)
        self.exit_button.draw(surface)
        hint_font = get_font(16)
        hint = hint_font.render('\u2191/\u7a7a\u683c:\u8df3\u8dc3  \u2193:\u4e0b\u8e72  ESC:\u6682\u505c',
                                True, (100, 130, 170))
        surface.blit(hint, (cx - hint.get_width() // 2, 500))

    def draw_game_hud(self, surface, score, high_score, avalanche_progress, chances=3, chances_used=0):
        score_font = get_font(26, bold=True)
        score_text = score_font.render(f'\u5206\u6570: {int(score)}', True, COLOR_WHITE)
        bg_rect = pygame.Rect(8, 8, score_text.get_width() + 16, 34)
        bg_surf = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
        bg_surf.fill((0, 0, 0, 120))
        surface.blit(bg_surf, bg_rect)
        surface.blit(score_text, (16, 12))
        if high_score > 0:
            hs_font = get_font(18)
            hs_text = hs_font.render(f'\u6700\u9ad8: {int(high_score)}', True, (200, 220, 255))
            surface.blit(hs_text, (16, 48))
        self._draw_chances(surface, chances, chances_used)
        bar_w = 180
        bar_h = 12
        bar_x = SCREEN_WIDTH - bar_w - 16
        bar_y = 14
        bg_surf2 = pygame.Surface((bar_w + 4, bar_h + 4), pygame.SRCALPHA)
        bg_surf2.fill((0, 0, 0, 100))
        surface.blit(bg_surf2, (bar_x - 2, bar_y - 2))
        pygame.draw.rect(surface, (60, 60, 80), (bar_x, bar_y, bar_w, bar_h),
                         border_radius=6)
        fill_w = int(bar_w * clamp(avalanche_progress, 0, 1))
        if fill_w > 0:
            r = int(150 + 105 * avalanche_progress)
            g = int(150 - 100 * avalanche_progress)
            b = int(150 - 100 * avalanche_progress)
            fill_color = (clamp(r, 0, 255), clamp(g, 0, 255), clamp(b, 0, 255))
            pygame.draw.rect(surface, fill_color,
                             (bar_x, bar_y, fill_w, bar_h), border_radius=6)
        label_font = get_font(14)
        label = label_font.render('\u96ea\u5d29', True, COLOR_WHITE)
        surface.blit(label, (bar_x - label.get_width() - 6, bar_y - 2))

    def _draw_chances(self, surface, chances, used):
        cx = SCREEN_WIDTH // 2
        y = 18
        font = get_font(16)
        label = font.render('\u673a\u4f1a:', True, (200, 220, 255))
        surface.blit(label, (cx - 100, y))
        for i in range(3):
            heart_x = cx - 60 + i * 30
            if i < (chances - used):
                color = (255, 80, 80)
            elif i < chances:
                color = (120, 60, 60)
            else:
                color = (60, 60, 60)
            pygame.draw.circle(surface, color, (heart_x, y + 8), 10)
            if i < (chances - used):
                pygame.draw.circle(surface, (255, 150, 150), (heart_x - 2, y + 6), 3)

    def draw_pause_overlay(self, surface):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        surface.blit(overlay, (0, 0))
        font = get_font(40, bold=True)
        text = font.render('\u6682\u505c', True, COLOR_WHITE)
        surface.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2,
                            SCREEN_HEIGHT // 2 - 40))
        hint_font = get_font(22)
        hint = hint_font.render('\u6309ESC\u7ee7\u7eed', True, (200, 200, 200))
        surface.blit(hint, (SCREEN_WIDTH // 2 - hint.get_width() // 2,
                            SCREEN_HEIGHT // 2 + 20))

    def draw_fall_prompt(self, surface, rise_clicks, fall_timer):
        font = get_font(22)
        remaining = max(0, fall_timer // 60)
        text = font.render(f'\u5feb\u70b9\u51fb\u8d77\u8eab! ({rise_clicks}/3)  {remaining}s',
                           True, COLOR_RED)
        bg = pygame.Surface((text.get_width() + 20, text.get_height() + 10), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 150))
        cx = SCREEN_WIDTH // 2
        surface.blit(bg, (cx - bg.get_width() // 2, SCREEN_HEIGHT - 70))
        surface.blit(text, (cx - text.get_width() // 2, SCREEN_HEIGHT - 65))

    def draw_end_screen(self, surface, score, high_score, new_record):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        surface.blit(overlay, (0, 0))
        font = get_font(44, bold=True)
        text = font.render('\u6e38\u620f\u7ed3\u675f', True, COLOR_RED)
        surface.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, 140))
        score_font = get_font(30)
        score_text = score_font.render(f'\u672c\u5c40\u5f97\u5206: {int(score)}',
                                       True, COLOR_WHITE)
        surface.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, 220))
        hs_font = get_font(26)
        hs_color = (255, 215, 0) if new_record else COLOR_WHITE
        hs_label = '\u65b0\u7eaa\u5f55!' if new_record else '\u6700\u9ad8\u5206'
        hs_text = hs_font.render(f'{hs_label}: {int(high_score)}', True, hs_color)
        surface.blit(hs_text, (SCREEN_WIDTH // 2 - hs_text.get_width() // 2, 270))
        if new_record:
            glow_font = get_font(20)
            glow = glow_font.render('\u2605 NEW RECORD \u2605', True, (255, 215, 0))
            ticks = pygame.time.get_ticks()
            alpha = int(128 + 127 * abs((ticks % 1000) / 1000 - 0.5) * 2)
            glow.set_alpha(alpha)
            surface.blit(glow, (SCREEN_WIDTH // 2 - glow.get_width() // 2, 310))
        mouse_pos = pygame.mouse.get_pos()
        self.restart_button.update(mouse_pos)
        self.exit_button2.update(mouse_pos)
        self.restart_button.draw(surface)
        self.exit_button2.draw(surface)

    def check_start_click(self, pos):
        return self.start_button.is_clicked(pos)

    def check_exit_click(self, pos):
        return self.exit_button.is_clicked(pos)

    def check_restart_click(self, pos):
        return self.restart_button.is_clicked(pos)

    def check_exit2_click(self, pos):
        return self.exit_button2.is_clicked(pos)

    def _draw_snow_ground(self, surface):
        ground_y = SCREEN_HEIGHT - 80
        for y in range(ground_y, SCREEN_HEIGHT):
            t = (y - ground_y) / 80
            r = int(240 - 20 * t)
            g = int(245 - 15 * t)
            b = int(255 - 15 * t)
            pygame.draw.line(surface, (r, g, b), (0, y), (SCREEN_WIDTH, y))

    def _draw_decorative_mountains(self, surface):
        mountains = [
            (100, 200, 130), (300, 250, 150), (500, 180, 120),
            (700, 220, 140), (850, 190, 110),
        ]
        ground_y = SCREEN_HEIGHT - 80
        for mx, mh, mw in mountains:
            pts = [
                (mx - mw, ground_y),
                (mx, ground_y - mh),
                (mx + mw, ground_y),
            ]
            pygame.draw.polygon(surface, (180, 195, 215), pts)
            snow_pts = [
                (mx - mw // 4, ground_y - mh + 25),
                (mx, ground_y - mh),
                (mx + mw // 4, ground_y - mh + 25),
            ]
            pygame.draw.polygon(surface, (230, 235, 245), snow_pts)

    def _draw_ski_icon(self, surface, cx, cy):
        pygame.draw.circle(surface, (255, 210, 170), (cx, cy - 8), 10)
        pygame.draw.circle(surface, (220, 80, 30), (cx, cy - 18), 7)
        pygame.draw.circle(surface, (220, 80, 30), (cx + 5, cy - 22), 4)
        pygame.draw.circle(surface, (0, 0, 0), (cx + 3, cy - 9), 2)
        pygame.draw.rect(surface, (30, 80, 180), (cx - 8, cy + 2, 16, 14),
                         border_radius=3)
        pygame.draw.line(surface, (100, 60, 30), (cx - 18, cy + 18), (cx + 18, cy + 18), 3)

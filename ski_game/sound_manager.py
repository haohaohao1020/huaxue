import numpy as np

try:
    import pygame
    import pygame.sndarray
    HAS_SNDARRAY = True
except ImportError:
    HAS_SNDARRAY = False

from .utils import clamp

SAMPLE_RATE = 22050


class SoundManager:
    def __init__(self):
        self.enabled = True
        self.sounds = {}
        self._channels = {}
        self._initialized = False
        self._init_mixer()

    def _init_mixer(self):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16,
                                  channels=2, buffer=512)
            self._initialized = True
            self._generate_sounds()
        except Exception:
            self._initialized = False
            self.enabled = False

    def _generate_sounds(self):
        if not self._initialized or not HAS_SNDARRAY:
            self.enabled = False
            return
        try:
            self.sounds['slide'] = self._make_slide()
            self.sounds['jump'] = self._make_jump()
            self.sounds['land'] = self._make_land()
            self.sounds['hit'] = self._make_hit()
            self.sounds['fall'] = self._make_fall()
            self.sounds['game_over'] = self._make_game_over()
            self.sounds['flip'] = self._make_flip()
            self.sounds['rise'] = self._make_rise()
        except Exception:
            self.enabled = False

    def _to_sound(self, wave):
        wave = np.clip(wave, -32767, 32767).astype(np.int16)
        stereo = np.column_stack((wave, wave))
        return pygame.sndarray.make_sound(stereo)

    def _envelope(self, length, attack=0.05, decay=0.1, sustain_level=0.7, release=0.2):
        env = np.ones(length, dtype=np.float64)
        att_len = int(length * attack)
        dec_len = int(length * decay)
        rel_len = int(length * release)
        sus_len = length - att_len - dec_len - rel_len
        if sus_len < 0:
            sus_len = 0
            total = att_len + dec_len + rel_len
            if total > 0:
                att_len = int(att_len * length / total)
                dec_len = int(dec_len * length / total)
                rel_len = length - att_len - dec_len
        if att_len > 0:
            env[:att_len] = np.linspace(0, 1, att_len)
        if dec_len > 0:
            env[att_len:att_len + dec_len] = np.linspace(1, sustain_level, dec_len)
        if sus_len > 0:
            env[att_len + dec_len:att_len + dec_len + sus_len] = sustain_level
        if rel_len > 0:
            env[-rel_len:] = np.linspace(sustain_level, 0, rel_len)
        return env

    def _make_slide(self):
        duration = 0.4
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, False)
        noise = np.random.uniform(-1, 1, n)
        env = self._envelope(n, attack=0.1, decay=0.2, sustain_level=0.3, release=0.5)
        wave = noise * env * 3000
        return self._to_sound(wave)

    def _make_jump(self):
        duration = 0.25
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, False)
        freq = 400 + 800 * (t / duration)
        wave = np.sin(2 * np.pi * freq * t) * 8000
        env = self._envelope(n, attack=0.02, decay=0.1, sustain_level=0.5, release=0.3)
        wave *= env
        return self._to_sound(wave)

    def _make_land(self):
        duration = 0.15
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, False)
        freq = 150 - 80 * (t / duration)
        wave = np.sin(2 * np.pi * freq * t) * 10000
        noise = np.random.uniform(-1, 1, n) * 3000
        env = self._envelope(n, attack=0.01, decay=0.3, sustain_level=0.2, release=0.4)
        combined = (wave + noise) * env
        return self._to_sound(combined)

    def _make_hit(self):
        duration = 0.2
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, False)
        noise = np.random.uniform(-1, 1, n)
        low = np.sin(2 * np.pi * 100 * t) * 0.5
        env = self._envelope(n, attack=0.01, decay=0.4, sustain_level=0.1, release=0.3)
        wave = (noise * 0.6 + low) * env * 10000
        return self._to_sound(wave)

    def _make_fall(self):
        duration = 0.35
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, False)
        freq = 500 - 350 * (t / duration)
        wave = np.sin(2 * np.pi * freq * t) * 8000
        env = self._envelope(n, attack=0.02, decay=0.2, sustain_level=0.4, release=0.4)
        wave *= env
        return self._to_sound(wave)

    def _make_game_over(self):
        duration = 0.8
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, False)
        freq1 = 400
        freq2 = 250
        half = n // 2
        wave = np.zeros(n, dtype=np.float64)
        wave[:half] = np.sin(2 * np.pi * freq1 * t[:half])
        wave[half:] = np.sin(2 * np.pi * freq2 * t[half:])
        env = self._envelope(n, attack=0.02, decay=0.1, sustain_level=0.6, release=0.4)
        wave *= env * 8000
        return self._to_sound(wave)

    def _make_flip(self):
        duration = 0.15
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, False)
        freq = 600 + 400 * (t / duration)
        wave = np.sin(2 * np.pi * freq * t) * 6000
        env = self._envelope(n, attack=0.01, decay=0.2, sustain_level=0.3, release=0.3)
        wave *= env
        return self._to_sound(wave)

    def _make_rise(self):
        duration = 0.3
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, False)
        freq = 300 + 600 * (t / duration)
        wave = np.sin(2 * np.pi * freq * t) * 7000
        env = self._envelope(n, attack=0.02, decay=0.2, sustain_level=0.5, release=0.3)
        wave *= env
        return self._to_sound(wave)

    def play(self, name):
        if not self.enabled or name not in self.sounds:
            return
        try:
            sound = self.sounds[name]
            channel = sound.play()
            if channel:
                self._channels[name] = channel
        except Exception:
            pass

    def stop(self, name):
        if name in self._channels:
            try:
                self._channels[name].stop()
            except Exception:
                pass
            del self._channels[name]

    def stop_all(self):
        try:
            pygame.mixer.stop()
        except Exception:
            pass
        self._channels.clear()

    def play_loop(self, name):
        if not self.enabled or name not in self.sounds:
            return
        try:
            sound = self.sounds[name]
            channel = sound.play(loops=-1)
            if channel:
                self._channels[name] = channel
        except Exception:
            pass

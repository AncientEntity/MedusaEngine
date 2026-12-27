"""The one clock. Everything that moves to the beat asks the conductor what time it is, and the conductor asks the mixer."""
import time

import pygame

from game.noisecomplaint.save import save

# name: (bpm, beats per bar)
TRACKS = {"menu": (84, 4), "practice": (96, 4), "polka": (112, 4), "techno": (126, 4), "diy": (104, 4), "waltz": (138, 3),
          "alarm": (144, 4), "dawn": (72, 4), "click": (120, 4)}
SNAP = 0.08         # Drift beyond this is a stall or a jump, so follow the music at once
STALL = 0.25        # A gap this long means the player could not have reacted


class Conductor:
    def __init__(self):
        self.track = None
        self.playing = False
        self.paused = False
        self.bpm, self.beatsPerBar = 120, 4
        self.audioTime = 0.0        # Seconds of music handed to the sound card
        self.time = 0.0             # Seconds of music the player has heard, after latency calibration
        self.delta = 0.0            # How far time moved this frame. 0 while paused
        self.realDelta = 0.0        # Wall clock, for menus and for when there is no music
        self.stalled = False        # True for one frame after a long freeze
        self._last = time.perf_counter()

    # --- Playback ---
    def Play(self, track, restart=False):
        if track == self.track and self.playing and not restart:
            if self.paused:
                self.Resume()
            return
        pygame.mixer.music.stop()
        pygame.mixer.music.load(f"game/noisecomplaint/audio/music/{track}.ogg")
        self.ApplyVolume()
        pygame.mixer.music.play(-1)
        self.track, self.playing, self.paused = track, True, False
        self.bpm, self.beatsPerBar = TRACKS[track]
        self.audioTime = 0.0
        self.time = -self.Offset()
        self.delta = 0.0

    def Stop(self):
        pygame.mixer.music.stop()
        self.playing = False
        self.track = None

    def Pause(self):
        if self.playing and not self.paused:
            pygame.mixer.music.pause()
            self.paused = True

    def Resume(self):
        if self.playing and self.paused:
            pygame.mixer.music.unpause()
            self.paused = False

    @staticmethod
    def ApplyVolume(scale=1.0):
        pygame.mixer.music.set_volume((save["music"] / 10) ** 1.5 * scale)

    @staticmethod
    def Offset():
        return save["offset"] / 1000

    # --- Clock ---
    def Tick(self):
        now = time.perf_counter()
        self.realDelta = max(0.0, now - self._last)
        self._last = now
        self.delta = 0.0
        self.stalled = False
        if not self.playing or self.paused:
            return
        # get_pos counts samples really sent to the device: it stops with a pause, never skips with a slow frame and keeps
        # counting when the track loops. It moves in small jumps, so glide on the wall clock and lean towards it.
        position = pygame.mixer.music.get_pos()
        if position < 0:
            return
        position /= 1000
        previous = self.audioTime
        guess = previous + self.realDelta
        error = position - guess
        if abs(error) > SNAP:
            guess = position
        else:
            guess += error * min(1.0, self.realDelta * 6)
        self.audioTime = max(previous, guess)
        self.delta = self.audioTime - previous
        self.stalled = self.delta > STALL
        self.time = self.audioTime - self.Offset()

    # --- Musical time. A tick is an eighth note, the finest thing the game asks you to play. ---
    @property
    def beatLength(self):
        return 60 / self.bpm

    @property
    def tickLength(self):
        return 30 / self.bpm

    @property
    def ticksPerBar(self):
        return self.beatsPerBar * 2

    @property
    def tick(self):
        return self.time / self.tickLength

    @property
    def beat(self):
        return self.time / self.beatLength

    def Pulse(self, sharpness=4.0):
        """1 on the beat, falling to 0 before the next."""
        if not self.playing:
            return 0.0
        return max(0.0, 1 - (self.beat % 1)) ** sharpness

    def Nearest(self):
        """(tick closest to now, seconds late). Early is negative."""
        tick = round(self.tick)
        return tick, self.time - tick * self.tickLength

    def NextBar(self, lead=0):
        """First tick of the next bar that is at least lead ticks away."""
        bar = self.ticksPerBar
        return int(-(-(self.tick + lead) // bar) * bar)


conductor = Conductor()

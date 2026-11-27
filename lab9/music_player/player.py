import os

import pygame

MUSIC_DIR = os.path.join(os.path.dirname(__file__), "music")


class Player:
    def __init__(self):
        self.tracks = sorted(f for f in os.listdir(MUSIC_DIR) if f.endswith((".wav", ".mp3")))
        self.index = 0
        self.playing = False
        self.length = 0

    def name(self):
        return self.tracks[self.index]

    def play(self):
        path = os.path.join(MUSIC_DIR, self.name())
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        self.length = pygame.mixer.Sound(path).get_length()
        self.playing = True

    def stop(self):
        pygame.mixer.music.stop()
        self.playing = False

    def next(self):
        self.index = (self.index + 1) % len(self.tracks)
        self.play()

    def prev(self):
        self.index = (self.index - 1) % len(self.tracks)
        self.play()

    def position(self):
        if not self.playing:
            return 0
        return min(pygame.mixer.music.get_pos() / 1000, self.length)

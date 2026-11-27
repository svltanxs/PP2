import math
import os
from datetime import datetime

import pygame

IMAGE = os.path.join(os.path.dirname(__file__), "images", "mickey_hand.png")
PIVOT = (213, 555)
TIP = (183, 0)


def blit_rotate(screen, image, pos, pivot, angle):
    rect = image.get_rect(topleft=(pos[0] - pivot[0], pos[1] - pivot[1]))
    offset = (pygame.math.Vector2(pos) - rect.center).rotate(-angle)
    rotated = pygame.transform.rotate(image, angle)
    screen.blit(rotated, rotated.get_rect(center=(pos[0] - offset.x, pos[1] - offset.y)))


class Hand:
    def __init__(self, image, length, flip=False):
        px, py = PIVOT
        tx, ty = TIP
        if flip:
            image = pygame.transform.flip(image, True, False)
            px = image.get_width() - px
            tx = image.get_width() - tx
        k = length / math.hypot(tx - px, ty - py)
        w, h = image.get_size()
        self.image = pygame.transform.smoothscale(image, (round(w * k), round(h * k)))
        self.pivot = (round(px * k), round(py * k))
        self.tilt = math.degrees(math.atan2(tx - px, py - ty))

    def draw(self, screen, center, angle):
        blit_rotate(screen, self.image, center, self.pivot, self.tilt - angle)


class Clock:
    def __init__(self, center, radius):
        self.center = center
        self.radius = radius
        self.font = pygame.font.SysFont("arial", 34, bold=True)
        image = pygame.image.load(IMAGE).convert_alpha()
        self.minute_hand = Hand(image, radius - 130)
        self.second_hand = Hand(image, radius - 88, flip=True)

    def draw(self, screen):
        now = datetime.now()
        cx, cy = self.center
        r = self.radius

        screen.fill("white")
        pygame.draw.circle(screen, "black", self.center, r, 6)

        for i in range(60):
            a = math.radians(i * 6)
            dx, dy = math.sin(a), -math.cos(a)
            big = i % 5 == 0
            r2 = r - (32 if big else 22)
            pygame.draw.line(screen, "black", (cx + dx * (r - 12), cy + dy * (r - 12)),
                             (cx + dx * r2, cy + dy * r2), 4 if big else 2)
            if big:
                text = self.font.render(str(i), True, "black")
                screen.blit(text, text.get_rect(center=(cx + dx * (r - 60), cy + dy * (r - 60))))

        self.minute_hand.draw(screen, self.center, now.minute * 6)
        self.second_hand.draw(screen, self.center, now.second * 6)
        pygame.draw.circle(screen, "black", self.center, 12)

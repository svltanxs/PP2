import pygame

RADIUS = 25
STEP = 20
SPEED = 2  # pixels per frame, so one 20-pixel step takes 5 frames


class Ball:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.x = width // 2
        self.y = height // 2
        # where the ball is going
        self.target_x = self.x
        self.target_y = self.y

    def move(self, dx, dy):
        new_x = self.target_x + dx
        new_y = self.target_y + dy
        # ignore the move if the ball would leave the screen
        if RADIUS <= new_x <= self.width - RADIUS and RADIUS <= new_y <= self.height - RADIUS:
            self.target_x = new_x
            self.target_y = new_y

    def update(self):
        # slide a little toward the target every frame
        if self.x < self.target_x:
            self.x = min(self.x + SPEED, self.target_x)
        elif self.x > self.target_x:
            self.x = max(self.x - SPEED, self.target_x)
        if self.y < self.target_y:
            self.y = min(self.y + SPEED, self.target_y)
        elif self.y > self.target_y:
            self.y = max(self.y - SPEED, self.target_y)

    def draw(self, screen):
        pygame.draw.circle(screen, (255, 0, 0), (self.x, self.y), RADIUS)

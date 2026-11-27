import pygame

from ball import Ball, STEP

pygame.init()
screen = pygame.display.set_mode((600, 400))
pygame.display.set_caption("Moving Ball")
clock = pygame.time.Clock()

ball = Ball(600, 400)

moves = {
    pygame.K_UP: (0, -STEP),
    pygame.K_DOWN: (0, STEP),
    pygame.K_LEFT: (-STEP, 0),
    pygame.K_RIGHT: (STEP, 0),
}

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key in moves:
            ball.move(*moves[event.key])

    ball.update()

    screen.fill((255, 255, 255))
    ball.draw(screen)
    pygame.display.flip()
    clock.tick(60)  # 60 frames per second

pygame.quit()

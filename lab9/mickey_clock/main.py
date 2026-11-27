import pygame

from clock import Clock

pygame.init()
screen = pygame.display.set_mode((600, 600))
pygame.display.set_caption("Mickey's Clock")

clock = Clock((300, 300), 280)
timer = pygame.time.Clock()

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    clock.draw(screen)
    pygame.display.flip()
    timer.tick(30)

pygame.quit()

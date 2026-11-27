import pygame

from player import Player

pygame.init()
screen = pygame.display.set_mode((500, 300))
pygame.display.set_caption("Music Player")
font = pygame.font.Font(None, 32)
small = pygame.font.Font(None, 24)

player = Player()
timer = pygame.time.Clock()


def text(s, x, y, f=font, color=(255, 255, 255)):
    screen.blit(f.render(s, True, color), (x, y))


def fmt(sec):
    return f"{int(sec) // 60}:{int(sec) % 60:02}"


running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_p:
                player.play()
            elif event.key == pygame.K_s:
                player.stop()
            elif event.key == pygame.K_n:
                player.next()
            elif event.key == pygame.K_b:
                player.prev()
            elif event.key == pygame.K_q:
                running = False

    # track finished -> play the next one
    if player.playing and not pygame.mixer.music.get_busy():
        player.next()

    screen.fill((30, 30, 40))

    # current track
    status = "Playing" if player.playing else "Stopped"
    text(f"{status}: {player.name()}", 20, 20)

    # progress bar
    pos = player.position()
    pygame.draw.rect(screen, (80, 80, 80), (20, 60, 460, 10))
    if player.length:
        pygame.draw.rect(screen, (0, 200, 100), (20, 60, 460 * pos / player.length, 10))
    text(f"{fmt(pos)} / {fmt(player.length)}", 20, 80, small)

    # playlist
    for i, name in enumerate(player.tracks):
        color = (0, 200, 100) if i == player.index else (180, 180, 180)
        text(f"{i + 1}. {name}", 20, 120 + i * 25, small, color)

    text("P - Play  S - Stop  N - Next  B - Back  Q - Quit", 20, 265, small, (150, 150, 150))

    pygame.display.flip()
    timer.tick(30)

pygame.quit()

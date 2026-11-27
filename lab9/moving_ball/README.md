# Moving Ball

Red ball on a white screen that you move with the arrow keys (pygame).

## Run

```
pip install pygame
python main.py
```

## Keys

- Arrow keys - move the ball 20 pixels (Up, Down, Left, Right)

## How it works

- `ball.py` - class `Ball`: red circle with radius 25 (50x50 pixels).
  `move()` checks the new position first and ignores the move if the ball
  would go off the screen. `update()` slides the ball 4 pixels per frame
  toward that position, so each 20-pixel step is a smooth animation.
- `main.py` - window, keyboard handling, white background, frame rate
  limited to 60 FPS with `pygame.time.Clock`.

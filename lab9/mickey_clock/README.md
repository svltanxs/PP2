# Mickey's Clock

Clock that shows minutes and seconds with Mickey Mouse hands.

- right hand - minutes
- left hand - seconds

## Run

```
pip install pygame
python main.py
```

## How it works

Every frame the program takes the current time with `datetime.now()` and
rotates the hand image with `pygame.transform.rotate()`:

```
minute angle = minute * 6
second angle = second * 6
```

The image is rotated around the end of the arm (`PIVOT` in `clock.py`), like in
https://stackoverflow.com/a/54714144. The finger in the picture is not exactly
on the line of the arm, so `Hand` adds a small angle (`tilt`) so the finger
points exactly at the numbers.

`datetime.now()` never returns second 60, so leap seconds don't break anything.

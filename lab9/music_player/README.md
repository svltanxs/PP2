# Music Player

Simple music player with keyboard controls (pygame).

## Run

```
pip install pygame
python main.py
```

## Keys

- P - play
- S - stop
- N - next track
- B - previous track (back)
- Q - quit

## How it works

- `player.py` - class `Player`: loads all `.wav` / `.mp3` files from `music/`
  into a playlist and plays them with `pygame.mixer.music`.
- `main.py` - window, keyboard handling and the screen: current track, progress
  bar with time, and the playlist (current track is green).

When a track ends, the next one starts automatically. To add songs, put
`.wav` or `.mp3` files into the `music/` folder.

# Web Karaoke

A karaoke app for your home network. One computer plays the videos, and guests search and queue songs from their phones.

## Files

Keep these in the same folder:

- `server.py`: runs the app, searches and downloads songs
- `index.html`: the player and queue
- `join.html`: song search for guests

## Requirements

- Python 3 (a recent version)
- [ffmpeg](https://ffmpeg.org), from your package manager
- [Deno](https://deno.com), which yt-dlp needs for YouTube
- An internet connection

## Setup (first time only)

From the project folder:

```bash
python3 -m venv .venv
.venv/bin/pip install -U "yt-dlp[default]"
```

## Run

```bash
.venv/bin/python server.py
```

The terminal shows two addresses:

- **Player:** `http://localhost:8000`. Open this on the computer connected to your screen and speakers.
- **Guests:** `http://<computer-ip>:8000/join`. Open this on phones on the same Wi-Fi.

Press `Ctrl+C` to stop.

## How to use

1. Open the player page.
2. On the join page, enter your name, search for a song and tap **Add**.
3. The song downloads, then plays when its turn comes.

**Skip song** and **Remove** work only on the player computer, using the `localhost` address.

## Troubleshooting

| Problem | What to try |
| --- | --- |
| Video doesn't start | Press play on the video. Browsers can block autoplay. |
| Search or downloads fail | Run `.venv/bin/pip install -U "yt-dlp[default]"`, and check that Deno is installed. |
| Songs show "failed" or disappear | Check that ffmpeg is installed and look at the terminal for errors. |
| Phones can't connect | Use the same Wi-Fi and allow port 8000 in your firewall. Guest networks often block this. |
| "Address already in use" | Another copy is running. Stop it, or change `PORT` in `server.py`. |

## Good to know

- The queue is cleared when the server stops.
- Downloaded videos stay in the `videos` folder. Delete them to free up space.
- Removing a song does not cancel its download.
- There is no password, so only run this on a network you trust.
- Downloading YouTube videos goes against YouTube's Terms of Service. Keep it private and don't host it publicly.

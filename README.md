# Dibu Auto Shorts

**Save a replay in OBS/Aitum. Let your Windows PC prepare and upload the Short.**

Made by [Dibu Plays](https://www.youtube.com/@iDibuPlays) for streamers who want to share moments while they play.

## Download

Get **DibuAutoShorts-Setup-1.0.0-Windows-x64.exe** from [Releases](https://github.com/dibuplays/dibu-auto-shorts/releases/latest). The installer includes Python and the app's libraries. Windows 10/11 on Intel/AMD 64-bit is the supported desktop target.

The first launch has four steps:

1. **Install video tools** — downloads FFmpeg and FFprobe from their Windows build publisher and checks the publisher's SHA-256 checksum. No PATH editing.
2. **Connect YouTube** — import your own Google Desktop OAuth JSON and choose your channel in Google's browser window.
3. **Browse** to the folder where Aitum Vertical/OBS saves replay clips.
4. Send an **Upload private test**, then click **Start auto uploads** when ready.

**[Follow the setup guide →](docs/QUICK_START.md)**

You still need a Google Cloud project with YouTube Data API v3 enabled. This app does not include Dibu's credentials or a shared YouTube connection. [Google setup instructions](docs/QUICK_START.md#connect-your-own-youtube-channel) are included.

## What it does

- Watches new completed replay files while the app stays open; old recordings are skipped when monitoring starts.
- Converts clips to 1080 × 1920 and keeps the final 1–179 seconds. Compatible vertical H.264 recordings are remuxed without another video encode.
- Uses your title/description templates, with optional AI titles based on five frames.
- Queues clips while another is uploading and remembers pending work after a restart.
- Checks the connected channel ID before each upload and records upload results to avoid reposting the same file save.
- Defaults to **private**. Choose public when you want new clips to publish automatically.

This uploads the replay moments **you save**. It does not identify exciting moments in a livestream, edit highlight montages, or add captions. Streamer.bot is optional: it can trigger Aitum/OBS to save a replay, while the app watches the saved files.

## Tutorial

[Recording script and shot list](docs/TUTORIAL_SCRIPT.md) · [Troubleshooting](docs/QUICK_START.md#troubleshooting) · [Privacy and deletion](docs/PRIVACY.md)

## Run from source

Install Python 3.12. On Windows, extract the source ZIP and double-click **Start-Windows.cmd**, or run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Linux/macOS can run the Python app with Tk, FFmpeg, and FFprobe installed, but packaged releases target Windows. The two original command-line entry points remain: `shorts.py` for manual commands and `watch_aitum.py` for folder monitoring. Use one app/monitor at a time.

```bash
python -m unittest discover -s tests -v
```

Tests exercise queue recovery, privacy, channel verification, interrupted uploads, downloader integrity, and video conversion when FFmpeg is available. They do not upload to a real YouTube channel. [Build and release instructions](docs/DEVELOPMENT.md).

## License and services

App source: [MIT](LICENSE). FFmpeg is downloaded separately and has its own license. Google libraries retain their licenses inside the packaged app. This project is independent of Google, YouTube, OBS, Aitum, and OpenAI.

Using YouTube integration is subject to the [YouTube Terms of Service](https://www.youtube.com/t/terms) and [Google Privacy Policy](https://policies.google.com/privacy). Only upload content you have permission to share.

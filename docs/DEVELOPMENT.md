# Development and Windows releases

Python 3.12 is the build target. Dependencies are pinned in requirements.txt. No live API credentials are required to run tests.

```bash
python -m venv .venv
# Activate the environment for your OS, then:
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python app.py
```

Media tests use FFmpeg/FFprobe on PATH and skip when absent. Other tests use temporary files and fake API responses. Never test public uploads from CI. On a Windows desktop, `python app.py --smoke-test` constructs the window, validates its fields, and exits.

## Build

On each push to main, GitHub Actions tests the code, constructs the Windows app with PyInstaller, runs a packaged smoke test, then builds a per-user Inno Setup installer and portable ZIP. Downloads and SHA-256 hashes are retained as the **DibuAutoShorts-Windows** workflow artifact. Python is bundled; FFmpeg is installed separately by the app's download button.

To reproduce manually on Windows with Inno Setup 6 installed:

```powershell
python -m pip install -r requirements.txt 'pyinstaller>=6.11,<7'
python -m PyInstaller --noconfirm --clean --windowed --onedir --name DibuAutoShorts --collect-all googleapiclient --collect-all google_auth_oauthlib --collect-data certifi --copy-metadata google-api-python-client app.py
& 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe' packaging\windows.iss
```

## Release

1. Update VERSION in app_config.py, the default in packaging/windows.iss, download filenames in docs, and RELEASE_NOTES.md together.
2. Test the installer on a Windows streaming PC, including a private upload with the intended channel. CI cannot prove Google sign-in or a real upload works for a particular account.
3. Push to main. Once the build passes, the workflow publishes the installer, portable ZIP, and SHA256SUMS.txt if this VERSION has no existing release. It never replaces an existing release's binaries. A version tag such as `v1.0.0` also builds/publishes when that release does not exist yet.

The first release should be treated as a beta until the real Windows/YouTube test is recorded. The app is unsigned. Set up code signing before presenting it as a broadly trusted Windows installer.

## State and concurrency

`DIBU_SHORTS_DATA_DIR` overrides the per-user data directory for isolated development. Credentials and state never live beside the installed executable.

The folder observer runs separately from the serial upload worker. SQLite stores each queued file's path/size/mtime and a settings snapshot. Upload claims distinguish a definite rejection from an ambiguous result. A claim with no known video ID blocks retry; confirm the outcome in Studio. This prevents blind retries after a network interruption, rather than promising exactly-once delivery across a remote API.

The GUI and folder-monitor CLI acquire a process lock. Run the manual uploader CLI only while the GUI/monitor is closed. Per-file claims also prevent competing uploads of the same save. Renaming/copying a file can create a separate identity; deduplication is not content-based.

## Legacy entry points

```powershell
python shorts.py auth
python shorts.py preview 'D:\Replays\clip.mkv' 'preview.mp4'
python shorts.py title-preview 'D:\Replays\clip.mkv'
python shorts.py upload 'D:\Replays\clip.mkv'
python watch_aitum.py
```

Configure the app first. Manual upload checks the saved channel ID; preview/title-preview do not upload. Existing credentials from the old tool are not migrated automatically. Reconnect in the app so the correct Google project and channel are explicit.

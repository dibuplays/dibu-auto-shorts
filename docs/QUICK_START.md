# Set up Dibu Auto Shorts

## Install the Windows app

1. Open [Releases](https://github.com/dibuplays/dibu-auto-shorts/releases/latest).
2. Download **DibuAutoShorts-Setup-1.0.0-Windows-x64.exe**. You do not need GitHub's **Source code** ZIP for the installer.
3. Run the installer and open **Dibu Auto Shorts**. Installation is for your Windows user and does not require an administrator account.
4. Click **Install video tools**. This downloads FFmpeg/FFprobe (roughly 120 MB), verifies the publisher's checksum, and saves them for the app. Keep the app open until Activity says the tools are installed.

The release executable is unsigned. Windows may show an unknown-publisher warning. Check you downloaded it from this repository's Releases page; the release also includes SHA256SUMS.txt. If your organization blocks unsigned apps, use the reviewed source or ask your administrator.

## Connect your own YouTube channel

This is a one-time Google setup for **your** account. The download contains no shared account keys.

1. Open [Google Cloud Console](https://console.cloud.google.com/), create a project, and give it a name such as **My Replay Shorts**.
2. Under **APIs & Services → Library**, enable **YouTube Data API v3**.
3. Open **Google Auth Platform** and complete its app setup. Google's names and available audience choices can vary by account. For a personal project used only by its creator, review **Personal mode** if offered; it cannot later become a shared app. For an **External** project in **Testing**, add your Google account under **Audience → Test users**.
4. Under **Clients**, create an OAuth client with application type **Desktop app**. Download its JSON file. An API key or service-account JSON will not work.
5. In Dibu Auto Shorts, click **Connect YouTube…** and select that JSON file.
6. In Google's browser window, choose the account and **YouTube channel** you want. A Brand Account may offer a channel choice. Grant the requested upload and read access.
7. Return to the app and check the **Connected** channel name. The app saves the channel's ID and verifies that ID before each upload.

For an External app left in Testing, Google's refresh-token grant for these scopes normally expires after seven days. Reconnect when needed. Review Google's current audience options for a lasting setup; OAuth verification and YouTube API quota/audit rules are separate processes. As documented by YouTube in November 2026, unverified API projects can upload public/unlisted videos within their available quota. The app still explicitly defaults to private.

## Point OBS/Aitum at a replay folder

1. Use a dedicated folder such as `C:\Users\YourName\Videos\Shorts Replays`.
2. In Aitum Vertical, use a **1080 × 1920** vertical canvas and set the **Backtrack/replay** save path to that folder. Set a replay length such as **30 seconds** and a save hotkey. Labels may differ between Aitum Vertical and Stream Suite versions.
3. Start Aitum's Backtrack/replay buffer and save one test clip. Confirm that it appears in the dedicated folder. OBS's main replay buffer and Aitum's vertical replay buffer are separate; use the control that saves your intended canvas.
4. For standard OBS, enable/start Replay Buffer and choose the same dedicated folder for its output instead. A landscape replay is fitted or center-cropped by the app.
5. In Dibu Auto Shorts, click **Browse…** and select that exact folder. Only files directly inside it are watched; subfolders are not scanned.

Use unique timestamped replay filenames. Keep unrelated recordings in another folder. Your replay's **first audio track** should contain the mic/game mix you want to upload.

## Send a private test

1. Leave **Visibility → private**.
2. Set clip length, layout, title, description, and audience. Gaming footage is not automatically made for kids; choose the audience that matches your content.
3. Click **Upload private test…** and choose the replay you just saved. This button always queues a new test as **private**, even if the Visibility field says public.
4. Watch Activity for the uploaded Shorts URL. Open [YouTube Studio](https://studio.youtube.com/) and wait for processing, then check the image, audio, title, and privacy.

The app creates vertical videos shorter than three minutes. YouTube makes the final Shorts classification. Uploading can succeed before a video finishes processing.

## Use it during a stream

1. Choose **public** when you want future replay saves to post publicly. Keep **private** if you want to review them in Studio first.
2. Click **Start auto uploads** before saving your next replay. **Every newly finished video file in the watched folder is eligible**, so use a dedicated replay folder.
3. Save a replay with your hotkey/Stream Deck whenever there is a moment worth sharing.
4. Leave the app running. It waits for a file to stop changing for six seconds and, on Windows, for the writer to close it, then queues it. Another clip can enter the queue during an upload.
5. Click **Stop** to stop watching. The current upload finishes; queued clips stay saved. Starting again resumes the queue before continuing with new saves.

Clips already present when monitoring starts are skipped unless they were previously queued. Clips saved while the app is closed are also skipped; use **Upload private test** to submit a particular old clip. Each queued clip keeps the settings and visibility it had when queued. Changing the Visibility field does not change pending clips or existing videos.

## Titles and optional AI

Templates support `{filename}`, `{game}`, `{date}`, and `{time}`. Example: `That moment in {game} #Shorts`. Dates/times use the PC's local clock when processing starts. Titles are limited to 100 characters and descriptions to 5,000 UTF-8 bytes.

AI is off by default. If you already configured `OPENAI_API_KEY` in your Windows environment for the earlier scripts, restart the app and select **AI titles** to reuse it. A ChatGPT subscription is separate from API usage. The app sends five reduced frames to OpenAI to suggest a title and a short description, and falls back to templates on missing credentials or an API error. It does not listen to dialogue. Keep AI off for footage you do not want sent to OpenAI. The optional model and title suffix can be edited in your local settings file while the app is closed.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| No new clip in Activity | Check the exact folder, start the app before saving, start Aitum's correct replay buffer, and wait for the clip to finish saving. |
| Google says access is blocked | Check your OAuth audience/test-user list, Desktop client type, selected account, and enabled YouTube Data API. |
| Google connection fails after a week | Reconnect. External Testing grants normally expire after seven days. |
| Wrong channel | Stop uploads, reconnect, and choose the intended channel. Pending jobs retain their original channel ID; they will fail rather than upload to a different one. |
| YouTube HTTP 403 | Check Google project's quota/API enablement and channel permissions in the consoles. After fixing the cause, click **Retry failures**. |
| A network error or “outcome unknown” | Check Studio before making another copy. This replay remains blocked from automatic retry to avoid posting it twice. Use a freshly saved replay only after confirming no upload exists. |
| Test button says already tracked | Check Activity/Studio. A file already queued or processed is not silently posted again. |
| FFmpeg download fails | Check connectivity to `www.gyan.dev`, then click **Install video tools** again. A checksum failure installs no executables. |
| HUD/facecam is cut off | Choose **fit**, or compose it inside Aitum's vertical canvas. Center crop can cut off corners. |
| Public setting but video is missing | Check Studio processing/errors, the queued clip's original visibility, and your channel/account restrictions. |

Local configuration, credentials, queue, and logs are under `%LOCALAPPDATA%\DibuAutoShorts`. The activity log is `state\shorts.log`. Keep token/credential JSON files private. See [Privacy and deletion](PRIVACY.md) before sharing logs or screenshots.

## Official references

- [YouTube upload guide](https://developers.google.com/youtube/data/guides/uploading_a_video)
- [YouTube API revision history](https://developers.google.com/youtube/data/revision_history)
- [Google Desktop OAuth](https://developers.google.com/identity/protocols/oauth2/native-app)
- [Google OAuth app audience options](https://support.google.com/cloud/answer/15549945)
- [OAuth grant expiration](https://developers.google.com/identity/protocols/oauth2)
- [YouTube Shorts format](https://support.google.com/youtube/answer/15424877)
- [Aitum Vertical](https://aitum.tv/download/vertical/)
- [FFmpeg Windows builds](https://www.gyan.dev/ffmpeg/builds/)

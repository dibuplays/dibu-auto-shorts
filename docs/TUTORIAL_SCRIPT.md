# Tutorial recording pack — Dibu Plays

**Suggested title:** Save a Replay → Auto Upload a YouTube Short! OBS + Aitum Setup

**Alternate:** I Turned My OBS Replay Button Into a YouTube Shorts Uploader

**Thumbnail words:** ONE BUTTON → SHORTS

**Format:** An 8–10 minute screen tutorial with a short demonstration first. This file is a recording script and shot list, not a finished video. Record the Google account steps yourself and mask credentials, email addresses, and account information.

## Prepare before recording

- A fresh Windows install of Dibu Auto Shorts, a dedicated replay folder, OBS with Aitum, and a short gameplay sample.
- A Google project/Desktop OAuth client for your own channel. Download the JSON before recording the import; never open its contents on camera.
- Use **private** during the walkthrough. Use a new replay filename for the final demo, because the app prevents reposting the same save.
- Record the app and Studio at a readable zoom. Capture your narration separately from game audio.
- Keep API keys, OAuth JSON contents, token files, sign-in codes, and personal account details outside the recording. Use cuts/blur for sensitive steps.
- Confirm the downloadable installer and private test work on your Windows streaming PC before telling viewers the release is ready.

## 0:00–0:25 — Show the result

**On screen:** Gameplay moment → replay-save hotkey → saved file → the app's queued/uploaded message → the private Short in Studio. Compress waiting with a visible cut.

**Say:**

“I just saved that replay in OBS. My PC turned it into a vertical clip and uploaded it to YouTube while I kept playing. In this video, I'll show you my Dibu Auto Shorts app, connect your own channel, and send a private test first.”

**Caption:** SAVE REPLAY → PREPARE CLIP → UPLOAD

## 0:25–0:55 — What viewers need

**On screen:** OBS/Aitum, the app, and a YouTube channel. Show the repository's Releases button.

**Say:**

“This is for a Windows streaming PC. You'll need OBS, a YouTube channel, and Aitum if you want a separate vertical replay layout. You choose the moments by saving a replay. The app handles preparing and uploading those saved clips. Streamer.bot is optional.”

“I'll put the download and written guide in the description. Everyone connects their own Google project and channel.”

## 0:55–1:35 — Install

**On screen:** Releases → Windows Setup EXE → installer → desktop app → Install video tools.

**Say:**

“Open Releases and download the file with Setup and Windows x64 in the name. Run the installer. You don't need to install Python for this version.”

“Open the app and click Install video tools. It downloads FFmpeg and FFprobe and checks the publisher's checksum. Wait until it says Ready. There are no PATH settings to edit.”

**Edit:** Cut most of the download, showing the start and completion.

## 1:35–3:35 — Connect YouTube

**On screen:** Cloud project → enable YouTube Data API v3 → Auth Platform audience → Desktop OAuth client → download JSON → Connect YouTube → channel name in app. Mask personal details.

**Say:**

“The only technical setup is Google's permission step. Create a Google Cloud project, then enable YouTube Data API v3.”

“In Google Auth Platform, complete the app setup. If you're using an External app in Testing, add your own Google account to Test users. If Google offers a personal-only mode, read the explanation before choosing it, because that mode can't later be converted into a shared app.”

“Create an OAuth client with the type Desktop app. Download the JSON. Keep that file private. It is different from an API key.”

“Back in Dibu Auto Shorts, click Connect YouTube and choose that downloaded file. Google's browser window will open. Choose the account and channel you actually want to upload to, and allow the requested access.”

“Check the Connected channel name here. The app also checks its channel ID before uploading.”

**Caption:** EXTERNAL TESTING? RECONNECT MAY BE NEEDED AFTER 7 DAYS

**Say:** “If you leave an External project in Testing, Google normally expires this permission after seven days. The written guide links the current audience options.”

## 3:35–4:50 — Aitum replay settings

**On screen:** Vertical scene at 1080 × 1920; backtrack/replay length; dedicated folder; save hotkey; first recorded audio track.

**Say:**

“In Aitum, build the vertical scene you want viewers to see. I'm using 1080 by 1920, with the gameplay and facecam already arranged.”

“Set the Backtrack or vertical replay length to 30 seconds and choose a dedicated save folder. Set a hotkey to save that vertical replay, then start the buffer. The wording can change between Aitum versions.”

“Aitum's vertical buffer is separate from OBS's main replay buffer, so check which one your hotkey saves. Save a clip now and make sure it appears in your folder.”

“Your first audio track should contain the game and microphone mix you want in the Short.”

**Caption:** USE A DEDICATED REPLAY FOLDER

## 4:50–5:45 — Configure the app

**On screen:** Browse folder, private visibility, 30 seconds, Fit, title template, description, audience, AI unchecked.

**Say:**

“Select that same folder in the app. Leave visibility on Private for now. Keep the last 30 seconds, then choose Fit to preserve the whole frame, or Crop to fill the vertical canvas from the center.”

“For the title, use a template. Filename, game, date, and time are available. The Game box fills the game placeholder; it doesn't automatically recognize the game.”

“Choose whether the content is made for kids. AI titles are optional, so I'll leave them off for this basic setup.”

## 5:45–6:45 — Private test

**On screen:** Upload private test → select clip → Activity → Studio → play result.

**Say:**

“Click Upload private test and choose the clip we saved. This button sends a new test privately even if your normal visibility is Public.”

“Watch Activity for the upload link, then open Studio. YouTube may need a little time to process it. Check the framing, mic, game audio, title, and privacy before enabling automatic public uploads.”

**Edit:** Show a short phone-style playback of the result.

## 6:45–7:45 — The live workflow

**On screen:** Choose public if demonstrating, click Start auto uploads, save a fresh replay, then Stop.

**Say:**

“When you're ready, choose Public if you want new saves to post automatically, then click Start auto uploads. From now on, every new finished clip in this folder is eligible for upload.”

“Keep the app open while streaming. When something happens, save the replay. It waits for saving to finish, prepares the clip, and uploads it. Another saved clip can wait in the queue while an upload runs.”

“Old clips already in the folder are skipped when monitoring starts. If you stop, the current upload finishes and the pending queue stays saved. Queued clips keep the settings they had when queued.”

## 7:45–8:25 — Optional AI and common issues

**On screen:** AI checkbox; then guide's troubleshooting table.

**Say:**

“My earlier setup also generated titles from gameplay frames. If you already have your own OpenAI API key configured, you can enable that here. It sends five small frames to OpenAI and uses API credits. It doesn't listen to the audio, and it falls back to your template if it can't generate a title.”

“If a network interruption leaves an upload's result unknown, check Studio first. The app blocks automatic retry of that replay so it doesn't accidentally post the same clip twice.”

“If no clip appears in Activity, check the folder, the correct Aitum buffer, and that you started monitoring before saving.”

## 8:25–8:45 — Close

**On screen:** End-to-end demo again, download/guide callout, Dibu Plays end screen.

**Say:**

“That's the setup: connect once, choose the folder, start the app, and save the replay moments you want to share. The download and full guide are below. If you're using this in your stream, tell me which game you're trying it with.”

## Description draft

Turn saved OBS/Aitum replay clips into YouTube Shorts with Dibu Auto Shorts. This Windows app watches your replay folder, prepares vertical clips, and uploads them to your own YouTube channel.

Download: https://github.com/dibuplays/dibu-auto-shorts/releases/latest

Setup guide: https://github.com/dibuplays/dibu-auto-shorts/blob/main/docs/QUICK_START.md

Source: https://github.com/dibuplays/dibu-auto-shorts

Requires your own Google Cloud project, Desktop OAuth client, and YouTube authorization. Start with a private test. AI titles are optional and use your own OpenAI API access.

Suggested chapters — replace timestamps after editing:

```text
0:00 Replay-to-Short demo
0:25 What you need
0:55 Install the app
1:35 Connect YouTube
3:35 Aitum replay setup
4:50 App settings
5:45 Private test
6:45 Auto-upload workflow
7:45 Optional AI and troubleshooting
```

## Optional 30-second promotional Short

**0–5 seconds:** “This replay button now uploads my YouTube Shorts.” Show the save.

**5–15 seconds:** Clip file appears → app queues it → uploaded URL. Label the wait as a time cut.

**15–25 seconds:** Show the result and the app's four setup controls.

**25–30 seconds:** “Full setup tutorial on Dibu Plays.”

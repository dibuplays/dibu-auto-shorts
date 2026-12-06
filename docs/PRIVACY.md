# Privacy, account access, and deletion

Dibu Auto Shorts runs on your PC. It has no Dibu-operated backend and sends no analytics to the project author.

## What is saved locally

On Windows, `%LOCALAPPDATA%\DibuAutoShorts` stores settings, your imported Desktop OAuth client, your Google access/refresh token, the replay queue/upload history, and activity logs. Video conversion uses a temporary local file, removed after processing. Original clips are left in your replay folder.

Treat the token as a password. Windows data is stored under your user profile, without additional app-level encryption. Other software or users with access to your profile can read these files. Do not upload them in a bug report or share them with viewers. Logs contain replay names, generated titles/descriptions, channel names, and upload links; they intentionally omit raw API responses and credentials.

## What leaves the PC

- **Google/YouTube:** Browser sign-in, channel identity queries, and the prepared video with title, description, visibility, and audience choice. The app requests `youtube.upload` and `youtube.readonly` scopes. It checks the selected channel ID before each upload.
- **OpenAI, only with AI titles enabled:** Five reduced gameplay frames and an instruction asking for a title/description. The request uses `store: false`; provider retention and abuse-monitoring policies still apply. The API key is read from `OPENAI_API_KEY` in your PC's environment, not saved in app settings.
- **Gyan FFmpeg builds:** The video-tools download and its checksum, when you click Install video tools. The download provider receives the ordinary connection information, such as your IP address. No gameplay is sent there.

The app does not use YouTube APIs to delete or edit existing videos. It uploads new videos and reads channel identity. View or change an uploaded video's visibility in YouTube Studio.

## Disconnect and delete

1. Stop uploads and close the app after its current upload finishes.
2. Open [Google Account connections](https://myaccount.google.com/connections) and remove this project's access. Deleting a local token alone does not revoke Google's grant.
3. Delete `%LOCALAPPDATA%\DibuAutoShorts` if you want to remove the app's saved settings, credentials, tools, logs, and queue.
4. Uninstall the app from Windows Settings if you no longer want it installed. Uninstalling preserves the data folder for upgrades; remove that folder separately for full local deletion.
5. Delete original clips and already uploaded YouTube videos separately if desired. Removing local app data does not remove videos from YouTube.

Deleting the upload history also removes duplicate protection for old files. Avoid submitting an already uploaded replay again.

Provider policies: [Google Privacy Policy](https://policies.google.com/privacy), [YouTube Terms](https://www.youtube.com/t/terms), [OpenAI API data controls](https://developers.openai.com/api/docs/guides/your-data).

from contextlib import ExitStack
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile
import hashlib

import app_config
from app_config import DEFAULTS, template_metadata, validate
import shorts
import video_tools
from watch_aitum import AppLock, FolderObserver, JobStore, ReplayMonitor


class IsolatedData(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.state = self.root / "state"
        self.state.mkdir()
        self.patches = ExitStack()
        for module, field, value in ((shorts, "STATE", self.state), (shorts, "TOKEN", self.root / "token.json"),
                                     (app_config, "DATA", self.root), (app_config, "CONFIG", self.root / "settings.json")):
            self.patches.enter_context(patch.object(module, field, value))
        self.store = JobStore(self.state / "uploads.sqlite3")
        self.settings = {**DEFAULTS, "watch_folder": str(self.root), "channel_id": "UC" + "x" * 22}

    def tearDown(self):
        self.patches.close()
        self.temporary.cleanup()

    def clip(self, name="a replay.mkv"):
        path = self.root / name
        path.write_bytes(b"some video")
        return path

    def count(self, status=None):
        with self.store.connect() as db:
            return db.execute("SELECT COUNT(*) FROM jobs" + (" WHERE status=?" if status else ""),
                              (status,) if status else ()).fetchone()[0]


class ConfigurationTests(IsolatedData):
    def test_private_and_ai_off_by_default(self):
        self.assertEqual(validate({})["privacy"], "private")
        self.assertFalse(validate({})["use_ai"])

    def test_rejects_bad_templates_audience_and_clip_length(self):
        for changes in ({"title": "{filename.__class__}"}, {"title": "{filename!r}"},
                        {"title": "{broken"}, {"max_seconds": True}, {"max_seconds": 180},
                        {"made_for_kids": "false"}, {"privacy": "published"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate(changes)

    def test_expanded_metadata_respects_api_limits(self):
        settings = validate({**self.settings, "title": "{filename}{game}",
                             "game": "界" * 120, "description": "{game}" * 15})
        metadata = template_metadata(self.root / "<a>" / "clip.mkv", settings)
        self.assertLessEqual(len(metadata["title"]), 100)
        self.assertLessEqual(len(metadata["description"].encode()), 5000)
        self.assertNotIn("<", metadata["title"])

    def test_round_trip_and_private_template_fallback(self):
        app_config.save_settings(self.settings)
        self.assertEqual(app_config.load_settings(), self.settings)
        with patch.object(shorts, "generate_metadata") as generate:
            metadata = shorts.choose_metadata(self.root / "render.mp4", self.settings, self.root / "winning moment.mkv")
            generate.assert_not_called()
        self.assertEqual(metadata["title"], "winning moment #Shorts")


class QueueTests(IsolatedData):
    def test_skips_old_files_then_waits_for_a_new_file_to_finish(self):
        self.clip("old.mkv")
        now = [0.0]
        observer = FolderObserver(self.root, self.store, self.settings, clock=lambda: now[0])
        self.clip("new.MKV")
        observer.poll()
        self.assertEqual(self.count(), 0)
        now[0] = 5
        observer.poll()
        self.assertEqual(self.count(), 0)
        now[0] = 7
        observer.poll()
        self.assertEqual(self.count(), 1)
        observer.poll()
        self.assertEqual(self.count(), 1)

    def test_growing_and_locked_files_are_not_queued(self):
        now = [0.0]
        observer = FolderObserver(self.root, self.store, self.settings, clock=lambda: now[0])
        source = self.clip()
        observer.poll()
        now[0] = 8
        source.write_bytes(b"more video data")
        observer.poll()
        self.assertEqual(self.count(), 0)
        now[0] = 16
        with patch("watch_aitum.is_closed", return_value=False):
            observer.poll()
        self.assertEqual(self.count(), 0)
        observer.poll()
        now[0] = 24
        observer.poll()
        self.assertEqual(self.count(), 1)

    def test_durable_queue_keeps_original_visibility(self):
        source = self.clip()
        self.store.add(source, self.settings)
        self.settings["privacy"] = "public"
        recreated = JobStore(self.store.database)
        row = recreated.next()
        self.assertEqual(json.loads(row[4])["privacy"], "private")
        recreated.recover()
        self.assertEqual(self.count("pending"), 1)

    def test_overwritten_old_filename_is_detected(self):
        source = self.clip()
        now = [0.0]
        observer = FolderObserver(self.root, self.store, self.settings, clock=lambda: now[0])
        source.write_bytes(b"a new, longer recording")
        observer.poll()
        now[0] = 8
        observer.poll()
        self.assertEqual(self.count(), 1)

    def test_missing_or_changed_queued_file_never_uploads(self):
        source = self.clip()
        self.store.add(source, self.settings)
        source.write_bytes(b"changed")
        with patch.object(shorts, "publish") as publish:
            ReplayMonitor(self.settings, self.store).process(self.store.next())
            publish.assert_not_called()
        self.assertEqual(self.count("failed"), 1)

    def test_unknown_upload_outcome_cannot_be_retried(self):
        source = self.clip()
        self.store.add(source, self.settings)
        row = self.store.next()
        self.store.finish(row[0], "failed")
        with self.store.connect() as db:
            db.execute("INSERT INTO uploads VALUES(?,?,?,NULL)", row[1:4])
        self.assertEqual(self.store.retry_failures(), 0)
        self.assertEqual(self.count("failed"), 1)

    def test_private_test_does_not_resume_a_pending_public_upload(self):
        public = self.clip("public.mkv")
        private = self.clip("private.mkv")
        self.store.add(public, {**self.settings, "privacy": "public"})
        private_id = self.store.add(private, {**self.settings, "privacy": "private"})
        row = self.store.next([private_id])
        self.assertEqual(Path(row[1]).name, "private.mkv")
        self.store.finish(row[0], "done", "private123")
        self.assertEqual(self.store.active_count([private_id]), 0)
        self.assertEqual(self.store.active_count(), 1)


class PublishTests(IsolatedData):
    def service(self):
        service = Mock()
        service.channels.return_value.list.return_value.execute.return_value = {
            "items": [{"id": self.settings["channel_id"], "snippet": {"title": "Test channel"}}]}
        return service

    def render(self, source, output, settings):
        output.write_bytes(b"rendered video")

    def test_success_is_deduplicated_and_uses_explicit_private_visibility(self):
        source = self.clip()
        service = self.service()
        with patch.object(shorts, "youtube_service", return_value=(service, None)), \
             patch.object(shorts, "render", side_effect=self.render), \
             patch.object(shorts, "upload", return_value="video123") as upload:
            self.assertEqual(shorts.publish(source, self.settings, self.settings["channel_id"]), "video123")
            self.assertEqual(shorts.publish(source, self.settings, self.settings["channel_id"]), "video123")
        upload.assert_called_once()
        self.assertEqual(upload.call_args.args[2]["privacy"], "private")
        self.assertEqual(upload.call_args.args[2]["title"], "a replay #Shorts")
        service.close.assert_called_once()

    def test_wrong_channel_stops_before_render_or_upload(self):
        source = self.clip()
        service = self.service()
        with patch.object(shorts, "youtube_service", return_value=(service, None)), \
             patch.object(shorts, "render") as render, patch.object(shorts, "upload") as upload:
            with self.assertRaises(RuntimeError):
                shorts.publish(source, self.settings, "UC" + "z" * 22)
        render.assert_not_called()
        upload.assert_not_called()

    def test_ambiguous_network_failure_preserves_claim(self):
        source = self.clip()
        with patch.object(shorts, "youtube_service", return_value=(self.service(), None)), \
             patch.object(shorts, "render", side_effect=self.render), \
             patch.object(shorts, "upload", side_effect=TimeoutError("connection interrupted")) as upload:
            with self.assertRaises(TimeoutError):
                shorts.publish(source, self.settings, self.settings["channel_id"])
            with self.assertRaisesRegex(RuntimeError, "outcome unknown"):
                shorts.publish(source, self.settings, self.settings["channel_id"])
        upload.assert_called_once()

    def test_definite_rejection_can_be_retried(self):
        error = RuntimeError("rejected")
        error.resp = Mock(status=403)
        source = self.clip()
        with patch.object(shorts, "youtube_service", return_value=(self.service(), None)), \
             patch.object(shorts, "render", side_effect=self.render), \
             patch.object(shorts, "upload", side_effect=[error, "success"]) as upload:
            with self.assertRaises(RuntimeError):
                shorts.publish(source, self.settings, self.settings["channel_id"])
            self.assertEqual(shorts.publish(source, self.settings, self.settings["channel_id"]), "success")
        self.assertEqual(upload.call_count, 2)

    def test_source_change_during_render_never_uploads(self):
        source = self.clip()
        def changed(source, output, settings):
            output.write_bytes(b"rendered")
            source.write_bytes(b"changed after rendering")
        with patch.object(shorts, "youtube_service", return_value=(self.service(), None)), \
             patch.object(shorts, "render", side_effect=changed), patch.object(shorts, "upload") as upload:
            with self.assertRaisesRegex(ValueError, "changed during"):
                shorts.publish(source, self.settings, self.settings["channel_id"])
        upload.assert_not_called()

    def test_google_upload_payload_and_resumable_upload(self):
        source = self.clip("short.mp4")
        service = Mock()
        service.videos.return_value.insert.return_value.next_chunk.return_value = (None, {"id": "result"})
        self.assertEqual(shorts.upload(service, source, self.settings), "result")
        request = service.videos.return_value.insert.call_args.kwargs
        self.assertEqual(request["body"]["status"], {"privacyStatus": "private", "selfDeclaredMadeForKids": False})
        self.assertFalse(request["notifySubscribers"])
        self.assertTrue(request["media_body"].resumable())


class DownloadTests(IsolatedData):
    def archive(self):
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as bundle:
            bundle.writestr("ffmpeg/bin/ffmpeg.exe", b"fake ffmpeg")
            bundle.writestr("ffmpeg/bin/ffprobe.exe", b"fake ffprobe")
            bundle.writestr("../../unexpected.txt", b"must not extract")
            bundle.writestr("ffmpeg/LICENSE", b"license")
        return output.getvalue()

    def test_verified_tools_install_without_extracting_arbitrary_paths(self):
        archive = self.archive()
        checksum = hashlib.sha256(archive).hexdigest().encode()
        with patch.object(video_tools, "DATA", self.root), \
             patch.object(video_tools, "urlopen", side_effect=[io.BytesIO(checksum), io.BytesIO(archive)]):
            video_tools.install_video_tools(report=lambda _: None)
        self.assertEqual((self.root / "tools/ffmpeg.exe").read_bytes(), b"fake ffmpeg")
        self.assertFalse((self.root / "unexpected.txt").exists())

    def test_checksum_mismatch_installs_no_executables(self):
        with patch.object(video_tools, "DATA", self.root), \
             patch.object(video_tools, "urlopen", side_effect=[io.BytesIO(b"0" * 64), io.BytesIO(self.archive())]):
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                video_tools.install_video_tools(report=lambda _: None)
        self.assertFalse((self.root / "tools/ffmpeg.exe").exists())


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is not installed")
class MediaTests(IsolatedData):
    def test_landscape_render_is_vertical_and_keeps_frame_rate(self):
        source, output = self.root / "source clip.mkv", self.root / "output.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=160x90:r=24:d=0.5",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)], check=True, capture_output=True)
        shorts.render(source, output, self.settings)
        duration, streams = shorts.probe_video(output)
        video = next(s for s in streams if s["codec_type"] == "video")
        self.assertEqual((video["width"], video["height"]), (1080, 1920))
        self.assertEqual(video["avg_frame_rate"], "24/1")
        self.assertLess(duration, 1)
        self.assertTrue(source.exists())

    def test_compatible_vertical_video_is_remuxed_without_encoding(self):
        source, output = self.root / "vertical.mkv", self.root / "output.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=green:s=1080x1920:r=8:d=0.5",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)], check=True, capture_output=True)
        with self.assertLogs("shorts", level="INFO") as logs:
            shorts.render(source, output, self.settings)
        self.assertTrue(any("without re-encoding" in line for line in logs.output))
        self.assertEqual(shorts.probe_video(output)[1][0]["avg_frame_rate"], "8/1")


if __name__ == "__main__":
    unittest.main()

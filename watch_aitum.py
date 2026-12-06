"""Durable replay queue and a folder observer that stays active during uploads."""
from __future__ import annotations

import ctypes
import json
import logging
import os
from pathlib import Path
import sqlite3
import threading
import time

from app_config import DATA, load_settings, validate
import shorts

LOG = logging.getLogger("shorts")
EXTENSIONS = {".mkv", ".mp4", ".mov", ".flv", ".webm", ".ts"}


def identity(path: Path):
    stat = path.stat()
    return os.path.normcase(str(path.resolve())), stat.st_size, stat.st_mtime_ns


def is_closed(path: Path) -> bool:
    if os.name != "nt":
        return True
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    open_file = kernel.CreateFileW
    open_file.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                         wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    open_file.restype = wintypes.HANDLE
    close_file = kernel.CloseHandle
    close_file.argtypes = (wintypes.HANDLE,)
    close_file.restype = wintypes.BOOL
    handle = open_file(str(path), 0x80000000, 0, None, 3, 0x80, None)
    if handle == ctypes.c_void_p(-1).value:
        error = ctypes.get_last_error()
        if error in (2, 3, 5, 32, 33):
            return False
        raise ctypes.WinError(error)
    close_file(handle)
    return True


class JobStore:
    def __init__(self, database=None):
        self.database = Path(database or shorts.STATE / "uploads.sqlite3")
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS jobs (id INTEGER PRIMARY KEY, path TEXT, "
                       "size INTEGER, modified INTEGER, settings TEXT, status TEXT DEFAULT 'pending', "
                       "video_id TEXT, UNIQUE(path,size,modified))")
            db.execute("CREATE TABLE IF NOT EXISTS uploads (path TEXT, size INTEGER, modified INTEGER, "
                       "video_id TEXT, PRIMARY KEY(path,size,modified))")

    def connect(self):
        return sqlite3.connect(self.database, timeout=15)

    def add(self, source, settings):
        key = identity(Path(source))
        with self.connect() as db:
            result = db.execute("INSERT OR IGNORE INTO jobs(path,size,modified,settings) VALUES(?,?,?,?)",
                                (*key, json.dumps(settings)))
            return result.lastrowid if result.rowcount == 1 else None

    def recover(self):
        # publish() checks its durable upload claim before any network write.
        with self.connect() as db:
            db.execute("UPDATE jobs SET status='pending' WHERE status='running'")

    def next(self, job_ids=None):
        with self.connect() as db:
            scope = "" if job_ids is None else " AND id IN (" + ",".join("?" for _ in job_ids) + ")"
            row = db.execute("SELECT id,path,size,modified,settings FROM jobs "
                             "WHERE status='pending'" + scope + " ORDER BY id LIMIT 1", job_ids or ()).fetchone()
            if row:
                db.execute("UPDATE jobs SET status='running' WHERE id=?", (row[0],))
        return row

    def active_count(self, job_ids=None):
        scope = "" if job_ids is None else " AND id IN (" + ",".join("?" for _ in job_ids) + ")"
        with self.connect() as db:
            return db.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('pending','running')" + scope,
                              job_ids or ()).fetchone()[0]

    def finish(self, job_id, status, video_id=None):
        with self.connect() as db:
            db.execute("UPDATE jobs SET status=?,video_id=? WHERE id=?", (status, video_id, job_id))

    def retry_failures(self):
        with self.connect() as db:
            return db.execute("UPDATE jobs SET status='pending' WHERE status='failed' AND NOT EXISTS "
                              "(SELECT 1 FROM uploads u WHERE u.path=jobs.path AND u.size=jobs.size "
                              "AND u.modified=jobs.modified)").rowcount


class FolderObserver:
    def __init__(self, folder, store, settings, stable_seconds=6, clock=time.monotonic):
        self.folder = Path(folder)
        self.store, self.settings = store, settings.copy()
        self.stable_seconds, self.clock = stable_seconds, clock
        self.observations = {}
        # Ignore old recordings, while detecting later overwrites of the same name.
        self.seen = self.snapshot()

    def snapshot(self):
        files = {}
        for path in self.folder.iterdir():
            try:
                if path.is_file() and path.suffix.lower() in EXTENSIONS:
                    files[path] = identity(path)
            except OSError:
                continue
        return files

    def poll(self):
        files = self.snapshot()
        for path in list(self.observations.keys() - files.keys()):
            self.observations.pop(path, None)
        for path, key in sorted(files.items()):
            if self.seen.get(path) == key:
                continue
            if key[1] == 0 or not is_closed(path):
                self.observations.pop(path, None)
                continue
            previous = self.observations.get(path)
            if previous is None or previous[0] != key:
                self.observations[path] = (key, self.clock())
            elif self.clock() - previous[1] >= self.stable_seconds:
                if self.store.add(path, self.settings):
                    LOG.info("Queued %s (%s)", path.name, self.settings["privacy"])
                self.seen[path] = key
                self.observations.pop(path, None)


def error_message(error):
    response = getattr(error, "resp", None)
    if response is not None:
        return f"YouTube returned HTTP {response.status}. See Troubleshooting in the guide."
    if type(error).__module__.startswith(("google.", "google_", "oauthlib.", "requests.")):
        return "Google connection failed. Check your connection or reconnect YouTube."
    if isinstance(error, __import__('subprocess').CalledProcessError):
        return "Video conversion failed. Check the input clip and try a shorter replay."
    return str(error)


class ReplayMonitor:
    def __init__(self, settings, store=None, job_ids=None):
        self.settings = settings.copy()
        self.store = store or JobStore()
        self.job_ids = job_ids
        self.stop_event = threading.Event()
        self.threads = []

    def start(self, observe=True):
        self.store.recover()
        self.stop_event.clear()
        if observe:
            observer = FolderObserver(self.settings["watch_folder"], self.store, self.settings)
            self.threads.append(threading.Thread(target=self.observe, args=(observer,), daemon=True))
        self.threads.append(threading.Thread(target=self.work, daemon=True))
        for thread in self.threads:
            thread.start()

    def observe(self, observer):
        while not self.stop_event.is_set():
            try:
                observer.poll()
            except OSError:
                LOG.warning("Replay folder is unavailable. Waiting for it to return…")
            self.stop_event.wait(1)

    def process(self, row):
        job_id, path, size, modified, serialized = row
        try:
            source = Path(path)
            if identity(source)[1:] != (size, modified):
                raise ValueError("Replay changed after it was queued. Save a new replay with a unique filename.")
            settings = json.loads(serialized)
            video_id = shorts.publish(source, settings, settings["channel_id"])
            self.store.finish(job_id, "done", video_id)
        except Exception as error:
            self.store.finish(job_id, "failed")
            LOG.error("%s: %s", Path(path).name, error_message(error))

    def work(self):
        while not self.stop_event.is_set():
            row = self.store.next(self.job_ids)
            if row:
                self.process(row)
            else:
                self.stop_event.wait(0.5)

    def stop(self):
        self.stop_event.set()

    def alive(self):
        return any(thread.is_alive() for thread in self.threads)


class AppLock:
    """One process owns the queue and OAuth token at a time."""
    def __init__(self):
        self.file = None

    def acquire(self):
        DATA.mkdir(parents=True, exist_ok=True)
        self.file = (DATA / "app.lock").open("a+b")
        self.file.seek(0)
        if not self.file.read(1):
            self.file.write(b"0")
            self.file.flush()
        self.file.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            self.file.close()
            raise RuntimeError("Dibu Auto Shorts is already running. Check your other windows.") from error

    def close(self):
        if self.file and not self.file.closed:
            self.file.close()


def main():
    shorts.STATE.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    settings = validate(load_settings(), ready=True)
    lock = AppLock()
    lock.acquire()
    monitor = ReplayMonitor(settings)
    try:
        monitor.start()
        LOG.info("Watching %s. Existing recordings are skipped. Ctrl+C to stop.", settings["watch_folder"])
        while monitor.alive():
            time.sleep(0.5)
    except KeyboardInterrupt:
        monitor.stop()
        LOG.info("Finishing the current upload before exiting…")
        while monitor.alive():
            time.sleep(0.5)
    finally:
        lock.close()


if __name__ == "__main__":
    main()

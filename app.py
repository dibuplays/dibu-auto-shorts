"""Dibu Auto Shorts — Windows desktop interface."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import queue
import shutil
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
import webbrowser

from app_config import DATA, VERSION, load_settings, save_settings, validate
import shorts
from video_tools import install_video_tools
from watch_aitum import AppLock, JobStore, ReplayMonitor, error_message

GUIDE = "https://github.com/dibuplays/dibu-auto-shorts/blob/main/docs/QUICK_START.md"


class QueueLog(logging.Handler):
    def __init__(self, events):
        super().__init__()
        self.events = events
        self.setFormatter(logging.Formatter("%(asctime)s  %(message)s", datefmt="%H:%M:%S"))

    def emit(self, record):
        self.events.put(("log", self.format(record)))


class App:
    def __init__(self, root):
        self.root = root
        self.settings = load_settings()
        self.events = queue.Queue()
        self.busy, self.closing = False, False
        self.monitor, self.mode = None, ""
        self.store = JobStore()
        self.widgets = []
        self.vars = {}
        root.title(f"Dibu Auto Shorts {VERSION}")
        root.geometry("880x820")
        root.minsize(760, 740)
        root.configure(bg="#101827")
        root.protocol("WM_DELETE_WINDOW", self.close)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background="#101827")
        style.configure("TLabel", background="#101827", foreground="#e9eef8", font=("Segoe UI", 10))
        style.configure("TCheckbutton", background="#101827", foreground="#e9eef8")
        style.configure("TLabelframe", background="#101827", bordercolor="#334155")
        style.configure("TLabelframe.Label", background="#101827", foreground="#b9afff", font=("Segoe UI", 11, "bold"))
        style.configure("TButton", font=("Segoe UI", 10), padding=7)
        style.configure("Accent.TButton", background="#a99aff", foreground="#111827")
        frame = ttk.Frame(root, padding=20)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(5, weight=1)
        ttk.Label(frame, text="DIBU AUTO SHORTS", font=("Segoe UI", 23, "bold")).grid(row=0, sticky="w")
        ttk.Label(frame, text="Save a replay. Share the moment.", foreground="#a9b5ca").grid(row=1, sticky="w", pady=(0, 14))

        setup = ttk.LabelFrame(frame, text="1. Set up once", padding=12)
        setup.grid(row=2, sticky="ew", pady=(0, 10))
        setup.columnconfigure(1, weight=1)
        self.button(setup, "Install video tools", self.tools).grid(row=0, column=0, sticky="w")
        self.tools_status = ttk.Label(setup, text="")
        self.tools_status.grid(row=0, column=1, sticky="w", padx=12)
        self.button(setup, "Connect YouTube…", self.connect).grid(row=1, column=0, sticky="w", pady=6)
        self.channel_status = ttk.Label(setup, text=self.channel_text())
        self.channel_status.grid(row=1, column=1, sticky="w", padx=12)
        self.field(setup, 2, "Replay folder", "watch_folder")
        self.button(setup, "Browse…", self.browse).grid(row=2, column=2, padx=(8, 0))

        settings = ttk.LabelFrame(frame, text="2. Choose how your Shorts upload", padding=12)
        settings.grid(row=3, sticky="ew", pady=(0, 10))
        settings.columnconfigure(1, weight=1)
        self.field(settings, 0, "Visibility", "privacy", ("private", "unlisted", "public"))
        self.field(settings, 1, "Keep last (seconds)", "max_seconds")
        self.field(settings, 2, "Layout", "layout", ("fit", "crop"))
        self.field(settings, 3, "Game (optional)", "game")
        self.field(settings, 4, "Title template", "title")
        ttk.Label(settings, text="Use {filename}, {game}, {date}, {time}. Fit keeps the whole frame; Crop fills it.",
                  foreground="#a9b5ca", font=("Segoe UI", 9)).grid(row=5, column=1, sticky="w")
        ttk.Label(settings, text="Description").grid(row=6, column=0, sticky="nw", padx=(0, 12), pady=6)
        self.description = tk.Text(settings, height=3, wrap="word", font=("Segoe UI", 10))
        self.description.insert("1.0", self.settings["description"])
        self.description.grid(row=6, column=1, columnspan=2, sticky="ew", pady=6)
        self.widgets.append(self.description)
        self.field(settings, 7, "Audience", "made_for_kids", ("Not made for kids", "Made for kids"))
        self.vars["made_for_kids"].set("Made for kids" if self.settings["made_for_kids"] else "Not made for kids")
        self.ai = tk.BooleanVar(value=self.settings["use_ai"])
        ai = ttk.Checkbutton(settings, text="AI titles from gameplay frames (optional; uses existing OPENAI_API_KEY)", variable=self.ai)
        ai.grid(row=8, column=1, columnspan=2, sticky="w", pady=5)
        self.widgets.append(ai)
        ttk.Label(settings, text="AI sends five small frames to OpenAI and uses API credits. Templates work without it.",
                  foreground="#a9b5ca", font=("Segoe UI", 9)).grid(row=9, column=1, sticky="w")

        controls = ttk.Frame(frame)
        controls.grid(row=4, sticky="ew", pady=(2, 10))
        self.button(controls, "Save settings", self.save).pack(side="left", padx=(0, 6))
        self.button(controls, "Upload private test…", self.test).pack(side="left", padx=6)
        self.start_button = self.button(controls, "Start auto uploads", self.start, "Accent.TButton")
        self.start_button.pack(side="left", padx=6)
        self.stop_button = ttk.Button(controls, text="Stop", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=6)

        activity = ttk.LabelFrame(frame, text="Activity", padding=10)
        activity.grid(row=5, sticky="nsew")
        self.log = scrolledtext.ScrolledText(activity, height=6, state="disabled", wrap="word",
                                           background="#0b1220", foreground="#dbeafe", font=("Consolas", 9))
        self.log.pack(fill="both", expand=True)
        bottom = ttk.Frame(frame)
        bottom.grid(row=6, sticky="ew", pady=(8, 0))
        self.status = tk.StringVar(value="Stopped · New uploads default to private")
        ttk.Label(bottom, textvariable=self.status).pack(side="left")
        self.button(bottom, "Retry failures", self.retry).pack(side="right", padx=4)
        ttk.Button(bottom, text="Setup guide", command=lambda: webbrowser.open(GUIDE)).pack(side="right", padx=4)
        shorts.STATE.mkdir(parents=True, exist_ok=True)
        handler = QueueLog(self.events)
        logger = logging.getLogger("shorts")
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
        file_handler = logging.FileHandler(shorts.STATE / "shorts.log", encoding="utf-8")
        file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(file_handler)
        self.refresh_tools()
        self.events.put(("log", "Old recordings are skipped when monitoring starts. Keep this app open while streaming."))
        root.after(100, self.tick)

    def button(self, parent, text, command, style="TButton"):
        button = ttk.Button(parent, text=text, command=command, style=style)
        self.widgets.append(button)
        return button

    def field(self, parent, row, label, name, options=None):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=3)
        var = tk.StringVar(value=str(self.settings[name]))
        self.vars[name] = var
        widget = ttk.Combobox(parent, textvariable=var, values=options, state="readonly") if options else ttk.Entry(parent, textvariable=var)
        widget.grid(row=row, column=1, sticky="ew", pady=3)
        self.widgets.append(widget)

    def channel_text(self):
        return "Connected: " + self.settings["channel_name"] if self.settings["channel_id"] and shorts.TOKEN.exists() else "Import your own Desktop OAuth JSON to connect"

    def refresh_tools(self):
        try:
            shorts.media_tool("ffmpeg")
            shorts.media_tool("ffprobe")
            self.tools_status.configure(text="Ready ✓")
        except RuntimeError:
            self.tools_status.configure(text="Click to install (Windows; one download)")

    def collect(self):
        settings = {**self.settings, **{key: var.get().strip() for key, var in self.vars.items()}}
        try:
            settings["max_seconds"] = int(settings["max_seconds"])
        except ValueError as error:
            raise ValueError("Clip length must be a whole number from 1 to 179 seconds.") from error
        settings["made_for_kids"] = self.vars["made_for_kids"].get() == "Made for kids"
        settings["description"] = self.description.get("1.0", "end-1c")
        settings["use_ai"] = self.ai.get()
        return validate(settings)

    def save(self):
        try:
            self.settings = save_settings(self.collect())
            self.events.put(("log", "Settings saved."))
            return self.settings.copy()
        except ValueError as error:
            messagebox.showerror("Check settings", str(error))

    def browse(self):
        folder = filedialog.askdirectory(title="Where OBS/Aitum saves replays")
        if folder:
            self.vars["watch_folder"].set(folder)

    def enabled(self, enabled):
        for widget in self.widgets:
            state = "readonly" if enabled and isinstance(widget, ttk.Combobox) else "normal" if enabled else "disabled"
            widget.configure(state=state)

    def background(self, task, done=None):
        self.busy = True
        self.enabled(False)
        def run():
            try:
                result = task()
                self.events.put(("done", (done, result)))
            except Exception as error:
                self.events.put(("error", error_message(error)))
        threading.Thread(target=run, daemon=True).start()

    def tools(self):
        if os.name != "nt":
            messagebox.showinfo("Video tools", "Install ffmpeg and ffprobe with your system package manager.")
            return
        self.status.set("Installing video tools…")
        self.background(lambda: install_video_tools(lambda message: self.events.put(("log", message))),
                        lambda _: self.refresh_tools())

    def connect(self):
        filename = filedialog.askopenfilename(title="Select your Google Desktop OAuth JSON", filetypes=[("Google OAuth JSON", "*.json")])
        if not filename:
            return
        try:
            config = json.loads(Path(filename).read_text(encoding="utf-8-sig"))
            installed = config.get("installed", {})
            if not installed.get("client_id") or not installed.get("client_secret"):
                raise ValueError("Choose a Desktop app OAuth JSON from your Google Cloud project.")
            if installed.get("auth_uri") != "https://accounts.google.com/o/oauth2/auth" or installed.get("token_uri") != "https://oauth2.googleapis.com/token":
                raise ValueError("This file does not use Google's official OAuth endpoints.")
            self.settings = save_settings(self.collect())
            DATA.mkdir(parents=True, exist_ok=True)
            if Path(filename).resolve() != shorts.CLIENT.resolve():
                shutil.copyfile(filename, shorts.CLIENT)
        except (ValueError, OSError) as error:
            messagebox.showerror("Cannot import credentials", str(error))
            return
        self.status.set("Choose your YouTube channel in the browser…")
        def connected(result):
            channel_id, name = result
            self.settings = save_settings({**self.settings, "channel_id": channel_id, "channel_name": name})
            self.channel_status.configure(text=self.channel_text())
            self.events.put(("log", f"Connected to {name}. Check this is your intended channel."))
        self.background(shorts.connect_channel, connected)

    def ready(self):
        settings = self.save()
        if settings is None:
            return
        try:
            validate(settings, ready=True)
            if not shorts.TOKEN.exists():
                raise ValueError("Connect YouTube first.")
            shorts.media_tool("ffmpeg")
            shorts.media_tool("ffprobe")
            return settings
        except (ValueError, RuntimeError) as error:
            messagebox.showerror("Finish setup", str(error))

    def launch_monitor(self, settings, observe, job_ids=None):
        self.monitor = ReplayMonitor(settings, self.store, job_ids=job_ids)
        self.monitor.start(observe=observe)
        self.mode = "watch" if observe else "test"
        self.enabled(False)
        self.stop_button.configure(state="normal")
        self.status.set(f"Watching · {settings['privacy']} · {settings['channel_name']}" if observe else "Processing queued uploads…")

    def start(self):
        settings = self.ready()
        if settings:
            self.launch_monitor(settings, True)
            self.events.put(("log", f"Auto uploads enabled ({settings['privacy']}). Every new completed replay in this folder is eligible."))

    def test(self):
        settings = self.ready()
        if not settings:
            return
        filename = filedialog.askopenfilename(title="Choose a replay for a PRIVATE test", filetypes=[("Replay video", "*.mkv *.mp4 *.mov *.flv *.webm *.ts")])
        if not filename:
            return
        job_id = self.store.add(filename, {**settings, "privacy": "private"})
        if job_id:
            self.launch_monitor(settings, False, job_ids=[job_id])
        else:
            messagebox.showinfo("Replay already tracked", "This replay is already queued or was processed. Check Activity or YouTube Studio; use a fresh replay for a new test.")

    def retry(self):
        settings = self.ready()
        if settings:
            count = self.store.retry_failures()
            self.events.put(("log", f"{count} failed upload(s) queued for retry. Unknown outcomes stay blocked; check Studio."))
            self.launch_monitor(settings, False)

    def stop(self):
        if self.monitor:
            self.monitor.stop()
            self.stop_button.configure(state="disabled")
            self.status.set("Stopping · finishing the current upload…")

    def tick(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.log.configure(state="normal")
                    self.log.insert("end", value + "\n")
                    self.log.see("end")
                    self.log.configure(state="disabled")
                elif kind == "done":
                    self.busy = False
                    callback, result = value
                    if callback:
                        callback(result)
                    self.enabled(True)
                    self.status.set("Ready · Start auto uploads when you begin streaming")
                elif kind == "error":
                    self.busy = False
                    self.enabled(True)
                    self.status.set("Stopped · check Activity")
                    self.events.put(("log", value))
                    messagebox.showerror("Action could not finish", value)
        except queue.Empty:
            pass
        if self.monitor:
            if self.mode == "test":
                active = self.store.active_count(self.monitor.job_ids)
                if not active:
                    self.monitor.stop()
            if not self.monitor.alive():
                self.monitor = None
                self.enabled(True)
                self.stop_button.configure(state="disabled")
                self.status.set("Stopped · queued replays are saved")
        if self.closing and self.monitor is None:
            self.root.destroy()
            return
        self.root.after(150, self.tick)

    def close(self):
        if self.busy:
            messagebox.showinfo("Please wait", "Finish the Google sign-in or video tools download before closing.")
        elif self.monitor:
            self.closing = True
            self.stop()
        else:
            self.root.destroy()


def main():
    root = tk.Tk()
    lock = AppLock()
    try:
        lock.acquire()
        app = App(root)
        if "--smoke-test" in sys.argv:
            root.withdraw()
            app.collect()
            root.update()
            root.destroy()
            return
        root.mainloop()
    except Exception as error:
        messagebox.showerror("Dibu Auto Shorts", error_message(error))
        if "--smoke-test" in sys.argv:
            raise
    finally:
        lock.close()


if __name__ == "__main__":
    main()

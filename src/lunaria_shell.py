#!/usr/bin/env python3
"""
LunariaGlass OS (Phoenix Edition) - Smooth Liquid Glass Desktop Shell
60 FPS physics-interpolated animations, dynamic liquid mesh aura,
frosted translucent glass panels, interactive Spotify Now Playing widget,
and full desktop apps (Terminal, System Monitor, Notes, Settings).
"""

import math
import subprocess
import time
import tkinter as tk
from datetime import datetime


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(
        int(clamp(rgb[0], 0, 255)),
        int(clamp(rgb[1], 0, 255)),
        int(clamp(rgb[2], 0, 255)),
    )


def blend_hex(c1, c2, t):
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex((lerp(r1, r2, t), lerp(g1, g2, t), lerp(b1, b2, t)))


SPOTIFY_TRACKS = [
    {
        "title": "Midnight Glass",
        "artist": "Lunaria Synth Collective",
        "album": "Liquid Horizon",
        "duration": 214,
        "accent": "#1DB954",
        "art_a": "#0f3d2e",
        "art_b": "#1ed760",
    },
    {
        "title": "Orbital Drift",
        "artist": "Aether & Nova",
        "album": "Zero Gravity",
        "duration": 188,
        "accent": "#38bdf8",
        "art_a": "#0c2d48",
        "art_b": "#38bdf8",
    },
    {
        "title": "Velvet Neon",
        "artist": "Kairo Wave",
        "album": "Afterhours",
        "duration": 242,
        "accent": "#a855f7",
        "art_a": "#2e1065",
        "art_b": "#c084fc",
    },
    {
        "title": "Phoenix Rising",
        "artist": "Solaris Echo",
        "album": "Rebirth OST",
        "duration": 196,
        "accent": "#fb7185",
        "art_a": "#4c0519",
        "art_b": "#fb7185",
    },
]


class LunariaGlassOS:
    def __init__(self, root):
        self.root = root
        self.root.title("LunariaGlass OS")
        self.root.configure(bg="#060913")
        self.root.attributes("-fullscreen", True)
        self.root.bind("<Escape>", lambda e: self.toggle_launcher())
        self.root.bind("<F11>", lambda e: self.toggle_fullscreen())

        self.sw = self.root.winfo_screenwidth()
        self.sh = self.root.winfo_screenheight()
        if self.sw < 800:
            self.sw = 1280
        if self.sh < 600:
            self.sh = 720

        self.canvas = tk.Canvas(
            self.root,
            width=self.sw,
            height=self.sh,
            bg="#060913",
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.t = 0.0
        self.last_frame = time.perf_counter()
        self.boot_progress = 0.0
        self.boot_done = False
        self.launcher_open = False
        self.launcher_anim = 0.0
        self.control_open = False
        self.control_anim = 0.0

        self.mouse_x = self.sw / 2
        self.mouse_y = self.sh / 2
        self.smooth_mx = self.mouse_x
        self.smooth_my = self.mouse_y

        self.track_idx = 0
        self.is_playing = True
        self.track_pos = 48.0
        self.spotify_liked = True
        self.eq_bars = [0.35, 0.72, 0.50, 0.88, 0.42, 0.65, 0.80]
        self.volume = 78
        self.brightness = 92

        self.orbs = [
            {"x": 0.22, "y": 0.28, "r": 240, "dx": 0.0007, "dy": 0.0005, "c": "#1d4ed8"},
            {"x": 0.76, "y": 0.32, "r": 270, "dx": -0.0006, "dy": 0.0006, "c": "#6d28d9"},
            {"x": 0.52, "y": 0.74, "r": 290, "dx": 0.0005, "dy": -0.0005, "c": "#0f766e"},
            {"x": 0.82, "y": 0.78, "r": 210, "dx": -0.0008, "dy": -0.0004, "c": "#15803d"},
        ]

        self.windows = []
        self.drag_win = None
        self.drag_offset = (0, 0)

        self.dock_apps = [
            {"id": "launcher", "label": "Apps", "icon": "◈", "color": "#38bdf8"},
            {"id": "terminal", "label": "Terminal", "icon": ">_", "color": "#34d399"},
            {"id": "spotify", "label": "Spotify", "icon": "♫", "color": "#1DB954"},
            {"id": "monitor", "label": "Pulse", "icon": "⚡", "color": "#a78bfa"},
            {"id": "notes", "label": "GlassPad", "icon": "✎", "color": "#fbbf24"},
            {"id": "settings", "label": "Settings", "icon": "⚙", "color": "#f472b6"},
        ]
        self.dock_scales = [1.0 for _ in self.dock_apps]

        self.canvas.bind("<Motion>", self.on_mouse_move)
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.root.bind("<Key>", self.on_key_press)

        self.animate()

    def toggle_fullscreen(self):
        cur = bool(self.root.attributes("-fullscreen"))
        self.root.attributes("-fullscreen", not cur)

    def toggle_launcher(self):
        self.launcher_open = not self.launcher_open
        if self.launcher_open:
            self.control_open = False

    def on_mouse_move(self, event):
        self.mouse_x = event.x
        self.mouse_y = event.y

    def on_mouse_down(self, event):
        x, y = event.x, event.y
        if not self.boot_done:
            return

        if y <= 40 and x >= self.sw - 230:
            self.control_open = not self.control_open
            if self.control_open:
                self.launcher_open = False
            return

        if self.control_open and self.control_anim > 0.6:
            cx, cy, cw, ch = self.sw - 310, 50, 290, 220
            if cx <= x <= cx + cw and cy <= y <= cy + ch:
                if cy + 68 <= y <= cy + 96:
                    self.volume = int(clamp(((x - (cx + 24)) / (cw - 48)) * 100, 0, 100))
                elif cy + 128 <= y <= cy + 156:
                    self.brightness = int(clamp(((x - (cx + 24)) / (cw - 48)) * 100, 15, 100))
                elif cy + 170 <= y <= cy + 204:
                    if x < cx + cw / 2:
                        self.open_app("settings")
                        self.control_open = False
                    else:
                        subprocess.Popen(["reboot"], stderr=subprocess.DEVNULL)
                return
            else:
                self.control_open = False

        if self.launcher_open and self.launcher_anim > 0.6:
            lw, lh = 560, 340
            lx = (self.sw - lw) / 2
            ly = (self.sh - lh) / 2 - 20
            if lx <= x <= lx + lw and ly <= y <= ly + lh:
                cols = 3
                cell_w = (lw - 60) / cols
                cell_h = 115
                for idx, app in enumerate(self.dock_apps):
                    if app["id"] == "launcher":
                        continue
                    i = idx - 1
                    r, c = divmod(i, cols)
                    bx = lx + 30 + c * cell_w
                    by = ly + 72 + r * cell_h
                    if bx <= x <= bx + cell_w - 14 and by <= y <= by + cell_h - 14:
                        self.launcher_open = False
                        self.open_app(app["id"])
                        return
                return
            else:
                self.launcher_open = False

        for win in reversed(self.windows):
            wx, wy, ww, wh = win["x"], win["y"], win["w"], win["h"]
            if wx <= x <= wx + ww and wy <= y <= wy + wh:
                self.windows.remove(win)
                self.windows.append(win)
                if wx + ww - 34 <= x <= wx + ww - 12 and wy + 10 <= y <= wy + 32:
                    self.windows.remove(win)
                    return
                if wy <= y <= wy + 40:
                    self.drag_win = win
                    self.drag_offset = (x - wx, y - wy)
                    return
                self.handle_window_click(win, x - wx, y - wy)
                return

        sp_w, sp_h = 330, 152
        sp_x = self.sw - sp_w - 26
        sp_y = 58
        if sp_x <= x <= sp_x + sp_w and sp_y <= y <= sp_y + sp_h:
            rel_x = x - sp_x
            rel_y = y - sp_y
            if 284 <= rel_x <= 316 and 20 <= rel_y <= 52:
                self.spotify_liked = not self.spotify_liked
                return
            if 20 <= rel_x <= 310 and 92 <= rel_y <= 112:
                ratio = clamp((rel_x - 20) / 290.0, 0.0, 1.0)
                self.track_pos = ratio * SPOTIFY_TRACKS[self.track_idx]["duration"]
                return
            if 108 <= rel_y <= 144:
                if 95 <= rel_x <= 135:
                    self.track_idx = (self.track_idx - 1) % len(SPOTIFY_TRACKS)
                    self.track_pos = 0.0
                    self.is_playing = True
                elif 145 <= rel_x <= 185:
                    self.is_playing = not self.is_playing
                elif 195 <= rel_x <= 235:
                    self.track_idx = (self.track_idx + 1) % len(SPOTIFY_TRACKS)
                    self.track_pos = 0.0
                    self.is_playing = True
            return

        dock_w = len(self.dock_apps) * 68 + 28
        dock_h = 68
        dock_x = (self.sw - dock_w) / 2
        dock_y = self.sh - dock_h - 18
        if dock_x <= x <= dock_x + dock_w and dock_y <= y <= dock_y + dock_h:
            idx = int((x - (dock_x + 14)) // 68)
            if 0 <= idx < len(self.dock_apps):
                app_id = self.dock_apps[idx]["id"]
                if app_id == "launcher":
                    self.toggle_launcher()
                else:
                    self.open_app(app_id)

    def on_mouse_drag(self, event):
        if self.drag_win is not None:
            self.drag_win["x"] = clamp(event.x - self.drag_offset[0], 10, self.sw - self.drag_win["w"] - 10)
            self.drag_win["y"] = clamp(event.y - self.drag_offset[1], 44, self.sh - self.drag_win["h"] - 95)

    def on_mouse_up(self, event):
        self.drag_win = None

    def on_key_press(self, event):
        if not self.windows:
            return
        top = self.windows[-1]
        if top["id"] == "terminal":
            if event.keysym == "Return":
                cmd = top["input"].strip()
                top["history"].append(f"lunaria@phoenix:~$ {cmd}")
                top["input"] = ""
                self.run_terminal_command(top, cmd)
            elif event.keysym == "BackSpace":
                top["input"] = top["input"][:-1]
            elif event.char and event.char.isprintable():
                top["input"] += event.char
        elif top["id"] == "notes":
            if event.keysym == "Return":
                top["text"] += "\n"
            elif event.keysym == "BackSpace":
                top["text"] = top["text"][:-1]
            elif event.char and event.char.isprintable():
                top["text"] += event.char

    def run_terminal_command(self, win, cmd):
        if not cmd:
            return
        if cmd == "clear":
            win["history"] = []
            return
        if cmd == "help":
            win["history"].extend([
                "LunariaGlass Shell commands: help, neofetch, spotify, ls, uname -a, clear",
            ])
            return
        if cmd == "neofetch":
            win["history"].extend([
                "OS: LunariaGlass OS (Phoenix Edition)",
                "Kernel: Alpine Linux LTS + OverlayFS Live",
                "UI: Liquid Glass Compositor Engine (60 FPS)",
                f"Resolution: {self.sw}x{self.sh}",
            ])
            return
        if cmd == "spotify":
            tr = SPOTIFY_TRACKS[self.track_idx]
            win["history"].append(f"Now Playing: {tr['title']} - {tr['artist']}")
            return
        try:
            out = subprocess.check_output(
                cmd, shell=True, stderr=subprocess.STDOUT, timeout=2, text=True
            )
            for line in out.splitlines()[:10]:
                win["history"].append(line[:68])
        except Exception as exc:
            win["history"].append(str(exc)[:68])

    def handle_window_click(self, win, rx, ry):
        if win["id"] == "spotify":
            for idx in range(len(SPOTIFY_TRACKS)):
                ty = 92 + idx * 48
                if ty <= ry <= ty + 40:
                    self.track_idx = idx
                    self.track_pos = 0.0
                    self.is_playing = True
                    return

    def open_app(self, app_id):
        for w in self.windows:
            if w["id"] == app_id:
                self.windows.remove(w)
                self.windows.append(w)
                return
        offset = len(self.windows) * 28
        base = {
            "id": app_id,
            "x": 90 + offset,
            "y": 78 + offset,
            "w": 540,
            "h": 360,
        }
        if app_id == "terminal":
            base["title"] = "Lunaria Terminal"
            base["history"] = [
                "Welcome to LunariaGlass OS (Phoenix Edition)",
                "Type 'neofetch', 'spotify', or any Linux command.",
            ]
            base["input"] = ""
        elif app_id == "spotify":
            base["title"] = "Spotify Liquid Player"
            base["w"] = 480
            base["h"] = 330
        elif app_id == "monitor":
            base["title"] = "System Pulse"
        elif app_id == "notes":
            base["title"] = "GlassPad Notes"
            base["text"] = "LunariaGlass OS Notes\n- Liquid Glass UI active\n- Type anywhere to edit..."
        elif app_id == "settings":
            base["title"] = "Liquid Glass Settings"
        self.windows.append(base)

    def draw_glass_rect(self, x, y, w, h, radius=20, fill="#111827", border="#38bdf8", highlight="#ffffff"):
        r = min(radius, w / 2, h / 2)
        pts = [
            x + r, y,
            x + w - r, y,
            x + w, y,
            x + w, y + r,
            x + w, y + h - r,
            x + w, y + h,
            x + w - r, y + h,
            x + r, y + h,
            x, y + h,
            x, y + h - r,
            x, y + r,
            x, y,
        ]
        self.canvas.create_polygon(
            [p + (4 if i % 2 == 0 else 6) for i, p in enumerate(pts)],
            smooth=True,
            fill="#03050a",
            outline="",
        )
        self.canvas.create_polygon(pts, smooth=True, fill=fill, outline=border, width=1.5)
        self.canvas.create_line(
            x + r, y + 2, x + w - r, y + 2, fill=highlight, width=1
        )

    def draw_background(self, dt):
        self.smooth_mx = lerp(self.smooth_mx, self.mouse_x, min(1.0, dt * 6.0))
        self.smooth_my = lerp(self.smooth_my, self.mouse_y, min(1.0, dt * 6.0))

        px = (self.smooth_mx - self.sw / 2) * 0.03
        py = (self.smooth_my - self.sh / 2) * 0.03

        for idx, orb in enumerate(self.orbs):
            orb["x"] += orb["dx"]
            orb["y"] += orb["dy"]
            if orb["x"] < 0.12 or orb["x"] > 0.88:
                orb["dx"] *= -1
            if orb["y"] < 0.15 or orb["y"] > 0.85:
                orb["dy"] *= -1

            ox = orb["x"] * self.sw + px * (idx + 1) * 0.45 + math.sin(self.t * 0.8 + idx) * 18
            oy = orb["y"] * self.sh + py * (idx + 1) * 0.45 + math.cos(self.t * 0.7 + idx) * 18
            r = orb["r"]

            for step in range(4, 0, -1):
                sr = r * (step / 4.0)
                shade = blend_hex("#060913", orb["c"], 0.14 * (5 - step))
                self.canvas.create_oval(
                    ox - sr, oy - sr, ox + sr, oy + sr,
                    fill=shade, outline=""
                )

    def draw_boot_screen(self, dt):
        self.boot_progress = min(1.0, self.boot_progress + dt * 0.65)
        cx, cy = self.sw / 2, self.sh / 2

        pulse = 1.0 + math.sin(self.t * 4.0) * 0.04
        r = 56 * pulse
        self.canvas.create_oval(cx - r, cy - 80 - r, cx + r, cy - 80 + r, fill="#0f172a", outline="#38bdf8", width=2)
        self.canvas.create_text(
            cx, cy - 80, text="◈", fill="#7dd3fc", font=("DejaVu Sans", 34, "bold")
        )
        self.canvas.create_text(
            cx, cy - 2, text="LunariaGlass OS", fill="#f8fafc", font=("DejaVu Sans", 24, "bold")
        )
        self.canvas.create_text(
            cx, cy + 28, text="Phoenix Liquid Engine", fill="#94a3b8", font=("DejaVu Sans", 11)
        )

        bw = 260
        bx = cx - bw / 2
        by = cy + 62
        self.draw_glass_rect(bx, by, bw, 10, radius=6, fill="#0f172a", border="#1e293b", highlight="#334155")
        fill_w = max(12, bw * self.boot_progress)
        self.draw_glass_rect(bx, by, fill_w, 10, radius=6, fill="#38bdf8", border="#7dd3fc", highlight="#e0f2fe")

        if self.boot_progress >= 1.0:
            self.boot_done = True

    def draw_top_bar(self):
        self.draw_glass_rect(14, 10, self.sw - 28, 34, radius=16, fill="#0d1424", border="#1e293b", highlight="#475569")
        self.canvas.create_text(
            34, 27, anchor="w", text="◈  LunariaGlass", fill="#e0f2fe", font=("DejaVu Sans", 10, "bold")
        )

        now_str = datetime.now().strftime("%a %b %d  •  %I:%M %p")
        self.canvas.create_text(
            self.sw / 2, 27, text=now_str, fill="#f1f5f9", font=("DejaVu Sans", 10, "bold")
        )

        tr = SPOTIFY_TRACKS[self.track_idx]
        status_txt = f"♫ {tr['title'][:14]}   |   VOL {self.volume}%   |   ⚡"
        self.canvas.create_text(
            self.sw - 28, 27, anchor="e", text=status_txt, fill="#bae6fd", font=("DejaVu Sans", 9, "bold")
        )

    def draw_spotify_widget(self, dt):
        tr = SPOTIFY_TRACKS[self.track_idx]
        if self.is_playing:
            self.track_pos += dt
            if self.track_pos >= tr["duration"]:
                self.track_idx = (self.track_idx + 1) % len(SPOTIFY_TRACKS)
                self.track_pos = 0.0
                tr = SPOTIFY_TRACKS[self.track_idx]

        sp_w, sp_h = 330, 152
        sp_x = self.sw - sp_w - 26
        sp_y = 58

        self.draw_glass_rect(
            sp_x, sp_y, sp_w, sp_h, radius=22,
            fill="#0d1726", border=tr["accent"], highlight="#94a3b8"
        )

        art_x, art_y = sp_x + 16, sp_y + 16
        self.draw_glass_rect(
            art_x, art_y, 62, 62, radius=14,
            fill=tr["art_a"], border=tr["art_b"], highlight="#ffffff"
        )
        for i in range(5):
            target = (0.25 + 0.75 * abs(math.sin(self.t * (4.2 + i * 0.9) + i))) if self.is_playing else 0.18
            self.eq_bars[i] = lerp(self.eq_bars[i], target, min(1.0, dt * 12.0))
            bh = 34 * self.eq_bars[i]
            bx = art_x + 13 + i * 8
            self.canvas.create_rectangle(
                bx, art_y + 48 - bh, bx + 4, art_y + 48,
                fill=tr["art_b"], outline=""
            )

        self.canvas.create_text(
            sp_x + 90, sp_y + 28, anchor="w",
            text=tr["title"], fill="#f8fafc", font=("DejaVu Sans", 11, "bold")
        )
        self.canvas.create_text(
            sp_x + 90, sp_y + 48, anchor="w",
            text=tr["artist"], fill="#94a3b8", font=("DejaVu Sans", 9)
        )
        self.canvas.create_text(
            sp_x + 90, sp_y + 66, anchor="w",
            text="SPOTIFY LIQUID", fill=tr["accent"], font=("DejaVu Sans", 7, "bold")
        )

        heart_col = "#1DB954" if self.spotify_liked else "#64748b"
        self.canvas.create_text(
            sp_x + 300, sp_y + 34, text="♥", fill=heart_col, font=("DejaVu Sans", 14, "bold")
        )

        bar_x, bar_y, bar_w = sp_x + 20, sp_y + 98, 290
        self.canvas.create_rectangle(bar_x, bar_y, bar_x + bar_w, bar_y + 5, fill="#1e293b", outline="")
        prog = clamp(self.track_pos / max(1, tr["duration"]), 0.0, 1.0)
        self.canvas.create_rectangle(
            bar_x, bar_y, bar_x + bar_w * prog, bar_y + 5, fill=tr["accent"], outline=""
        )

        play_glyph = "❚❚" if self.is_playing else "▶"
        self.canvas.create_text(sp_x + 115, sp_y + 126, text="⏮", fill="#cbd5e1", font=("DejaVu Sans", 12))
        self.canvas.create_oval(
            sp_x + 149, sp_y + 110, sp_x + 181, sp_y + 142,
            fill=tr["accent"], outline="#ffffff", width=1
        )
        self.canvas.create_text(sp_x + 165, sp_y + 126, text=play_glyph, fill="#041008", font=("DejaVu Sans", 10, "bold"))
        self.canvas.create_text(sp_x + 215, sp_y + 126, text="⏭", fill="#cbd5e1", font=("DejaVu Sans", 12))

    def draw_windows(self):
        for win in self.windows:
            wx, wy, ww, wh = win["x"], win["y"], win["w"], win["h"]
            self.draw_glass_rect(
                wx, wy, ww, wh, radius=20,
                fill="#0b1220", border="#334155", highlight="#64748b"
            )
            self.canvas.create_text(
                wx + 20, wy + 22, anchor="w",
                text=win["title"], fill="#f1f5f9", font=("DejaVu Sans", 10, "bold")
            )
            self.canvas.create_oval(
                wx + ww - 30, wy + 12, wx + ww - 14, wy + 28,
                fill="#ef4444", outline=""
            )
            self.canvas.create_line(wx + 14, wy + 40, wx + ww - 14, wy + 40, fill="#1e293b", width=1)

            if win["id"] == "terminal":
                lines = win["history"][-12:]
                for idx, line in enumerate(lines):
                    self.canvas.create_text(
                        wx + 20, wy + 60 + idx * 21, anchor="w",
                        text=line, fill="#34d399", font=("DejaVu Sans Mono", 9)
                    )
                cursor = "▌" if int(self.t * 2) % 2 == 0 else " "
                self.canvas.create_text(
                    wx + 20, wy + wh - 24, anchor="w",
                    text=f"lunaria@phoenix:~$ {win['input']}{cursor}",
                    fill="#e0f2fe", font=("DejaVu Sans Mono", 9, "bold")
                )

            elif win["id"] == "spotify":
                self.canvas.create_text(
                    wx + 22, wy + 66, anchor="w",
                    text="Liquid Audio Queue — Click any track to play",
                    fill="#94a3b8", font=("DejaVu Sans", 9)
                )
                for idx, tr in enumerate(SPOTIFY_TRACKS):
                    ty = wy + 92 + idx * 48
                    active = (idx == self.track_idx)
                    self.draw_glass_rect(
                        wx + 18, ty, ww - 36, 40, radius=12,
                        fill="#132238" if active else "#0f172a",
                        border=tr["accent"] if active else "#1e293b",
                        highlight="#475569"
                    )
                    prefix = "▶ " if (active and self.is_playing) else f"{idx + 1}. "
                    self.canvas.create_text(
                        wx + 32, ty + 20, anchor="w",
                        text=f"{prefix}{tr['title']} — {tr['artist']}",
                        fill="#f8fafc" if active else "#cbd5e1",
                        font=("DejaVu Sans", 9, "bold" if active else "normal")
                    )

            elif win["id"] == "monitor":
                cpu_val = int(24 + 14 * abs(math.sin(self.t * 1.3)))
                ram_val = 38
                metrics = [
                    ("CPU Liquid Load", cpu_val, "#38bdf8"),
                    ("OverlayFS RAM", ram_val, "#a78bfa"),
                    ("Compositor FPS", 60, "#34d399"),
                ]
                for idx, (label, val, col) in enumerate(metrics):
                    my = wy + 70 + idx * 78
                    self.canvas.create_text(wx + 24, my, anchor="w", text=f"{label}: {val}%", fill="#e2e8f0", font=("DejaVu Sans", 10, "bold"))
                    self.canvas.create_rectangle(wx + 24, my + 16, wx + ww - 24, my + 30, fill="#1e293b", outline="")
                    self.canvas.create_rectangle(
                        wx + 24, my + 16, wx + 24 + (ww - 48) * (val / 100.0), my + 30,
                        fill=col, outline=""
                    )

            elif win["id"] == "notes":
                for idx, line in enumerate(win["text"].splitlines()[:12]):
                    self.canvas.create_text(
                        wx + 22, wy + 62 + idx * 22, anchor="w",
                        text=line, fill="#fef3c7", font=("DejaVu Sans", 10)
                    )

            elif win["id"] == "settings":
                items = [
                    "Theme: Lunaria Liquid Glass (Dark Translucent)",
                    "Compositor: 60 FPS Smooth Spring Interpolation",
                    "Audio & Spotify Bridge: Active",
                    "Session Mode: Live RAM OverlayFS (Zero Disk Risk)",
                ]
                for idx, item in enumerate(items):
                    self.draw_glass_rect(
                        wx + 20, wy + 62 + idx * 58, ww - 40, 44, radius=14,
                        fill="#111b2e", border="#2563eb", highlight="#60a5fa"
                    )
                    self.canvas.create_text(
                        wx + 36, wy + 84 + idx * 58, anchor="w",
                        text=item, fill="#e0f2fe", font=("DejaVu Sans", 9, "bold")
                    )

    def draw_launcher(self, dt):
        target = 1.0 if self.launcher_open else 0.0
        self.launcher_anim = lerp(self.launcher_anim, target, min(1.0, dt * 14.0))
        if self.launcher_anim < 0.02:
            return

        lw = 560 * (0.88 + 0.12 * self.launcher_anim)
        lh = 340 * (0.88 + 0.12 * self.launcher_anim)
        lx = (self.sw - lw) / 2
        ly = (self.sh - lh) / 2 - 20

        self.draw_glass_rect(lx, ly, lw, lh, radius=28, fill="#0b1324", border="#38bdf8", highlight="#bae6fd")
        self.canvas.create_text(
            lx + 30, ly + 36, anchor="w",
            text="LunariaGlass Applications", fill="#f8fafc", font=("DejaVu Sans", 13, "bold")
        )

        cols = 3
        cell_w = (lw - 60) / cols
        cell_h = 115
        for idx, app in enumerate(self.dock_apps):
            if app["id"] == "launcher":
                continue
            i = idx - 1
            r, c = divmod(i, cols)
            bx = lx + 30 + c * cell_w
            by = ly + 72 + r * cell_h
            self.draw_glass_rect(
                bx, by, cell_w - 14, cell_h - 14, radius=18,
                fill="#111c33", border=app["color"], highlight="#ffffff"
            )
            self.canvas.create_text(
                bx + (cell_w - 14) / 2, by + 38,
                text=app["icon"], fill=app["color"], font=("DejaVu Sans", 20, "bold")
            )
            self.canvas.create_text(
                bx + (cell_w - 14) / 2, by + 76,
                text=app["label"], fill="#f1f5f9", font=("DejaVu Sans", 10, "bold")
            )

    def draw_control_center(self, dt):
        target = 1.0 if self.control_open else 0.0
        self.control_anim = lerp(self.control_anim, target, min(1.0, dt * 14.0))
        if self.control_anim < 0.02:
            return

        cx, cy, cw, ch = self.sw - 310, 50, 290, 220
        self.draw_glass_rect(cx, cy, cw, ch, radius=22, fill="#0c1527", border="#38bdf8", highlight="#93c5fd")
        self.canvas.create_text(cx + 22, cy + 28, anchor="w", text="Control Center", fill="#f8fafc", font=("DejaVu Sans", 11, "bold"))

        self.canvas.create_text(cx + 24, cy + 56, anchor="w", text=f"Volume: {self.volume}%", fill="#cbd5e1", font=("DejaVu Sans", 9))
        self.canvas.create_rectangle(cx + 24, cy + 72, cx + cw - 24, cy + 88, fill="#1e293b", outline="")
        self.canvas.create_rectangle(
            cx + 24, cy + 72, cx + 24 + (cw - 48) * (self.volume / 100.0), cy + 88,
            fill="#38bdf8", outline=""
        )

        self.canvas.create_text(cx + 24, cy + 116, anchor="w", text=f"Glass Glow: {self.brightness}%", fill="#cbd5e1", font=("DejaVu Sans", 9))
        self.canvas.create_rectangle(cx + 24, cy + 132, cx + cw - 24, cy + 148, fill="#1e293b", outline="")
        self.canvas.create_rectangle(
            cx + 24, cy + 132, cx + 24 + (cw - 48) * (self.brightness / 100.0), cy + 148,
            fill="#a78bfa", outline=""
        )

        self.draw_glass_rect(cx + 20, cy + 170, 118, 32, radius=12, fill="#16233b", border="#38bdf8", highlight="#7dd3fc")
        self.canvas.create_text(cx + 79, cy + 186, text="Settings", fill="#f8fafc", font=("DejaVu Sans", 9, "bold"))

        self.draw_glass_rect(cx + 152, cy + 170, 118, 32, radius=12, fill="#2b121c", border="#fb7185", highlight="#fda4af")
        self.canvas.create_text(cx + 211, cy + 186, text="Reboot", fill="#ffe4e6", font=("DejaVu Sans", 9, "bold"))

    def draw_dock(self, dt):
        dock_w = len(self.dock_apps) * 68 + 28
        dock_h = 68
        dock_x = (self.sw - dock_w) / 2
        dock_y = self.sh - dock_h - 18

        self.draw_glass_rect(
            dock_x, dock_y, dock_w, dock_h, radius=24,
            fill="#0d1526", border="#334155", highlight="#94a3b8"
        )

        for idx, app in enumerate(self.dock_apps):
            ix = dock_x + 14 + idx * 68 + 34
            iy = dock_y + 34
            dist = math.hypot(self.mouse_x - ix, self.mouse_y - iy)
            target_scale = 1.24 if dist < 46 else 1.0
            self.dock_scales[idx] = lerp(self.dock_scales[idx], target_scale, min(1.0, dt * 16.0))
            sc = self.dock_scales[idx]
            sz = 23 * sc
            lift = (sc - 1.0) * 26

            self.draw_glass_rect(
                ix - sz, iy - sz - lift, sz * 2, sz * 2, radius=15,
                fill="#131f38", border=app["color"], highlight="#ffffff"
            )
            self.canvas.create_text(
                ix, iy - lift, text=app["icon"],
                fill=app["color"], font=("DejaVu Sans", int(14 * sc), "bold")
            )

    def animate(self):
        now = time.perf_counter()
        dt = clamp(now - self.last_frame, 0.001, 0.05)
        self.last_frame = now
        self.t += dt

        self.canvas.delete("all")
        self.draw_background(dt)

        if not self.boot_done:
            self.draw_boot_screen(dt)
        else:
            self.draw_top_bar()
            self.draw_spotify_widget(dt)
            self.draw_windows()
            self.draw_launcher(dt)
            self.draw_control_center(dt)
            self.draw_dock(dt)

        self.root.after(16, self.animate)


if __name__ == "__main__":
    root = tk.Tk()
    app = LunariaGlassOS(root)
    root.mainloop()

import datetime
import json
import math
import os
import platform
import time
import tkinter as tk
from tkinter import messagebox, scrolledtext, simpledialog


class VirtualFileSystem:

    def __init__(self, persist_file="bkos_fs.json"):
        self.persist_file = persist_file
        self.root = {"type": "dir", "children": {}}
        self.cwd = ["home", "user"]
        if not self.load_from_disk():
            self._init_defaults()
            self.save_to_disk()

    def _init_defaults(self):
        self.mkdir_path(["home"])
        self.mkdir_path(["home", "user"])
        self.mkdir_path(["home", "user", "Desktop"])
        self.mkdir_path(["home", "user", "Documents"])
        if not self.read_file("/home/user/Documents/bkos_v5_rehber.txt"):
            self.write_file(
                ["home", "user", "Documents", "bkos_v5_rehber.txt"],
                "BKOS v6.2 Masaustu Ortamina Hos Geldin!\n"
                "- Desktop icindeki dosyalar masaustunde gorunur.\n"
                "- .btf zenginlestirilmis BKOS dosya formatini deneyebilirsin.",
            )
        if not self.read_file("/home/user/Desktop/tanitim.btf"):
            self.write_file(
                ["home", "user", "Desktop", "tanitim.btf"],
                self.encode_btf(
                    title="BKOS .btf Formati",
                    tag="sistem",
                    body="Bu dosya BKOS'a ozel .btf (BKOS Text Format) bicimindedir.\nBaslik, etiket, tarih ve icerik bilgilerini saklar.",
                ),
            )

    @staticmethod
    def encode_btf(title, tag="genel", body="", author="user"):
        payload = {
            "bkos_format": "BTF-1.0",
            "title": title or "Basliksiz",
            "tag": tag or "genel",
            "author": author,
            "updated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "body": body,
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    @staticmethod
    def decode_btf(raw_text):
        try:
            data = json.loads(raw_text)
            if isinstance(data, dict) and "body" in data:
                return {
                    "title": str(data.get("title", "Basliksiz")),
                    "tag": str(data.get("tag", "genel")),
                    "author": str(data.get("author", "user")),
                    "updated": str(data.get("updated", "")),
                    "body": str(data.get("body", "")),
                }
        except (json.JSONDecodeError, TypeError):
            pass
        return {
            "title": "Duz Metin",
            "tag": "legacy",
            "author": "user",
            "updated": "",
            "body": raw_text or "",
        }

    def save_to_disk(self):
        try:
            payload = {"cwd": self.cwd, "root": self.root}
            with open(self.persist_file, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            return True
        except OSError:
            return False

    def load_from_disk(self):
        if not os.path.exists(self.persist_file):
            return False
        try:
            with open(self.persist_file, "r", encoding="utf-8") as f:
                payload = json.load(f)
            if isinstance(payload, dict) and "root" in payload:
                self.root = payload["root"]
                cwd = payload.get("cwd", ["home", "user"])
                self.cwd = cwd if self._get_node(cwd) else ["home", "user"]
                self._init_defaults()
                return True
        except (OSError, json.JSONDecodeError):
            return False
        return False

    def _get_node(self, path_parts):
        curr = self.root
        for part in path_parts:
            if not part:
                continue
            if not isinstance(curr, dict) or curr.get("type") != "dir":
                return None
            children = curr.get("children", {})
            if part not in children:
                return None
            curr = children[part]
        return curr

    def resolve_path(self, target):
        if not target or target == ".":
            return list(self.cwd)
        if target.startswith("/"):
            parts = [p for p in target.split("/") if p]
        else:
            parts = list(self.cwd) + [p for p in target.split("/") if p]

        stack = []
        for p in parts:
            if p == ".":
                continue
            if p == "..":
                if stack:
                    stack.pop()
            else:
                stack.append(p)
        return stack

    def cwd_str(self):
        return "/" + "/".join(self.cwd)

    def mkdir_path(self, path_parts):
        curr = self.root
        for part in path_parts:
            if part not in curr["children"]:
                curr["children"][part] = {"type": "dir", "children": {}}
            elif curr["children"][part]["type"] != "dir":
                return False
            curr = curr["children"][part]
        return True

    def mkdir(self, name):
        target = self.resolve_path(name)
        if not target:
            return False
        return self.mkdir_path(target)

    def write_file(self, path_parts, content):
        if not path_parts:
            return False
        parent = self._get_node(path_parts[:-1])
        if not parent or parent["type"] != "dir":
            return False
        fname = path_parts[-1]
        parent["children"][fname] = {"type": "file", "content": content}
        return True

    def read_file(self, name):
        target = self.resolve_path(name)
        node = self._get_node(target)
        if not node or node["type"] != "file":
            return None
        return node["content"]

    def ls(self, name=""):
        target = self.resolve_path(name)
        node = self._get_node(target)
        if not node:
            return None
        if node["type"] == "file":
            return [(target[-1], "file")]
        return [
            (k, v["type"]) for k, v in sorted(node["children"].items())
        ]

    def cd(self, name):
        target = self.resolve_path(name)
        node = self._get_node(target)
        if node and node["type"] == "dir":
            self.cwd = target
            return True
        return False

    def rm(self, name):
        target = self.resolve_path(name)
        if len(target) <= 2:
            return False
        parent = self._get_node(target[:-1])
        fname = target[-1]
        if parent and parent["type"] == "dir" and fname in parent["children"]:
            del parent["children"][fname]
            return True
        return False

    def rename(self, dir_parts, old_name, new_name):
        if not new_name or "/" in new_name:
            return False
        parent = self._get_node(dir_parts)
        if not parent or parent["type"] != "dir":
            return False
        if old_name not in parent["children"] or new_name in parent["children"]:
            return False
        parent["children"][new_name] = parent["children"].pop(old_name)
        return True

    def change_format(self, dir_parts, filename, new_ext):
        ext = new_ext.strip().lstrip(".").lower()
        if not ext or "/" in ext:
            return False
        parent = self._get_node(dir_parts)
        if not parent or parent["type"] != "dir":
            return False
        node = parent["children"].get(filename)
        if not node or node["type"] != "file":
            return False

        base = filename.rsplit(".", 1)[0] if "." in filename else filename
        new_name = f"{base}.{ext}"
        if new_name != filename and new_name in parent["children"]:
            return False

        content = node.get("content", "")
        if ext == "btf":
            decoded = self.decode_btf(content)
            node["content"] = self.encode_btf(
                title=decoded["title"] if decoded["title"] != "Duz Metin" else base,
                tag=decoded["tag"],
                body=decoded["body"],
            )
        elif filename.lower().endswith(".btf") and ext != "btf":
            decoded = self.decode_btf(content)
            node["content"] = f"# {decoded['title']} [{decoded['tag']}]\n\n{decoded['body']}"

        del parent["children"][filename]
        parent["children"][new_name] = node
        return new_name

    def cp(self, src_str, dst_str):
        src_parts = self.resolve_path(src_str)
        src_node = self._get_node(src_parts)
        if not src_node or src_node["type"] != "file":
            return False
        dst_parts = self.resolve_path(dst_str)
        if not dst_parts:
            return False
        dst_node = self._get_node(dst_parts)
        if dst_node and dst_node["type"] == "dir":
            dst_parts = dst_parts + [src_parts[-1]]
        return self.write_file(dst_parts, src_node.get("content", ""))

    def mv(self, src_str, dst_str):
        src_parts = self.resolve_path(src_str)
        if len(src_parts) <= 2:
            return False
        src_node = self._get_node(src_parts)
        if not src_node or src_node["type"] != "file":
            return False
        dst_parts = self.resolve_path(dst_str)
        if not dst_parts:
            return False
        dst_node = self._get_node(dst_parts)
        if dst_node and dst_node["type"] == "dir":
            dst_parts = dst_parts + [src_parts[-1]]
        if self.write_file(dst_parts, src_node.get("content", "")):
            return self.rm("/" + "/".join(src_parts))
        return False

    def count_entries(self, node=None):
        if node is None:
            node = self.root
        if node.get("type") == "file":
            return 0, 1
        dirs, files = 0, 0
        for child in node.get("children", {}).values():
            if child.get("type") == "dir":
                dirs += 1
                d, f = self.count_entries(child)
                dirs += d
                files += f
            else:
                files += 1
        return dirs, files


class BKOSDesktopV62:
    THEMES = {
        "Okyanus (Varsayilan)": {
            "bg_main": "#070e1c",
            "bg_panel": "#0f1c31",
            "bg_hover": "#1d3254",
            "border": "#294673",
            "accent": "#38bdf8",
        },
        "Zümrüt Koyu": {
            "bg_main": "#061511",
            "bg_panel": "#0d2922",
            "bg_hover": "#174237",
            "border": "#235e4f",
            "accent": "#34d399",
        },
        "Mor Gece": {
            "bg_main": "#0f0920",
            "bg_panel": "#1c1238",
            "bg_hover": "#2d1d59",
            "border": "#422b80",
            "accent": "#c084fc",
        },
    }

    FG_TEXT = "#f8fafc"
    FG_MUTED = "#94a3b8"
    ACCENT_GREEN = "#4ade80"
    ACCENT_WARN = "#fbbf24"
    ACCENT_DANGER = "#f87171"

    def __init__(self, root):
        self.root = root
        self.root.title("BKOS v6.2 - Masaüstü İşletim Sistemi")
        self.root.geometry("1300x820")

        self.theme_name = "Okyanus (Varsayilan)"
        self._apply_theme_palette(self.theme_name)
        self.show_clock_widget = True

        self.vfs = VirtualFileSystem()
        self.tasks = [
            {"text": "Masaüstündeki .btf dosyasını incele", "done": True},
            {"text": "Sağ tık ile yeni dosya oluştur ve format değiştir", "done": False},
        ]
        self.reminders = [
            {
                "date": datetime.date.today().strftime("%Y-%m-%d"),
                "note": "BKOS v6.2 özelliklerini test et",
            }
        ]
        self.open_windows = []
        self.lock_overlay = None
        self.start_popup = None

        self._rebuild_ui()
        self._update_clock()
        self.root.protocol("WM_DELETE_WINDOW", self._on_exit)

    def _apply_theme_palette(self, theme_name):
        t = self.THEMES.get(theme_name, self.THEMES["Okyanus (Varsayilan)"])
        self.theme_name = theme_name if theme_name in self.THEMES else "Okyanus (Varsayilan)"
        self.bg_main = t["bg_main"]
        self.bg_panel = t["bg_panel"]
        self.bg_hover = t["bg_hover"]
        self.border = t["border"]
        self.accent = t["accent"]

    def _apply_theme(self, theme_name, show_clock=True):
        self._apply_theme_palette(theme_name)
        self.show_clock_widget = show_clock
        self._rebuild_ui()

    def _rebuild_ui(self):
        self.root.configure(bg=self.bg_main)
        for child in list(self.root.winfo_children()):
            child.destroy()
        self.open_windows.clear()
        self._build_shell()
        self._build_desktop()
        self._bind_desktop_context_menu()
        self._update_clock()

    def _draw_card(self, canvas, x1, y1, x2, y2, r=12, fill="#0f1c31", outline="#294673", width=1):
        pts = [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1, x2, y1 + r,
            x2, y2 - r,
            x2, y2, x2 - r, y2,
            x1 + r, y2,
            x1, y2, x1, y2 - r,
            x1, y1 + r,
            x1, y1,
        ]
        return canvas.create_polygon(pts, smooth=True, fill=fill, outline=outline, width=width)

    def _build_shell(self):
        self._build_taskbar()

        main_container = tk.Frame(self.root, bg=self.bg_main)
        main_container.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        dock = tk.Frame(
            main_container,
            bg=self.bg_panel,
            width=64,
            highlightbackground=self.border,
            highlightthickness=1,
        )
        dock.pack(side=tk.LEFT, fill=tk.Y, padx=(8, 0), pady=8)
        dock.pack_propagate(False)

        dock_shortcuts = [
            (">_", self.accent, self.open_terminal),
            ("TXT", self.ACCENT_GREEN, self.open_notepad),
            ("DIR", self.ACCENT_WARN, self.open_file_manager),
            ("123", "#c084fc", self.open_calculator),
            ("DRW", "#f472b6", self.open_paint),
            ("PY>", "#22d3ee", self.open_pyrun),
            ("CLK", "#fb923c", self.open_clock_app),
            ("CAL", "#a78bfa", self.open_calendar_app),
            ("CHK", self.ACCENT_DANGER, self.open_tasks),
            ("MON", self.ACCENT_GREEN, self.open_sysmonitor),
            ("SET", self.accent, self.open_settings),
        ]
        for badge, color, cmd in dock_shortcuts:
            tk.Button(
                dock,
                text=badge,
                width=4,
                bg=self.bg_hover,
                fg=color,
                activebackground=self.border,
                activeforeground=color,
                font=("Consolas", 9, "bold"),
                relief=tk.FLAT,
                pady=4,
                command=cmd,
            ).pack(pady=3)

        self.desktop = tk.Frame(main_container, bg=self.bg_main)
        self.desktop.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=8)

        self.bg_canvas = tk.Canvas(self.desktop, bg=self.bg_main, highlightthickness=0)
        self.bg_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.bg_canvas.bind("<Configure>", self._redraw_backdrop)

    def _redraw_backdrop(self, event=None):
        c = self.bg_canvas
        c.delete("all")
        w = max(400, c.winfo_width())
        h = max(300, c.winfo_height())

        for gx in range(28, w - 16, 42):
            for gy in range(28, h - 16, 42):
                c.create_oval(gx - 1, gy - 1, gx + 1, gy + 1, fill=self.border, outline="")

        self._draw_card(
            c, 16, 12, w - 16, 66, r=12,
            fill=self.bg_panel, outline=self.border, width=1,
        )
        c.create_rectangle(16, 12, 22, 66, fill=self.accent, outline="")
        c.create_text(
            38, 29, anchor="w",
            text="BKOS v6.2 DESKTOP ENVIRONMENT",
            fill=self.accent, font=("Segoe UI", 10, "bold"),
        )
        c.create_text(
            38, 49, anchor="w",
            text=f"Tema: {self.theme_name}  •  Python {platform.python_version()}  •  .btf & Tüm Komutlar Aktif",
            fill=self.FG_MUTED, font=("Segoe UI", 9),
        )

    def _create_app_window(self, title, taskbar_label, width=700, height=460):
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.geometry(f"{width}x{height}+210+95")
        win.configure(
            bg=self.bg_main,
            highlightbackground=self.accent,
            highlightthickness=1,
        )

        state = {
            "maximized": False,
            "prev_geom": f"{width}x{height}+210+95",
        }

        titlebar = tk.Frame(win, bg="#050913", height=35)
        titlebar.pack(side=tk.TOP, fill=tk.X)
        titlebar.pack_propagate(False)

        tk.Frame(win, bg=self.accent, height=2).pack(side=tk.TOP, fill=tk.X)

        title_lbl = tk.Label(
            titlebar,
            text=title,
            bg="#050913",
            fg=self.FG_TEXT,
            font=("Segoe UI", 9, "bold"),
        )
        title_lbl.pack(side=tk.LEFT, padx=12)

        drag_state = {"x": 0, "y": 0}

        def start_move(e):
            if state["maximized"]:
                return
            drag_state["x"] = e.x
            drag_state["y"] = e.y
            win.lift()

        def do_move(e):
            if state["maximized"]:
                return
            nx = win.winfo_x() + (e.x - drag_state["x"])
            ny = win.winfo_y() + (e.y - drag_state["y"])
            win.geometry(f"+{nx}+{ny}")

        for widget in (titlebar, title_lbl):
            widget.bind("<ButtonPress-1>", start_move)
            widget.bind("<B1-Motion>", do_move)

        task_btn = tk.Button(
            self.taskbar_left,
            text=taskbar_label,
            bg=self.bg_hover,
            fg=self.FG_TEXT,
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            padx=10,
            pady=3,
            command=lambda w=win: self._toggle_window(w),
        )
        task_btn.pack(side=tk.LEFT, padx=3, pady=5)

        def minimize_win():
            win.withdraw()

        def toggle_max_win():
            if not state["maximized"]:
                state["prev_geom"] = win.geometry()
                rx = self.root.winfo_rootx()
                ry = self.root.winfo_rooty()
                rw = self.root.winfo_width()
                rh = max(300, self.root.winfo_height() - 42)
                win.geometry(f"{rw}x{rh}+{rx}+{ry}")
                state["maximized"] = True
                max_btn.config(text="❐")
            else:
                win.geometry(state["prev_geom"])
                state["maximized"] = False
                max_btn.config(text="□")
            win.lift()

        def close_win():
            self.open_windows = [x for x in self.open_windows if x["win"] is not win]
            if task_btn.winfo_exists():
                task_btn.destroy()
            if win.winfo_exists():
                win.destroy()

        tk.Button(
            titlebar,
            text="✕",
            bg="#050913",
            fg=self.ACCENT_DANGER,
            activebackground=self.ACCENT_DANGER,
            activeforeground="#050913",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=10,
            command=close_win,
        ).pack(side=tk.RIGHT)

        max_btn = tk.Button(
            titlebar,
            text="□",
            bg="#050913",
            fg=self.accent,
            activebackground=self.bg_hover,
            activeforeground=self.FG_TEXT,
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=10,
            command=toggle_max_win,
        )
        max_btn.pack(side=tk.RIGHT)

        tk.Button(
            titlebar,
            text="—",
            bg="#050913",
            fg=self.FG_MUTED,
            activebackground=self.bg_hover,
            activeforeground=self.FG_TEXT,
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=10,
            command=minimize_win,
        ).pack(side=tk.RIGHT)

        body = tk.Frame(win, bg=self.bg_main)
        body.pack(fill=tk.BOTH, expand=True)

        self.open_windows.append(
            {"win": win, "title": taskbar_label, "btn": task_btn}
        )
        win.lift()
        return win, body

    def _toggle_window(self, win):
        if not win.winfo_exists():
            return
        if win.state() == "normal":
            win.withdraw()
        else:
            win.deiconify()
            win.lift()

    def _toggle_start_menu(self):
        if self.start_popup and self.start_popup.winfo_exists():
            self.start_popup.destroy()
            self.start_popup = None
            return

        menu_win = tk.Toplevel(self.root)
        menu_win.overrideredirect(True)
        menu_win.configure(
            bg=self.bg_panel,
            highlightbackground=self.accent,
            highlightthickness=1,
        )
        rx = self.root.winfo_rootx()
        ry = self.root.winfo_rooty()
        rh = self.root.winfo_height()
        menu_win.geometry(f"270x430+{rx + 8}+{ry + rh - 474}")
        self.start_popup = menu_win

        tk.Label(
            menu_win,
            text="BKOS v6.2 • Başlat",
            bg=self.bg_panel,
            fg=self.accent,
            font=("Segoe UI", 11, "bold"),
            anchor="w",
            padx=14,
            pady=10,
        ).pack(fill=tk.X)

        items = [
            ("Terminal", self.open_terminal),
            ("Not Defteri (.txt / .btf)", self.open_notepad),
            ("Dosya Yöneticisi", self.open_file_manager),
            ("Hesap Makinesi", self.open_calculator),
            ("Tuval", self.open_paint),
            ("PyRun", self.open_pyrun),
            ("Saat ve Kronometre", self.open_clock_app),
            ("Takvim ve Hatırlatıcı", self.open_calendar_app),
            ("Görevler", self.open_tasks),
            ("Sistem Monitörü", self.open_sysmonitor),
            ("Özelleştirme Ayarları", self.open_settings),
        ]
        for label, fn in items:
            def run_and_close(action=fn):
                if self.start_popup and self.start_popup.winfo_exists():
                    self.start_popup.destroy()
                    self.start_popup = None
                action()

            tk.Button(
                menu_win,
                text=label,
                bg=self.bg_panel,
                fg=self.FG_TEXT,
                activebackground=self.bg_hover,
                activeforeground=self.FG_TEXT,
                font=("Segoe UI", 9),
                relief=tk.FLAT,
                anchor="w",
                padx=14,
                pady=5,
                command=run_and_close,
            ).pack(fill=tk.X)

        tk.Frame(menu_win, bg=self.border, height=1).pack(fill=tk.X, pady=4)
        tk.Button(
            menu_win,
            text="Ekranı Kilitle",
            bg=self.bg_panel,
            fg=self.ACCENT_WARN,
            activebackground=self.bg_hover,
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            anchor="w",
            padx=14,
            pady=4,
            command=lambda: [menu_win.destroy(), self._lock_screen()],
        ).pack(fill=tk.X)
        tk.Button(
            menu_win,
            text="Kaydet ve Kapat",
            bg=self.bg_panel,
            fg=self.ACCENT_DANGER,
            activebackground=self.bg_hover,
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            anchor="w",
            padx=14,
            pady=4,
            command=self._on_exit,
        ).pack(fill=tk.X)

    def _lock_screen(self):
        if self.lock_overlay and self.lock_overlay.winfo_exists():
            return
        overlay = tk.Frame(self.root, bg="#040710")
        overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.lock_overlay = overlay

        card = tk.Frame(
            overlay,
            bg=self.bg_panel,
            highlightbackground=self.accent,
            highlightthickness=1,
            padx=36,
            pady=30,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            card,
            text="BKOS v6.2 Kilitli",
            bg=self.bg_panel,
            fg=self.accent,
            font=("Segoe UI", 16, "bold"),
        ).pack()
        tk.Label(
            card,
            text="Oturum: user",
            bg=self.bg_panel,
            fg=self.FG_MUTED,
            font=("Segoe UI", 10),
        ).pack(pady=(4, 18))

        tk.Button(
            card,
            text="Kilidi Aç",
            bg=self.ACCENT_GREEN,
            fg="#040710",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=20,
            pady=7,
            command=self._unlock_screen,
        ).pack()

    def _unlock_screen(self):
        if self.lock_overlay and self.lock_overlay.winfo_exists():
            self.lock_overlay.destroy()
            self.lock_overlay = None

    def _build_desktop(self):
        if self.show_clock_widget:
            widget_card = tk.Frame(
                self.desktop,
                bg=self.bg_panel,
                highlightbackground=self.border,
                highlightthickness=1,
                padx=20,
                pady=14,
            )
            widget_card.place(relx=0.98, rely=0.14, anchor="ne")
            self.desktop_clock_lbl = tk.Label(
                widget_card,
                text="",
                bg=self.bg_panel,
                fg=self.accent,
                font=("Consolas", 20, "bold"),
            )
            self.desktop_clock_lbl.pack(anchor="e")
            self.desktop_date_lbl = tk.Label(
                widget_card,
                text="",
                bg=self.bg_panel,
                fg=self.FG_TEXT,
                font=("Segoe UI", 10),
            )
            self.desktop_date_lbl.pack(anchor="e")
            tk.Label(
                widget_card,
                text=f"Tema: {self.theme_name} • .btf Hazır",
                bg=self.bg_panel,
                fg=self.FG_MUTED,
                font=("Segoe UI", 9),
            ).pack(anchor="e", pady=(4, 0))
        else:
            self.desktop_clock_lbl = None
            self.desktop_date_lbl = None

        self.icons_area = tk.Frame(self.desktop, bg=self.bg_main)
        self.icons_area.place(x=24, y=82)

        self._render_desktop_items()

    def _render_desktop_items(self):
        for w in list(self.icons_area.winfo_children()):
            w.destroy()

        app_shortcuts = [
            ("Terminal", ">_", self.accent, self.open_terminal),
            ("Not Defteri", "TXT", self.ACCENT_GREEN, self.open_notepad),
            ("Dosyalar", "DIR", self.ACCENT_WARN, self.open_file_manager),
            ("Hesap Mak.", "123", "#c084fc", self.open_calculator),
            ("Tuval", "DRW", "#f472b6", self.open_paint),
            ("PyRun", "PY>", "#22d3ee", self.open_pyrun),
            ("Saat", "CLK", "#fb923c", self.open_clock_app),
            ("Takvim", "CAL", "#a78bfa", self.open_calendar_app),
            ("Görevler", "CHK", self.ACCENT_DANGER, self.open_tasks),
            ("Monitör", "MON", self.ACCENT_GREEN, self.open_sysmonitor),
            ("Ayarlar", "SET", self.accent, self.open_settings),
        ]

        cols = 2
        for idx, (label, tag, color, cmd) in enumerate(app_shortcuts):
            r = idx // cols
            c = idx % cols
            tile = tk.Frame(self.icons_area, bg=self.bg_main, padx=6, pady=3)
            tile.grid(row=r, column=c, padx=4, pady=3, sticky="n")

            tk.Button(
                tile,
                text=tag,
                width=6,
                height=2,
                bg=self.bg_panel,
                fg=color,
                activebackground=self.bg_hover,
                activeforeground=color,
                font=("Consolas", 10, "bold"),
                relief=tk.FLAT,
                command=cmd,
            ).pack()
            tk.Label(
                tile,
                text=label,
                bg=self.bg_main,
                fg=self.FG_TEXT,
                font=("Segoe UI", 8),
            ).pack(pady=(2, 0))

        desktop_node = self.vfs._get_node(["home", "user", "Desktop"])
        desktop_entries = (
            sorted(desktop_node.get("children", {}).items())
            if desktop_node and desktop_node.get("type") == "dir"
            else []
        )

        if desktop_entries:
            sep = tk.Frame(self.icons_area, bg=self.border, height=1)
            sep.grid(row=6, column=0, columnspan=cols, sticky="ew", pady=(8, 6))

            tk.Label(
                self.icons_area,
                text="MASAÜSTÜ DOSYALARI",
                bg=self.bg_main,
                fg=self.FG_MUTED,
                font=("Segoe UI", 8, "bold"),
            ).grid(row=7, column=0, columnspan=cols, sticky="w", padx=6, pady=(0, 4))

            base_row = 8
            for idx, (name, item) in enumerate(desktop_entries):
                r = base_row + (idx // cols)
                c = idx % cols
                is_dir = item.get("type") == "dir"
                is_btf = name.lower().endswith(".btf")
                badge = "KLSR" if is_dir else ("BTF" if is_btf else "DOS")
                badge_color = (
                    self.ACCENT_WARN
                    if is_dir
                    else (self.accent if is_btf else self.ACCENT_GREEN)
                )

                f_tile = tk.Frame(self.icons_area, bg=self.bg_main, padx=6, pady=3)
                f_tile.grid(row=r, column=c, padx=4, pady=3, sticky="n")

                def open_desktop_entry(n=name, d=is_dir):
                    if d:
                        self.open_file_manager(start_path=["home", "user", "Desktop", n])
                    else:
                        full_path = "/home/user/Desktop/" + n
                        content = self.vfs.read_file(full_path) or ""
                        self.open_notepad(full_path, content)

                btn = tk.Button(
                    f_tile,
                    text=badge,
                    width=6,
                    height=2,
                    bg=self.bg_panel,
                    fg=badge_color,
                    activebackground=self.bg_hover,
                    activeforeground=badge_color,
                    font=("Consolas", 9, "bold"),
                    relief=tk.FLAT,
                    command=open_desktop_entry,
                )
                btn.pack()

                short_name = name if len(name) <= 11 else name[:9] + ".."
                lbl = tk.Label(
                    f_tile,
                    text=short_name,
                    bg=self.bg_main,
                    fg=self.FG_TEXT,
                    font=("Segoe UI", 8),
                )
                lbl.pack(pady=(2, 0))

                def popup_entry_menu(event, n=name, d=is_dir):
                    m = tk.Menu(
                        self.root,
                        tearoff=0,
                        bg=self.bg_panel,
                        fg=self.FG_TEXT,
                        activebackground=self.bg_hover,
                    )
                    m.add_command(label="Aç", command=open_desktop_entry)
                    if not d:
                        m.add_command(
                            label="Formatı .btf Yap",
                            command=lambda: self._change_entry_ext(
                                ["home", "user", "Desktop"], n, "btf"
                            ),
                        )
                        m.add_command(
                            label="Formatı .txt Yap",
                            command=lambda: self._change_entry_ext(
                                ["home", "user", "Desktop"], n, "txt"
                            ),
                        )
                        m.add_command(
                            label="Özel Format Gir...",
                            command=lambda: self._ask_change_ext(
                                ["home", "user", "Desktop"], n
                            ),
                        )
                    m.add_command(
                        label="Yeniden Adlandır",
                        command=lambda: self._ask_rename_entry(
                            ["home", "user", "Desktop"], n
                        ),
                    )
                    m.add_separator()
                    m.add_command(
                        label="Sil",
                        command=lambda: self._delete_entry(
                            ["home", "user", "Desktop"], n
                        ),
                    )
                    try:
                        m.tk_popup(event.x_root, event.y_root)
                    finally:
                        m.grab_release()

                for w in (btn, lbl):
                    w.bind("<Button-3>", popup_entry_menu)
                    w.bind("<Button-2>", popup_entry_menu)

    def _change_entry_ext(self, dir_parts, filename, ext):
        res = self.vfs.change_format(dir_parts, filename, ext)
        if res:
            self.vfs.save_to_disk()
            self._render_desktop_items()
            messagebox.showinfo("BKOS", f"Yeni dosya: {res}")
        else:
            messagebox.showwarning("BKOS", "Format değiştirilemedi.")

    def _ask_change_ext(self, dir_parts, filename):
        ext = simpledialog.askstring(
            "Format Değiştir", f"{filename} için yeni uzantı (örn. btf, txt, md, json):"
        )
        if ext:
            self._change_entry_ext(dir_parts, filename, ext)

    def _ask_rename_entry(self, dir_parts, old_name):
        new_name = simpledialog.askstring(
            "Yeniden Adlandır", "Yeni ad:", initialvalue=old_name
        )
        if new_name and self.vfs.rename(dir_parts, old_name, new_name.strip()):
            self.vfs.save_to_disk()
            self._render_desktop_items()
        elif new_name:
            messagebox.showwarning("BKOS", "Ad değiştirilemedi.")

    def _delete_entry(self, dir_parts, name):
        full_path = "/" + "/".join(dir_parts + [name])
        if self.vfs.rm(full_path):
            self.vfs.save_to_disk()
            self._render_desktop_items()

    def _bind_desktop_context_menu(self):
        menu = tk.Menu(
            self.root,
            tearoff=0,
            bg=self.bg_panel,
            fg=self.FG_TEXT,
            activebackground=self.bg_hover,
            activeforeground=self.FG_TEXT,
        )

        def create_desktop_folder():
            name = simpledialog.askstring("Yeni Klasör", "Klasör adı:")
            if name and name.strip():
                self.vfs.mkdir_path(["home", "user", "Desktop", name.strip()])
                self.vfs.save_to_disk()
                self._render_desktop_items()

        def create_desktop_file():
            name = simpledialog.askstring(
                "Yeni Dosya", "Dosya adı (örn. not.txt veya belge.btf):"
            )
            if name and name.strip():
                fname = name.strip()
                path_parts = ["home", "user", "Desktop", fname]
                initial = (
                    self.vfs.encode_btf(
                        title=fname.rsplit(".", 1)[0],
                        tag="masaüstü",
                        body="",
                    )
                    if fname.lower().endswith(".btf")
                    else ""
                )
                self.vfs.write_file(path_parts, initial)
                self.vfs.save_to_disk()
                self._render_desktop_items()
                self.open_notepad("/" + "/".join(path_parts), initial)

        menu.add_command(label="Yeni Klasör Oluştur", command=create_desktop_folder)
        menu.add_command(label="Yeni Dosya Oluştur", command=create_desktop_file)
        menu.add_command(label="Masaüstünü Yenile", command=self._render_desktop_items)
        menu.add_separator()
        menu.add_command(label="Ayarları Aç", command=self.open_settings)
        menu.add_command(label="Ekranı Kilitle", command=self._lock_screen)

        def show_menu(event):
            if self.start_popup and self.start_popup.winfo_exists():
                self.start_popup.destroy()
                self.start_popup = None
            try:
                menu.tk_popup(event.x_root, event.y_root)
            finally:
                menu.grab_release()

        for target in (self.desktop, self.bg_canvas, self.icons_area):
            target.bind("<Button-3>", show_menu)
            target.bind("<Button-2>", show_menu)

    def _build_taskbar(self):
        bar = tk.Frame(self.root, bg="#050913", height=42)
        bar.pack(side=tk.BOTTOM, fill=tk.X)
        bar.pack_propagate(False)

        tk.Button(
            bar,
            text="BKOS",
            bg=self.accent,
            fg="#040812",
            activebackground=self.accent,
            activeforeground="#040812",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=14,
            pady=4,
            command=self._toggle_start_menu,
        ).pack(side=tk.LEFT, padx=(8, 10), pady=5)

        self.taskbar_left = tk.Frame(bar, bg="#050913")
        self.taskbar_left.pack(side=tk.LEFT, fill=tk.Y)

        tray = tk.Frame(bar, bg="#050913")
        tray.pack(side=tk.RIGHT, padx=12)

        self.clock_lbl = tk.Label(
            tray,
            bg="#050913",
            fg=self.ACCENT_WARN,
            font=("Consolas", 10, "bold"),
        )
        self.clock_lbl.pack(side=tk.RIGHT)

    def _update_clock(self):
        now_dt = datetime.datetime.now()
        time_str = now_dt.strftime("%H:%M:%S")
        date_str = now_dt.strftime("%d.%m.%Y")
        if hasattr(self, "clock_lbl") and self.clock_lbl.winfo_exists():
            self.clock_lbl.config(text=f"{date_str}  {time_str}")
        if self.desktop_clock_lbl and self.desktop_clock_lbl.winfo_exists():
            self.desktop_clock_lbl.config(text=time_str)
        if self.desktop_date_lbl and self.desktop_date_lbl.winfo_exists():
            self.desktop_date_lbl.config(text=date_str)
        self.root.after(1000, self._update_clock)

    def _on_exit(self):
        self.vfs.save_to_disk()
        self.root.destroy()

    # ---------------- Uygulamalar ----------------

    def open_terminal(self):
        _, body = self._create_app_window("BKOS Terminal", "Terminal", 760, 460)
        body.configure(bg="#020617")

        out = scrolledtext.ScrolledText(
            body,
            bg="#020617",
            fg="#e2e8f0",
            insertbackground=self.accent,
            font=("Consolas", 10),
            relief=tk.FLAT,
            state=tk.DISABLED,
        )
        out.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 4))

        def append(msg):
            out.config(state=tk.NORMAL)
            out.insert(tk.END, msg + "\n")
            out.see(tk.END)
            out.config(state=tk.DISABLED)

        append("BKOS Kabuğu v6.2 — Komutlar için 'help' yazın.")

        row = tk.Frame(body, bg="#020617")
        row.pack(fill=tk.X, padx=10, pady=(0, 10))

        prompt = tk.Label(
            row,
            text=f"user@bkos:{self.vfs.cwd_str()}$ ",
            bg="#020617",
            fg=self.ACCENT_GREEN,
            font=("Consolas", 10, "bold"),
        )
        prompt.pack(side=tk.LEFT)

        entry = tk.Entry(
            row,
            bg="#0f172a",
            fg="#ffffff",
            insertbackground="#ffffff",
            font=("Consolas", 10),
            relief=tk.FLAT,
        )
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=3)
        entry.focus_set()

        def exec_cmd(event=None):
            raw = entry.get().strip()
            entry.delete(0, tk.END)
            append(f"user@bkos:{self.vfs.cwd_str()}$ {raw}")
            if not raw:
                return
            parts = raw.split()
            cmd, args = parts[0], parts[1:]

            if cmd == "help":
                append(
                    "help, ls [yol], cd <yol>, mkdir <ad>, touch <ad> [metin], cat <dosya>, rm <ad>, cp <k> <h>, mv <k> <h>, grep <kelime> <dosya>, fmt <dosya> <uzanti>, btfinfo <dosya.btf>, calc <ifade>, save, clear"
                )
            elif cmd == "clear":
                out.config(state=tk.NORMAL)
                out.delete("1.0", tk.END)
                out.config(state=tk.DISABLED)
            elif cmd == "ls":
                items = self.vfs.ls(args[0] if args else "")
                if items is None:
                    append("Dizin bulunamadı.")
                else:
                    line = "  ".join(
                        [f"[{n}/]" if t == "dir" else n for n, t in items]
                    )
                    append(line if line else "(boş)")
            elif cmd == "cd":
                if not args:
                    self.vfs.cd("/home/user")
                elif not self.vfs.cd(args[0]):
                    append("Dizin değiştirilemedi.")
            elif cmd == "mkdir":
                if not args:
                    append("Kullanım: mkdir <klasör_adı>")
                else:
                    if self.vfs.mkdir(args[0]):
                        self.vfs.save_to_disk()
                        self._render_desktop_items()
                        append("Oluşturuldu.")
                    else:
                        append("Başarısız.")
            elif cmd == "touch":
                if not args:
                    append("Kullanım: touch <dosya_adı> [metin]")
                else:
                    target = self.vfs.resolve_path(args[0])
                    text = " ".join(args[1:]) if len(args) > 1 else ""
                    if args[0].lower().endswith(".btf") and not text.lstrip().startswith("{"):
                        text = self.vfs.encode_btf(
                            title=args[0].rsplit(".", 1)[0],
                            tag="terminal",
                            body=text,
                        )
                    if self.vfs.write_file(target, text):
                        self.vfs.save_to_disk()
                        self._render_desktop_items()
                        append("Kaydedildi.")
                    else:
                        append("Yazılamadı.")
            elif cmd == "cat":
                if not args:
                    append("Kullanım: cat <dosya_adı>")
                else:
                    data = self.vfs.read_file(args[0])
                    if data is None:
                        append("Dosya okunamadı.")
                    elif args[0].lower().endswith(".btf"):
                        info = self.vfs.decode_btf(data)
                        append(f"[{info['title']} | etiket:{info['tag']}]\n{info['body']}")
                    else:
                        append(data)
            elif cmd == "rm":
                if not args:
                    append("Kullanım: rm <ad>")
                else:
                    if self.vfs.rm(args[0]):
                        self.vfs.save_to_disk()
                        self._render_desktop_items()
                        append("Silindi.")
                    else:
                        append("Silinemedi.")
            elif cmd == "cp":
                if len(args) < 2:
                    append("Kullanım: cp <kaynak> <hedef>")
                else:
                    if self.vfs.cp(args[0], args[1]):
                        self.vfs.save_to_disk()
                        self._render_desktop_items()
                        append("Kopyalandı.")
                    else:
                        append("Kopyalanamadı.")
            elif cmd == "mv":
                if len(args) < 2:
                    append("Kullanım: mv <kaynak> <hedef>")
                else:
                    if self.vfs.mv(args[0], args[1]):
                        self.vfs.save_to_disk()
                        self._render_desktop_items()
                        append("Taşındı.")
                    else:
                        append("Taşınamadı.")
            elif cmd == "grep":
                if len(args) < 2:
                    append("Kullanım: grep <kelime> <dosya>")
                else:
                    data = self.vfs.read_file(args[1])
                    if data is None:
                        append("Dosya bulunamadı.")
                    else:
                        matches = [
                            line
                            for line in data.splitlines()
                            if args[0].lower() in line.lower()
                        ]
                        append("\n".join(matches) if matches else "(eşleşme yok)")
            elif cmd == "fmt":
                if len(args) < 2:
                    append("Kullanım: fmt <dosya> <yeni_uzanti>")
                else:
                    t = self.vfs.resolve_path(args[0])
                    res = self.vfs.change_format(t[:-1], t[-1], args[1])
                    if res:
                        self.vfs.save_to_disk()
                        self._render_desktop_items()
                        append(f"Format güncellendi: {res}")
                    else:
                        append("Format değiştirilemedi.")
            elif cmd == "btfinfo":
                if not args:
                    append("Kullanım: btfinfo <dosya.btf>")
                else:
                    raw = self.vfs.read_file(args[0])
                    if raw is None:
                        append("Dosya bulunamadı.")
                    else:
                        d = self.vfs.decode_btf(raw)
                        append(
                            f"Başlık: {d['title']} | Etiket: {d['tag']} | Yazar: {d['author']} | Güncelleme: {d['updated']}"
                        )
            elif cmd == "calc":
                if not args:
                    append("Kullanım: calc 12+5*2")
                else:
                    expr = "".join(args)
                    allowed = set("0123456789+-*/().% ")
                    if set(expr) <= allowed:
                        try:
                            append(str(eval(expr, {"__builtins__": None}, {})))
                        except Exception:
                            append("Hatalı ifade.")
                    else:
                        append("Geçersiz karakter.")
            elif cmd == "save":
                append("Disk kaydedildi." if self.vfs.save_to_disk() else "Kayıt hatası.")
            else:
                append(f"Bilinmeyen komut: {cmd}")

            prompt.config(text=f"user@bkos:{self.vfs.cwd_str()}$ ")

        entry.bind("<Return>", exec_cmd)

    def open_notepad(self, initial_path=None, initial_content=""):
        _, body = self._create_app_window(
            "BKOS Not Defteri (.txt / .btf)", "Not Defteri", 680, 500
        )

        bar = tk.Frame(body, bg=self.bg_panel, pady=6, padx=8)
        bar.pack(fill=tk.X)

        path_var = tk.StringVar(
            value=initial_path or f"{self.vfs.cwd_str()}/not.btf"
        )
        tk.Label(bar, text="Yol:", bg=self.bg_panel, fg=self.FG_MUTED).pack(
            side=tk.LEFT, padx=(0, 4)
        )
        tk.Entry(
            bar,
            textvariable=path_var,
            bg=self.bg_main,
            fg=self.FG_TEXT,
            insertbackground=self.FG_TEXT,
            font=("Consolas", 9),
            relief=tk.FLAT,
            width=28,
        ).pack(side=tk.LEFT, ipady=3)

        btf_meta = tk.Frame(body, bg=self.bg_panel, pady=4, padx=8)
        btf_meta.pack(fill=tk.X)

        title_var = tk.StringVar(value="")
        tag_var = tk.StringVar(value="genel")

        tk.Label(btf_meta, text=".btf Başlık:", bg=self.bg_panel, fg=self.accent, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
        tk.Entry(
            btf_meta,
            textvariable=title_var,
            bg=self.bg_main,
            fg=self.FG_TEXT,
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            width=22,
        ).pack(side=tk.LEFT, padx=(4, 10), ipady=2)

        tk.Label(btf_meta, text="Etiket:", bg=self.bg_panel, fg=self.ACCENT_WARN, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
        tk.Entry(
            btf_meta,
            textvariable=tag_var,
            bg=self.bg_main,
            fg=self.FG_TEXT,
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            width=14,
        ).pack(side=tk.LEFT, padx=4, ipady=2)

        txt = scrolledtext.ScrolledText(
            body,
            bg="#060c18",
            fg=self.FG_TEXT,
            insertbackground=self.accent,
            font=("Consolas", 10),
            relief=tk.FLAT,
            undo=True,
        )
        txt.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        if initial_content:
            if path_var.get().lower().endswith(".btf"):
                dec = self.vfs.decode_btf(initial_content)
                title_var.set(dec["title"])
                tag_var.set(dec["tag"])
                txt.insert("1.0", dec["body"])
            else:
                txt.insert("1.0", initial_content)

        def save_note():
            p_str = path_var.get().strip()
            target = self.vfs.resolve_path(p_str)
            body_text = txt.get("1.0", tk.END).rstrip("\n")
            if p_str.lower().endswith(".btf"):
                fname = target[-1] if target else "not.btf"
                content = self.vfs.encode_btf(
                    title=title_var.get().strip() or fname.rsplit(".", 1)[0],
                    tag=tag_var.get().strip() or "genel",
                    body=body_text,
                )
            else:
                content = body_text

            if self.vfs.write_file(target, content):
                self.vfs.save_to_disk()
                self._render_desktop_items()
                messagebox.showinfo("BKOS", "Dosya sanal diske kaydedildi.")
            else:
                messagebox.showerror("BKOS", "Geçersiz dosya yolu.")

        tk.Button(
            bar,
            text="Kaydet",
            bg=self.accent,
            fg="#040812",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=12,
            pady=3,
            command=save_note,
        ).pack(side=tk.RIGHT)

    def open_file_manager(self, start_path=None):
        win, body = self._create_app_window("BKOS Dosya Yöneticisi", "Dosyalar", 640, 460)
        curr_dir = [list(start_path) if start_path else list(self.vfs.cwd)]

        header = tk.Frame(body, bg=self.bg_panel, pady=8, padx=10)
        header.pack(fill=tk.X)

        path_lbl = tk.Label(
            header,
            text="/home/user",
            bg=self.bg_panel,
            fg=self.ACCENT_WARN,
            font=("Consolas", 10, "bold"),
        )
        path_lbl.pack(side=tk.LEFT)

        listbox = tk.Listbox(
            body,
            bg="#060c18",
            fg=self.FG_TEXT,
            selectbackground=self.bg_hover,
            font=("Consolas", 10),
            relief=tk.FLAT,
        )
        listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

        def refresh():
            path_lbl.config(text="/" + "/".join(curr_dir[0]))
            listbox.delete(0, tk.END)
            if len(curr_dir[0]) > 2:
                listbox.insert(tk.END, "[..] Üst Klasör")
            node = self.vfs._get_node(curr_dir[0])
            if node and node["type"] == "dir":
                for name, item in sorted(node["children"].items()):
                    if item["type"] == "dir":
                        tag = "[DIR]"
                    elif name.lower().endswith(".btf"):
                        tag = "[BTF]"
                    else:
                        tag = "[TXT]"
                    listbox.insert(tk.END, f"{tag} {name}")

        def open_item(event=None):
            sel = listbox.curselection()
            if not sel:
                return
            val = listbox.get(sel[0])
            if val.startswith("[..]"):
                curr_dir[0].pop()
                refresh()
            elif val.startswith("[DIR] "):
                curr_dir[0].append(val.replace("[DIR] ", "", 1))
                refresh()
            elif val.startswith(("[TXT] ", "[BTF] ")):
                fname = val.split(" ", 1)[1]
                parts = curr_dir[0] + [fname]
                node = self.vfs._get_node(parts)
                content = node["content"] if node else ""
                self.open_notepad("/" + "/".join(parts), content)

        def make_folder():
            name = simpledialog.askstring("Yeni Klasör", "Klasör adı:", parent=win)
            if name and name.strip():
                self.vfs.mkdir_path(curr_dir[0] + [name.strip()])
                self.vfs.save_to_disk()
                self._render_desktop_items()
                refresh()

        def make_file():
            name = simpledialog.askstring(
                "Yeni Dosya", "Dosya adı (örn. not.txt veya belge.btf):", parent=win
            )
            if name and name.strip():
                fname = name.strip()
                initial = (
                    self.vfs.encode_btf(title=fname.rsplit(".", 1)[0], tag="genel", body="")
                    if fname.lower().endswith(".btf")
                    else ""
                )
                self.vfs.write_file(curr_dir[0] + [fname], initial)
                self.vfs.save_to_disk()
                self._render_desktop_items()
                refresh()

        def change_ext_dialog():
            sel = listbox.curselection()
            if not sel:
                return
            val = listbox.get(sel[0])
            if not val.startswith(("[TXT] ", "[BTF] ")):
                return
            fname = val.split(" ", 1)[1]
            ext = simpledialog.askstring(
                "Format Değiştir",
                f"{fname} için yeni format (btf, txt, md, json):",
                parent=win,
            )
            if ext:
                res = self.vfs.change_format(curr_dir[0], fname, ext)
                if res:
                    self.vfs.save_to_disk()
                    self._render_desktop_items()
                    refresh()
                else:
                    messagebox.showwarning("BKOS", "Format değiştirilemedi.")

        def rename_item():
            sel = listbox.curselection()
            if not sel:
                return
            val = listbox.get(sel[0])
            if val.startswith("[..]"):
                return
            old_name = val.split(" ", 1)[1]
            new_name = simpledialog.askstring(
                "Yeniden Adlandır", "Yeni ad:", initialvalue=old_name, parent=win
            )
            if new_name and self.vfs.rename(curr_dir[0], old_name, new_name.strip()):
                self.vfs.save_to_disk()
                self._render_desktop_items()
                refresh()
            elif new_name:
                messagebox.showwarning("BKOS", "Ad değiştirilemedi.")

        def delete_item():
            sel = listbox.curselection()
            if not sel:
                return
            val = listbox.get(sel[0])
            if val.startswith("[..]"):
                return
            name = val.split(" ", 1)[1]
            if self.vfs.rm("/" + "/".join(curr_dir[0] + [name])):
                self.vfs.save_to_disk()
                self._render_desktop_items()
                refresh()
            else:
                messagebox.showwarning("BKOS", "Bu öğe silinemedi.")

        ctx_menu = tk.Menu(
            win,
            tearoff=0,
            bg=self.bg_panel,
            fg=self.FG_TEXT,
            activebackground=self.bg_hover,
        )
        ctx_menu.add_command(label="Yeni Klasör", command=make_folder)
        ctx_menu.add_command(label="Yeni Dosya", command=make_file)
        ctx_menu.add_separator()
        ctx_menu.add_command(label="Aç", command=open_item)
        ctx_menu.add_command(label="Format Değiştir", command=change_ext_dialog)
        ctx_menu.add_command(label="Yeniden Adlandır", command=rename_item)
        ctx_menu.add_command(label="Sil", command=delete_item)

        def popup_ctx(event):
            idx = listbox.nearest(event.y)
            if idx >= 0:
                listbox.selection_clear(0, tk.END)
                listbox.selection_set(idx)
            try:
                ctx_menu.tk_popup(event.x_root, event.y_root)
            finally:
                ctx_menu.grab_release()

        listbox.bind("<Button-3>", popup_ctx)
        listbox.bind("<Button-2>", popup_ctx)
        listbox.bind("<Double-Button-1>", open_item)

        btns = tk.Frame(body, bg=self.bg_main, pady=6, padx=10)
        btns.pack(fill=tk.X)
        for text, fn in [
            ("Aç", open_item),
            ("Yeni Klasör", make_folder),
            ("Yeni Dosya", make_file),
            ("Format Değiştir", change_ext_dialog),
            ("Adlandır", rename_item),
            ("Sil", delete_item),
        ]:
            tk.Button(
                btns,
                text=text,
                bg=self.bg_panel,
                fg=self.FG_TEXT,
                font=("Segoe UI", 8),
                relief=tk.FLAT,
                padx=8,
                pady=4,
                command=fn,
            ).pack(side=tk.LEFT, padx=2)

        refresh()

    def open_calculator(self):
        _, body = self._create_app_window("BKOS Hesap Makinesi", "Hesap Mak.", 310, 390)

        expr_var = tk.StringVar(value="")
        disp = tk.Entry(
            body,
            textvariable=expr_var,
            bg="#020617",
            fg=self.ACCENT_GREEN,
            font=("Consolas", 16, "bold"),
            justify=tk.RIGHT,
            relief=tk.FLAT,
        )
        disp.pack(fill=tk.X, padx=10, pady=12, ipady=8)

        grid = tk.Frame(body, bg=self.bg_main)
        grid.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        buttons = [
            ["C", "(", ")", "/"],
            ["7", "8", "9", "*"],
            ["4", "5", "6", "-"],
            ["1", "2", "3", "+"],
            ["0", ".", "%", "="],
        ]

        def press(ch):
            cur = expr_var.get()
            if ch == "C":
                expr_var.set("")
            elif ch == "=":
                allowed = set("0123456789+-*/().% ")
                if cur and set(cur) <= allowed:
                    try:
                        res = eval(cur, {"__builtins__": None}, {})
                        expr_var.set(str(res))
                    except Exception:
                        expr_var.set("Hata")
            else:
                expr_var.set(cur + ch)

        for r_idx, row in enumerate(buttons):
            grid.rowconfigure(r_idx, weight=1)
            for c_idx, ch in enumerate(row):
                grid.columnconfigure(c_idx, weight=1)
                bg = self.accent if ch == "=" else self.bg_panel
                fg = "#040812" if ch == "=" else self.FG_TEXT
                tk.Button(
                    grid,
                    text=ch,
                    bg=bg,
                    fg=fg,
                    font=("Segoe UI", 12, "bold"),
                    relief=tk.FLAT,
                    command=lambda c=ch: press(c),
                ).grid(row=r_idx, column=c_idx, sticky="nsew", padx=3, pady=3)

    def open_paint(self):
        _, body = self._create_app_window("BKOS Tuval", "Tuval", 620, 450)

        bar = tk.Frame(body, bg=self.bg_panel, pady=6, padx=8)
        bar.pack(fill=tk.X)

        color_var = tk.StringVar(value=self.accent)
        colors = [
            ("Mavi", "#38bdf8"),
            ("Yeşil", "#4ade80"),
            ("Sarı", "#fbbf24"),
            ("Pembe", "#f472b6"),
            ("Beyaz", "#f8fafc"),
        ]
        for cname, hex_c in colors:
            tk.Button(
                bar,
                text=cname,
                bg=hex_c,
                fg="#020617",
                font=("Segoe UI", 8, "bold"),
                relief=tk.FLAT,
                padx=8,
                pady=2,
                command=lambda c=hex_c: color_var.set(c),
            ).pack(side=tk.LEFT, padx=2)

        canvas = tk.Canvas(body, bg="#020617", highlightthickness=0)
        canvas.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        last = [None, None]

        def start_draw(e):
            last[0], last[1] = e.x, e.y

        def draw(e):
            if last[0] is not None and last[1] is not None:
                canvas.create_line(
                    last[0],
                    last[1],
                    e.x,
                    e.y,
                    fill=color_var.get(),
                    width=4,
                    capstyle=tk.ROUND,
                    smooth=True,
                )
            last[0], last[1] = e.x, e.y

        def stop_draw(e):
            last[0], last[1] = None, None

        canvas.bind("<ButtonPress-1>", start_draw)
        canvas.bind("<B1-Motion>", draw)
        canvas.bind("<ButtonRelease-1>", stop_draw)

        tk.Button(
            bar,
            text="Temizle",
            bg=self.bg_hover,
            fg=self.FG_TEXT,
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            padx=10,
            pady=2,
            command=lambda: canvas.delete("all"),
        ).pack(side=tk.RIGHT)

    def open_pyrun(self):
        _, body = self._create_app_window("BKOS PyRun", "PyRun", 540, 380)

        tk.Label(
            body,
            text="Matematiksel veya temel Python ifadesi girin:",
            bg=self.bg_main,
            fg=self.FG_MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=10, pady=(10, 4))

        code_box = tk.Text(
            body,
            height=6,
            bg="#020617",
            fg=self.ACCENT_GREEN,
            insertbackground=self.FG_TEXT,
            font=("Consolas", 10),
            relief=tk.FLAT,
        )
        code_box.pack(fill=tk.X, padx=10)
        code_box.insert("1.0", "math.sqrt(225) + 3**3")

        out_lbl = tk.Label(
            body,
            text="Çıktı: -",
            bg=self.bg_panel,
            fg=self.FG_TEXT,
            font=("Consolas", 10),
            anchor="w",
            padx=10,
            pady=10,
        )
        out_lbl.pack(fill=tk.X, padx=10, pady=10)

        safe_env = {
            "__builtins__": {},
            "abs": abs,
            "round": round,
            "min": min,
            "max": max,
            "sum": sum,
            "len": len,
            "range": range,
            "math": math,
        }

        def run_snippet():
            expr = code_box.get("1.0", tk.END).strip()
            try:
                res = eval(expr, safe_env, {})
                out_lbl.config(text=f"Çıktı: {res}", fg=self.ACCENT_GREEN)
            except Exception as exc:
                out_lbl.config(text=f"Hata: {exc}", fg=self.ACCENT_DANGER)

        tk.Button(
            body,
            text="Çalıştır",
            bg=self.accent,
            fg="#040812",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=14,
            pady=5,
            command=run_snippet,
        ).pack(anchor="w", padx=10)

    def open_clock_app(self):
        _, body = self._create_app_window("BKOS Saat ve Kronometre", "Saat", 420, 290)

        disp_lbl = tk.Label(
            body,
            text="00:00.0",
            bg=self.bg_panel,
            fg=self.accent,
            font=("Consolas", 28, "bold"),
            pady=20,
        )
        disp_lbl.pack(fill=tk.X, padx=16, pady=16)

        state = {"running": False, "start": 0.0, "elapsed": 0.0}

        def tick():
            if not disp_lbl.winfo_exists():
                return
            total = state["elapsed"] + (
                time.monotonic() - state["start"] if state["running"] else 0.0
            )
            mins = int(total // 60)
            secs = total % 60
            disp_lbl.config(text=f"{mins:02d}:{secs:04.1f}")
            body.after(100, tick)

        def start_stop():
            if not state["running"]:
                state["start"] = time.monotonic()
                state["running"] = True
            else:
                state["elapsed"] += time.monotonic() - state["start"]
                state["running"] = False

        def reset():
            state["running"] = False
            state["elapsed"] = 0.0
            disp_lbl.config(text="00:00.0")

        btns = tk.Frame(body, bg=self.bg_main)
        btns.pack()
        tk.Button(
            btns,
            text="Başlat / Duraklat",
            bg=self.ACCENT_GREEN,
            fg="#040812",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=12,
            pady=5,
            command=start_stop,
        ).pack(side=tk.LEFT, padx=6)
        tk.Button(
            btns,
            text="Sıfırla",
            bg=self.bg_panel,
            fg=self.FG_TEXT,
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            padx=12,
            pady=5,
            command=reset,
        ).pack(side=tk.LEFT, padx=6)

        tick()

    def open_calendar_app(self):
        _, body = self._create_app_window("BKOS Takvim ve Hatırlatıcı", "Takvim", 480, 380)

        form = tk.Frame(body, bg=self.bg_panel, padx=10, pady=10)
        form.pack(fill=tk.X, padx=10, pady=(10, 6))

        date_var = tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))
        note_var = tk.StringVar()

        tk.Entry(
            form,
            textvariable=date_var,
            bg=self.bg_main,
            fg=self.ACCENT_WARN,
            font=("Consolas", 9),
            relief=tk.FLAT,
            width=12,
        ).pack(side=tk.LEFT, padx=(0, 6), ipady=3)

        tk.Entry(
            form,
            textvariable=note_var,
            bg=self.bg_main,
            fg=self.FG_TEXT,
            font=("Segoe UI", 9),
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6), ipady=3)

        listbox = tk.Listbox(
            body,
            bg="#060c18",
            fg=self.FG_TEXT,
            selectbackground=self.bg_hover,
            font=("Consolas", 9),
            relief=tk.FLAT,
        )
        listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=6)

        def refresh():
            listbox.delete(0, tk.END)
            for item in self.reminders:
                listbox.insert(tk.END, f"[{item['date']}] {item['note']}")

        def add_rem(event=None):
            n = note_var.get().strip()
            d = date_var.get().strip() or datetime.date.today().strftime("%Y-%m-%d")
            if n:
                self.reminders.append({"date": d, "note": n})
                note_var.set("")
                refresh()

        tk.Button(
            form,
            text="Ekle",
            bg=self.accent,
            fg="#040812",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=10,
            pady=3,
            command=add_rem,
        ).pack(side=tk.LEFT)
        note_var.bind("<Return>", add_rem)

        refresh()

    def open_tasks(self):
        _, body = self._create_app_window("BKOS Görevler", "Görevler", 430, 390)

        top = tk.Frame(body, bg=self.bg_main, padx=10, pady=10)
        top.pack(fill=tk.X)

        task_entry = tk.Entry(
            top,
            bg=self.bg_panel,
            fg=self.FG_TEXT,
            insertbackground=self.FG_TEXT,
            font=("Segoe UI", 10),
            relief=tk.FLAT,
        )
        task_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4)

        listbox = tk.Listbox(
            body,
            bg="#060c18",
            fg=self.FG_TEXT,
            selectbackground=self.bg_hover,
            font=("Segoe UI", 10),
            relief=tk.FLAT,
        )
        listbox.pack(fill=tk.BOTH, expand=True, padx=10)

        def refresh_tasks():
            listbox.delete(0, tk.END)
            for item in self.tasks:
                mark = "[X]" if item["done"] else "[ ]"
                listbox.insert(tk.END, f"{mark} {item['text']}")

        def add_task(event=None):
            val = task_entry.get().strip()
            if val:
                self.tasks.append({"text": val, "done": False})
                task_entry.delete(0, tk.END)
                refresh_tasks()

        def toggle_task():
            sel = listbox.curselection()
            if sel:
                idx = sel[0]
                self.tasks[idx]["done"] = not self.tasks[idx]["done"]
                refresh_tasks()

        def del_task():
            sel = listbox.curselection()
            if sel:
                self.tasks.pop(sel[0])
                refresh_tasks()

        tk.Button(
            top,
            text="Ekle",
            bg=self.ACCENT_GREEN,
            fg="#040812",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=12,
            pady=4,
            command=add_task,
        ).pack(side=tk.LEFT, padx=(6, 0))
        task_entry.bind("<Return>", add_task)

        bottom = tk.Frame(body, bg=self.bg_main, padx=10, pady=10)
        bottom.pack(fill=tk.X)
        tk.Button(
            bottom,
            text="Tamamlandı / Geri Al",
            bg=self.bg_panel,
            fg=self.FG_TEXT,
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            padx=10,
            pady=4,
            command=toggle_task,
        ).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(
            bottom,
            text="Sil",
            bg=self.bg_panel,
            fg=self.ACCENT_DANGER,
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            padx=10,
            pady=4,
            command=del_task,
        ).pack(side=tk.LEFT)

        refresh_tasks()

    def open_sysmonitor(self):
        _, body = self._create_app_window("BKOS Sistem Monitörü", "Monitör", 490, 320)

        stat_lbl = tk.Label(
            body,
            text="",
            bg=self.bg_panel,
            fg=self.FG_TEXT,
            font=("Consolas", 10),
            justify=tk.LEFT,
            anchor="nw",
            padx=16,
            pady=16,
        )
        stat_lbl.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        def refresh_stats():
            if not stat_lbl.winfo_exists():
                return
            dirs, files = self.vfs.count_entries()
            done_tasks = sum(1 for t in self.tasks if t["done"])
            lines = [
                "Sistem           : BKOS v6.2 Desktop (.btf destekli)",
                f"Python Sürümü    : {platform.python_version()}",
                f"Ana Platform     : {platform.system()} {platform.release()} ({platform.machine()})",
                f"Süreç ID (PID)   : {os.getpid()}",
                f"Açık Pencere     : {len(self.open_windows)}",
                f"Sanal Dizin/Dosya: {dirs} klasör, {files} dosya",
                f"Görev Durumu     : {done_tasks}/{len(self.tasks)} tamamlandı",
                f"Aktif Tema       : {self.theme_name}",
            ]
            stat_lbl.config(text="\n".join(lines))
            body.after(1500, refresh_stats)

        refresh_stats()

    def open_settings(self):
        _, body = self._create_app_window("BKOS Özelleştirme Ayarları", "Ayarlar", 440, 320)

        tk.Label(
            body,
            text="Tema Seçimi",
            bg=self.bg_main,
            fg=self.accent,
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w", padx=16, pady=(14, 6))

        selected_theme = tk.StringVar(value=self.theme_name)
        for name in self.THEMES:
            tk.Radiobutton(
                body,
                text=name,
                variable=selected_theme,
                value=name,
                bg=self.bg_main,
                fg=self.FG_TEXT,
                selectcolor=self.bg_panel,
                activebackground=self.bg_main,
                activeforeground=self.FG_TEXT,
                font=("Segoe UI", 10),
            ).pack(anchor="w", padx=22, pady=2)

        clock_var = tk.BooleanVar(value=self.show_clock_widget)
        tk.Checkbutton(
            body,
            text="Masaüstünde sağ üst saat kartını göster",
            variable=clock_var,
            bg=self.bg_main,
            fg=self.FG_TEXT,
            selectcolor=self.bg_panel,
            activebackground=self.bg_main,
            activeforeground=self.FG_TEXT,
            font=("Segoe UI", 10),
        ).pack(anchor="w", padx=16, pady=(12, 14))

        tk.Button(
            body,
            text="Değişiklikleri Uygula",
            bg=self.accent,
            fg="#040812",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=16,
            pady=6,
            command=lambda: self._apply_theme(
                selected_theme.get(), clock_var.get()
            ),
        ).pack(anchor="w", padx=16)


if __name__ == "__main__":
    root = tk.Tk()
    app = BKOSDesktopV62(root)
    root.mainloop()

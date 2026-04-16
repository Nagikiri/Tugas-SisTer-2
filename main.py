# main.py

import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
import time
import math
import random
from datetime import datetime

from models.request_response import RequestResponseModel
from models.publish_subscribe import PublishSubscribeModel
from models.message_passing import MessagePassingModel

#  PALET WARNA  

C = {
    "bg":           "#F5F6FA",
    "sidebar":      "#1E2235",
    "sidebar_sel":  "#2D3250",
    "card":         "#FFFFFF",
    "border":       "#E2E5EF",
    "txt":          "#1A1D2E",
    "txt2":         "#6B7280",
    "txt_inv":      "#FFFFFF",

    "rr":   "#3B6FE8",   # biru   – Request-Response
    "ps":   "#22A87A",   # hijau  – Publish-Subscribe
    "mp":   "#9B5CF6",   # ungu   – Message Passing
    "cmp":  "#F59E0B",   # emas   – Perbandingan

    "rr_bg": "#EEF3FD",
    "ps_bg": "#E8F7F3",
    "mp_bg": "#F3EEFF",

    "success": "#22A87A",
    "warn":    "#F59E0B",
    "error":   "#EF4444",
    "log_bg":  "#0F1117",
    "log_fg":  "#E2E8F0",
}

TAB_META = [
    ("rr",  "↔️",  "Request\nResponse"),
    ("ps",  "📢",  "Publish\nSubscribe"),
    ("mp",  "💬",  "Message\nPassing"),
    ("cmp", "📊", "Perban\ndingan"),
]

#  CANVAS ANIMASI JARINGAN

class NetworkCanvas(tk.Canvas):
    R = 32          # radius node
    STEPS = 40      # frame per animasi
    FPS  = 16       # ms antar frame

    def __init__(self, parent, accent, **kw):
        super().__init__(parent, bg=C["card"],
                         highlightthickness=1,
                         highlightbackground=C["border"], **kw)
        self.accent = accent
        self._nodes = {}   # {id: (x, y, label)}
        self._anims = []   # list animasi aktif

    # node management 
    def set_nodes(self, nodes: list):
        """nodes = [(id, x, y, label, role)]  role: 'client'|'server'|'pub'|'sub'|'node'"""
        self._nodes = {n[0]: n for n in nodes}
        self._redraw_static()

    def _redraw_static(self):
        self.delete("static")
        for nid, (_, x, y, label, role) in self._nodes.items():
            self._draw_node(x, y, label, role, tag="static")

    def _draw_node(self, x, y, label, role, tag="static", highlight=False):
        r = self.R
        # shadow
        self.create_oval(x-r+3, y-r+3, x+r+3, y+r+3,
                         fill="#D1D5DB", outline="", tags=(tag,))
        # fill
        if highlight:
            fill = self.accent
            fg   = "white"
        elif role == "server":
            fill = self.accent
            fg   = "white"
        else:
            fill = C["card"]
            fg   = C["txt"]

        self.create_oval(x-r, y-r, x+r, y+r,
                         fill=fill, outline=self.accent, width=2, tags=(tag,))
        # label (wrap jika ada \n)
        self.create_text(x, y, text=label,
                         font=("Helvetica", 8, "bold"),
                         fill=fg, justify="center", tags=(tag,))

    # animasi pesan 
    def shoot(self, from_id, to_id, label="msg", color=None, on_done=None):
        """Jalankan animasi partikel dari from_id ke to_id."""
        color = color or self.accent
        if from_id not in self._nodes or to_id not in self._nodes:
            return
        _, fx, fy, _, _ = self._nodes[from_id]
        _, tx, ty, _, _ = self._nodes[to_id]
        # titik awal / akhir di tepi lingkaran
        ax, ay = self._edge(fx, fy, tx, ty)
        bx, by = self._edge(tx, ty, fx, fy)

        # garis putus-putus
        line = self.create_line(ax, ay, bx, by,
                                fill=color, width=1, dash=(5, 4),
                                tags=("anim",))
        # partikel
        pr = 8
        dot = self.create_oval(ax-pr, ay-pr, ax+pr, ay+pr,
                               fill=color, outline="white", width=1.5,
                               tags=("anim",))
        txt = self.create_text(ax, ay-18, text=label[:10],
                               fill=color, font=("Helvetica", 7, "bold"),
                               tags=("anim",))
        self._flash(from_id)
        self._step_anim(dot, txt, line, ax, ay, bx, by, 0, to_id, on_done)

    def _step_anim(self, dot, txt, line, ax, ay, bx, by, step, to_id, on_done):
        try:
            if step > self.STEPS:
                self.delete(dot); self.delete(txt); self.delete(line)
                self._flash(to_id)
                if on_done:
                    self.after(80, on_done)
                return
            t = step / self.STEPS
            # ease-in-out
            t2 = t*t*(3-2*t)
            cx = ax + (bx-ax)*t2
            cy = ay + (by-ay)*t2
            pr = 8
            self.coords(dot, cx-pr, cy-pr, cx+pr, cy+pr)
            self.coords(txt, cx, cy-18)
            self.after(self.FPS,
                       lambda: self._step_anim(dot, txt, line, ax, ay, bx, by,
                                               step+1, to_id, on_done))
        except tk.TclError:
            pass

    def _flash(self, nid):
        if nid not in self._nodes:
            return
        _, x, y, _, _ = self._nodes[nid]
        r = self.R + 8
        ring = self.create_oval(x-r, y-r, x+r, y+r,
                                outline=self.accent, width=2,
                                fill="", tags=("flash",))
        self.after(350, lambda: self._safe_del(ring))

    def _safe_del(self, item):
        try:
            self.delete(item)
        except tk.TclError:
            pass

    def _edge(self, x1, y1, x2, y2):
        dx, dy = x2-x1, y2-y1
        d = math.hypot(dx, dy) or 1
        return x1 + dx/d*(self.R+4), y1 + dy/d*(self.R+4)

    def clear_anims(self):
        self.delete("anim")
        self.delete("flash")


# ─────────────────────────────────────────────
#  WIDGET LOG MINI
# ─────────────────────────────────────────────
class LogBox(tk.Frame):
    def __init__(self, parent, height=5, **kw):
        super().__init__(parent, bg=C["log_bg"], **kw)
        self.txt = tk.Text(self, height=height, bg=C["log_bg"], fg=C["log_fg"],
                           font=("Courier", 8), relief="flat", bd=0,
                           state="disabled", wrap="word")
        sb = tk.Scrollbar(self, command=self.txt.yview, bg=C["log_bg"],
                          troughcolor=C["log_bg"])
        self.txt.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.txt.pack(fill="both", expand=True, padx=6, pady=4)
        # warna tag
        for tag, col in [("ok","#4ADE80"),("wait","#60A5FA"),
                         ("info","#94A3B8"),("err","#F87171"),
                         ("send","#FCD34D"),("recv","#A78BFA")]:
            self.txt.tag_config(tag, foreground=col)

    def write(self, text, tag="info"):
        def _do():
            self.txt.configure(state="normal")
            self.txt.insert("end", text, tag)
            self.txt.see("end")
            self.txt.configure(state="disabled")
        try:
            self.txt.after(0, _do)
        except Exception:
            pass

    def clear(self):
        self.txt.configure(state="normal")
        self.txt.delete("1.0", "end")
        self.txt.configure(state="disabled")


# ─────────────────────────────────────────────
#  KARTU STATISTIK
# ─────────────────────────────────────────────
class StatCard(tk.Frame):
    def __init__(self, parent, title, accent, **kw):
        super().__init__(parent, bg=C["card"],
                         highlightthickness=1,
                         highlightbackground=C["border"], **kw)
        tk.Label(self, text=title, bg=C["card"],
                 fg=C["txt2"], font=("Helvetica", 8)).pack(pady=(8, 2))
        self._val = tk.StringVar(value="—")
        tk.Label(self, textvariable=self._val, bg=C["card"],
                 fg=accent, font=("Helvetica", 16, "bold")).pack(pady=(0, 8))

    def set(self, v):
        self._val.set(str(v))


# ─────────────────────────────────────────────
#  APLIKASI UTAMA
# ─────────────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simulasi Komunikasi Sistem Terdistribusi")
        self.geometry("1100x740")
        self.minsize(960, 680)
        self.configure(bg=C["bg"])

        # model
        self.model_rr = RequestResponseModel()
        self.model_ps = PublishSubscribeModel()
        self.model_mp = MessagePassingModel()
        self.model_mp.tambah_node("NodeA")
        self.model_mp.tambah_node("NodeB")
        self.model_mp.tambah_node("NodeC")

        self._active_tab = "rr"
        self._frames = {}
        self._build()

    # ══════════════════════════════════════════
    #  LAYOUT UTAMA
    # ══════════════════════════════════════════
    def _build(self):
        # ── Sidebar kiri ──────────────────────
        self._sidebar = tk.Frame(self, bg=C["sidebar"], width=110)
        self._sidebar.pack(side="left", fill="y")
        self._sidebar.pack_propagate(False)

        # Logo / judul
        tk.Label(self._sidebar, text="◈ SDS", bg=C["sidebar"],
                 fg=C["txt_inv"], font=("Helvetica", 12, "bold")).pack(pady=(20, 4))
        tk.Label(self._sidebar, text="Simulasi\nSistem\nTerdistribusi",
                 bg=C["sidebar"], fg="#8A93B2",
                 font=("Helvetica", 7), justify="center").pack(pady=(0, 20))

        tk.Frame(self._sidebar, bg="#2D3250", height=1).pack(fill="x", padx=12, pady=4)

        self._nav_btns = {}
        for key, icon, label in TAB_META:
            btn = tk.Button(
                self._sidebar,
                text=f"{icon}\n{label}",
                bg=C["sidebar"], fg="#8A93B2",
                font=("Helvetica", 8), relief="flat",
                bd=0, pady=10, cursor="hand2",
                activebackground=C["sidebar_sel"],
                activeforeground=C["txt_inv"],
                command=lambda k=key: self._switch(k)
            )
            btn.pack(fill="x", padx=6, pady=2)
            self._nav_btns[key] = btn

        # ── Area konten ───────────────────────
        self._content = tk.Frame(self, bg=C["bg"])
        self._content.pack(side="left", fill="both", expand=True)

        # Header strip
        hdr = tk.Frame(self._content, bg=C["sidebar"], height=48)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        self._hdr_title = tk.Label(hdr, text="", bg=C["sidebar"],
                                   fg=C["txt_inv"],
                                   font=("Helvetica", 12, "bold"))
        self._hdr_title.pack(side="left", padx=20, pady=12)
        self._hdr_sub = tk.Label(hdr, text="", bg=C["sidebar"],
                                 fg="#8A93B2", font=("Helvetica", 8))
        self._hdr_sub.pack(side="left", padx=4, pady=12)

        # Frame kontainer untuk tiap tab
        self._container = tk.Frame(self._content, bg=C["bg"])
        self._container.pack(fill="both", expand=True, padx=12, pady=8)

        for key, _, _ in TAB_META:
            f = tk.Frame(self._container, bg=C["bg"])
            self._frames[key] = f

        self._build_tab_rr()
        self._build_tab_ps()
        self._build_tab_mp()
        self._build_tab_cmp()

        self._switch("rr")

    def _switch(self, key):
        self._active_tab = key
        for k, f in self._frames.items():
            f.place_forget()
        self._frames[key].place(relwidth=1, relheight=1)

        # sidebar highlight
        accent_map = {"rr": C["rr"], "ps": C["ps"], "mp": C["mp"], "cmp": C["cmp"]}
        for k, btn in self._nav_btns.items():
            if k == key:
                btn.configure(bg=C["sidebar_sel"],
                              fg=accent_map.get(k, C["txt_inv"]))
            else:
                btn.configure(bg=C["sidebar"], fg="#8A93B2")

        titles = {
            "rr":  ("Request-Response",
                    "Sinkron · Client menunggu balasan server"),
            "ps":  ("Publish-Subscribe",
                    "Asinkron · Broadcast ke semua subscriber"),
            "mp":  ("Message Passing",
                    "Asinkron · Pesan masuk inbox penerima"),
            "cmp": ("Perbandingan Model",
                    "Bandingkan performa ketiga model"),
        }
        t, s = titles[key]
        self._hdr_title.configure(text=t)
        self._hdr_sub.configure(text=s)

    # ══════════════════════════════════════════
    #  HELPER UI
    # ══════════════════════════════════════════
    def _card(self, parent, title=None, accent=None, **kw):
        wrap = tk.Frame(parent, bg=C["card"],
                        highlightthickness=1,
                        highlightbackground=C["border"], **kw)
        if title:
            tk.Label(wrap, text=title, bg=C["card"],
                     fg=accent or C["txt2"],
                     font=("Helvetica", 9, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        return wrap

    def _btn(self, parent, text, cmd, accent, **kw):
        return tk.Button(parent, text=text, command=cmd,
                         bg=accent, fg="white",
                         font=("Helvetica", 9, "bold"),
                         relief="flat", bd=0, padx=14, pady=6,
                         activebackground=accent, cursor="hand2", **kw)

    def _lbl_entry(self, parent, label, default, width=20, bg=None):
        bg = bg or C["card"]
        row = tk.Frame(parent, bg=bg)
        tk.Label(row, text=label, bg=bg, fg=C["txt2"],
                 font=("Helvetica", 8)).pack(side="left", padx=(0, 6))
        e = tk.Entry(row, width=width, bg=C["bg"], fg=C["txt"],
                     relief="flat", bd=0, font=("Helvetica", 9),
                     highlightthickness=1,
                     highlightbackground=C["border"],
                     highlightcolor=C["rr"],
                     insertbackground=C["txt"])
        e.insert(0, default)
        e.pack(side="left")
        return row, e

    # ══════════════════════════════════════════
    #  TAB 1 — REQUEST-RESPONSE
    # ══════════════════════════════════════════
    def _build_tab_rr(self):
        tab = self._frames["rr"]
        # kiri: diagram + kontrol
        left = tk.Frame(tab, bg=C["bg"])
        left.pack(side="left", fill="both", expand=True)

        # canvas
        c_card = self._card(left, "Diagram Alur Komunikasi", C["rr"])
        c_card.pack(fill="x", pady=(0, 8))

        self.rr_canvas = NetworkCanvas(c_card, C["rr"], height=220)
        self.rr_canvas.pack(fill="x", padx=10, pady=(0, 10))
        self._rr_init_canvas()

        # kontrol
        ctrl = self._card(left, "Kontrol Simulasi", C["rr"])
        ctrl.pack(fill="x", pady=(0, 8))

        r1, self.rr_entry = self._lbl_entry(ctrl, "Pesan:", "Cek saldo rekening", width=28)
        r1.pack(anchor="w", padx=12, pady=(4, 2))

        r2 = tk.Frame(ctrl, bg=C["card"])
        r2.pack(anchor="w", padx=12, pady=(4, 8))
        tk.Label(r2, text="Delay server (s):", bg=C["card"],
                 fg=C["txt2"], font=("Helvetica", 8)).pack(side="left", padx=(0, 6))
        self.rr_delay = tk.DoubleVar(value=1.0)
        tk.Scale(r2, from_=0.2, to=3.0, resolution=0.2,
                 orient="horizontal", variable=self.rr_delay,
                 bg=C["card"], fg=C["txt"], troughcolor=C["rr_bg"],
                 highlightthickness=0, length=160,
                 font=("Helvetica", 8)).pack(side="left")

        btn_row = tk.Frame(ctrl, bg=C["card"])
        btn_row.pack(anchor="w", padx=12, pady=(0, 10))
        self._btn(btn_row, "▶  Kirim Request",
                  self._rr_send, C["rr"]).pack(side="left", padx=(0, 8))
        self._btn(btn_row, "⟳  Reset",
                  self._rr_reset, C["txt2"]).pack(side="left")

        # kanan: statistik + log
        right = tk.Frame(tab, bg=C["bg"], width=260)
        right.pack(side="right", fill="y", padx=(8, 0))
        right.pack_propagate(False)

        stat_lbl = tk.Label(right, text="Statistik", bg=C["bg"],
                            fg=C["txt"], font=("Helvetica", 9, "bold"))
        stat_lbl.pack(anchor="w")

        stat_grid = tk.Frame(right, bg=C["bg"])
        stat_grid.pack(fill="x", pady=(4, 8))
        self.rr_sc_req  = StatCard(stat_grid, "REQUEST",  C["rr"])
        self.rr_sc_res  = StatCard(stat_grid, "RESPONSE", C["rr"])
        self.rr_sc_lat  = StatCard(stat_grid, "AVG LATENCY (ms)", C["rr"])
        for i, w in enumerate([self.rr_sc_req, self.rr_sc_res, self.rr_sc_lat]):
            w.grid(row=0, column=i, sticky="ew", padx=3)
        stat_grid.columnconfigure(0, weight=1)
        stat_grid.columnconfigure(1, weight=1)
        stat_grid.columnconfigure(2, weight=1)

        tk.Label(right, text="Log Aktivitas", bg=C["bg"],
                 fg=C["txt"], font=("Helvetica", 9, "bold")).pack(anchor="w")
        self.rr_log = LogBox(right, height=12)
        self.rr_log.pack(fill="both", expand=True, pady=(4, 0))

    def _rr_init_canvas(self):
        nodes = [
            ("client", 100, 110, "CLIENT\n(ATM)", "client"),
            ("server", 560, 110, "SERVER\n(Bank)", "server"),
        ]
        self.rr_canvas.set_nodes(nodes)

    def _rr_send(self):
        pesan = self.rr_entry.get().strip() or "Hello"
        self.rr_log.write(f"[{_ts()}] Client kirim: '{pesan}'\n", "send")
        self.rr_log.write(f"[{_ts()}] Menunggu respons server...\n", "wait")

        def run():
            self.rr_canvas.shoot("client", "server", "REQUEST →",
                                  color=C["rr"])
            time.sleep(self.rr_delay.get() * 0.5 + 0.3)
            resp = self.model_rr.kirim_request("1", pesan, self.rr_delay.get())
            self.rr_canvas.shoot("server", "client", "← RESPONSE",
                                  color=C["success"])
            time.sleep(0.3)
            self.rr_log.write(f"[{_ts()}] Respons: '{resp[:45]}'\n\n", "ok")
            s = self.model_rr.stats
            self.rr_sc_req.set(s["total_request"])
            self.rr_sc_res.set(s["total_response"])
            self.rr_sc_lat.set(f"{s['rata_latency']} ms")

        threading.Thread(target=run, daemon=True).start()

    def _rr_reset(self):
        self.model_rr = RequestResponseModel()
        self.rr_canvas.delete("all")
        self._rr_init_canvas()
        self.rr_log.clear()
        for w in [self.rr_sc_req, self.rr_sc_res, self.rr_sc_lat]:
            w.set("—")

    # ══════════════════════════════════════════
    #  TAB 2 — PUBLISH-SUBSCRIBE
    # ══════════════════════════════════════════
    def _build_tab_ps(self):
        tab = self._frames["ps"]

        left = tk.Frame(tab, bg=C["bg"])
        left.pack(side="left", fill="both", expand=True)

        c_card = self._card(left, "Diagram Broadcast", C["ps"])
        c_card.pack(fill="x", pady=(0, 8))
        self.ps_canvas = NetworkCanvas(c_card, C["ps"], height=220)
        self.ps_canvas.pack(fill="x", padx=10, pady=(0, 10))

        # kontrol subscribe
        sub_card = self._card(left, "Daftarkan Subscriber", C["ps"])
        sub_card.pack(fill="x", pady=(0, 8))

        sr1 = tk.Frame(sub_card, bg=C["card"])
        sr1.pack(anchor="w", padx=12, pady=(4, 2))
        tk.Label(sr1, text="Nama:", bg=C["card"], fg=C["txt2"],
                 font=("Helvetica", 8)).pack(side="left", padx=(0, 4))
        self.ps_sub_name = tk.Entry(sr1, width=10, bg=C["bg"], fg=C["txt"],
                                    relief="flat", font=("Helvetica", 9),
                                    highlightthickness=1,
                                    highlightbackground=C["border"],
                                    highlightcolor=C["ps"])
        self.ps_sub_name.insert(0, "User1")
        self.ps_sub_name.pack(side="left", padx=(0, 12))
        tk.Label(sr1, text="Topik:", bg=C["card"], fg=C["txt2"],
                 font=("Helvetica", 8)).pack(side="left", padx=(0, 4))
        self.ps_sub_topic = tk.Entry(sr1, width=10, bg=C["bg"], fg=C["txt"],
                                     relief="flat", font=("Helvetica", 9),
                                     highlightthickness=1,
                                     highlightbackground=C["border"],
                                     highlightcolor=C["ps"])
        self.ps_sub_topic.insert(0, "berita")
        self.ps_sub_topic.pack(side="left")

        sr2 = tk.Frame(sub_card, bg=C["card"])
        sr2.pack(anchor="w", padx=12, pady=(6, 10))
        self._btn(sr2, "✔  Daftarkan", self._ps_subscribe, C["ps"]).pack(side="left", padx=(0, 8))
        self._btn(sr2, "⟳  Reset", self._ps_reset, C["txt2"]).pack(side="left")

        self.ps_members_var = tk.StringVar(value="Belum ada subscriber")
        tk.Label(sub_card, textvariable=self.ps_members_var,
                 bg=C["card"], fg=C["txt2"],
                 font=("Helvetica", 8), wraplength=500).pack(anchor="w", padx=12, pady=(0, 8))

        # kontrol publish
        pub_card = self._card(left, "Kirim Publikasi", C["ps"])
        pub_card.pack(fill="x", pady=(0, 8))

        pr1 = tk.Frame(pub_card, bg=C["card"])
        pr1.pack(anchor="w", padx=12, pady=(4, 2))
        tk.Label(pr1, text="Topik:", bg=C["card"], fg=C["txt2"],
                 font=("Helvetica", 8)).pack(side="left", padx=(0, 4))
        self.ps_pub_topic = tk.Entry(pr1, width=10, bg=C["bg"], fg=C["txt"],
                                     relief="flat", font=("Helvetica", 9),
                                     highlightthickness=1,
                                     highlightbackground=C["border"],
                                     highlightcolor=C["ps"])
        self.ps_pub_topic.insert(0, "berita")
        self.ps_pub_topic.pack(side="left", padx=(0, 12))
        tk.Label(pr1, text="Pesan:", bg=C["card"], fg=C["txt2"],
                 font=("Helvetica", 8)).pack(side="left", padx=(0, 4))
        self.ps_pub_msg = tk.Entry(pr1, width=28, bg=C["bg"], fg=C["txt"],
                                   relief="flat", font=("Helvetica", 9),
                                   highlightthickness=1,
                                   highlightbackground=C["border"],
                                   highlightcolor=C["ps"])
        self.ps_pub_msg.insert(0, "Update sistem dijadwalkan jam 14.00")
        self.ps_pub_msg.pack(side="left")

        pr2 = tk.Frame(pub_card, bg=C["card"])
        pr2.pack(anchor="w", padx=12, pady=(6, 10))
        self._btn(pr2, " Publish", self._ps_publish, C["ps"]).pack(side="left")

        # kanan
        right = tk.Frame(tab, bg=C["bg"], width=260)
        right.pack(side="right", fill="y", padx=(8, 0))
        right.pack_propagate(False)

        stat_grid = tk.Frame(right, bg=C["bg"])
        stat_grid.pack(fill="x", pady=(0, 8))
        self.ps_sc_pub  = StatCard(stat_grid, "PUBLISH",  C["ps"])
        self.ps_sc_recv = StatCard(stat_grid, "DITERIMA", C["ps"])
        for i, w in enumerate([self.ps_sc_pub, self.ps_sc_recv]):
            w.grid(row=0, column=i, sticky="ew", padx=3)
        stat_grid.columnconfigure(0, weight=1)
        stat_grid.columnconfigure(1, weight=1)

        tk.Label(right, text="Log Publikasi", bg=C["bg"],
                 fg=C["txt"], font=("Helvetica", 9, "bold")).pack(anchor="w")
        self.ps_log = LogBox(right, height=16)
        self.ps_log.pack(fill="both", expand=True, pady=(4, 0))

    def _ps_refresh_canvas(self):
        subs_all = []
        for t, ss in self.model_ps.topik.items():
            for s in ss:
                subs_all.append(s)
        subs_uniq = list(dict.fromkeys(subs_all))

        pub_x, pub_y = 80, 110
        nodes = [("__pub__", pub_x, pub_y, "PUBLISHER", "server")]
        n = len(subs_uniq)
        for i, s in enumerate(subs_uniq):
            sy = 50 + i * (180 // max(n, 1)) + 40
            nodes.append((s, 520, sy, f"SUB\n{s}", "client"))
        self.ps_canvas.set_nodes(nodes)

    def _ps_subscribe(self):
        name  = self.ps_sub_name.get().strip() or "User"
        topic = self.ps_sub_topic.get().strip() or "umum"
        self.model_ps.daftar_subscriber(topic, name)
        self.ps_log.write(f"[{_ts()}] {name} subscribe topik '{topic}'\n", "ok")
        # refresh daftar
        lst = []
        for t, ss in self.model_ps.topik.items():
            for s in ss:
                lst.append(f"{s}@{t}")
        self.ps_members_var.set("Subscriber: " + ", ".join(lst) if lst else "Belum ada")
        self._ps_refresh_canvas()

    def _ps_publish(self):
        topic = self.ps_pub_topic.get().strip() or "umum"
        msg   = self.ps_pub_msg.get().strip() or "(kosong)"

        self.ps_log.write(f"[{_ts()}] Publish → '{topic}': {msg}\n", "send")

        def run():
            subs = self.model_ps.topik.get(topic, [])
            if not subs:
                self.ps_log.write(f"[{_ts()}] ⚠ Tidak ada subscriber di topik '{topic}'\n\n", "err")
                return
            for s in subs:
                self.ps_canvas.shoot("__pub__", s, "MSG", color=C["ps"])
                time.sleep(0.35)
                self.ps_log.write(f"[{_ts()}] {s} menerima pesan\n", "recv")
            self.model_ps.publish("Publisher", topic, msg)
            st = self.model_ps.stats
            self.ps_sc_pub.set(st["total_publish"])
            self.ps_sc_recv.set(st["total_terima"])
            self.ps_log.write("\n", "info")

        threading.Thread(target=run, daemon=True).start()

    def _ps_reset(self):
        self.model_ps = PublishSubscribeModel()
        self.ps_canvas.delete("all")
        self.ps_log.clear()
        self.ps_members_var.set("Belum ada subscriber")
        self.ps_sc_pub.set("—")
        self.ps_sc_recv.set("—")

    # ══════════════════════════════════════════
    #  TAB 3 — MESSAGE PASSING
    # ══════════════════════════════════════════
    def _build_tab_mp(self):
        tab = self._frames["mp"]

        left = tk.Frame(tab, bg=C["bg"])
        left.pack(side="left", fill="both", expand=True)

        c_card = self._card(left, "Diagram Pengiriman Pesan", C["mp"])
        c_card.pack(fill="x", pady=(0, 8))
        self.mp_canvas = NetworkCanvas(c_card, C["mp"], height=200)
        self.mp_canvas.pack(fill="x", padx=10, pady=(0, 10))
        self._mp_init_canvas()

        ctrl = self._card(left, "Kirim Pesan ke Inbox", C["mp"])
        ctrl.pack(fill="x", pady=(0, 8))

        mr1 = tk.Frame(ctrl, bg=C["card"])
        mr1.pack(anchor="w", padx=12, pady=(4, 2))
        tk.Label(mr1, text="Dari:", bg=C["card"], fg=C["txt2"],
                 font=("Helvetica", 8)).pack(side="left", padx=(0, 4))
        self.mp_from = ttk.Combobox(mr1, values=["NodeA","NodeB","NodeC"],
                                    width=8, state="readonly", font=("Helvetica", 9))
        self.mp_from.set("NodeA")
        self.mp_from.pack(side="left", padx=(0, 12))
        tk.Label(mr1, text="Ke:", bg=C["card"], fg=C["txt2"],
                 font=("Helvetica", 8)).pack(side="left", padx=(0, 4))
        self.mp_to = ttk.Combobox(mr1, values=["NodeA","NodeB","NodeC"],
                                  width=8, state="readonly", font=("Helvetica", 9))
        self.mp_to.set("NodeB")
        self.mp_to.pack(side="left", padx=(0, 12))
        tk.Label(mr1, text="Pesan:", bg=C["card"], fg=C["txt2"],
                 font=("Helvetica", 8)).pack(side="left", padx=(0, 4))
        self.mp_msg_entry = tk.Entry(mr1, width=24, bg=C["bg"], fg=C["txt"],
                                     relief="flat", font=("Helvetica", 9),
                                     highlightthickness=1,
                                     highlightbackground=C["border"],
                                     highlightcolor=C["mp"])
        self.mp_msg_entry.insert(0, "Halo, bagaimana kabarmu?")
        self.mp_msg_entry.pack(side="left")

        mr2 = tk.Frame(ctrl, bg=C["card"])
        mr2.pack(anchor="w", padx=12, pady=(6, 10))
        self._btn(mr2, "Kirim", self._mp_send, C["mp"]).pack(side="left", padx=(0, 8))
        self._btn(mr2, "⟳  Reset", self._mp_reset, C["txt2"]).pack(side="left")

        # 3 inbox cards
        inbox_row = tk.Frame(left, bg=C["bg"])
        inbox_row.pack(fill="x", pady=(0, 8))
        self.mp_inbox_boxes = {}
        self.mp_counter_vars = {}
        clrs = {"NodeA": C["rr"], "NodeB": C["ps"], "NodeC": C["mp"]}
        for node in ["NodeA", "NodeB", "NodeC"]:
            col = clrs[node]
            card = tk.Frame(inbox_row, bg=C["card"],
                            highlightthickness=1,
                            highlightbackground=col)
            card.pack(side="left", fill="both", expand=True, padx=4)
            tk.Label(card, text=f"📬 {node}", bg=C["card"],
                     fg=col, font=("Helvetica", 9, "bold")).pack(anchor="w", padx=8, pady=(8, 2))
            cnt = tk.StringVar(value="0 pesan")
            self.mp_counter_vars[node] = cnt
            tk.Label(card, textvariable=cnt, bg=C["card"],
                     fg=C["txt2"], font=("Helvetica", 8)).pack(anchor="w", padx=8)
            box = tk.Text(card, height=5, bg="#FAFAFA", fg=C["txt"],
                          font=("Courier", 8), relief="flat", state="disabled", wrap="word")
            box.pack(fill="both", padx=6, pady=4)
            self.mp_inbox_boxes[node] = box
            self._btn(card, f"Buka Inbox",
                      lambda n=node: self._mp_read(n), col,
                      width=12).pack(fill="x", padx=6, pady=(0, 8))

        # kanan: log
        right = tk.Frame(tab, bg=C["bg"], width=240)
        right.pack(side="right", fill="y", padx=(8, 0))
        right.pack_propagate(False)

        stat_grid = tk.Frame(right, bg=C["bg"])
        stat_grid.pack(fill="x", pady=(0, 8))
        self.mp_sc_send = StatCard(stat_grid, "TERKIRIM", C["mp"])
        self.mp_sc_recv = StatCard(stat_grid, "DIBACA",   C["mp"])
        for i, w in enumerate([self.mp_sc_send, self.mp_sc_recv]):
            w.grid(row=0, column=i, sticky="ew", padx=3)
        stat_grid.columnconfigure(0, weight=1)
        stat_grid.columnconfigure(1, weight=1)

        tk.Label(right, text="Log Aktivitas", bg=C["bg"],
                 fg=C["txt"], font=("Helvetica", 9, "bold")).pack(anchor="w")
        self.mp_log = LogBox(right, height=20)
        self.mp_log.pack(fill="both", expand=True, pady=(4, 0))

    def _mp_init_canvas(self):
        nodes = [
            ("NodeA", 100, 100, "NodeA", "client"),
            ("NodeB", 320, 60,  "NodeB", "client"),
            ("NodeC", 540, 100, "NodeC", "client"),
        ]
        self.mp_canvas.set_nodes(nodes)

    def _mp_send(self):
        fr  = self.mp_from.get()
        to  = self.mp_to.get()
        msg = self.mp_msg_entry.get().strip() or "(kosong)"

        def run():
            self.mp_canvas.shoot(fr, to, color=C["mp"])
            ok = self.model_mp.kirim_pesan(fr, to, msg)
            if ok:
                cnt = self.model_mp.cek_inbox(to)
                self.mp_counter_vars[to].set(f"{cnt} pesan")
                self.mp_log.write(f"[{_ts()}]  {fr} → {to}: '{msg}'\n", "ok")
                self.mp_sc_send.set(self.model_mp.stats["total_kirim"])
            else:
                self.mp_log.write(f"[{_ts()}] Gagal kirim ke {to}\n", "err")

        threading.Thread(target=run, daemon=True).start()

    def _mp_read(self, node):
        msgs = self.model_mp.baca_pesan(node)
        box  = self.mp_inbox_boxes[node]
        box.configure(state="normal")
        box.delete("1.0", "end")
        if not msgs:
            box.insert("end", " Inbox kosong\n")
        else:
            for sender, isi in msgs:
                box.insert("end", f" [{sender}] {isi}\n\n")
        box.configure(state="disabled")
        self.mp_counter_vars[node].set("0 pesan")
        self.mp_sc_recv.set(self.model_mp.stats["total_terima"])
        self.mp_log.write(f"[{_ts()}] {node} membuka inbox\n", "recv")

    def _mp_reset(self):
        self.model_mp = MessagePassingModel()
        self.model_mp.tambah_node("NodeA")
        self.model_mp.tambah_node("NodeB")
        self.model_mp.tambah_node("NodeC")
        self.mp_canvas.delete("all")
        self._mp_init_canvas()
        self.mp_log.clear()
        for node, box in self.mp_inbox_boxes.items():
            box.configure(state="normal")
            box.delete("1.0", "end")
            box.configure(state="disabled")
            self.mp_counter_vars[node].set("0 pesan")
        self.mp_sc_send.set("—")
        self.mp_sc_recv.set("—")

    # ══════════════════════════════════════════
    #  TAB 4 — PERBANDINGAN
    # ══════════════════════════════════════════
    def _build_tab_cmp(self):
        tab = self._frames["cmp"]

        top_row = tk.Frame(tab, bg=C["bg"])
        top_row.pack(fill="x", pady=(0, 8))
        self._btn(top_row, "Perbarui Data", self._cmp_refresh, C["cmp"]).pack(side="left")

        # Canvas diagram - Bar Chart
        chart_card2 = self._card(tab, "Diagram Perbandingan: Statistik Aktivitas", C["cmp"])
        chart_card2.pack(fill="x", pady=(0, 8))
        self.cmp_canvas2 = tk.Canvas(chart_card2, bg=C["card"], height=240,
                                     highlightthickness=0)
        self.cmp_canvas2.pack(fill="x", padx=10, pady=(0, 10))

        # Tabel karakteristik
        char_card = self._card(tab, "Penjelasan Karakteristik Model Komunikasi", C["cmp"])
        char_card.pack(fill="x", pady=(0, 8))

        cols = ("Model", "Tipe", "Pola", "Coupling", "Latensi", "Skalabilitas", "Gunakan Ketika")
        tree = ttk.Treeview(char_card, columns=cols, show="headings", height=3)
        for col, w in zip(cols, [120, 80, 80, 80, 90, 100, 210]):
            tree.heading(col, text=col)
            tree.column(col, width=w, anchor="center")
        tree.insert("", "end", values=("Request-Response", "Sinkron", "1-ke-1", "Tight", "Rendah", "Sedang", "Memerlukan konfirmasi instan"), tags=("rr",))
        tree.insert("", "end", values=("Publish-Subscribe", "Asinkron", "1-ke-N", "Loose", "Tinggi", "Sangat Baik", "Notifikasi broadcast ke banyak klien"), tags=("ps",))
        tree.insert("", "end", values=("Message Passing", "Asinkron", "1-ke-N", "Loose", "Tinggi", "Baik", "Komunikasi asinkron antar node/service"), tags=("mp",))
        tree.tag_configure("rr", foreground=C["rr"])
        tree.tag_configure("ps", foreground=C["ps"])
        tree.tag_configure("mp", foreground=C["mp"])
        tree.pack(fill="x", padx=12, pady=(0, 10))

        # Statistik simulasi stat cards
        stat_card = self._card(tab, "Statistik Hasil Simulasi", C["cmp"])
        stat_card.pack(fill="x", pady=(0, 8))

        sg = tk.Frame(stat_card, bg=C["card"])
        sg.pack(fill="x", padx=12, pady=(4, 8))
        self.cmp_sc = {}
        labels = [
            ("rr_req", "RR Request", C["rr"]),
            ("rr_lat", "RR Avg Latency", C["rr"]),
            ("ps_pub", "PS Publish", C["ps"]),
            ("ps_recv","PS Diterima",  C["ps"]),
            ("mp_send","MP Terkirim",  C["mp"]),
            ("mp_recv","MP Dibaca",    C["mp"]),
        ]
        for i, (k, lbl, col) in enumerate(labels):
            w = StatCard(sg, lbl, col)
            w.grid(row=0, column=i, sticky="ew", padx=3)
            self.cmp_sc[k] = w
        for i in range(6):
            sg.columnconfigure(i, weight=1)

        # Analisis
        analysis_card = self._card(tab, "Ringkasan Perbandingan", C["cmp"])
        analysis_card.pack(fill="both", expand=True, pady=(0, 0))
        self.cmp_log = LogBox(analysis_card, height=5)
        self.cmp_log.pack(fill="both", expand=True, padx=8, pady=(0, 10))

    def _cmp_refresh(self):
        s_rr = self.model_rr.stats
        s_ps = self.model_ps.stats
        s_mp = self.model_mp.stats
        self.cmp_sc["rr_req"].set(s_rr["total_request"])
        self.cmp_sc["rr_lat"].set(f"{s_rr['rata_latency']} ms")
        self.cmp_sc["ps_pub"].set(s_ps["total_publish"])
        self.cmp_sc["ps_recv"].set(s_ps["total_terima"])
        self.cmp_sc["mp_send"].set(s_mp["total_kirim"])
        self.cmp_sc["mp_recv"].set(s_mp["total_terima"])

        self._cmp_draw_bar_chart()

        self.cmp_log.clear()
        self.cmp_log.write("ANALISIS PERBANDINGAN MODEL\n\n", "send")
        self.cmp_log.write(f"Request-Response  : {s_rr['total_request']} request | "
                           f"latency {s_rr['rata_latency']} ms\n", "ok")
        self.cmp_log.write(f"Publish-Subscribe : {s_ps['total_publish']} publish | "
                           f"{s_ps['total_terima']} diterima\n", "ok")
        self.cmp_log.write(f"Message Passing   : {s_mp['total_kirim']} terkirim | "
                           f"{s_mp['total_terima']} dibaca\n\n", "ok")
        self.cmp_log.write(
            "REKOMENDASI:\n"
            "- RR: Untuk transaksi sinkron yang memerlukan konfirmasi instan\n"
            "- PS: Untuk notifikasi broadcast ke banyak penerima\n"
            "- MP: Untuk komunikasi asinkron antar node dengan inbox",
            "info"
        )

    def _cmp_draw_bar_chart(self):
        """Bar chart: Statistik Aktivitas"""
        canvas = self.cmp_canvas2
        canvas.delete("all")
        
        w = canvas.winfo_width() or 900
        h = 220

        # Get stats
        s_rr = self.model_rr.stats
        s_ps = self.model_ps.stats
        s_mp = self.model_mp.stats

        # Data untuk chart: (label, nilai_rr, nilai_ps, nilai_mp)
        max_val = max(
            s_rr["total_request"],
            s_ps["total_publish"],
            s_mp["total_kirim"],
            s_ps["total_terima"],
            s_mp["total_terima"],
            1  # prevent div by zero
        )

        data = [
            ("Laporan Kirim", s_rr["total_request"], s_ps["total_publish"], s_mp["total_kirim"]),
            ("Laporan Terima", 0, s_ps["total_terima"], s_mp["total_terima"]),
        ]

        # Axis setup
        pad_l, pad_r, pad_t, pad_b = 70, 30, 30, 50
        ax_x1, ax_x2 = pad_l, w - pad_r
        ax_y1, ax_y2 = pad_t, h - pad_b

        # Axis lines
        canvas.create_line(ax_x1, ax_y2, ax_x2, ax_y2, fill=C["border"], width=2)
        canvas.create_line(ax_x1, ax_y2, ax_x1, ax_y1, fill=C["border"], width=2)

        # Y-axis labels and grid lines with numbers
        usable_h = ax_y2 - ax_y1
        step_count = 5
        for i in range(step_count + 1):
            y = ax_y2 - (usable_h * i / step_count)
            val = int(max_val * i / step_count)
            canvas.create_line(ax_x1 - 5, y, ax_x1, y, fill=C["border"], width=1)
            canvas.create_text(ax_x1 - 15, y, text=str(val), fill=C["txt2"],
                             font=("Helvetica", 7), anchor="e")
            if i < step_count:
                canvas.create_line(ax_x1, y, ax_x2, y, fill="#E8EAED", width=1)

        # Y-axis label
        canvas.create_text(ax_x1 - 45, (ax_y1 + ax_y2) // 2,
                          text="Jumlah", fill=C["txt2"],
                          font=("Helvetica", 8), justify="center")
        
        # X-axis label
        canvas.create_text((ax_x1 + ax_x2) // 2, ax_y2 + 40,
                          text="Tipe Aktivitas",
                          fill=C["txt2"], font=("Helvetica", 8))

        usable_w = ax_x2 - ax_x1
        usable_h = ax_y2 - ax_y1

        # Draw bars
        bar_width = usable_w / (len(data) * 4 + 1)
        colors = [C["rr"], C["ps"], C["mp"]]
        labels_short = ["RR", "PS", "MP"]

        for row_idx, (category, val_rr, val_ps, val_mp) in enumerate(data):
            vals = [val_rr, val_ps, val_mp]
            bar_x_start = ax_x1 + (row_idx + 0.5) * usable_w / len(data)

            for col_idx, (val, col, lbl) in enumerate(zip(vals, colors, labels_short)):
                # Bar position
                x1 = bar_x_start - bar_width * 1.5 + col_idx * bar_width * 1.2
                bar_height = (val / max_val) * usable_h if max_val > 0 else 0
                y1 = ax_y2 - bar_height
                y2 = ax_y2

                # Draw bar
                canvas.create_rectangle(x1, y1, x1 + bar_width * 0.9, y2,
                                       fill=col, outline=col, width=1)
                
                # Value label on top
                if val > 0:
                    canvas.create_text((x1 + x1 + bar_width * 0.9) / 2, y1 - 5,
                                      text=str(int(val)), fill=col,
                                      font=("Helvetica", 7, "bold"))

            # Category label
            canvas.create_text(bar_x_start, ax_y2 + 15,
                             text=category, fill=C["txt"],
                             font=("Helvetica", 8, "bold"))

        # Legend
        legend_items = [("RR", C["rr"]), ("PS", C["ps"]), ("MP", C["mp"])]
        legend_x = ax_x1 + 10
        legend_y = ax_y1 + 10
        for i, (lbl, col) in enumerate(legend_items):
            r = 6
            canvas.create_rectangle(legend_x + i * 60, legend_y - r,
                                   legend_x + i * 60 + r * 2, legend_y + r,
                                   fill=col, outline=col)
            canvas.create_text(legend_x + i * 60 + 15, legend_y,
                             text=lbl, fill=C["txt2"],
                             font=("Helvetica", 7), anchor="w")


# ─────────────────────────────────────────────
#  UTILITAS
# ─────────────────────────────────────────────
def _ts():
    return datetime.now().strftime("%H:%M:%S")


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = App()
    app.mainloop()
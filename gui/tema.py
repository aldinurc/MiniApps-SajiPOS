"""Warna, font, gaya ttk, dan helper tampilan yang dipakai semua layar."""
from types import SimpleNamespace
from tkinter import ttk
from tkinter import font as tkfont

BG = "#f5f1ec"
ACCENT = "#c0562b"
ACCENT_DARK = "#9e4421"
TEXT = "#2b2b2b"
MEJA_WARNA = {
    "Kosong": ("#e3f1e5", "#2e7d32"),
    "Terisi": ("#fff1b8", "#6b5300"),
    "Dimasak": ("#ffd9a8", "#7a3e00"),
    "Belum Bayar": ("#f8c9c9", "#8e1b1b"),
}
MEJA_DIPILIH = (ACCENT, "white")
WARNA_PRIORITAS = {"hijau": "#d8f0da", "kuning": "#fff1b8", "merah": "#f8c9c9"}


def rp(n):
    return "Rp " + f"{int(n):,}".replace(",", ".")


def pesan_error(e):
    return str(e.args[0]) if e.args else str(e)


def buat_font(root):
    base = tkfont.nametofont("TkDefaultFont")
    base.configure(size=10)
    family = base.actual("family")
    return SimpleNamespace(
        bold=tkfont.Font(family=family, size=10, weight="bold"),
        title=tkfont.Font(family=family, size=18, weight="bold"),
        head=tkfont.Font(family=family, size=12, weight="bold"),
        total=tkfont.Font(family=family, size=14, weight="bold"),
        meja=tkfont.Font(family=family, size=10, weight="bold"),
    )


def setup_style(root, f):
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=BG, foreground=TEXT)
    s.configure("TFrame", background=BG)
    s.configure("TLabel", background=BG, foreground=TEXT)
    s.configure("TLabelframe", background=BG, bordercolor="#d8cfc4")
    s.configure("TLabelframe.Label", background=BG, foreground=ACCENT_DARK, font=f.head)
    s.configure("TNotebook", background=BG, borderwidth=0)
    s.configure("TNotebook.Tab", padding=(12, 8), font=f.bold, background="#e6ddd2")
    s.map("TNotebook.Tab", background=[("selected", "white")],
          foreground=[("selected", ACCENT_DARK)])
    s.configure("Treeview", rowheight=28, background="white",
                fieldbackground="white", bordercolor="#d8cfc4")
    s.configure("Treeview.Heading", font=f.bold, background="#ece4da",
                foreground=TEXT, padding=6)
    s.map("Treeview", background=[("selected", "#f2c9b4")],
          foreground=[("selected", TEXT)])
    s.configure("TButton", padding=(12, 7))
    s.configure("Accent.TButton", background=ACCENT, foreground="white",
                font=f.bold, padding=(14, 9))
    s.map("Accent.TButton", background=[("active", ACCENT_DARK), ("disabled", "#cdbfb3")])
    s.configure("Danger.TButton", foreground="#b00020", padding=(12, 7))
    s.configure("Total.TLabel", font=f.total, foreground=ACCENT_DARK)
    s.configure("Head.TLabel", font=f.head)

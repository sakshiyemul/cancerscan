"""
CancerScan – AI Powered Lung Cancer Detection System
Login & Registration System
Futuristic Anti-Gravity Glassmorphism Theme
"""
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk, ImageEnhance, ImageFilter
import database
import os
import sys
import re
import math
import random
import time

# ── Ensure DB ────────────────────────────────────────────────────────────────
database.init_db()

# ── Constants ─────────────────────────────────────────────────────────────────
WIN_W, WIN_H   = 1280, 780
BG_DARK        = "#080515"
PURPLE_BG      = "#1A1333"
PURPLE_MID     = "#2D1F5E"
PURPLE_ACCENT  = "#7B5EA7"
CYAN           = "#00D4FF"
CYAN_DARK      = "#007A99"
CYAN_GLOW      = "#00FFFF"
CYAN_DIM       = "#0A3A4F"
CYAN_BORDER    = "#00B4D8"
# Transparent card colors (very dark with alpha-like effect)
GLASS_BG       = "#0F0C20"
GLASS_FIELD    = "#1A1530"
CARD_ALPHA     = "#110E22"
CARD_BORDER    = "#2A2248"
WHITE          = "#FFFFFF"
OFF_WHITE      = "#E8E4F0"
LIGHT_TEXT     = "#C8C0D8"
MUTED_TEXT     = "#8878A8"
ERROR_RED      = "#FF4757"
SUCCESS_GREEN  = "#00D4AA"
BORDER_COLOR   = "#2A2248"
GLOW_OUTER     = "#0A0820"
GLOW_MID       = "#15112B"
GLOW_INNER     = "#201A38"
BG_IMG_PATH    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "LoginImage.jpg")

# Fonts
_FONT_FAMILY   = "Segoe UI"
FONT_TITLE     = (_FONT_FAMILY, 28, "bold")
FONT_TITLE_LG  = (_FONT_FAMILY, 34, "bold")
FONT_SUB       = (_FONT_FAMILY, 11)
FONT_LABEL     = (_FONT_FAMILY, 10, "bold")
FONT_INPUT     = (_FONT_FAMILY, 11)
FONT_BTN       = (_FONT_FAMILY, 12, "bold")
FONT_LINK      = (_FONT_FAMILY, 9)
FONT_LINK_BOLD = (_FONT_FAMILY, 9, "bold underline")
FONT_SMALL     = (_FONT_FAMILY, 9)
FONT_ICON      = (_FONT_FAMILY, 28)
FONT_TINY      = (_FONT_FAMILY, 7)

# ═══════════════════════════════════════════════════════════════════════════════
#  PARTICLE SYSTEM  (floating tech particles for atmosphere)
# ═══════════════════════════════════════════════════════════════════════════════
class Particle:
    def __init__(self, w, h):
        self.reset(w, h)

    def reset(self, w, h):
        self.x  = random.uniform(0, w)
        self.y  = random.uniform(0, h)
        self.vx = random.uniform(-0.3, 0.3)
        self.vy = random.uniform(-0.5, -0.08)
        self.r  = random.uniform(1.0, 3.0)
        self.alpha = random.uniform(0.2, 0.85)
        self.life  = random.uniform(80, 260)
        self.age   = 0

    def step(self, w, h):
        self.x  += self.vx
        self.y  += self.vy
        self.age += 1
        if self.age > self.life or self.x < 0 or self.x > w or self.y < 0:
            self.reset(w, h)


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN APPLICATION
# ═══════════════════════════════════════════════════════════════════════════════
class CancerScanApp:
    def __init__(self, root):
        self.root = root
        self.root.title("CancerScan – AI Powered Lung Cancer Detection")
        self.root.geometry(f"{WIN_W}x{WIN_H}")
        self.root.resizable(True, True)
        self.root.configure(bg=BG_DARK)

        self._bg_photo    = None
        self._show_pw     = False
        self._show_reg_pw = False
        self._show_reg_cpw= False
        self._particles   = []
        self._anim_running= True
        self._current_page= "login"   # "login" | "register"
        self._float_tick  = 0         # counter for floating animation

        # ── Canvas (full window) ──────────────────────────────────────────────
        self.canvas = tk.Canvas(root, bg=BG_DARK, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # ── Init particles  (more particles = more atmosphere) ────────────────
        for _ in range(80):
            self._particles.append(Particle(WIN_W, WIN_H))

        # ── Build pages ───────────────────────────────────────────────────────
        self._build_login_page()
        self._build_register_page()

        # ── Draw & animate ────────────────────────────────────────────────────
        self.root.bind("<Configure>", self._on_resize)
        self._draw_bg()
        self._animate()

        # ── Show login first ──────────────────────────────────────────────────
        self.root.after(80, self._show_login)

    # ─────────────────────────────────────────────────────────────────────────
    #  BACKGROUND  (dark overlay on lung image)
    # ─────────────────────────────────────────────────────────────────────────
    def _draw_bg(self):
        w = self.root.winfo_width()  or WIN_W
        h = self.root.winfo_height() or WIN_H
        self.canvas.delete("bg")

        try:
            img = Image.open(BG_IMG_PATH).convert("RGB")
            ir  = img.width / img.height
            wr  = w / h
            if wr > ir:
                nw, nh = w, int(w / ir)
            else:
                nh, nw = h, int(h * ir)
            img = img.resize((nw, nh), Image.LANCZOS)
            lft = (nw - w) // 2
            top = (nh - h) // 2
            img = img.crop((lft, top, lft + w, top + h))
            # Moderate darken + slight blur for depth (keep image visible)
            img = ImageEnhance.Brightness(img).enhance(0.50)
            img = img.filter(ImageFilter.GaussianBlur(radius=3))
            self._bg_photo = ImageTk.PhotoImage(img)
            self.canvas.create_image(0, 0, anchor="nw", image=self._bg_photo, tags="bg")
        except Exception:
            self.canvas.create_rectangle(0, 0, w, h, fill=BG_DARK, outline="", tags="bg")

        self._raise_all()

    # ─────────────────────────────────────────────────────────────────────────
    #  ANIMATION  (particles + floating card)
    # ─────────────────────────────────────────────────────────────────────────
    def _animate(self):
        if not self._anim_running:
            return
        w = self.root.winfo_width()  or WIN_W
        h = self.root.winfo_height() or WIN_H
        self.canvas.delete("particle")
        if self._current_page != "login":
            for p in self._particles:
                p.step(w, h)
                frac = 1 - p.age / max(p.life, 1)
                bright = int(140 * frac * p.alpha)
                r_c = min(255, bright + 80)
                g_c = min(255, bright + 40)
                b_c = min(255, bright + 140)
                color = f"#{r_c:02x}{g_c:02x}{b_c:02x}"
                x, y, r = p.x, p.y, p.r * frac
                if r > 0.4:
                    self.canvas.create_oval(x-r, y-r, x+r, y+r, fill=color, outline="", tags="particle")

        # ── Floating card animation (gentle sine wave) ────────────────────────
        self._float_tick += 1
        float_offset = math.sin(self._float_tick * 0.025) * 6  # ±6px gentle bob
        if self._current_page == "login":
            cx = int(w * 0.70)
            cy = h // 2 + int(float_offset)
            self.canvas.coords(self._login_win, cx, cy)
        else:
            cx = w // 2
            cy = h // 2 + int(float_offset)
            self.canvas.coords(self._reg_win, cx, cy)

        self._raise_all()
        self.root.after(40, self._animate)

    def _raise_all(self):
        for tag in ("login_glow", "login_card", "reg_card"):
            self.canvas.tag_raise(tag)

    def _on_resize(self, event):
        if event.widget == self.root:
            self._draw_bg()

    # ─────────────────────────────────────────────────────────────────────────
    #  HELPERS  (glassmorphism widgets)
    # ─────────────────────────────────────────────────────────────────────────
    def _glow_glass_frame(self, tag, padx=50, pady=20):
        """
        Multi-layered glow frame to simulate glassmorphism with neon border.
        Layers: outer glow → mid glow → cyan border → glass card
        """
        # Outer glow layer (soft shadow)
        glow3 = tk.Frame(self.canvas, bg=GLOW_OUTER, padx=6, pady=6)
        # Mid glow layer
        glow2 = tk.Frame(glow3, bg=GLOW_MID, padx=3, pady=3)
        glow2.pack(fill="both", expand=True)
        # Inner glow / cyan border
        glow1 = tk.Frame(glow2, bg=GLOW_INNER, padx=1, pady=1)
        glow1.pack(fill="both", expand=True)
        # Actual glass card
        inner = tk.Frame(glow1, bg=CARD_ALPHA, padx=padx, pady=pady)
        inner.pack(fill="both", expand=True)
        return glow3, inner

    def _glass_frame(self, tag, padx=45, pady=25):
        """Standard glassmorphism frame for registration page."""
        outer = tk.Frame(self.canvas, bg=BORDER_COLOR, padx=1, pady=1)
        inner = tk.Frame(outer, bg=CARD_ALPHA, padx=padx, pady=pady)
        inner.pack(fill="both", expand=True)
        return outer, inner

    def _section_label(self, parent, text, bg=None):
        bg = bg or CARD_ALPHA
        tk.Label(parent, text=text, font=FONT_LABEL,
                 bg=bg, fg=LIGHT_TEXT).pack(anchor="w", pady=(6, 2))

    def _glass_input(self, parent, show=""):
        """Transparent-feeling input with glowing focus outline."""
        frame = tk.Frame(parent, bg=GLASS_FIELD, highlightbackground=BORDER_COLOR,
                         highlightthickness=1, highlightcolor=CYAN)
        frame.pack(fill=tk.X, pady=(0, 2))
        e = tk.Entry(frame, font=FONT_INPUT, bg=GLASS_FIELD, fg=WHITE,
                     insertbackground=CYAN_GLOW, relief="flat", show=show,
                     highlightthickness=0, bd=6)
        e.pack(fill=tk.X, ipady=4, padx=4)
        # Neon glow on focus
        e.bind("<FocusIn>",  lambda ev: frame.config(highlightbackground=CYAN, highlightthickness=2))
        e.bind("<FocusOut>", lambda ev: frame.config(highlightbackground=BORDER_COLOR, highlightthickness=1))
        return e

    def _input_field(self, parent, placeholder="", show=""):
        """Legacy input for registration page."""
        frame = tk.Frame(parent, bg=GLASS_FIELD, highlightbackground=BORDER_COLOR,
                         highlightthickness=1)
        frame.pack(fill=tk.X, pady=(0, 2))
        e = tk.Entry(frame, font=FONT_INPUT, bg=GLASS_FIELD, fg=WHITE,
                     insertbackground=CYAN, relief="flat", show=show,
                     highlightthickness=0, bd=5)
        e.pack(fill=tk.X, ipady=3, padx=4)
        e.bind("<FocusIn>",  lambda ev: frame.config(highlightbackground=CYAN))
        e.bind("<FocusOut>", lambda ev: frame.config(highlightbackground=BORDER_COLOR))
        return e

    def _error_label(self, parent, bg=None):
        bg = bg or CARD_ALPHA
        lbl = tk.Label(parent, text="", font=FONT_SMALL,
                       bg=bg, fg=ERROR_RED)
        lbl.pack(anchor="w")
        return lbl

    def _glow_button(self, parent, text, command, width=28):
        """Gradient-like glow button with neon hover pulse."""
        # Outer glow wrapper
        btn_glow = tk.Frame(parent, bg=CYAN_DIM, padx=2, pady=2)
        btn_glow.pack(fill=tk.X, pady=(14, 6))
        btn = tk.Button(btn_glow, text=text, command=command,
                        bg=CYAN, fg=BG_DARK, font=FONT_BTN,
                        relief="flat", cursor="hand2",
                        width=width, pady=8, bd=0,
                        activebackground=CYAN_GLOW, activeforeground=BG_DARK)
        btn.pack(fill=tk.X)
        # Neon pulse hover
        btn.bind("<Enter>", lambda e: (btn.config(bg=CYAN_GLOW), btn_glow.config(bg=CYAN)))
        btn.bind("<Leave>", lambda e: (btn.config(bg=CYAN), btn_glow.config(bg=CYAN_DIM)))
        return btn

    def _cyan_button(self, parent, text, command, width=28):
        """Standard button for registration page."""
        btn = tk.Button(parent, text=text, command=command,
                        bg=CYAN, fg=BG_DARK, font=FONT_BTN,
                        relief="flat", cursor="hand2",
                        width=width, pady=7, bd=0,
                        activebackground=CYAN_GLOW, activeforeground=BG_DARK)
        btn.pack(fill=tk.X, pady=(12, 4))
        btn.bind("<Enter>", lambda e: btn.config(bg=CYAN_GLOW))
        btn.bind("<Leave>", lambda e: btn.config(bg=CYAN))
        return btn

    def _link_label(self, parent, text, command, bg=None):
        bg = bg or CARD_ALPHA
        lbl = tk.Label(parent, text=text, font=FONT_LINK,
                       bg=bg, fg=CYAN, cursor="hand2")
        lbl.bind("<Button-1>", lambda e: command())
        lbl.bind("<Enter>", lambda e: lbl.config(fg=CYAN_GLOW))
        lbl.bind("<Leave>", lambda e: lbl.config(fg=CYAN))
        return lbl

    # ─────────────────────────────────────────────────────────────────────────
    #  LOGIN PAGE  (Transparent Glassmorphism Card)
    # ─────────────────────────────────────────────────────────────────────────
    def _build_login_page(self):
        BG = CARD_ALPHA  # transparent-look background
        FG_FIELD = GLASS_FIELD

        # ── Outer card with subtle border ─────────────────────────────────────
        outer = tk.Frame(self.canvas, bg=CARD_BORDER, padx=1, pady=1)
        card = tk.Frame(outer, bg=BG, padx=52, pady=40)
        card.pack(fill="both", expand=True)
        self._login_outer = outer
        self._login_card  = card

        # ── Logo + App Name ───────────────────────────────────────────────────
        brand = tk.Frame(card, bg=BG)
        brand.pack(anchor="w", pady=(0, 6))
        tk.Label(brand, text="🫁", font=(_FONT_FAMILY, 22),
                 bg=BG, fg=CYAN).pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(brand, text="CancerScan", font=(_FONT_FAMILY, 14, "bold"),
                 bg=BG, fg=OFF_WHITE).pack(side=tk.LEFT)

        # ── Title ─────────────────────────────────────────────────────────────
        tk.Label(card, text="Welcome Back", font=FONT_TITLE_LG,
                 bg=BG, fg=WHITE).pack(anchor="w", pady=(8, 2))
        tk.Label(card, text="Sign in to continue to your dashboard",
                 font=FONT_SUB, bg=BG, fg=MUTED_TEXT).pack(anchor="w", pady=(0, 22))

        # ── Username Field ────────────────────────────────────────────────────
        tk.Label(card, text="Username", font=FONT_LABEL,
                 bg=BG, fg=OFF_WHITE).pack(anchor="w", pady=(0, 4))
        user_frame = tk.Frame(card, bg=FG_FIELD, highlightbackground=BORDER_COLOR,
                              highlightthickness=1, highlightcolor=PURPLE_ACCENT)
        user_frame.pack(fill=tk.X, pady=(0, 4))
        self._l_user = tk.Entry(user_frame, font=FONT_INPUT, bg=FG_FIELD, fg=WHITE,
                                insertbackground=WHITE, relief="flat",
                                highlightthickness=0, bd=8)
        self._l_user.pack(fill=tk.X, ipady=3, padx=4)
        self._l_user.insert(0, "Enter your username")
        self._l_user.config(fg=MUTED_TEXT)
        self._l_user.bind("<FocusIn>", lambda e: (
            (self._l_user.delete(0, tk.END), self._l_user.config(fg=WHITE))
            if self._l_user.get() == "Enter your username" else None,
            user_frame.config(highlightbackground=PURPLE_ACCENT, highlightthickness=2)
        ))
        self._l_user.bind("<FocusOut>", lambda e: (
            (self._l_user.insert(0, "Enter your username"), self._l_user.config(fg=MUTED_TEXT))
            if not self._l_user.get() else None,
            user_frame.config(highlightbackground=BORDER_COLOR, highlightthickness=1)
        ))
        self._l_user_err = self._error_label(card)

        # ── Password Field ────────────────────────────────────────────────────
        tk.Label(card, text="Password", font=FONT_LABEL,
                 bg=BG, fg=OFF_WHITE).pack(anchor="w", pady=(10, 4))
        pw_frame = tk.Frame(card, bg=FG_FIELD,
                            highlightbackground=BORDER_COLOR, highlightthickness=1,
                            highlightcolor=PURPLE_ACCENT)
        pw_frame.pack(fill=tk.X, pady=(0, 4))
        self._l_pass = tk.Entry(pw_frame, font=FONT_INPUT, bg=FG_FIELD,
                                fg=WHITE, insertbackground=WHITE, relief="flat",
                                show="•", highlightthickness=0, bd=8)
        self._l_pass.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=3, padx=4)
        self._l_pass.bind("<FocusIn>",  lambda e: pw_frame.config(highlightbackground=PURPLE_ACCENT, highlightthickness=2))
        self._l_pass.bind("<FocusOut>", lambda e: pw_frame.config(highlightbackground=BORDER_COLOR, highlightthickness=1))
        self._l_eye_btn = tk.Button(pw_frame, text="👁", bg=FG_FIELD, fg=MUTED_TEXT,
                                    relief="flat", bd=0, cursor="hand2", font=(_FONT_FAMILY, 11),
                                    command=self._toggle_login_pw,
                                    activebackground=FG_FIELD, activeforeground=WHITE)
        self._l_eye_btn.pack(side=tk.RIGHT, padx=10)
        self._l_pass_err = self._error_label(card)

        # ── Forgot Password ───────────────────────────────────────────────────
        forgot_row = tk.Frame(card, bg=BG)
        forgot_row.pack(fill=tk.X, pady=(2, 14))
        tk.Label(forgot_row, text="Forgot your password?", font=FONT_LINK,
                 bg=BG, fg=MUTED_TEXT).pack(side=tk.LEFT)
        reset_lbl = tk.Label(forgot_row, text=" Reset Password", font=FONT_LINK_BOLD,
                             bg=BG, fg=WHITE, cursor="hand2")
        reset_lbl.pack(side=tk.LEFT)
        reset_lbl.bind("<Button-1>", lambda e: self._forgot_pw())
        reset_lbl.bind("<Enter>", lambda e: reset_lbl.config(fg=CYAN))
        reset_lbl.bind("<Leave>", lambda e: reset_lbl.config(fg=WHITE))

        # ── Role Selection ────────────────────────────────────────────────────
        self._role = tk.StringVar(value="pathologist")
        role_row = tk.Frame(card, bg=BG)
        role_row.pack(fill=tk.X, pady=(0, 6))
        tk.Label(role_row, text="Login as:", font=FONT_SMALL,
                 bg=BG, fg=MUTED_TEXT).pack(side=tk.LEFT, padx=(0, 8))
        for val, txt in [("pathologist", "Pathologist"), ("admin", "Admin")]:
            tk.Radiobutton(role_row, text=txt, variable=self._role, value=val,
                           bg=BG, fg=LIGHT_TEXT, selectcolor=FG_FIELD,
                           activebackground=BG, font=FONT_SMALL,
                           activeforeground=WHITE).pack(side=tk.LEFT, padx=(0, 10))

        # ── Login Button (gradient-like glow) ─────────────────────────────────
        btn_glow = tk.Frame(card, bg=PURPLE_ACCENT, padx=2, pady=2)
        btn_glow.pack(fill=tk.X, pady=(6, 14))
        login_btn = tk.Button(btn_glow, text="Sign In", command=self._do_login,
                              bg=WHITE, fg="#1A1333", font=FONT_BTN,
                              relief="flat", cursor="hand2",
                              pady=10, bd=0,
                              activebackground="#E0E0E0", activeforeground="#1A1333")
        login_btn.pack(fill=tk.X)
        login_btn.bind("<Enter>", lambda e: (login_btn.config(bg="#F0F0F0"), btn_glow.config(bg=CYAN)))
        login_btn.bind("<Leave>", lambda e: (login_btn.config(bg=WHITE), btn_glow.config(bg=PURPLE_ACCENT)))

        # ── Sign Up Footer ────────────────────────────────────────────────────
        footer = tk.Frame(card, bg=BG)
        footer.pack(pady=(0, 0))
        tk.Label(footer, text="Don't have an account?", font=FONT_LINK,
                 bg=BG, fg=MUTED_TEXT).pack(side=tk.LEFT)
        signup_lbl = tk.Label(footer, text=" Sign Up", font=FONT_LINK_BOLD,
                              bg=BG, fg=WHITE, cursor="hand2")
        signup_lbl.pack(side=tk.LEFT)
        signup_lbl.bind("<Button-1>", lambda e: self._show_register())
        signup_lbl.bind("<Enter>", lambda e: signup_lbl.config(fg=CYAN))
        signup_lbl.bind("<Leave>", lambda e: signup_lbl.config(fg=WHITE))

        # ── Place on canvas (right side, centered vertically) ─────────────────
        self._login_win = self.canvas.create_window(
            int(WIN_W * 0.72), WIN_H // 2,
            window=outer, anchor="center", tags=("login_card",)
        )

    def _toggle_login_pw(self):
        self._show_pw = not self._show_pw
        self._l_pass.config(show="" if self._show_pw else "•")
        self._l_eye_btn.config(text="🙈" if self._show_pw else "👁")

    def _do_login(self):
        user = self._l_user.get().strip()
        if user in ("Username", "Enter your username"):
            user = ""
        pw   = self._l_pass.get().strip()
        ok   = True

        self._l_user_err.config(text="")
        self._l_pass_err.config(text="")

        if not user:
            self._l_user_err.config(text="⚠ Username cannot be empty")
            ok = False
        if not pw:
            self._l_pass_err.config(text="⚠ Password cannot be empty")
            ok = False
        elif len(pw) < 6:
            self._l_pass_err.config(text="⚠ Password must be at least 6 characters")
            ok = False
        if not ok:
            return

        db_role = database.verify_user(user, pw)
        if db_role:
            selected = self._role.get()
            if db_role == selected:
                self._anim_running = False
                self.root.destroy()
                self._launch_app(db_role)
            else:
                messagebox.showerror("Access Denied",
                    f"Your account role is '{db_role}', not '{selected}'.\nPlease select the correct role.")
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")

    def _forgot_pw(self):
        messagebox.showinfo("Forgot Password",
            "Please contact your system administrator to reset your password.")

    def _launch_app(self, role):
        if role == "admin":
            os.system("python admin_panel.py")
        elif role == "pathologist":
            os.system("python test_ui3.py")

    # ─────────────────────────────────────────────────────────────────────────
    #  REGISTER PAGE  (Phase 3)
    # ─────────────────────────────────────────────────────────────────────────
    def _build_register_page(self):
        BG = CARD_ALPHA
        FG_FIELD = GLASS_FIELD

        # ── Outer card ────────────────────────────────────────────────────────
        outer = tk.Frame(self.canvas, bg=CARD_BORDER, padx=1, pady=1)
        card = tk.Frame(outer, bg=BG, padx=40, pady=25)
        card.pack(fill="both", expand=True)
        self._reg_outer = outer
        self._reg_card  = card

        # ── Title ─────────────────────────────────────────────────────────────
        brand = tk.Frame(card, bg=BG)
        brand.pack(anchor="w", pady=(0, 4))
        tk.Label(brand, text="🫁", font=(_FONT_FAMILY, 18),
                 bg=BG, fg=CYAN).pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(brand, text="CancerScan", font=(_FONT_FAMILY, 12, "bold"),
                 bg=BG, fg=OFF_WHITE).pack(side=tk.LEFT)

        tk.Label(card, text="Create Account",
                 font=(_FONT_FAMILY, 22, "bold"),
                 bg=BG, fg=WHITE).pack(anchor="w", pady=(6, 2))
        tk.Label(card, text="Register as a Pathologist",
                 font=FONT_SUB, bg=BG, fg=MUTED_TEXT).pack(anchor="w")
        tk.Frame(card, bg=CYAN, height=2, width=80).pack(anchor="w", pady=(8, 14))

        # ── Two-column grid ───────────────────────────────────────────────────
        def col_field(parent, col, label, show=""):
            col_fr = tk.Frame(parent, bg=BG, padx=6)
            col_fr.grid(row=0, column=col, sticky="ew", padx=4)
            parent.columnconfigure(col, weight=1)
            tk.Label(col_fr, text=label, font=FONT_SMALL,
                     bg=BG, fg=LIGHT_TEXT).pack(anchor="w", pady=(4, 1))
            # Input field
            frame = tk.Frame(col_fr, bg=FG_FIELD, highlightbackground=BORDER_COLOR,
                             highlightthickness=1, highlightcolor=PURPLE_ACCENT)
            frame.pack(fill=tk.X, pady=(0, 2))
            e = tk.Entry(frame, font=FONT_INPUT, bg=FG_FIELD, fg=WHITE,
                         insertbackground=WHITE, relief="flat", show=show,
                         highlightthickness=0, bd=6)
            e.pack(fill=tk.X, ipady=2, padx=4)
            e.bind("<FocusIn>",  lambda ev: frame.config(highlightbackground=PURPLE_ACCENT, highlightthickness=2))
            e.bind("<FocusOut>", lambda ev: frame.config(highlightbackground=BORDER_COLOR, highlightthickness=1))
            err = self._error_label(col_fr)
            return e, err

        grid = tk.Frame(card, bg=BG)
        grid.pack(fill=tk.X)
        self._r_name, self._r_name_err     = col_field(grid, 0, "👤 Full Name")
        self._r_email, self._r_email_err   = col_field(grid, 1, "✉️ Email")

        grid2 = tk.Frame(card, bg=BG)
        grid2.pack(fill=tk.X, pady=(4, 0))
        self._r_mobile, self._r_mobile_err = col_field(grid2, 0, "📱 Mobile (10 digits)")
        self._r_hosp, _                    = col_field(grid2, 1, "🏥 Hospital / Organization")

        grid3 = tk.Frame(card, bg=BG)
        grid3.pack(fill=tk.X, pady=(4, 0))
        self._r_lic, self._r_lic_err       = col_field(grid3, 0, "🪪 Medical License ID")
        self._r_uname, self._r_uname_err   = col_field(grid3, 1, "🔑 Username")

        grid4 = tk.Frame(card, bg=BG)
        grid4.pack(fill=tk.X, pady=(4, 0))
        self._r_pw, self._r_pw_err         = col_field(grid4, 0, "🔒 Password (min 6)", show="•")
        self._r_cpw, self._r_cpw_err       = col_field(grid4, 1, "🔒 Confirm Password", show="•")

        # Show/Hide for passwords
        self._reg_show_pw = False
        def _toggle_reg_pw():
            self._reg_show_pw = not self._reg_show_pw
            self._r_pw.config(show="" if self._reg_show_pw else "•")
            self._r_cpw.config(show="" if self._reg_show_pw else "•")
        eye_btn = tk.Button(card, text="👁 Show / Hide passwords",
                  command=_toggle_reg_pw, bg=BG, fg=MUTED_TEXT,
                  relief="flat", font=FONT_SMALL, cursor="hand2",
                  bd=0, activebackground=BG, activeforeground=WHITE)
        eye_btn.pack(anchor="w", pady=(2, 0))

        # ── Success msg ───────────────────────────────────────────────────────
        self._r_success = tk.Label(card, text="", font=FONT_SMALL,
                                   bg=BG, fg=SUCCESS_GREEN)
        self._r_success.pack(anchor="w")

        # ── Register Button ───────────────────────────────────────────────────
        btn_glow = tk.Frame(card, bg=PURPLE_ACCENT, padx=2, pady=2)
        btn_glow.pack(fill=tk.X, pady=(8, 8))
        reg_btn = tk.Button(btn_glow, text="✅  Register", command=self._do_register,
                            bg=WHITE, fg="#1A1333", font=FONT_BTN,
                            relief="flat", cursor="hand2",
                            pady=8, bd=0,
                            activebackground="#E0E0E0", activeforeground="#1A1333")
        reg_btn.pack(fill=tk.X)
        reg_btn.bind("<Enter>", lambda e: (reg_btn.config(bg="#F0F0F0"), btn_glow.config(bg=CYAN)))
        reg_btn.bind("<Leave>", lambda e: (reg_btn.config(bg=WHITE), btn_glow.config(bg=PURPLE_ACCENT)))

        # ── Back to login ─────────────────────────────────────────────────────
        back = tk.Frame(card, bg=BG)
        back.pack(fill=tk.X, pady=(4, 0))
        back_lbl = tk.Label(back, text="← Back to Login", font=FONT_LINK_BOLD,
                            bg=BG, fg=WHITE, cursor="hand2")
        back_lbl.pack(side=tk.LEFT)
        back_lbl.bind("<Button-1>", lambda e: self._show_login())
        back_lbl.bind("<Enter>", lambda e: back_lbl.config(fg=CYAN))
        back_lbl.bind("<Leave>", lambda e: back_lbl.config(fg=WHITE))

        # ── Place on canvas (centered, hidden initially) ──────────────────────
        self._reg_win = self.canvas.create_window(
            WIN_W // 2, WIN_H // 2,
            window=outer, anchor="center", tags=("reg_card",)
        )
        self.canvas.itemconfigure(self._reg_win, state="hidden")

    def _do_register(self):
        # Gather
        name   = self._r_name.get().strip()
        email  = self._r_email.get().strip()
        mobile = self._r_mobile.get().strip()
        hosp   = self._r_hosp.get().strip()
        lic    = self._r_lic.get().strip()
        uname  = self._r_uname.get().strip()
        pw     = self._r_pw.get().strip()
        cpw    = self._r_cpw.get().strip()

        # Reset errors
        for lbl in [self._r_name_err, self._r_email_err, self._r_mobile_err,
                    self._r_lic_err, self._r_uname_err, self._r_pw_err, self._r_cpw_err]:
            lbl.config(text="")
        self._r_success.config(text="")

        ok = True
        def err(lbl, msg):
            nonlocal ok
            lbl.config(text=f"⚠ {msg}")
            ok = False

        if not name:
            err(self._r_name_err, "Full name is required")
        if not email or not re.match(r"^[\w.+-]+@[\w-]+\.\w+$", email):
            err(self._r_email_err, "Enter a valid email address")
        if not mobile.isdigit() or len(mobile) != 10:
            err(self._r_mobile_err, "Mobile must be exactly 10 digits")
        if not lic:
            err(self._r_lic_err, "License ID is required")
        if not uname:
            err(self._r_uname_err, "Username is required")
        if len(pw) < 6:
            err(self._r_pw_err, "Password must be ≥ 6 characters")
        if pw != cpw:
            err(self._r_cpw_err, "Passwords do not match")

        if not ok:
            return

        # Check duplicates via database
        try:
            existing = database.verify_user(uname, pw)
            conn = database.get_connection()
            cur  = conn.cursor()
            cur.execute("SELECT id FROM users WHERE username = ?", (uname,))
            if cur.fetchone():
                err(self._r_uname_err, "Username already taken")
                ok = False
            conn.close()
        except Exception:
            pass

        if not ok:
            return

        # Save user
        try:
            success = database.add_user({
                "username": uname,
                "password": pw,
                "role": "pathologist",
                "full_name": name,
                "email": email,
                "mobile": mobile,
                "hospital": hosp,
                "license_id": lic,
            })
            if success:
                self._r_success.config(text="✅ Registration successful! Redirecting to login...")
                self.root.after(2000, self._show_login)
            else:
                messagebox.showerror("Error", "Registration failed. Please try again.")
        except Exception as ex:
            try:
                database.add_user({"username": uname, "password": pw, "role": "pathologist"})
                self._r_success.config(text="✅ Registration successful! Redirecting to login...")
                self.root.after(2000, self._show_login)
            except Exception as ex2:
                messagebox.showerror("Error", f"Registration failed:\n{ex2}")

    # ─────────────────────────────────────────────────────────────────────────
    #  PAGE SWITCHING  (Phase 4)
    # ─────────────────────────────────────────────────────────────────────────
    def _show_login(self):
        self._current_page = "login"
        self.canvas.itemconfigure(self._reg_win, state="hidden")
        self.canvas.itemconfigure(self._login_win, state="normal")
        self._raise_all()

    def _show_register(self):
        self._current_page = "register"
        self.canvas.itemconfigure(self._login_win, state="hidden")
        self.canvas.itemconfigure(self._reg_win, state="normal")
        self._raise_all()


# ═══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    root = tk.Tk()
    app  = CancerScanApp(root)
    root.update()
    app._draw_bg()
    root.mainloop()

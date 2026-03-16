#!/usr/bin/env python3
"""
Neko Desktop — Neko Atsume-inspired desktop pet with multi-cat visits.

Folder structure:
  cat-playtime/
  ├── desktop_pet.py          (this file)
  ├── assets/
  │   ├── cats/
  │   │   ├── Classic/        idle.png, active.png, sleep.png
  │   │   ├── Cheddar/        idle.png, idle2.png, active.png, active2.png, sleep.png
  │   │   └── ...             (one folder per cat)
  │   └── ui/
  │       ├── yard_bg.png
  │       ├── bowl_empty.png
  │       └── bowl_full.png
  ├── data/
  │   └── save_data.json
  ├── requirements.txt
  └── README.md
"""

import tkinter as tk
from PIL import Image, ImageTk, ImageDraw
import random
import json
import os

# ─── Paths ───────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(BASE_DIR, "assets")
CAT_DIR = os.path.join(ASSET_DIR, "cats")
UI_DIR = os.path.join(ASSET_DIR, "ui")
DATA_DIR = os.path.join(BASE_DIR, "data")
SAVE_FILE = os.path.join(DATA_DIR, "save_data.json")

# ─── Sizes ───────────────────────────────────────────────────────────────────
BG_SIZE = (520, 380)
CAT_SIZE = (110, 110)
BOWL_SIZE = (80, 50)
MAX_VISITORS = 3

# Where cats sit in the yard (x, y)
CAT_SLOTS = [(110, 210), (260, 235), (410, 205)]
BOWL_POS = (260, 300)

# ─── Timing (ms) ─────────────────────────────────────────────────────────────
ENGINE_TICK = 8_000
STATE_CYCLE = 6_000
ANIM_TICK = 500
FIRST_VISIT = 2_000
CLICK_ACTIVE_DURATION = 3_000

# ─── Probabilities ───────────────────────────────────────────────────────────
VISIT_CHANCE_EMPTY = 0.25
VISIT_CHANCE_FULL = 0.80
RARE_CHANCE = 0.30
LEAVE_CHANCE = 0.12
FISH_PER_VISIT = 5
REFILL_COST = 3

# ─── Cat Catalog ─────────────────────────────────────────────────────────────
# Each cat: folder name under assets/cats/, type, and state->filenames mapping.
# To add a new cat: create a folder, add pngs, add entry here.
CAT_CATALOG = {
    "Classic": {
        "type": "Common",
        "states": {
            "idle":   ["idle.png"],
            "active": ["active.png"],
            "sleep":  ["sleep.png"],
        },
    },
    "Cheddar": {
        "type": "Rare",
        "states": {
            "idle":   ["idle.png", "idle2.png"],
            "active": ["active.png", "active2.png"],
            "sleep":  ["sleep.png"],
        },
    },
    "Cloudy": {
        "type": "Common",
        "states": {
            "idle":   ["idle.png"],
            "active": ["active.png"],
            "sleep":  ["sleep.png"],
        },
    },
    "Marmalade": {
        "type": "Common",
        "states": {
            "idle":   ["idle.png"],
            "active": ["active.png", "active2.png"],
            "sleep":  ["sleep.png", "sleep2.png"],
        },
    },
    "Sashimi": {
        "type": "Common",
        "states": {
            "idle":   ["idle.png", "idle2.png"],
            "active": ["idle.png"],
            "sleep":  ["sleep.png"],
        },
    },
    "Sorbet": {
        "type": "Common",
        "states": {
            "idle":   ["idle.png"],
            "active": ["idle.png"],
            "sleep":  ["sleep.png"],
        },
    },
    "JamesBond": {
        "type": "Rare",
        "states": {
            "idle":   ["active.png"],
            "active": ["active.png"],
            "sleep":  ["sleep.png"],
        },
    },
    "Jeeves": {
        "type": "Rare",
        "states": {
            "idle":   ["idle.png"],
            "active": ["idle.png"],
            "sleep":  ["idle.png"],
        },
    },
}

STATES = ["idle", "active", "sleep"]
STATE_EMOJI = {"idle": "😺", "active": "😸", "sleep": "😴"}


# ─── Sprite Loading (NO aggressive bg removal) ──────────────────────────────

def load_image(path, size):
    """Load and resize an image. Returns None if missing."""
    try:
        img = Image.open(path).convert("RGBA")
        img = img.resize(size, Image.LANCZOS)
        return ImageTk.PhotoImage(img)
    except (FileNotFoundError, OSError):
        return None


def make_placeholder(size, color, label="?"):
    """Colored square fallback."""
    img = Image.new("RGBA", size, color)
    d = ImageDraw.Draw(img)
    d.text((size[0] // 2, size[1] // 2), label, fill="white", anchor="mm")
    return ImageTk.PhotoImage(img)


def load_cat_sprites():
    """Load all cat sprites from assets/cats/<name>/. Returns nested dict."""
    sprites = {}
    colors = ["#FFA500", "#FF6347", "#B0C4DE", "#FF8C00",
              "#FA8072", "#FFB6C1", "#2F4F4F", "#708090"]
    for i, (name, info) in enumerate(CAT_CATALOG.items()):
        sprites[name] = {}
        cat_folder = os.path.join(CAT_DIR, name)
        for state, filenames in info["states"].items():
            frames = []
            for fn in filenames:
                path = os.path.join(cat_folder, fn)
                img = load_image(path, CAT_SIZE)
                if img is None:
                    print(f"[!] Missing: {path}")
                    img = make_placeholder(CAT_SIZE, colors[i % len(colors)], name[0])
                frames.append(img)
            sprites[name][state] = frames
    return sprites


# ─── Save Data ───────────────────────────────────────────────────────────────

class SaveData:
    def __init__(self):
        self.silver_fish = 10
        self.cats_seen = []
        self.total_visits = 0
        self._load()

    def _load(self):
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE) as f:
                    d = json.load(f)
                self.silver_fish = d.get("silver_fish", 10)
                self.cats_seen = d.get("cats_seen", [])
                self.total_visits = d.get("total_visits", 0)
            except (json.JSONDecodeError, IOError):
                pass

    def save(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(SAVE_FILE, "w") as f:
            json.dump({
                "silver_fish": self.silver_fish,
                "cats_seen": self.cats_seen,
                "total_visits": self.total_visits,
            }, f)

    def deposit(self, n):
        self.silver_fish += n
        self.save()

    def spend(self, n):
        if self.silver_fish >= n:
            self.silver_fish -= n
            self.save()
            return True
        return False

    def record(self, name):
        self.total_visits += 1
        if name not in self.cats_seen:
            self.cats_seen.append(name)
        self.save()


# ─── Visitor ─────────────────────────────────────────────────────────────────

class Visitor:
    def __init__(self, name, slot):
        self.name = name
        self.slot = slot
        self.state = "idle"
        self.frame = 0
        self.clicked = False

    def cycle_state(self):
        if self.clicked:
            return
        self.state = random.choice(STATES)
        self.frame = 0

    def set_active(self):
        self.clicked = True
        self.state = "active"
        self.frame = 0

    def clear_click(self):
        self.clicked = False

    def tick_frame(self):
        self.frame += 1


# ─── App ─────────────────────────────────────────────────────────────────────

class NekoDeskApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Neko Desktop")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.config(bg="white")
        try:
            self.root.wm_attributes("-transparentcolor", "white")
        except tk.TclError:
            pass

        self.save = SaveData()
        self.sprites = load_cat_sprites()
        self.food_full = False
        self.visitors = []
        self.drag = {"x": 0, "y": 0}
        self.notif_timer = None

        # Load UI images
        self.bg_img = load_image(os.path.join(UI_DIR, "yard_bg.png"), BG_SIZE)
        self.bowl_empty_img = load_image(os.path.join(UI_DIR, "bowl_empty.png"), BOWL_SIZE)
        self.bowl_full_img = load_image(os.path.join(UI_DIR, "bowl_full.png"), BOWL_SIZE)

        if not self.bg_img:
            self.bg_img = make_placeholder(BG_SIZE, "#86BB6A", "Yard")
        if not self.bowl_empty_img:
            self.bowl_empty_img = make_placeholder(BOWL_SIZE, "#A09080", "Empty")
        if not self.bowl_full_img:
            self.bowl_full_img = make_placeholder(BOWL_SIZE, "#D2A050", "Full")

        self._build_ui()
        self._bind_events()
        self._position()
        self._render()

        # Start loops
        self._engine_loop()
        self._state_loop()
        self._anim_loop()
        self.root.after(FIRST_VISIT, self._force_first_visit)

        self.root.mainloop()

    # ── UI Build ──

    def _build_ui(self):
        W, H = BG_SIZE
        top_pad = 40
        total_h = H + top_pad

        self.canvas = tk.Canvas(self.root, width=W, height=total_h,
                                bg="white", highlightthickness=0)
        self.canvas.pack()

        # Background
        self.canvas.create_image(W // 2, top_pad + H // 2, image=self.bg_img)

        # Notification bar
        self.notif_bg = self.canvas.create_rectangle(
            10, 5, W - 10, 35, fill="#1a1a2e", outline="#333355",
            width=2, state="hidden")
        self.notif_text = self.canvas.create_text(
            W // 2, 20, text="", fill="#FFD700",
            font=("Arial", 10, "bold"), state="hidden")

        # Bowl (always visible)
        bx, by = BOWL_POS
        self.bowl_item = self.canvas.create_image(
            bx, top_pad + by, image=self.bowl_empty_img)
        self.bowl_label = self.canvas.create_text(
            bx, top_pad + by + 32, text="Empty — Right-click to refill!",
            fill="#553300", font=("Arial", 8, "bold"))

        # Cat slots (sprite + name + state emoji)
        self.cat_items = []
        self.name_items = []
        self.emoji_items = []
        for cx, cy in CAT_SLOTS:
            cat = self.canvas.create_image(cx, top_pad + cy, state="hidden")
            name = self.canvas.create_text(
                cx, top_pad + cy + CAT_SIZE[1] // 2 + 14, text="",
                fill="#FFD700", font=("Arial", 9, "bold"), state="hidden")
            emoji = self.canvas.create_text(
                cx, top_pad + cy - CAT_SIZE[1] // 2 - 12, text="",
                fill="white", font=("Arial", 14), state="hidden")
            self.cat_items.append(cat)
            self.name_items.append(name)
            self.emoji_items.append(emoji)

        # Fish counter (bottom right)
        self.fish_text = self.canvas.create_text(
            W - 15, total_h - 12, text="", anchor="e",
            fill="#1a1a2e", font=("Arial", 10, "bold"))

        # Visitor count (bottom left)
        self.count_text = self.canvas.create_text(
            15, total_h - 12, text="", anchor="w",
            fill="#1a1a2e", font=("Arial", 9))

        self.top_pad = top_pad

    def _position(self):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - BG_SIZE[0]) // 2
        y = sh - BG_SIZE[1] - 120
        self.root.geometry(f"+{x}+{y}")

    # ── Rendering ──

    def _render(self):
        occupied = {v.slot for v in self.visitors}

        for i in range(MAX_VISITORS):
            if i in occupied:
                v = next(vis for vis in self.visitors if vis.slot == i)
                frames = self.sprites[v.name].get(v.state,
                         self.sprites[v.name]["idle"])
                img = frames[v.frame % len(frames)]
                self.canvas.itemconfig(self.cat_items[i], image=img, state="normal")

                cat_type = CAT_CATALOG[v.name]["type"]
                star = "⭐ " if cat_type == "Rare" else ""
                self.canvas.itemconfig(self.name_items[i],
                                       text=f"{star}{v.name}", state="normal")
                self.canvas.itemconfig(self.emoji_items[i],
                                       text=STATE_EMOJI.get(v.state, ""),
                                       state="normal")
            else:
                self.canvas.itemconfig(self.cat_items[i], state="hidden")
                self.canvas.itemconfig(self.name_items[i], state="hidden")
                self.canvas.itemconfig(self.emoji_items[i], state="hidden")

        # Bowl
        if self.food_full:
            self.canvas.itemconfig(self.bowl_item, image=self.bowl_full_img)
            self.canvas.itemconfig(self.bowl_label, text="🍣 Bowl: FULL",
                                   fill="#228B22")
        else:
            self.canvas.itemconfig(self.bowl_item, image=self.bowl_empty_img)
            cost_msg = f"Empty (right-click to refill, {REFILL_COST} fish)"
            self.canvas.itemconfig(self.bowl_label, text=cost_msg, fill="#884400")

        # Counters
        self.canvas.itemconfig(self.fish_text,
                               text=f"🐟 {self.save.silver_fish} Silver Fish")
        n = len(self.visitors)
        self.canvas.itemconfig(self.count_text,
                               text=f"🐱 {n}/{MAX_VISITORS} cats visiting"
                               if n else "🐱 Yard is empty...")

    # ── Visit Engine ──

    def _engine_loop(self):
        # Departures
        leaving = [v for v in self.visitors if random.random() < LEAVE_CHANCE]
        for v in leaving:
            self.visitors.remove(v)
            self.save.deposit(FISH_PER_VISIT)
            self._notify(f"🐟 {v.name} left you {FISH_PER_VISIT} Silver Fish!")

        # Arrivals
        occupied_slots = {v.slot for v in self.visitors}
        visiting_names = {v.name for v in self.visitors}

        for slot in range(MAX_VISITORS):
            if slot in occupied_slots:
                continue
            chance = VISIT_CHANCE_FULL if self.food_full else VISIT_CHANCE_EMPTY
            if random.random() > chance:
                continue

            # Pick cat
            if self.food_full and random.random() < RARE_CHANCE:
                pool = [n for n, c in CAT_CATALOG.items()
                        if c["type"] == "Rare" and n not in visiting_names]
            else:
                pool = [n for n, c in CAT_CATALOG.items()
                        if c["type"] == "Common" and n not in visiting_names]
            if not pool:
                pool = [n for n in CAT_CATALOG if n not in visiting_names]
            if not pool:
                break

            name = random.choice(pool)
            self.visitors.append(Visitor(name, slot))
            visiting_names.add(name)
            self.save.record(name)

            cat_type = CAT_CATALOG[name]["type"]
            label = f"⭐ {name}" if cat_type == "Rare" else name
            self._notify(f"🐱 {label} came to visit!")

        # Food consumed when cats arrive
        if self.visitors and self.food_full:
            self.food_full = False

        self._render()
        self.root.after(ENGINE_TICK, self._engine_loop)

    def _force_first_visit(self):
        if self.visitors:
            return
        pool = [n for n, c in CAT_CATALOG.items() if c["type"] == "Common"]
        name = random.choice(pool)
        self.visitors.append(Visitor(name, 1))  # center slot
        self.save.record(name)
        self._notify(f"🐱 {name} came to visit!")
        self._render()

    # ── State Cycling ──

    def _state_loop(self):
        for v in self.visitors:
            v.cycle_state()
        self._render()
        self.root.after(STATE_CYCLE, self._state_loop)

    # ── Animation ──

    def _anim_loop(self):
        for v in self.visitors:
            v.tick_frame()
        if self.visitors:
            self._render()
        self.root.after(ANIM_TICK, self._anim_loop)

    # ── Click on Cat ──

    def _on_cat_click(self, event):
        """Check if click hit a visiting cat, make it active."""
        for v in self.visitors:
            cx, cy = CAT_SLOTS[v.slot]
            cy += self.top_pad
            half = CAT_SIZE[0] // 2
            if (cx - half <= event.x <= cx + half and
                    cy - half <= event.y <= cy + half):
                v.set_active()
                self.save.deposit(1)
                self._notify(f"❤️ You petted {v.name}! +1 fish")
                self._render()
                self.root.after(CLICK_ACTIVE_DURATION, lambda vis=v: self._reset_click(vis))
                return

    def _reset_click(self, v):
        if v in self.visitors:
            v.clear_click()
            v.cycle_state()
            self._render()

    # ── Notifications ──

    def _notify(self, msg):
        if self.notif_timer:
            self.root.after_cancel(self.notif_timer)
        self.canvas.itemconfig(self.notif_bg, state="normal")
        self.canvas.itemconfig(self.notif_text, text=msg, state="normal")
        self.notif_timer = self.root.after(4000, self._hide_notif)

    def _hide_notif(self):
        self.canvas.itemconfig(self.notif_bg, state="hidden")
        self.canvas.itemconfig(self.notif_text, state="hidden")

    # ── Drag ──

    def _bind_events(self):
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-3>", self._show_menu)

    def _on_press(self, event):
        self.drag["x"] = event.x
        self.drag["y"] = event.y
        self.drag["moved"] = False

    def _on_drag(self, event):
        dx = event.x - self.drag["x"]
        dy = event.y - self.drag["y"]
        if abs(dx) > 3 or abs(dy) > 3:
            self.drag["moved"] = True
        x = self.root.winfo_x() + dx
        y = self.root.winfo_y() + dy
        self.root.geometry(f"+{x}+{y}")

    def _on_release(self, event):
        if not self.drag.get("moved", False):
            # Check bowl click first
            if self._on_bowl_click(event):
                return
            self._on_cat_click(event)

    # ── Click on Bowl ──

    def _on_bowl_click(self, event):
        """Check if click hit the bowl, refill if possible."""
        bx, by = BOWL_POS
        by += self.top_pad
        bw, bh = BOWL_SIZE
        if (bx - bw // 2 <= event.x <= bx + bw // 2 and
                by - bh // 2 <= event.y <= by + bh // 2):
            if self.food_full:
                self._notify("🍣 Bowl is already full!")
            elif self.save.silver_fish >= REFILL_COST:
                self._refill()
            else:
                self._notify(f"🐟 Need {REFILL_COST} fish to refill!")
            return True
        return False

    # ── Right-Click Menu ──

    def _show_menu(self, event):
        m = tk.Menu(self.root, tearoff=0, font=("Arial", 10),
                    bg="#1a1a2e", fg="white",
                    activebackground="#16213e", activeforeground="#FFD700")

        m.add_command(label=f"🐟 Silver Fish: {self.save.silver_fish}",
                      state="disabled")
        m.add_command(label=f"📊 Total Visits: {self.save.total_visits}",
                      state="disabled")
        m.add_separator()

        # Bowl
        if self.food_full:
            m.add_command(label="🍣 Bowl is full!", state="disabled")
        else:
            if self.save.silver_fish >= REFILL_COST:
                m.add_command(label=f"🍣 Refill Bowl (-{REFILL_COST} fish)",
                              command=self._refill)
            else:
                m.add_command(
                    label=f"🍣 Refill Bowl (need {REFILL_COST} fish)",
                    state="disabled")

        m.add_separator()

        # Current visitors
        if self.visitors:
            for v in self.visitors:
                t = CAT_CATALOG[v.name]["type"]
                e = STATE_EMOJI.get(v.state, "")
                star = "⭐ " if t == "Rare" else ""
                m.add_command(label=f"  {e} {star}{v.name} ({v.state})",
                              state="disabled")
        else:
            m.add_command(label="  🐱 No visitors...", state="disabled")

        m.add_separator()

        # Catbook
        seen = self.save.cats_seen
        total = len(CAT_CATALOG)
        m.add_command(label=f"📒 Catbook ({len(seen)}/{total})",
                      state="disabled")
        for name, info in CAT_CATALOG.items():
            if name in seen:
                star = "⭐" if info["type"] == "Rare" else " •"
                m.add_command(label=f"   {star} {name}", state="disabled")
            else:
                m.add_command(label="    ? ? ?", state="disabled")

        m.add_separator()
        m.add_command(label="❌ Quit", command=self._quit)
        m.tk_popup(event.x_root, event.y_root)

    def _refill(self):
        if self.save.spend(REFILL_COST):
            self.food_full = True
            self._notify("🍣 Bowl refilled! More cats incoming!")
            self._render()

    def _quit(self):
        self.save.save()
        self.root.destroy()


if __name__ == "__main__":
    NekoDeskApp()

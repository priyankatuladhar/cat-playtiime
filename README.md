# 🐱 Desktop Pet - Cat Playtime

A lightweight Neko Atsume-inspired desktop companion built with tkinter.

## Setup

```bash
pip install -r requirements.txt
python desktop_pet.py
```

## Controls

- **Left-click + drag** the cat to move it around your screen
- **Right-click** to open the menu:
  - **Place Food** — costs 1 fish, attracts a rare cat (30% chance)
  - **Status** — toggle the fish/state display
  - **Quit** — save and exit

## How It Works

- The cat sits on top of all windows (always-on-top, frameless)
- Every 30 seconds it randomly switches between idle, sleeping, and active states
- You earn **1 fish per minute** just for having the cat on screen
- Placing food may attract a **rare visitor** (+5 bonus fish)
- Fish count and cats seen are saved to `save_data.json`

## Swapping Images

Edit the `IMAGES` dict in `desktop_pet.py`:

```python
IMAGES = {
    "idle":   "your_idle_cat.png",
    "sleep":  "your_sleeping_cat.png",
    "active": "your_active_cat.png",
    "rare":   "your_rare_cat.png",
    "food":   "your_food_bowl.png",
}
```

All images are resized to 128×128 (pet) or 64×64 (food) automatically.

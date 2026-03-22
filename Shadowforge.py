
import tkinter as tk
from tkinter import ttk, messagebox
import random
import json
from pathlib import Path

# =========================
# Shadowforge
# =========================
TILE = 50
MAP_W = 12
MAP_H = 12
SAVE_FILE = Path("shadowforge_save.json")

TILE_COLORS = {
    "grass": "#2f6b2f",
    "forest": "#244d2f",
    "water": "#1f4f8f",
    "mountain": "#6c707b",
    "town": "#6b4b2f",
    "dungeon": "#4a2a4a",
    "castle": "#3b3f63",
    "shrine": "#5b5b7a",
}

WEAPONS = [
    ("Fists", 0, 0),
    ("Rusty Sword", 4, 20),
    ("Knight Blade", 8, 45),
    ("Dragon Fang", 13, 90),
]

ARMORS = [
    ("Cloth", 0, 0),
    ("Leather", 2, 18),
    ("Chainmail", 5, 40),
    ("Titan Plate", 9, 85),
]

ENEMY_TYPES = [
    {"name": "Slime", "hp": (18, 28), "atk": (3, 6), "gold": (5, 10), "xp": (4, 7), "color": "#62ff7a"},
    {"name": "Goblin", "hp": (25, 38), "atk": (5, 9), "gold": (8, 14), "xp": (6, 10), "color": "#ffcc4d"},
    {"name": "Skeleton", "hp": (30, 45), "atk": (7, 11), "gold": (10, 18), "xp": (8, 13), "color": "#e5e5e5"},
    {"name": "Orc", "hp": (40, 55), "atk": (8, 14), "gold": (12, 22), "xp": (10, 16), "color": "#ff8a5b"},
]

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

class Shadowforge:
    def __init__(self, root):
        self.root = root
        self.root.title("Shadowforge")
        self.root.geometry("1220x920")
        self.root.configure(bg="#0f1116")
        self.root.resizable(False, False)

        self.settings = {
            "fullscreen": False,
            "gold_ui": True,
        }

        self._setup_style()

        self.menu_frame = ttk.Frame(self.root)
        self.game_frame = ttk.Frame(self.root)
        self.pause_overlay = None
        self.battle_win = None

        self.build_menu()
        self.build_game_ui()
        self.show_menu()

        self.root.bind("<Escape>", self.toggle_pause)
        self.root.bind("<F11>", self.toggle_fullscreen)

        self.load_menu_state()

    # =========================
    # STYLE
    # =========================
    def _setup_style(self):
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except Exception:
            pass

        self.style.configure("TFrame", background="#0f1116")
        self.style.configure("Card.TFrame", background="#171b22")
        self.style.configure("Top.TFrame", background="#13171e")
        self.style.configure("Title.TLabel", background="#0f1116", foreground="#ffffff", font=("Segoe UI", 24, "bold"))
        self.style.configure("Sub.TLabel", background="#0f1116", foreground="#b7c0d6", font=("Segoe UI", 10))
        self.style.configure("Stat.TLabel", background="#171b22", foreground="#f5f7fb", font=("Segoe UI", 10, "bold"))
        self.style.configure("Small.TLabel", background="#171b22", foreground="#c8d0df", font=("Segoe UI", 9))
        self.style.configure("Menu.TButton", font=("Segoe UI", 11, "bold"), padding=10)
        self.style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=8)

    # =========================
    # HELPERS
    # =========================
    def log(self, msg):
        self.log_box.config(state="normal")
        self.log_box.insert(tk.END, msg + "\n")
        self.log_box.see(tk.END)
        self.log_box.config(state="disabled")

    def is_boss_at(self, x, y):
        return any(
            b.get("x") == x and b.get("y") == y and not b.get("defeated", False)
            for b in getattr(self, "bosses", [])
        )

    def set_buttons(self, battle_active):
        state = "normal" if battle_active else "disabled"
        for btn in [self.attack_btn, self.special_btn, self.item_btn, self.guard_btn, self.run_btn]:
            btn.config(state=state)

    def update_menu_continue(self):
        self.continue_btn.config(state=("normal" if SAVE_FILE.exists() else "disabled"))

    def refresh_shop_text(self):
        if not hasattr(self, "shop_text"):
            return
        p = self.player
        idx_w = next((i for i, w in enumerate(WEAPONS) if w[0] == p["weapon"]), 0)
        idx_a = next((i for i, a in enumerate(ARMORS) if a[0] == p["armor_name"]), 0)
        next_w = WEAPONS[min(idx_w + 1, len(WEAPONS) - 1)]
        next_a = ARMORS[min(idx_a + 1, len(ARMORS) - 1)]
        self.shop_text.config(state="normal")
        self.shop_text.delete("1.0", tk.END)
        self.shop_text.insert(
            "end",
            f"Potion ............. 8 gold\n"
            f"Elixir .............. 18 gold\n"
            f"Weapon Upgrade ...... {next_w[2]} gold\n"
            f"Armor Upgrade ....... {next_a[2]} gold\n\n"
            f"Weapon: {p['weapon']} (+{p['weapon_bonus']})\n"
            f"Armor: {p['armor_name']} ({p['armor']})\n"
            f"Gold: {p['gold']}\n"
        )
        self.shop_text.config(state="disabled")

    # =========================
    # MENU
    # =========================
    def build_menu(self):
        for w in self.menu_frame.winfo_children():
            w.destroy()

        self.menu_frame.pack(fill="both", expand=True)

        banner = ttk.Frame(self.menu_frame, style="Card.TFrame")
        banner.place(relx=0.5, rely=0.5, anchor="center", width=640, height=520)

        title = ttk.Label(banner, text="SHADOWFORGE", style="Title.TLabel")
        title.pack(pady=(28, 4))

        sub = ttk.Label(
            banner,
            text="Ultra Steam-Style RPG Edition",
            background="#171b22",
            foreground="#d3dcf2",
            font=("Segoe UI", 12, "bold")
        )
        sub.pack()

        desc = (
            "A polished turn-based RPG with a menu, settings, achievements,\n"
            "save/load, boss phases, shop, quests, inventory, and battle UI."
        )
        ttk.Label(banner, text=desc, style="Small.TLabel", justify="center").pack(pady=18)

        btns = ttk.Frame(banner, style="Card.TFrame")
        btns.pack(pady=10)

        ttk.Button(btns, text="New Game", style="Menu.TButton", width=20, command=self.start_new_game).grid(row=0, column=0, padx=6, pady=6)
        self.continue_btn = ttk.Button(btns, text="Continue", style="Menu.TButton", width=20, command=self.continue_game)
        self.continue_btn.grid(row=1, column=0, padx=6, pady=6)
        ttk.Button(btns, text="Achievements", style="Menu.TButton", width=20, command=self.show_achievements).grid(row=2, column=0, padx=6, pady=6)
        ttk.Button(btns, text="Settings", style="Menu.TButton", width=20, command=self.open_settings).grid(row=3, column=0, padx=6, pady=6)
        ttk.Button(btns, text="Quit", style="Menu.TButton", width=20, command=self.root.destroy).grid(row=4, column=0, padx=6, pady=6)

        footer = ttk.Label(
            banner,
            text="Tip: Use WASD or arrow keys. Press Esc to pause. F11 toggles fullscreen.",
            background="#171b22",
            foreground="#8f9bb5"
        )
        footer.pack(side="bottom", pady=12)

    def show_menu(self):
        self.game_frame.pack_forget()
        self.menu_frame.pack(fill="both", expand=True)
        self.update_menu_continue()

    def load_menu_state(self):
        self.update_menu_continue()

    # =========================
    # GAME UI
    # =========================
    def build_game_ui(self):
        for w in self.game_frame.winfo_children():
            w.destroy()

        top = ttk.Frame(self.game_frame)
        top.pack(fill="both", expand=True, padx=12, pady=12)

        left = ttk.Frame(top)
        left.grid(row=0, column=0, sticky="n")

        right = ttk.Frame(top)
        right.grid(row=0, column=1, sticky="n", padx=(12, 0))

        bottom = ttk.Frame(self.game_frame)
        bottom.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        header = ttk.Frame(left)
        header.pack(fill="x", pady=(0, 10))
        ttk.Label(header, text="SHADOWFORGE", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="Forge your legend in the Ashen Realm.", style="Sub.TLabel").pack(anchor="w")

        map_wrap = ttk.Frame(left, style="Card.TFrame")
        map_wrap.pack()

        self.canvas = tk.Canvas(map_wrap, width=MAP_W * TILE, height=MAP_H * TILE, bg="#0b0d12", highlightthickness=0)
        self.canvas.pack(padx=10, pady=10)

        control_row = ttk.Frame(left)
        control_row.pack(fill="x", pady=(10, 0))

        move_card = ttk.Frame(control_row, style="Card.TFrame")
        move_card.grid(row=0, column=0, padx=(0, 10), sticky="n")
        ttk.Label(move_card, text="Movement", style="Stat.TLabel").pack(pady=(10, 4))
        grid = ttk.Frame(move_card, style="Card.TFrame")
        grid.pack(padx=8, pady=(0, 10))
        ttk.Button(grid, text="↑", width=5, command=lambda: self.try_move(0, -1)).grid(row=0, column=1, pady=2)
        ttk.Button(grid, text="←", width=5, command=lambda: self.try_move(-1, 0)).grid(row=1, column=0, padx=2)
        ttk.Button(grid, text="↓", width=5, command=lambda: self.try_move(0, 1)).grid(row=1, column=1, padx=2)
        ttk.Button(grid, text="→", width=5, command=lambda: self.try_move(1, 0)).grid(row=1, column=2, padx=2)

        actions = ttk.Frame(control_row, style="Card.TFrame")
        actions.grid(row=0, column=1, sticky="n")
        ttk.Label(actions, text="Actions", style="Stat.TLabel").pack(pady=(10, 4))
        row1 = ttk.Frame(actions, style="Card.TFrame")
        row1.pack(padx=8, pady=3)
        ttk.Button(row1, text="Shop", width=12, command=self.open_shop).grid(row=0, column=0, padx=3, pady=3)
        ttk.Button(row1, text="Rest", width=12, command=self.rest_at_town).grid(row=0, column=1, padx=3, pady=3)
        row2 = ttk.Frame(actions, style="Card.TFrame")
        row2.pack(padx=8, pady=3)
        ttk.Button(row2, text="Save", width=12, command=self.save_game).grid(row=0, column=0, padx=3, pady=3)
        ttk.Button(row2, text="Pause", width=12, command=self.toggle_pause).grid(row=0, column=1, padx=3, pady=3)
        row3 = ttk.Frame(actions, style="Card.TFrame")
        row3.pack(padx=8, pady=(3, 10))
        ttk.Button(row3, text="Menu", width=12, command=self.return_to_menu).grid(row=0, column=0, padx=3, pady=3)
        ttk.Button(row3, text="New Game", width=12, command=self.start_new_game).grid(row=0, column=1, padx=3, pady=3)

        self.stats_card = ttk.Frame(right, style="Card.TFrame")
        self.stats_card.pack(fill="x", pady=(0, 12))
        ttk.Label(self.stats_card, text="Player", style="Stat.TLabel").pack(anchor="w", padx=10, pady=(10, 4))
        self.stats_label = ttk.Label(self.stats_card, text="", style="Small.TLabel", justify="left")
        self.stats_label.pack(anchor="w", padx=10, pady=(0, 10))

        self.enemy_card = ttk.Frame(right, style="Card.TFrame")
        self.enemy_card.pack(fill="x", pady=(0, 12))
        ttk.Label(self.enemy_card, text="Enemy", style="Stat.TLabel").pack(anchor="w", padx=10, pady=(10, 4))
        self.enemy_label = ttk.Label(self.enemy_card, text="No enemy selected", style="Small.TLabel", justify="left")
        self.enemy_label.pack(anchor="w", padx=10, pady=(0, 10))

        self.quest_card = ttk.Frame(right, style="Card.TFrame")
        self.quest_card.pack(fill="x", pady=(0, 12))
        ttk.Label(self.quest_card, text="Quests", style="Stat.TLabel").pack(anchor="w", padx=10, pady=(10, 4))
        self.quest_label = ttk.Label(self.quest_card, text="", style="Small.TLabel", justify="left")
        self.quest_label.pack(anchor="w", padx=10, pady=(0, 10))

        self.inventory_card = ttk.Frame(right, style="Card.TFrame")
        self.inventory_card.pack(fill="x", pady=(0, 12))
        ttk.Label(self.inventory_card, text="Inventory", style="Stat.TLabel").pack(anchor="w", padx=10, pady=(10, 4))
        self.inventory_label = ttk.Label(self.inventory_card, text="", style="Small.TLabel", justify="left")
        self.inventory_label.pack(anchor="w", padx=10, pady=(0, 10))

        self.ach_card = ttk.Frame(right, style="Card.TFrame")
        self.ach_card.pack(fill="x")
        ttk.Label(self.ach_card, text="Achievements", style="Stat.TLabel").pack(anchor="w", padx=10, pady=(10, 4))
        self.ach_label = ttk.Label(self.ach_card, text="", style="Small.TLabel", justify="left")
        self.ach_label.pack(anchor="w", padx=10, pady=(0, 10))

        log_wrap = ttk.Frame(bottom, style="Card.TFrame")
        log_wrap.pack(fill="both", expand=True)
        ttk.Label(log_wrap, text="Adventure Log", style="Stat.TLabel").pack(anchor="w", padx=10, pady=(10, 4))
        self.log_box = tk.Text(
            log_wrap,
            height=11,
            bg="#0c0f14",
            fg="#e8eefc",
            insertbackground="#ffffff",
            relief="flat",
            wrap="word",
            font=("Consolas", 10)
        )
        self.log_box.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.log_box.config(state="disabled")

        self.status_bar = ttk.Label(bottom, text="", style="Small.TLabel")
        self.status_bar.pack(anchor="w", pady=(8, 0))

        # battle buttons only active in battle
        self.attack_btn = ttk.Button(bottom, text="Attack", command=self.player_attack)
        self.special_btn = ttk.Button(bottom, text="Special", command=self.special_attack)
        self.item_btn = ttk.Button(bottom, text="Item", command=self.use_item)
        self.guard_btn = ttk.Button(bottom, text="Guard", command=self.guard)
        self.run_btn = ttk.Button(bottom, text="Run", command=self.try_run)

        self.set_buttons(False)

    # =========================
    # NEW GAME / LOAD
    # =========================
    def default_player(self):
        return {
            "x": 1,
            "y": 1,
            "hp": 120,
            "max_hp": 120,
            "mp": 30,
            "max_mp": 30,
            "atk": 12,
            "armor": 3,
            "crit": 0.15,
            "gold": 0,
            "xp": 0,
            "level": 1,
            "skill_points": 0,
            "potions": 3,
            "elixirs": 1,
            "weapon": "Fists",
            "weapon_bonus": 0,
            "armor_name": "Cloth",
        }

    def new_game(self):
        self.player = self.default_player()
        self.game_over = False
        self.paused = False
        self.in_battle = False
        self.battle_guard = False
        self.turns = 0
        self.kills = 0
        self.chests_opened = 0
        self.shrines_used = 0
        self.bosses_defeated = 0
        self.seen = set()
        self.achievements = {
            "first_blood": False,
            "treasure_hunter": False,
            "boss_slayer": False,
            "level_5": False,
            "shrine_blessed": False,
        }
        self.quest_state = {
            "slay": {"name": "Hunter's Call", "goal": 5, "progress": 0, "reward_gold": 35, "reward_xp": 20, "done": False},
            "chests": {"name": "Treasure Hunter", "goal": 3, "progress": 0, "reward_gold": 25, "reward_xp": 18, "done": False},
            "boss": {"name": "World Champion", "goal": 2, "progress": 0, "reward_gold": 80, "reward_xp": 40, "done": False},
            "shrine": {"name": "Blessed Wanderer", "goal": 1, "progress": 0, "reward_gold": 20, "reward_xp": 15, "done": False},
        }

        self.map_tiles = self.generate_map()
        self.chests = set()
        self.enemies = []
        self.bosses = []
        self.current_enemy = None

        self.build_bosses()
        self.spawn_chests(8)
        self.spawn_enemies(10)
        self.update_seen()

    def generate_map(self):
        tiles = []
        for y in range(MAP_H):
            row = []
            for x in range(MAP_W):
                r = random.random()
                if r < 0.09:
                    row.append("water")
                elif r < 0.27:
                    row.append("forest")
                elif r < 0.38:
                    row.append("mountain")
                else:
                    row.append("grass")
            tiles.append(row)

        tiles[0][0] = "town"
        tiles[MAP_H // 2][MAP_W // 2] = "castle"
        tiles[MAP_H - 1][MAP_W - 1] = "dungeon"
        tiles[1][MAP_W - 2] = "shrine"
        tiles[MAP_H - 2][2] = "shrine"
        return tiles

    def build_bosses(self):
        lvl = self.player["level"]
        self.bosses = [
            {
                "name": "Void Reaper",
                "x": MAP_W // 2,
                "y": MAP_H // 2,
                "hp": 165 + lvl * 20,
                "max_hp": 165 + lvl * 20,
                "atk": 13 + lvl * 3,
                "gold": 120,
                "xp": 70,
                "boss": True,
                "phase": 1,
                "rage": False,
                "defeated": False,
                "color": "#d86cff",
            },
            {
                "name": "Infernal King",
                "x": MAP_W - 1,
                "y": MAP_H - 1,
                "hp": 190 + lvl * 24,
                "max_hp": 190 + lvl * 24,
                "atk": 15 + lvl * 3,
                "gold": 160,
                "xp": 85,
                "boss": True,
                "phase": 1,
                "rage": False,
                "defeated": False,
                "color": "#ff4545",
            },
        ]

    def spawn_chests(self, count):
        tries = 0
        while len(self.chests) < count and tries < 1000:
            tries += 1
            x = random.randint(0, MAP_W - 1)
            y = random.randint(0, MAP_H - 1)
            if (x, y) in self.chests:
                continue
            if (x, y) == (self.player["x"], self.player["y"]):
                continue
            if self.map_tiles[y][x] in ("town", "dungeon", "castle", "shrine"):
                continue
            if self.is_boss_at(x, y):
                continue
            self.chests.add((x, y))

    def spawn_enemies(self, count):
        tries = 0
        while len(self.enemies) < count and tries < 1200:
            tries += 1
            x = random.randint(0, MAP_W - 1)
            y = random.randint(0, MAP_H - 1)
            if self.map_tiles[y][x] in ("town", "dungeon", "castle", "shrine", "water"):
                continue
            if (x, y) == (self.player["x"], self.player["y"]):
                continue
            if any(e["x"] == x and e["y"] == y for e in self.enemies):
                continue
            if self.is_boss_at(x, y):
                continue

            et = random.choice(ENEMY_TYPES)
            bonus = max(0, self.player["level"] - 1)
            hp = random.randint(*et["hp"]) + bonus * 4
            atk = random.randint(*et["atk"]) + bonus * 2
            gold = random.randint(*et["gold"]) + bonus * 2
            xp = random.randint(*et["xp"]) + bonus * 2

            self.enemies.append({
                "name": et["name"],
                "x": x,
                "y": y,
                "hp": hp,
                "max_hp": hp,
                "atk": atk,
                "gold": gold,
                "xp": xp,
                "color": et["color"],
                "boss": False,
            })

    # =========================
    # START / CONTINUE
    # =========================
    def start_new_game(self):
        self.new_game()
        self.show_game()
        self.build_game_ui()
        self.draw_all()
        self.update_ui()
        self.log("🌍 Welcome to Shadowforge.")
        self.log("Your legend begins now.")
        self.save_game()

    def continue_game(self):
        self.load_game()

    def show_game(self):
        self.menu_frame.pack_forget()
        self.game_frame.pack(fill="both", expand=True)

    def return_to_menu(self):
        if self.in_battle:
            self.end_battle()
        self.save_game()
        self.show_menu()

    # =========================
    # SAVE / LOAD
    # =========================
    def serialize_state(self):
        return {
            "player": self.player,
            "map_tiles": self.map_tiles,
            "chests": list(self.chests),
            "enemies": self.enemies,
            "bosses": self.bosses,
            "quest_state": self.quest_state,
            "seen": list(self.seen),
            "achievements": self.achievements,
            "turns": self.turns,
            "kills": self.kills,
            "chests_opened": self.chests_opened,
            "shrines_used": self.shrines_used,
            "bosses_defeated": self.bosses_defeated,
            "settings": self.settings,
        }

    def deserialize_state(self, data):
        self.player = data["player"]
        self.map_tiles = data["map_tiles"]
        self.chests = set(tuple(v) for v in data["chests"])
        self.enemies = data["enemies"]
        self.bosses = data["bosses"]
        self.quest_state = data["quest_state"]
        self.seen = set(tuple(v) for v in data.get("seen", []))
        self.achievements = data.get("achievements", self.achievements)
        self.turns = data.get("turns", 0)
        self.kills = data.get("kills", 0)
        self.chests_opened = data.get("chests_opened", 0)
        self.shrines_used = data.get("shrines_used", 0)
        self.bosses_defeated = data.get("bosses_defeated", 0)
        self.settings.update(data.get("settings", {}))
        self.game_over = False
        self.paused = False
        self.in_battle = False
        self.battle_guard = False
        self.current_enemy = None

    def save_game(self):
        try:
            SAVE_FILE.write_text(json.dumps(self.serialize_state(), indent=2), encoding="utf-8")
            self.update_menu_continue()
        except Exception as e:
            self.log(f"Save failed: {e}")

    def load_game(self):
        if not SAVE_FILE.exists():
            self.start_new_game()
            return
        try:
            data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
            self.deserialize_state(data)
            self.show_game()
            self.build_game_ui()
            self.draw_all()
            self.update_ui()
            self.log("📂 Save loaded.")
        except Exception as e:
            messagebox.showerror("Load Failed", str(e))
            self.start_new_game()

    # =========================
    # DRAW
    # =========================
    def update_seen(self):
        px, py = self.player["x"], self.player["y"]
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                x, y = px + dx, py + dy
                if 0 <= x < MAP_W and 0 <= y < MAP_H:
                    self.seen.add((x, y))

    def draw_all(self):
        self.canvas.delete("all")
        self.draw_map()
        self.draw_chests()
        self.draw_enemies()
        self.draw_player()
        self.draw_overlay()

    def draw_map(self):
        px, py = self.player["x"], self.player["y"]
        for y in range(MAP_H):
            for x in range(MAP_W):
                tile = self.map_tiles[y][x]
                x1 = x * TILE
                y1 = y * TILE
                x2 = x1 + TILE
                y2 = y1 + TILE

                visible = (x, y) in self.seen

                if not visible:
                    fill = "#090b10"
                else:
                    fill = TILE_COLORS.get(tile, "#2f6b2f")

                outline = "#10131a" if visible else "#06070a"
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline=outline, width=2)

                if not visible:
                    continue

                if tile == "grass":
                    self.canvas.create_line(x1 + 10, y1 + 30, x1 + 18, y1 + 24, fill="#3a8a3a", width=2)
                    self.canvas.create_line(x1 + 26, y1 + 34, x1 + 34, y1 + 28, fill="#3a8a3a", width=2)
                elif tile == "forest":
                    self.canvas.create_oval(x1 + 10, y1 + 12, x1 + 25, y1 + 27, fill="#1d3f1d", outline="")
                    self.canvas.create_oval(x1 + 24, y1 + 16, x1 + 41, y1 + 33, fill="#315f31", outline="")
                elif tile == "water":
                    self.canvas.create_arc(x1 + 6, y1 + 10, x1 + 42, y1 + 36, start=10, extent=160, style="arc", outline="#6fc4ff", width=2)
                elif tile == "mountain":
                    self.canvas.create_polygon(x1 + 8, y1 + 34, x1 + 24, y1 + 10, x1 + 40, y1 + 34, fill="#8992a1", outline="")
                elif tile == "town":
                    self.canvas.create_text(x1 + TILE // 2, y1 + TILE // 2, text="🏠", font=("Segoe UI Emoji", 20))
                elif tile == "dungeon":
                    self.canvas.create_text(x1 + TILE // 2, y1 + TILE // 2, text="🕳️", font=("Segoe UI Emoji", 20))
                elif tile == "castle":
                    self.canvas.create_text(x1 + TILE // 2, y1 + TILE // 2, text="🏰", font=("Segoe UI Emoji", 20))
                elif tile == "shrine":
                    self.canvas.create_text(x1 + TILE // 2, y1 + TILE // 2, text="✨", font=("Segoe UI Emoji", 20))

    def draw_player(self):
        x1 = self.player["x"] * TILE
        y1 = self.player["y"] * TILE
        x2 = x1 + TILE
        y2 = y1 + TILE
        self.canvas.create_oval(x1 + 7, y1 + 7, x2 - 7, y2 - 7, fill="#3fa7ff", outline="")
        self.canvas.create_oval(x1 + 13, y1 + 13, x2 - 13, y2 - 13, fill="#8cd8ff", outline="")
        self.canvas.create_text(x1 + TILE // 2, y1 + TILE // 2 + 1, text="🧙", font=("Segoe UI Emoji", 20))
        self.canvas.create_rectangle(x1 + 2, y1 + 2, x2 - 2, y2 - 2, outline="#dff6ff", width=2)

    def draw_chests(self):
        for x, y in self.chests:
            if (x, y) not in self.seen:
                continue
            x1 = x * TILE
            y1 = y * TILE
            self.canvas.create_rectangle(x1 + 15, y1 + 20, x1 + 33, y1 + 39, fill="#c78b3c", outline="#fff0b8", width=2)
            self.canvas.create_rectangle(x1 + 15, y1 + 13, x1 + 33, y1 + 25, fill="#9f6d29", outline="#fff0b8", width=2)
            self.canvas.create_line(x1 + 24, y1 + 13, x1 + 24, y1 + 39, fill="#ffe3a6", width=2)

    def draw_enemies(self):
        for e in self.enemies:
            if e["hp"] <= 0 or (e["x"], e["y"]) not in self.seen:
                continue
            x1 = e["x"] * TILE
            y1 = e["y"] * TILE
            x2 = x1 + TILE
            y2 = y1 + TILE
            self.canvas.create_oval(x1 + 8, y1 + 8, x2 - 8, y2 - 8, fill=e["color"], outline="#ffffff", width=2)
            self.canvas.create_text(x1 + TILE // 2, y1 + TILE // 2 + 1, text="☠", font=("Segoe UI Symbol", 18), fill="#111")
            bar_w = TILE - 16
            ratio = max(0, e["hp"]) / max(1, e["max_hp"])
            self.canvas.create_rectangle(x1 + 8, y2 - 10, x1 + 8 + bar_w, y2 - 5, fill="#2b2f39", outline="")
            self.canvas.create_rectangle(x1 + 8, y2 - 10, x1 + 8 + int(bar_w * ratio), y2 - 5, fill="#ff5e6c", outline="")

        for b in self.bosses:
            if b.get("defeated") or (b["x"], b["y"]) not in self.seen:
                continue
            x1 = b["x"] * TILE
            y1 = b["y"] * TILE
            x2 = x1 + TILE
            y2 = y1 + TILE
            self.canvas.create_oval(x1 + 4, y1 + 4, x2 - 4, y2 - 4, fill=b["color"], outline="#ffe6ff", width=3)
            self.canvas.create_text(x1 + TILE // 2, y1 + TILE // 2 + 1, text="👑", font=("Segoe UI Emoji", 19))
            bar_w = TILE - 12
            ratio = max(0, b["hp"]) / max(1, b["max_hp"])
            self.canvas.create_rectangle(x1 + 6, y2 - 11, x1 + 6 + bar_w, y2 - 5, fill="#2b2f39", outline="")
            self.canvas.create_rectangle(x1 + 6, y2 - 11, x1 + 6 + int(bar_w * ratio), y2 - 5, fill="#ff8eff", outline="")

    def draw_overlay(self):
        p = self.player
        text = f"LVL {p['level']}  GOLD {p['gold']}  POTIONS {p['potions']}  ELIXIRS {p['elixirs']}  SP {p['skill_points']}"
        self.canvas.create_rectangle(8, 8, 460, 38, fill="#000000", outline="", stipple="gray25")
        self.canvas.create_text(16, 22, anchor="w", text=text, fill="#ffffff", font=("Segoe UI", 10, "bold"))

    # =========================
    # UPDATE UI
    # =========================
    def update_ui(self):
        p = self.player
        self.stats_label.config(text=(
            f"HP: {p['hp']}/{p['max_hp']}\n"
            f"MP: {p['mp']}/{p['max_mp']}\n"
            f"ATK: {p['atk']} (+{p['weapon_bonus']})\n"
            f"ARMOR: {p['armor']}\n"
            f"CRIT: {int(p['crit'] * 100)}%\n"
            f"GOLD: {p['gold']}\n"
            f"XP: {p['xp']}/{p['level'] * 20}\n"
            f"LEVEL: {p['level']}\n"
            f"SKILL POINTS: {p['skill_points']}\n"
            f"WEAPON: {p['weapon']}\n"
            f"ARMOR: {p['armor_name']}"
        ))

        if self.current_enemy:
            e = self.current_enemy
            self.enemy_label.config(text=(
                f"Name: {e['name']}\n"
                f"HP: {max(0, e['hp'])}/{e['max_hp']}\n"
                f"ATK: {e['atk']}\n"
                f"Gold: {e['gold']}\n"
                f"XP: {e['xp']}\n"
                f"Type: {'Boss' if e.get('boss') else 'Normal'}"
            ))
        else:
            self.enemy_label.config(text="No enemy selected")

        quest_lines = [
            f"{self.quest_state['slay']['name']}: {'Done' if self.quest_state['slay']['done'] else str(self.quest_state['slay']['progress']) + '/' + str(self.quest_state['slay']['goal'])}",
            f"{self.quest_state['chests']['name']}: {'Done' if self.quest_state['chests']['done'] else str(self.quest_state['chests']['progress']) + '/' + str(self.quest_state['chests']['goal'])}",
            f"{self.quest_state['boss']['name']}: {'Done' if self.quest_state['boss']['done'] else str(self.quest_state['boss']['progress']) + '/' + str(self.quest_state['boss']['goal'])}",
            f"{self.quest_state['shrine']['name']}: {'Done' if self.quest_state['shrine']['done'] else str(self.quest_state['shrine']['progress']) + '/' + str(self.quest_state['shrine']['goal'])}",
        ]
        self.quest_label.config(text="\n".join(quest_lines))

        self.inventory_label.config(text=(
            f"Potions: {p['potions']}\n"
            f"Elixirs: {p['elixirs']}\n"
            f"Weapon: {p['weapon']}\n"
            f"Armor: {p['armor_name']}\n"
            f"Seen Tiles: {len(self.seen)}"
        ))

        ach_count = sum(1 for v in self.achievements.values() if v)
        self.ach_label.config(text=(
            f"Unlocked: {ach_count}/5\n"
            f"First Blood: {'Yes' if self.achievements['first_blood'] else 'No'}\n"
            f"Treasure Hunter: {'Yes' if self.achievements['treasure_hunter'] else 'No'}\n"
            f"Boss Slayer: {'Yes' if self.achievements['boss_slayer'] else 'No'}\n"
            f"Level 5: {'Yes' if self.achievements['level_5'] else 'No'}"
        ))

        self.status_bar.config(
            text=f"Mode: {'Battle' if self.in_battle else 'Explore'} | Position: ({p['x']}, {p['y']}) | Enemies: {len([e for e in self.enemies if e['hp'] > 0])} | Bosses defeated: {self.bosses_defeated}"
        )

        self.refresh_shop_text()
        self.update_battle_window()

    # =========================
    # SETTINGS / ACHIEVEMENTS
    # =========================
    def open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("Settings")
        win.geometry("360x220")
        win.resizable(False, False)
        win.configure(bg="#13171e")

        frame = ttk.Frame(win)
        frame.pack(fill="both", expand=True, padx=14, pady=14)

        ttk.Label(frame, text="Settings", style="Title.TLabel").pack(anchor="w")

        fs = tk.BooleanVar(value=self.settings.get("fullscreen", False))
        gold = tk.BooleanVar(value=self.settings.get("gold_ui", True))

        ttk.Checkbutton(frame, text="Fullscreen", variable=fs, command=lambda: self._apply_fullscreen(fs.get())).pack(anchor="w", pady=10)
        ttk.Checkbutton(frame, text="Gold UI Accent", variable=gold, command=lambda: self._set_gold_ui(gold.get())).pack(anchor="w")

        btns = ttk.Frame(frame)
        btns.pack(anchor="w", pady=16)
        ttk.Button(btns, text="Reset Save", command=self.reset_save).grid(row=0, column=0, padx=4)
        ttk.Button(btns, text="Close", command=win.destroy).grid(row=0, column=1, padx=4)

    def _apply_fullscreen(self, on):
        self.settings["fullscreen"] = on
        self.root.attributes("-fullscreen", on)

    def _set_gold_ui(self, on):
        self.settings["gold_ui"] = on

    def toggle_fullscreen(self, event=None):
        self._apply_fullscreen(not self.settings.get("fullscreen", False))

    def reset_save(self):
        if SAVE_FILE.exists():
            SAVE_FILE.unlink()
        self.update_menu_continue()
        messagebox.showinfo("Shadowforge", "Save deleted.")

    def show_achievements(self):
        win = tk.Toplevel(self.root)
        win.title("Achievements")
        win.geometry("420x320")
        win.resizable(False, False)
        win.configure(bg="#13171e")

        frame = ttk.Frame(win)
        frame.pack(fill="both", expand=True, padx=14, pady=14)
        ttk.Label(frame, text="Achievements", style="Title.TLabel").pack(anchor="w")
        txt = tk.Text(frame, height=12, bg="#0c0f14", fg="#e8eefc", relief="flat", font=("Consolas", 10))
        txt.pack(fill="both", expand=True, pady=10)
        lines = []
        for key, val in self.achievements.items():
            label = key.replace("_", " ").title()
            lines.append(f"[{'X' if val else ' '}] {label}")
        txt.insert("end", "\n".join(lines))
        txt.config(state="disabled")
        ttk.Button(frame, text="Close", command=win.destroy).pack(anchor="e")

    def unlock_achievement(self, key, title):
        if not self.achievements.get(key, False):
            self.achievements[key] = True
            self.log(f"🏆 Achievement unlocked: {title}")
            self.save_game()
            self.update_ui()

    # =========================
    # MAP EVENTS
    # =========================
    def check_tile_events(self):
        px, py = self.player["x"], self.player["y"]
        tile = self.map_tiles[py][px]

        if (px, py) in self.chests:
            self.chests.remove((px, py))
            self.chests_opened += 1
            self.quest_state["chests"]["progress"] = min(self.chests_opened, self.quest_state["chests"]["goal"])
            drop = random.choice(["gold", "potion", "elixir", "weapon", "armor", "xp"])
            if drop == "gold":
                amount = random.randint(15, 40)
                self.player["gold"] += amount
                self.log(f"🪙 Chest: +{amount} gold.")
            elif drop == "potion":
                self.player["potions"] += 1
                self.log("🧪 Chest: potion found.")
            elif drop == "elixir":
                self.player["elixirs"] += 1
                self.log("✨ Chest: elixir found.")
            elif drop == "weapon":
                self.upgrade_random_weapon()
                self.log(f"⚔️ Chest: found {self.player['weapon']}.")
            elif drop == "armor":
                self.upgrade_random_armor()
                self.log(f"🛡️ Chest: found {self.player['armor_name']}.")
            else:
                amount = random.randint(8, 18)
                self.player["xp"] += amount
                self.log(f"✨ Chest: +{amount} XP.")
            self.unlock_achievement("treasure_hunter", "Treasure Hunter")
            self.update_quests()

        if tile == "shrine":
            if self.shrines_used < 2:
                heal = 25 + self.player["level"] * 2
                mp = 10 + self.player["level"]
                self.player["hp"] = min(self.player["max_hp"], self.player["hp"] + heal)
                self.player["mp"] = min(self.player["max_mp"], self.player["mp"] + mp)
                self.shrines_used += 1
                self.quest_state["shrine"]["progress"] = 1
                self.log(f"✨ Shrine blessing: +{heal} HP, +{mp} MP.")
                self.unlock_achievement("shrine_blessed", "Blessed Wanderer")
                self.update_quests()
                self.map_tiles[py][px] = "grass"

        if tile == "town":
            self.log("🏠 Town reached. Shop and rest are available.")
        elif tile == "castle":
            self.log("🏰 You stand before the castle. A powerful foe lurks here.")
        elif tile == "dungeon":
            self.log("🕳️ The dungeon breathes darkness.")

    def update_quests(self):
        self.quest_state["slay"]["progress"] = min(self.kills, self.quest_state["slay"]["goal"])
        self.quest_state["chests"]["progress"] = min(self.chests_opened, self.quest_state["chests"]["goal"])
        self.quest_state["boss"]["progress"] = min(self.bosses_defeated, self.quest_state["boss"]["goal"])
        self.quest_state["shrine"]["progress"] = min(self.shrines_used, self.quest_state["shrine"]["goal"])

        self.complete_quest("slay")
        self.complete_quest("chests")
        self.complete_quest("boss")
        self.complete_quest("shrine")

    def complete_quest(self, key):
        q = self.quest_state[key]
        if not q["done"] and q["progress"] >= q["goal"]:
            q["done"] = True
            self.player["gold"] += q["reward_gold"]
            self.player["xp"] += q["reward_xp"]
            self.log(f"📜 Quest complete: {q['name']}! +{q['reward_gold']} gold, +{q['reward_xp']} XP.")
            self.check_level_up()

    # =========================
    # MOVEMENT
    # =========================
    def try_move(self, dx, dy):
        if self.game_over or self.in_battle or getattr(self, "paused", False):
            return

        nx = clamp(self.player["x"] + dx, 0, MAP_W - 1)
        ny = clamp(self.player["y"] + dy, 0, MAP_H - 1)

        if self.map_tiles[ny][nx] == "water":
            self.log("🌊 Water blocks the way.")
            return

        self.player["x"] = nx
        self.player["y"] = ny
        self.turns += 1
        self.player["hp"] = min(self.player["max_hp"], self.player["hp"] + 1)
        self.player["mp"] = min(self.player["max_mp"], self.player["mp"] + 1)

        self.update_seen()
        self.check_tile_events()
        self.check_combat()

        if not self.in_battle:
            self.move_enemies()
            self.auto_spawn()

        self.check_level_up()
        self.save_game()
        self.draw_all()
        self.update_ui()

    def auto_spawn(self):
        normal = len([e for e in self.enemies if e["hp"] > 0])
        if normal < 6:
            self.spawn_enemies(2)
        if len(self.chests) < 5 and random.random() < 0.25:
            self.spawn_chests(1)

    def move_enemies(self):
        for e in self.enemies:
            if e["hp"] <= 0:
                continue
            dist = abs(e["x"] - self.player["x"]) + abs(e["y"] - self.player["y"])
            if dist <= 5:
                e["x"] += 1 if self.player["x"] > e["x"] else -1 if self.player["x"] < e["x"] else 0
                e["y"] += 1 if self.player["y"] > e["y"] else -1 if self.player["y"] < e["y"] else 0
            else:
                e["x"] += random.choice([-1, 0, 1])
                e["y"] += random.choice([-1, 0, 1])

            e["x"] = clamp(e["x"], 0, MAP_W - 1)
            e["y"] = clamp(e["y"], 0, MAP_H - 1)

            if self.map_tiles[e["y"]][e["x"]] == "water":
                e["x"], e["y"] = clamp(e["x"], 0, MAP_W - 1), clamp(e["y"], 0, MAP_H - 1)

    # =========================
    # COMBAT
    # =========================
    def check_combat(self):
        for b in self.bosses:
            if not b.get("defeated") and b["x"] == self.player["x"] and b["y"] == self.player["y"]:
                self.start_battle(b)
                return

        for e in self.enemies:
            if e["hp"] > 0 and e["x"] == self.player["x"] and e["y"] == self.player["y"]:
                self.start_battle(e)
                return

    def start_battle(self, enemy):
        self.in_battle = True
        self.current_enemy = enemy
        self.battle_guard = False
        self.log(f"⚔️ Battle started against {enemy['name']}!")
        self.open_battle_window()
        self.set_buttons(True)
        self.update_ui()
        self.draw_all()

    def open_battle_window(self):
        if self.battle_win and self.battle_win.winfo_exists():
            self.battle_win.lift()
            return

        self.battle_win = tk.Toplevel(self.root)
        self.battle_win.title("Battle - Shadowforge")
        self.battle_win.geometry("470x360")
        self.battle_win.resizable(False, False)
        self.battle_win.configure(bg="#13171e")
        self.battle_win.protocol("WM_DELETE_WINDOW", self.try_run)

        frame = ttk.Frame(self.battle_win)
        frame.pack(fill="both", expand=True, padx=14, pady=14)

        self.battle_name = ttk.Label(frame, text="", style="Title.TLabel")
        self.battle_name.pack(anchor="w")

        self.battle_type = ttk.Label(frame, text="", style="Sub.TLabel")
        self.battle_type.pack(anchor="w")

        self.enemy_hp_text = ttk.Label(frame, text="", background="#171b22", foreground="#e8eefc")
        self.enemy_hp_text.pack(anchor="w", pady=(10, 3))
        self.enemy_hp_bar = ttk.Progressbar(frame, orient="horizontal", length=430, mode="determinate")
        self.enemy_hp_bar.pack(anchor="w")

        self.player_hp_text = ttk.Label(frame, text="", background="#171b22", foreground="#e8eefc")
        self.player_hp_text.pack(anchor="w", pady=(12, 3))
        self.player_hp_bar = ttk.Progressbar(frame, orient="horizontal", length=430, mode="determinate")
        self.player_hp_bar.pack(anchor="w")

        self.player_mp_text = ttk.Label(frame, text="", background="#171b22", foreground="#e8eefc")
        self.player_mp_text.pack(anchor="w", pady=(12, 3))
        self.player_mp_bar = ttk.Progressbar(frame, orient="horizontal", length=430, mode="determinate")
        self.player_mp_bar.pack(anchor="w")

        btns = ttk.Frame(frame)
        btns.pack(fill="x", pady=(16, 0))

        self.attack_btn = ttk.Button(btns, text="Attack", width=12, command=self.player_attack)
        self.special_btn = ttk.Button(btns, text="Special", width=12, command=self.special_attack)
        self.item_btn = ttk.Button(btns, text="Item", width=12, command=self.use_item)
        self.guard_btn = ttk.Button(btns, text="Guard", width=12, command=self.guard)
        self.run_btn = ttk.Button(btns, text="Run", width=12, command=self.try_run)

        self.attack_btn.grid(row=0, column=0, padx=4, pady=4)
        self.special_btn.grid(row=0, column=1, padx=4, pady=4)
        self.item_btn.grid(row=0, column=2, padx=4, pady=4)
        self.guard_btn.grid(row=1, column=0, padx=4, pady=4)
        self.run_btn.grid(row=1, column=1, padx=4, pady=4)

        self.set_buttons(True)
        self.update_battle_window()

    def update_battle_window(self):
        if not self.current_enemy:
            return
        if not (self.battle_win and self.battle_win.winfo_exists()):
            return

        p = self.player
        e = self.current_enemy
        self.battle_name.config(text=f"{e['name']}{'  (BOSS)' if e.get('boss') else ''}")
        self.battle_type.config(text=f"Phase {e.get('phase', 0)}{' | Rage' if e.get('rage') else ''}")

        self.enemy_hp_text.config(text=f"Enemy HP: {max(0, e['hp'])}/{e['max_hp']}")
        self.enemy_hp_bar["maximum"] = max(1, e["max_hp"])
        self.enemy_hp_bar["value"] = max(0, e["hp"])

        self.player_hp_text.config(text=f"Your HP: {p['hp']}/{p['max_hp']}")
        self.player_hp_bar["maximum"] = max(1, p["max_hp"])
        self.player_hp_bar["value"] = p["hp"]

        self.player_mp_text.config(text=f"Your MP: {p['mp']}/{p['max_mp']}")
        self.player_mp_bar["maximum"] = max(1, p["max_mp"])
        self.player_mp_bar["value"] = p["mp"]

    def update_boss_phase(self, boss):
        ratio = boss["hp"] / max(1, boss["max_hp"])
        if ratio < 0.5 and boss["phase"] == 1:
            boss["phase"] = 2
            boss["atk"] += 5
            self.log(f"🔥 {boss['name']} enters Phase 2!")
        if ratio < 0.25 and not boss["rage"]:
            boss["rage"] = True
            boss["atk"] += 7
            self.log(f"💀 {boss['name']} enters RAGE MODE!")

    def player_attack(self):
        if not self.in_battle or not self.current_enemy:
            return
        p = self.player
        e = self.current_enemy
        dmg = random.randint(max(1, p["atk"] - 1), p["atk"] + 5) + p["weapon_bonus"]
        if random.random() < p["crit"]:
            dmg = int(dmg * 1.8)
            self.log("💥 Critical hit!")
        self.log(f"🗡️ You deal {dmg} damage.")
        e["hp"] -= dmg
        if e["hp"] <= 0:
            self.win_battle()
        else:
            self.enemy_turn()

    def special_attack(self):
        if not self.in_battle or not self.current_enemy:
            return
        p = self.player
        e = self.current_enemy
        cost = 8
        if p["mp"] < cost:
            self.log("✨ Not enough MP.")
            return
        p["mp"] -= cost
        dmg = random.randint(14, 22) + (p["level"] * 2) + p["weapon_bonus"]
        if random.random() < 0.25:
            dmg += 8
            self.log("💥 Special upgraded to a huge hit!")
        self.log(f"🔥 Special attack hits for {dmg}.")
        e["hp"] -= dmg
        if e["hp"] <= 0:
            self.win_battle()
        else:
            self.enemy_turn()

    def use_item(self):
        if not self.in_battle:
            return
        p = self.player
        if p["potions"] > 0:
            p["potions"] -= 1
            heal = random.randint(24, 40) + p["level"] * 2
            p["hp"] = min(p["max_hp"], p["hp"] + heal)
            self.log(f"🧪 Potion heals {heal} HP.")
            self.enemy_turn()
        elif p["elixirs"] > 0:
            p["elixirs"] -= 1
            heal_hp = random.randint(22, 36)
            heal_mp = random.randint(10, 18)
            p["hp"] = min(p["max_hp"], p["hp"] + heal_hp)
            p["mp"] = min(p["max_mp"], p["mp"] + heal_mp)
            self.log(f"✨ Elixir heals {heal_hp} HP and {heal_mp} MP.")
            self.enemy_turn()
        else:
            self.log("You have no items.")
            self.update_ui()

    def guard(self):
        if not self.in_battle:
            return
        self.battle_guard = True
        self.log("🛡️ You brace for impact.")
        self.enemy_turn()

    def try_run(self):
        if not self.in_battle or not self.current_enemy:
            return
        chance = 0.55 + self.player["level"] * 0.03
        if self.current_enemy.get("boss"):
            chance -= 0.20
        if random.random() < chance:
            self.log("🏃 You escaped!")
            self.end_battle()
        else:
            self.log("❌ Escape failed.")
            self.enemy_turn()

    def enemy_turn(self):
        if not self.current_enemy:
            return
        e = self.current_enemy
        p = self.player

        if e.get("boss"):
            self.update_boss_phase(e)
            roll = random.random()
            if roll < 0.22:
                dmg = e["atk"] + random.randint(5, 10)
                self.log(f"🔥 {e['name']} unleashes a smash for {dmg}.")
            elif roll < 0.40:
                heal = random.randint(10, 18)
                e["hp"] = min(e["max_hp"], e["hp"] + heal)
                self.log(f"💚 {e['name']} regenerates {heal} HP.")
                self.update_ui()
                self.update_battle_window()
                return
            else:
                dmg = max(1, e["atk"] + random.randint(-2, 4))
                self.log(f"👹 {e['name']} attacks for {dmg}.")
        else:
            dmg = max(1, e["atk"] - p["armor"] + random.randint(-2, 3))
            self.log(f"👹 {e['name']} attacks for {dmg}.")

        if self.battle_guard:
            dmg = max(1, dmg // 2)
            self.log("🛡️ Guard reduced the damage.")
            self.battle_guard = False

        p["hp"] -= dmg
        if p["hp"] <= 0:
            p["hp"] = 0
            self.game_over = True
            self.log("💀 You were defeated.")
            self.end_battle()
            self.update_ui()
            self.draw_all()
            self.save_game()
            return

        self.update_ui()
        self.update_battle_window()
        self.draw_all()

    def win_battle(self):
        e = self.current_enemy
        p = self.player
        p["gold"] += e["gold"]
        p["xp"] += e["xp"]
        self.kills += 1
        self.quest_state["slay"]["progress"] = min(self.kills, self.quest_state["slay"]["goal"])
        self.log(f"🏆 {e['name']} defeated! +{e['gold']} gold, +{e['xp']} XP.")
        if e.get("boss"):
            e["defeated"] = True
            self.bosses_defeated += 1
            self.quest_state["boss"]["progress"] = min(self.bosses_defeated, self.quest_state["boss"]["goal"])
            self.unlock_achievement("boss_slayer", "Boss Slayer")
        else:
            if e in self.enemies:
                self.enemies.remove(e)
            self.unlock_achievement("first_blood", "First Blood")

        if random.random() < 0.35:
            drop = random.choice(["potion", "elixir", "gold"])
            if drop == "potion":
                p["potions"] += 1
                self.log("🧪 Dropped potion.")
            elif drop == "elixir":
                p["elixirs"] += 1
                self.log("✨ Dropped elixir.")
            else:
                bonus = random.randint(8, 20)
                p["gold"] += bonus
                self.log(f"🪙 Dropped {bonus} gold.")

        self.current_enemy = None
        self.in_battle = False
        self.battle_guard = False
        self.set_buttons(False)
        self.close_battle_window()
        self.check_level_up()
        self.update_quests()
        self.save_game()
        self.draw_all()
        self.update_ui()

    def end_battle(self):
        self.current_enemy = None
        self.in_battle = False
        self.battle_guard = False
        self.set_buttons(False)
        self.close_battle_window()
        self.draw_all()
        self.update_ui()

    def close_battle_window(self):
        if self.battle_win and self.battle_win.winfo_exists():
            try:
                self.battle_win.destroy()
            except Exception:
                pass
        self.battle_win = None

    # =========================
    # LEVEL / UPGRADES
    # =========================
    def check_level_up(self):
        while self.player["xp"] >= self.player["level"] * 20:
            need = self.player["level"] * 20
            self.player["xp"] -= need
            self.player["level"] += 1
            self.player["skill_points"] += 1
            self.player["max_hp"] += 18
            self.player["max_mp"] += 5
            self.player["atk"] += 3
            self.player["armor"] += 1
            self.player["hp"] = self.player["max_hp"]
            self.player["mp"] = self.player["max_mp"]
            self.log(f"✨ Level up! You are now level {self.player['level']}.")
            if self.player["level"] >= 5:
                self.unlock_achievement("level_5", "Level 5")
        self.update_ui()

    def upgrade_random_weapon(self):
        idx = next((i for i, w in enumerate(WEAPONS) if w[0] == self.player["weapon"]), 0)
        if idx < len(WEAPONS) - 1:
            w = WEAPONS[idx + 1]
            self.player["weapon"] = w[0]
            self.player["weapon_bonus"] = w[1]
            self.player["atk"] += 2
        else:
            self.player["gold"] += 15

    def upgrade_random_armor(self):
        idx = next((i for i, a in enumerate(ARMORS) if a[0] == self.player["armor_name"]), 0)
        if idx < len(ARMORS) - 1:
            a = ARMORS[idx + 1]
            self.player["armor_name"] = a[0]
            self.player["armor"] = a[1]
        else:
            self.player["gold"] += 15

    # =========================
    # TOWN / SHOP
    # =========================
    def rest_at_town(self):
        if self.game_over:
            return
        if self.map_tiles[self.player["y"]][self.player["x"]] != "town":
            self.log("🏠 You must be in town.")
            return
        if self.player["gold"] < 10:
            self.log("Not enough gold to rest.")
            return
        self.player["gold"] -= 10
        self.player["hp"] = self.player["max_hp"]
        self.player["mp"] = self.player["max_mp"]
        self.player["potions"] += 1
        self.log("❤️ Rested at the inn.")
        self.save_game()
        self.update_ui()
        self.draw_all()

    def open_shop(self):
        if self.game_over:
            return
        if self.map_tiles[self.player["y"]][self.player["x"]] != "town":
            self.log("🏠 You must be in town.")
            return

        win = tk.Toplevel(self.root)
        win.title("Shadowforge Shop")
        win.geometry("460x400")
        win.resizable(False, False)
        win.configure(bg="#13171e")

        wrap = ttk.Frame(win)
        wrap.pack(fill="both", expand=True, padx=14, pady=14)

        ttk.Label(wrap, text="Town Shop", style="Title.TLabel").pack(anchor="w")
        ttk.Label(wrap, text="Buy upgrades and healing items.", style="Sub.TLabel").pack(anchor="w", pady=(0, 10))

        self.shop_text = tk.Text(wrap, height=10, bg="#0c0f14", fg="#e8eefc", relief="flat", font=("Consolas", 10))
        self.shop_text.pack(fill="x", pady=(0, 10))
        self.refresh_shop_text()

        btns = ttk.Frame(wrap)
        btns.pack(fill="x")

        ttk.Button(btns, text="Potion (8g)", command=lambda: self.buy_potion(win)).grid(row=0, column=0, padx=4, pady=4)
        ttk.Button(btns, text="Elixir (18g)", command=lambda: self.buy_elixir(win)).grid(row=0, column=1, padx=4, pady=4)
        ttk.Button(btns, text="Weapon", command=lambda: self.buy_weapon(win)).grid(row=1, column=0, padx=4, pady=4)
        ttk.Button(btns, text="Armor", command=lambda: self.buy_armor(win)).grid(row=1, column=1, padx=4, pady=4)
        ttk.Button(btns, text="Close", command=win.destroy).grid(row=2, column=0, columnspan=2, padx=4, pady=8)

    def buy_potion(self, shop_win=None):
        if self.player["gold"] >= 8:
            self.player["gold"] -= 8
            self.player["potions"] += 1
            self.log("🧪 Potion bought.")
            self.save_game()
            self.update_ui()
            self.draw_all()
            if shop_win:
                shop_win.destroy()
                self.open_shop()
        else:
            self.log("Not enough gold.")

    def buy_elixir(self, shop_win=None):
        if self.player["gold"] >= 18:
            self.player["gold"] -= 18
            self.player["elixirs"] += 1
            self.log("✨ Elixir bought.")
            self.save_game()
            self.update_ui()
            self.draw_all()
            if shop_win:
                shop_win.destroy()
                self.open_shop()
        else:
            self.log("Not enough gold.")

    def buy_weapon(self, shop_win=None):
        idx = next((i for i, w in enumerate(WEAPONS) if w[0] == self.player["weapon"]), 0)
        if idx >= len(WEAPONS) - 1:
            self.log("⚔️ Max weapon tier reached.")
            return
        w = WEAPONS[idx + 1]
        if self.player["gold"] >= w[2]:
            self.player["gold"] -= w[2]
            self.player["weapon"] = w[0]
            self.player["weapon_bonus"] = w[1]
            self.player["atk"] += 2
            self.log(f"⚔️ Bought {w[0]}.")
            self.save_game()
            self.update_ui()
            self.draw_all()
            if shop_win:
                shop_win.destroy()
                self.open_shop()
        else:
            self.log("Not enough gold for that weapon.")

    def buy_armor(self, shop_win=None):
        idx = next((i for i, a in enumerate(ARMORS) if a[0] == self.player["armor_name"]), 0)
        if idx >= len(ARMORS) - 1:
            self.log("🛡️ Max armor tier reached.")
            return
        a = ARMORS[idx + 1]
        if self.player["gold"] >= a[2]:
            self.player["gold"] -= a[2]
            self.player["armor_name"] = a[0]
            self.player["armor"] = a[1]
            self.log(f"🛡️ Bought {a[0]}.")
            self.save_game()
            self.update_ui()
            self.draw_all()
            if shop_win:
                shop_win.destroy()
                self.open_shop()
        else:
            self.log("Not enough gold for that armor.")

    # =========================
    # PAUSE / FULLSCREEN
    # =========================
    def toggle_pause(self, event=None):
        if self.game_over or not self.game_frame.winfo_ismapped():
            return
        if self.paused:
            self.resume_game()
            return

        self.paused = True
        self.pause_overlay = tk.Toplevel(self.root)
        self.pause_overlay.title("Paused")
        self.pause_overlay.geometry("320x240")
        self.pause_overlay.resizable(False, False)
        self.pause_overlay.configure(bg="#13171e")
        self.pause_overlay.attributes("-topmost", True)
        self.pause_overlay.protocol("WM_DELETE_WINDOW", self.resume_game)

        wrap = ttk.Frame(self.pause_overlay)
        wrap.pack(fill="both", expand=True, padx=14, pady=14)

        ttk.Label(wrap, text="Paused", style="Title.TLabel").pack(anchor="w")
        ttk.Button(wrap, text="Resume", command=self.resume_game).pack(fill="x", pady=6)
        ttk.Button(wrap, text="Save", command=self.save_game).pack(fill="x", pady=6)
        ttk.Button(wrap, text="Settings", command=self.open_settings).pack(fill="x", pady=6)
        ttk.Button(wrap, text="Menu", command=self.return_to_menu).pack(fill="x", pady=6)

    def resume_game(self):
        self.paused = False
        if self.pause_overlay and self.pause_overlay.winfo_exists():
            try:
                self.pause_overlay.destroy()
            except Exception:
                pass
        self.pause_overlay = None

    def toggle_fullscreen(self, event=None):
        self.settings["fullscreen"] = not self.settings.get("fullscreen", False)
        self.root.attributes("-fullscreen", self.settings["fullscreen"])

    # =========================
    # ACHIEVEMENTS / GAME OVER
    # =========================
    def unlock_achievement(self, key, name):
        if not self.achievements.get(key, False):
            self.achievements[key] = True
            self.log(f"🏆 Achievement unlocked: {name}")
            self.save_game()
            self.update_ui()

    def end_game(self):
        self.game_over = True
        self.set_buttons(False)
        self.close_battle_window()
        self.save_game()
        self.log("💀 Game Over. Return to the menu or start a new game.")
        self.show_menu()

    # =========================
    # BINDINGS
    # =========================
    def bind_keys(self):
        self.root.bind("<w>", lambda e: self.try_move(0, -1))
        self.root.bind("<a>", lambda e: self.try_move(-1, 0))
        self.root.bind("<s>", lambda e: self.try_move(0, 1))
        self.root.bind("<d>", lambda e: self.try_move(1, 0))
        self.root.bind("<Up>", lambda e: self.try_move(0, -1))
        self.root.bind("<Left>", lambda e: self.try_move(-1, 0))
        self.root.bind("<Down>", lambda e: self.try_move(0, 1))
        self.root.bind("<Right>", lambda e: self.try_move(1, 0))
        self.root.bind("f", lambda e: self.special_attack())
        self.root.bind("p", lambda e: self.use_item())

if __name__ == "__main__":
    root = tk.Tk()
    app = Shadowforge(root)
    root.mainloop()

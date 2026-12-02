import json
import random
import time
import tkinter as tk
from pathlib import Path

from grid import DIFFICULTIES, generate_grid, get_line_cells
from words import WORDS_BY_GENRE

BEST_TIMES_FILE = Path(__file__).with_name("best_times.json")
HARD_DIFFICULTIES = {"Hard (20x20)", "Expert (25x25)"}

CELL_LAYOUT: dict[int, tuple[int, int]] = {
    10: (46, 15),
    15: (35, 12),
    20: (27, 10),
    25: (21, 9),
}

MOTIVATIONS: tuple[str, ...] = (
    "Please don't give up! You've got this — take one more look at the diagonals!",
    "Hang in there! You can do this! Try scanning backwards or bottom-to-top.",
    "Don't quit now! Every word is hiding in plain sight — trust your eyes!",
    "You're closer than you think! Take a deep breath and give it one more scan!",
)

THEMES: dict[str, dict[str, object]] = {
    "light": {
        "app_bg": "#f3f5f9",
        "card_bg": "#ffffff",
        "card_border": "#dce3ee",
        "pill_bg": "#f1f5f9",
        "pill_border": "#e2e8f0",
        "board_bg": "#e6ecf5",
        "cell_bg": "#ffffff",
        "cell_hover": "#e0e7ff",
        "grid_line": "#dce3ee",
        "text": "#0f172a",
        "muted": "#64748b",
        "accent": "#4f46e5",
        "accent_hover": "#4338ca",
        "danger_bg": "#fef2f2",
        "danger_fg": "#dc2626",
        "danger_hover": "#fee2e2",
        "drag_pill": "#fde047",
        "found_text": "#15803d",
        "found_chip_bg": "#ecfdf5",
        "revealed_text": "#b45309",
        "revealed_chip_bg": "#fef3c7",
        "revealed_pill": "#fdba74",
        "word_chip_bg": "#f8fafc",
        "track_bg": "#e2e8f0",
        "palette": (
            "#bbf7d0",
            "#bfdbfe",
            "#e9d5ff",
            "#fbcfe8",
            "#99f6e4",
            "#fed7aa",
        ),
    },
    "dark": {
        "app_bg": "#090d16",
        "card_bg": "#121826",
        "card_border": "#1f293d",
        "pill_bg": "#1a2234",
        "pill_border": "#263147",
        "board_bg": "#0c111d",
        "cell_bg": "#171f30",
        "cell_hover": "#232e47",
        "grid_line": "#1f293d",
        "text": "#f1f5f9",
        "muted": "#94a3b8",
        "accent": "#6366f1",
        "accent_hover": "#818cf8",
        "danger_bg": "#2b161e",
        "danger_fg": "#fda4af",
        "danger_hover": "#3f1e2b",
        "drag_pill": "#d97706",
        "found_text": "#4ade80",
        "found_chip_bg": "#112c22",
        "revealed_text": "#fbbf24",
        "revealed_chip_bg": "#2e200b",
        "revealed_pill": "#b45309",
        "word_chip_bg": "#182032",
        "track_bg": "#1f293d",
        "palette": (
            "#059669",
            "#2563eb",
            "#7c3aed",
            "#db2777",
            "#0d9488",
            "#4f46e5",
        ),
    },
}


def format_time(seconds: int) -> str:
    mins, secs = divmod(max(0, seconds), 60)
    return f"{mins:02d}:{secs:02d}"


def mask_word(word: str) -> str:
    return f"{'•' * len(word)} ({len(word)})"


class WordSearchApp:
    """Word Search game with refined Light/Dark UI, full setup screen, and 1-by-1 reveal."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Word Search")
        self.root.resizable(False, False)
        self._set_app_icon()

        self.theme_name = "dark"
        self.grid_size = 10
        self.cell_size = 48
        self.letter_font_size = 15

        self.genre_var = tk.StringVar(value=next(iter(WORDS_BY_GENRE)))
        self.difficulty_var = tk.StringVar(value="Easy (10x10)")
        self.show_words_var = tk.BooleanVar(value=True)

        self.game_started = False
        self.game_over = False
        self.revealing = False
        self.grid: list[list[str]] = []
        self.placements: dict[str, list[tuple[int, int]]] = {}
        self.words_order: list[str] = []
        self.remaining_words: set[str] = set()
        self.revealed_words: set[str] = set()
        self.total_words = 0
        self.found_count = 0
        self.found_cells: set[tuple[int, int]] = set()
        self.found_lines: list[tuple[list[tuple[int, int]], int | None]] = []
        self.drag_cells: list[tuple[int, int]] = []
        self.start_cell: tuple[int, int] | None = None
        self.hover_cell: tuple[int, int] | None = None
        self.cell_rects: list[list[int]] = []
        self.cell_texts: list[list[int]] = []
        self.word_labels: dict[str, tk.Label] = {}

        self.start_time = 0.0
        self.timer_running = False
        self.timer_job: str | None = None
        self.reveal_job: str | None = None
        self.confetti_job: str | None = None
        self.win_dialog_job: str | None = None
        self.best_times = self._load_best_times()

        self.category_btns: dict[str, tk.Button] = {}
        self.diff_btns: dict[str, tk.Button] = {}

        self._build_ui()
        self._apply_theme()
        self.show_opening_screen()

    @property
    def theme(self) -> dict[str, object]:
        return THEMES[self.theme_name]

    def _set_app_icon(self) -> None:
        try:
            icon = tk.PhotoImage(width=16, height=16)
            icon.put("#4f46e5", to=(0, 0, 16, 16))
            icon.put("#ffffff", to=(3, 4, 5, 12))
            icon.put("#ffffff", to=(7, 7, 9, 11))
            icon.put("#ffffff", to=(11, 4, 13, 12))
            icon.put("#ffffff", to=(5, 10, 7, 12))
            icon.put("#ffffff", to=(9, 10, 11, 12))
            self._app_icon = icon
            self.root.iconphoto(True, icon)
        except tk.TclError:
            pass

    def _build_ui(self) -> None:
        self.container = tk.Frame(self.root, padx=20, pady=16)
        self.container.pack(fill="both", expand=True)

        # Header card
        self.header_card = tk.Frame(self.container, highlightthickness=1, padx=18, pady=14)
        self.header_card.pack(fill="x", pady=(0, 14))

        self.top_row = tk.Frame(self.header_card)
        self.top_row.pack(fill="x")

        self.title_box = tk.Frame(self.top_row)
        self.title_box.pack(side="left")

        self.title_lbl = tk.Label(
            self.title_box, text="Word Search", font=("Segoe UI", 17, "bold")
        )
        self.title_lbl.pack(anchor="w")

        self.subtitle_var = tk.StringVar(value="Select your options below to begin")
        self.subtitle_lbl = tk.Label(
            self.title_box, textvariable=self.subtitle_var, font=("Segoe UI", 9)
        )
        self.subtitle_lbl.pack(anchor="w")

        self.stats_frame = tk.Frame(self.top_row)
        self.stats_frame.pack(side="right")

        self.theme_btn = tk.Button(
            self.stats_frame,
            text="☀ Light",
            command=self._toggle_theme,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=5,
        )
        self.theme_btn.pack(side="right", padx=(8, 0))

        self.best_var = tk.StringVar(value="Best --:--")
        self.best_pill = tk.Label(
            self.stats_frame,
            textvariable=self.best_var,
            font=("Consolas", 10, "bold"),
            highlightthickness=1,
            padx=12,
            pady=5,
        )
        self.best_pill.pack(side="right", padx=(8, 0))

        self.timer_var = tk.StringVar(value="⏱ 00:00")
        self.timer_pill = tk.Label(
            self.stats_frame,
            textvariable=self.timer_var,
            font=("Consolas", 11, "bold"),
            highlightthickness=1,
            padx=12,
            pady=4,
        )
        self.timer_pill.pack(side="right")

        # Active game bar
        self.game_bar = tk.Frame(self.header_card)

        self.meta_pills_frame = tk.Frame(self.game_bar)
        self.meta_pills_frame.pack(side="left")

        self.meta_cat_var = tk.StringVar()
        self.meta_diff_var = tk.StringVar()
        self.meta_names_var = tk.StringVar()
        self.meta_pills: list[tk.Label] = []
        for var in (self.meta_cat_var, self.meta_diff_var, self.meta_names_var):
            pill = tk.Label(
                self.meta_pills_frame,
                textvariable=var,
                font=("Segoe UI", 9, "bold"),
                highlightthickness=1,
                padx=10,
                pady=4,
            )
            pill.pack(side="left", padx=(0, 8))
            self.meta_pills.append(pill)

        self.setup_btn = tk.Button(
            self.game_bar,
            text="Change Setup",
            command=self.show_opening_screen,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=5,
        )
        self.setup_btn.pack(side="right")

        self.play_again_btn = tk.Button(
            self.game_bar,
            text="New Board",
            command=self.start_game,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=5,
        )
        self.play_again_btn.pack(side="right", padx=(0, 8))

        self.give_up_btn = tk.Button(
            self.game_bar,
            text="Give Up",
            command=self._on_give_up,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=5,
        )
        self.give_up_btn.pack(side="right", padx=(0, 8))

        # Main stage
        self.stage = tk.Frame(self.container)
        self.stage.pack(fill="both", expand=True)

        self._build_opening_screen()
        self._build_play_area()

        # Status bar
        self.status_card = tk.Frame(self.container, highlightthickness=1, padx=16, pady=10)
        self.status_card.pack(fill="x", pady=(14, 0))

        self.status_var = tk.StringVar()
        self.status_label = tk.Label(
            self.status_card,
            textvariable=self.status_var,
            font=("Segoe UI", 10),
            anchor="w",
        )
        self.status_label.pack(fill="x")

    def _build_opening_screen(self) -> None:
        self.opening_card = tk.Frame(
            self.stage, highlightthickness=1, padx=26, pady=22
        )

        self.open_heading = tk.Label(
            self.opening_card,
            text="Configure Your Puzzle",
            font=("Segoe UI", 14, "bold"),
        )
        self.open_heading.pack(anchor="w")

        self.open_sub = tk.Label(
            self.opening_card,
            text="Pick a category, grid difficulty, and word list visibility before starting.",
            font=("Segoe UI", 9),
        )
        self.open_sub.pack(anchor="w", pady=(2, 16))

        # 1. Category grid
        self.cat_section_lbl = tk.Label(
            self.opening_card, text="CATEGORY", font=("Segoe UI", 8, "bold")
        )
        self.cat_section_lbl.pack(anchor="w", pady=(0, 6))

        self.cat_grid = tk.Frame(self.opening_card)
        self.cat_grid.pack(fill="x", pady=(0, 16))
        for idx, genre in enumerate(WORDS_BY_GENRE):
            btn = tk.Button(
                self.cat_grid,
                text=genre,
                command=lambda g=genre: self._select_category(g),
                font=("Segoe UI", 10, "bold"),
                relief="flat",
                cursor="hand2",
                width=12,
                pady=7,
            )
            btn.grid(row=idx // 5, column=idx % 5, padx=4, pady=4, sticky="ew")
            self.category_btns[genre] = btn
        for col in range(5):
            self.cat_grid.columnconfigure(col, weight=1)

        # 2. Difficulty grid
        self.diff_section_lbl = tk.Label(
            self.opening_card,
            text="DIFFICULTY & GRID SIZE",
            font=("Segoe UI", 8, "bold"),
        )
        self.diff_section_lbl.pack(anchor="w", pady=(0, 6))

        self.diff_grid = tk.Frame(self.opening_card)
        self.diff_grid.pack(fill="x", pady=(0, 16))
        for idx, (diff, (size, count)) in enumerate(DIFFICULTIES.items()):
            label = f"{diff.split()[0]}\n{size}×{size} • {count} words"
            btn = tk.Button(
                self.diff_grid,
                text=label,
                command=lambda d=diff: self._select_difficulty(d),
                font=("Segoe UI", 9, "bold"),
                relief="flat",
                cursor="hand2",
                padx=12,
                pady=9,
            )
            btn.grid(row=0, column=idx, padx=4, sticky="ew")
            self.diff_btns[diff] = btn
        for col in range(len(DIFFICULTIES)):
            self.diff_grid.columnconfigure(col, weight=1)

        # 3. Word Names visibility
        self.names_section_lbl = tk.Label(
            self.opening_card,
            text="WORD NAMES VISIBILITY (LOCKED AFTER START)",
            font=("Segoe UI", 8, "bold"),
        )
        self.names_section_lbl.pack(anchor="w", pady=(0, 6))

        self.names_row = tk.Frame(self.opening_card)
        self.names_row.pack(fill="x", pady=(0, 18))

        self.show_names_btn = tk.Button(
            self.names_row,
            text="Show Word Names",
            command=lambda: self._select_show_names(True),
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            pady=8,
        )
        self.show_names_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.hide_names_btn = tk.Button(
            self.names_row,
            text="Hide Word Names (Challenge)",
            command=lambda: self._select_show_names(False),
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            pady=8,
        )
        self.hide_names_btn.pack(side="left", fill="x", expand=True, padx=(6, 0))

        self.open_start_btn = tk.Button(
            self.opening_card,
            text="Start Game",
            command=self.start_game,
            font=("Segoe UI", 12, "bold"),
            relief="flat",
            cursor="hand2",
            pady=11,
        )
        self.open_start_btn.pack(fill="x")

    def _build_play_area(self) -> None:
        self.play_area = tk.Frame(self.stage)

        self.grid_card = tk.Frame(self.play_area, highlightthickness=1, padx=12, pady=12)
        self.grid_card.pack(side="left")

        self.canvas = tk.Canvas(self.grid_card, highlightthickness=0, cursor="hand2")
        self.canvas.pack()
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Motion>", self._on_hover)
        self.canvas.bind("<Leave>", self._on_leave)

        self.side_card = tk.Frame(
            self.play_area, highlightthickness=1, padx=16, pady=14, width=280
        )
        self.side_card.pack(side="left", fill="both", expand=True, padx=(14, 0))

        self.side_header = tk.Frame(self.side_card)
        self.side_header.pack(fill="x", pady=(0, 8))

        self.side_title_lbl = tk.Label(
            self.side_header, text="Words to Find", font=("Segoe UI", 12, "bold")
        )
        self.side_title_lbl.pack(side="left")

        self.progress_var = tk.StringVar(value="0 / 8")
        self.progress_lbl = tk.Label(
            self.side_header, textvariable=self.progress_var, font=("Segoe UI", 10, "bold")
        )
        self.progress_lbl.pack(side="right", padx=(16, 0))

        self.progress_canvas = tk.Canvas(self.side_card, height=6, highlightthickness=0)
        self.progress_canvas.pack(fill="x", pady=(0, 12))

        self.words_frame = tk.Frame(self.side_card)
        self.words_frame.pack(anchor="nw", fill="both", expand=True)

    def _toggle_theme(self) -> None:
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self.theme_btn.config(
            text="☀ Light" if self.theme_name == "dark" else "🌙 Dark"
        )
        self._apply_theme()
        if self.game_started:
            self._redraw_canvas_styles()
            self._refresh_word_labels()
            self._update_progress_bar()

    def _apply_theme(self) -> None:
        t = self.theme
        self.root.configure(bg=t["app_bg"])
        self.container.configure(bg=t["app_bg"])
        self.stage.configure(bg=t["app_bg"])
        self.play_area.configure(bg=t["app_bg"])

        for card in (
            self.header_card,
            self.opening_card,
            self.grid_card,
            self.side_card,
            self.status_card,
        ):
            card.configure(bg=t["card_bg"], highlightbackground=t["card_border"])

        for frame in (
            self.top_row,
            self.title_box,
            self.stats_frame,
            self.game_bar,
            self.meta_pills_frame,
            self.cat_grid,
            self.diff_grid,
            self.names_row,
            self.side_header,
            self.words_frame,
        ):
            frame.configure(bg=t["card_bg"])

        for lbl in (
            self.title_lbl,
            self.open_heading,
            self.side_title_lbl,
            self.status_label,
        ):
            lbl.configure(bg=t["card_bg"], fg=t["text"])

        for lbl in (
            self.subtitle_lbl,
            self.open_sub,
            self.cat_section_lbl,
            self.diff_section_lbl,
            self.names_section_lbl,
        ):
            lbl.configure(bg=t["card_bg"], fg=t["muted"])

        self.progress_lbl.configure(bg=t["card_bg"], fg=t["accent"])

        self.timer_pill.configure(
            bg=t["pill_bg"], fg=t["text"], highlightbackground=t["pill_border"]
        )
        self.best_pill.configure(
            bg=t["pill_bg"], fg=t["muted"], highlightbackground=t["pill_border"]
        )
        for pill in self.meta_pills:
            pill.configure(
                bg=t["pill_bg"], fg=t["text"], highlightbackground=t["pill_border"]
            )

        for btn in (self.theme_btn, self.setup_btn):
            btn.configure(
                bg=t["pill_bg"],
                fg=t["text"],
                activebackground=t["cell_hover"],
                activeforeground=t["text"],
            )
        for btn in (self.open_start_btn, self.play_again_btn):
            btn.configure(
                bg=t["accent"],
                fg="#ffffff",
                activebackground=t["accent_hover"],
                activeforeground="#ffffff",
            )
        self.give_up_btn.configure(
            bg=t["danger_bg"],
            fg=t["danger_fg"],
            activebackground=t["danger_hover"],
            activeforeground=t["danger_fg"],
        )

        self.canvas.configure(bg=t["board_bg"])
        self.progress_canvas.configure(bg=t["track_bg"])
        self._refresh_opening_buttons()

    def _refresh_opening_buttons(self) -> None:
        t = self.theme
        selected_genre = self.genre_var.get()
        for genre, btn in self.category_btns.items():
            is_sel = genre == selected_genre
            btn.configure(
                bg=t["accent"] if is_sel else t["pill_bg"],
                fg="#ffffff" if is_sel else t["text"],
                activebackground=t["accent_hover"] if is_sel else t["cell_hover"],
                activeforeground="#ffffff" if is_sel else t["text"],
            )

        selected_diff = self.difficulty_var.get()
        for diff, btn in self.diff_btns.items():
            is_sel = diff == selected_diff
            btn.configure(
                bg=t["accent"] if is_sel else t["pill_bg"],
                fg="#ffffff" if is_sel else t["text"],
                activebackground=t["accent_hover"] if is_sel else t["cell_hover"],
                activeforeground="#ffffff" if is_sel else t["text"],
            )

        show = self.show_words_var.get()
        self.show_names_btn.configure(
            bg=t["accent"] if show else t["pill_bg"],
            fg="#ffffff" if show else t["text"],
            activebackground=t["accent_hover"] if show else t["cell_hover"],
            activeforeground="#ffffff" if show else t["text"],
        )
        self.hide_names_btn.configure(
            bg=t["accent"] if not show else t["pill_bg"],
            fg="#ffffff" if not show else t["text"],
            activebackground=t["accent_hover"] if not show else t["cell_hover"],
            activeforeground="#ffffff" if not show else t["text"],
        )

    def _select_category(self, genre: str) -> None:
        self.genre_var.set(genre)
        self._refresh_opening_buttons()
        self._update_best_label()

    def _select_difficulty(self, difficulty: str) -> None:
        self.difficulty_var.set(difficulty)
        if difficulty in HARD_DIFFICULTIES:
            show = self._show_choice_dialog(
                title="Word Names Visibility",
                badge="?",
                heading=f"{difficulty} Selected",
                body=(
                    "Do you want to see the word names in the side panel?\n"
                    "Hide them for an extra challenge — your choice locks once the game starts."
                ),
                primary_text="Show Word Names",
                secondary_text="Hide Names (Challenge)",
            )
            self.show_words_var.set(show)
        else:
            self.show_words_var.set(True)
        self._refresh_opening_buttons()
        self._update_best_label()

    def _select_show_names(self, show: bool) -> None:
        self.show_words_var.set(show)
        self._refresh_opening_buttons()
        self._update_best_label()

    def _record_key(self) -> str:
        suffix = "" if self.show_words_var.get() else " | Hidden"
        return f"{self.difficulty_var.get()} | {self.genre_var.get()}{suffix}"

    def _load_best_times(self) -> dict[str, int]:
        try:
            data = json.loads(BEST_TIMES_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {
                    str(k): int(v)
                    for k, v in data.items()
                    if isinstance(v, (int, float))
                }
        except (OSError, ValueError, TypeError):
            pass
        return {}

    def _save_best_times(self) -> None:
        try:
            BEST_TIMES_FILE.write_text(
                json.dumps(self.best_times, indent=2), encoding="utf-8"
            )
        except OSError:
            pass

    def _update_best_label(self) -> None:
        best = self.best_times.get(self._record_key())
        label = "Best (Hidden)" if not self.show_words_var.get() else "Best"
        text = f"{label} {format_time(best)}" if best is not None else f"{label} --:--"
        self.best_var.set(text)

    def _stop_timer(self) -> None:
        self.timer_running = False
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

    def _cancel_reveal(self) -> None:
        self.revealing = False
        if self.reveal_job is not None:
            self.root.after_cancel(self.reveal_job)
            self.reveal_job = None

    def _cancel_celebration(self) -> None:
        if self.confetti_job is not None:
            self.root.after_cancel(self.confetti_job)
            self.confetti_job = None
        if self.win_dialog_job is not None:
            self.root.after_cancel(self.win_dialog_job)
            self.win_dialog_job = None
        if hasattr(self, "canvas"):
            self.canvas.delete("confetti")

    def _start_timer(self) -> None:
        self._stop_timer()
        self.start_time = time.monotonic()
        self.timer_running = True
        self.timer_var.set("⏱ 00:00")
        self._tick_timer()

    def _tick_timer(self) -> None:
        if not self.timer_running:
            return
        elapsed = int(time.monotonic() - self.start_time)
        self.timer_var.set(f"⏱ {format_time(elapsed)}")
        self.timer_job = self.root.after(250, self._tick_timer)

    def show_opening_screen(self) -> None:
        """Display the full opening setup screen where every option can be chosen."""
        self._stop_timer()
        self._cancel_reveal()
        self._cancel_celebration()
        self.game_started = False
        self.game_over = False

        self.play_area.pack_forget()
        self.game_bar.pack_forget()
        self.opening_card.pack(fill="both", expand=True)

        self.timer_var.set("⏱ 00:00")
        self.subtitle_var.set("Select your options below to begin")
        self._refresh_opening_buttons()
        self._update_best_label()
        self.status_label.config(fg=self.theme["text"])
        self.status_var.set(
            "Pick a category, difficulty, and Show/Hide Names, then click Start Game."
        )

    def start_game(self) -> None:
        """Lock settings, generate the puzzle, switch to play view, and start the timer."""
        self._cancel_reveal()
        self._cancel_celebration()
        genre = self.genre_var.get()
        difficulty = self.difficulty_var.get()
        self.grid_size, word_count = DIFFICULTIES[difficulty]
        self.cell_size, self.letter_font_size = CELL_LAYOUT[self.grid_size]

        self.grid, self.placements = generate_grid(
            WORDS_BY_GENRE[genre], size=self.grid_size, count=word_count
        )
        words = list(self.placements.keys())

        self.game_started = True
        self.game_over = False
        self.words_order = words
        self.remaining_words = set(words)
        self.revealed_words = set()
        self.total_words = len(words)
        self.found_count = 0
        self.found_cells = set()
        self.found_lines = []
        self.drag_cells = []
        self.start_cell = None
        self.hover_cell = None

        self.opening_card.pack_forget()
        self.game_bar.pack(fill="x", pady=(12, 0))
        self.play_area.pack(fill="both", expand=True)

        self.meta_cat_var.set(genre)
        self.meta_diff_var.set(difficulty)
        self.meta_names_var.set(
            "Names: Shown" if self.show_words_var.get() else "Names: Hidden"
        )
        self.subtitle_var.set(
            "Find hidden words horizontally, vertically, or diagonally"
        )
        self.give_up_btn.config(state="normal")

        canvas_px = self.grid_size * self.cell_size
        self.canvas.config(width=canvas_px, height=canvas_px, cursor="hand2")
        self._draw_grid()
        self._draw_word_list(words)
        self.progress_var.set(f"0 / {self.total_words}")
        self._update_progress_bar()
        self._update_best_label()
        self.status_label.config(fg=self.theme["text"])
        self.status_var.set(
            "Press and drag across letters in a straight line to select a word."
        )
        self._start_timer()

    def _on_give_up(self) -> None:
        if not self.game_started or self.game_over or self.revealing:
            return
        remaining = len(self.remaining_words)
        found = self.total_words - remaining
        quote = random.choice(MOTIVATIONS)
        keep_playing = self._show_choice_dialog(
            title="Don't Give Up!",
            badge="!",
            heading="Wait — Don't Give Up Yet!",
            body=(
                f"{quote}\n\n"
                f"Progress so far: {found} / {self.total_words} words found "
                f"({remaining} left).\n"
                "You can do this — give it one more try!"
            ),
            primary_text="I Can Do This! Keep Playing",
            secondary_text="Give Up & Reveal",
            secondary_danger=True,
        )
        if keep_playing:
            return

        self._stop_timer()
        self.game_over = True
        self.revealing = True
        self.start_cell = None
        self.drag_cells = []
        self.hover_cell = None
        self.give_up_btn.config(state="disabled")
        self.canvas.config(cursor="arrow")
        self._refresh_highlights()

        pending = [w for w in self.words_order if w in self.remaining_words]
        self.status_label.config(fg=self.theme["revealed_text"])
        self.status_var.set("Revealing remaining words one by one...")
        self._animate_reveal_step(pending, 0, 1)

    def _build_frameless_modal(
        self, title: str, accent_color: str, on_close
    ) -> tuple[tk.Toplevel, tk.Frame]:
        """Create a frameless, draggable, themed modal shell."""
        t = self.theme
        dialog = tk.Toplevel(self.root)
        dialog.withdraw()
        dialog.overrideredirect(True)
        dialog.configure(bg=t["card_bg"])
        dialog.transient(self.root)

        outer = tk.Frame(
            dialog,
            bg=t["card_bg"],
            highlightbackground=accent_color,
            highlightthickness=2,
        )
        outer.pack(fill="both", expand=True)

        tk.Frame(outer, bg=accent_color, height=3).pack(fill="x")

        title_bar = tk.Frame(outer, bg=t["pill_bg"], padx=14, pady=8)
        title_bar.pack(fill="x")

        title_lbl = tk.Label(
            title_bar,
            text=title,
            font=("Segoe UI", 9, "bold"),
            bg=t["pill_bg"],
            fg=t["muted"],
        )
        title_lbl.pack(side="left")

        tk.Button(
            title_bar,
            text="✕",
            command=on_close,
            font=("Segoe UI", 9, "bold"),
            bg=t["pill_bg"],
            fg=t["muted"],
            activebackground=t["cell_hover"],
            activeforeground=t["text"],
            relief="flat",
            cursor="hand2",
            padx=6,
            pady=0,
        ).pack(side="right")

        drag_offset = [0, 0]

        def start_move(event: tk.Event) -> None:
            drag_offset[0] = event.x_root - dialog.winfo_x()
            drag_offset[1] = event.y_root - dialog.winfo_y()

        def do_move(event: tk.Event) -> None:
            nx = event.x_root - drag_offset[0]
            ny = event.y_root - drag_offset[1]
            sw = dialog.winfo_screenwidth()
            sh = dialog.winfo_screenheight()
            dw = max(1, dialog.winfo_width())
            dh = max(1, dialog.winfo_height())
            nx = min(max(16, nx), max(16, sw - dw - 16))
            ny = min(max(16, ny), max(16, sh - dh - 48))
            dialog.geometry(f"+{nx}+{ny}")

        for w in (title_bar, title_lbl):
            w.bind("<ButtonPress-1>", start_move)
            w.bind("<B1-Motion>", do_move)

        wrap = tk.Frame(outer, bg=t["card_bg"], padx=24, pady=18)
        wrap.pack(fill="both", expand=True)
        return dialog, wrap

    def _present_modal(self, dialog: tk.Toplevel) -> None:
        dialog.update_idletasks()
        dw = max(dialog.winfo_width(), dialog.winfo_reqwidth())
        dh = max(dialog.winfo_height(), dialog.winfo_reqheight())
        sw = dialog.winfo_screenwidth()
        sh = dialog.winfo_screenheight()

        rw = self.root.winfo_width()
        rh = self.root.winfo_height()
        if rw > 1 and rh > 1:
            px = self.root.winfo_rootx() + (rw - dw) // 2
            py = self.root.winfo_rooty() + (rh - dh) // 2
        else:
            px = (sw - dw) // 2
            py = (sh - dh) // 2

        margin = 16
        max_x = max(margin, sw - dw - margin)
        max_y = max(margin, sh - dh - 48)
        px = min(max(margin, px), max_x)
        py = min(max(margin, py), max_y)

        dialog.geometry(f"{dw}x{dh}+{px}+{py}")
        dialog.deiconify()
        dialog.lift()
        dialog.grab_set()
        dialog.focus_force()
        dialog.update_idletasks()
        self.root.wait_window(dialog)

    def _show_choice_dialog(
        self,
        title: str,
        badge: str,
        heading: str,
        body: str,
        primary_text: str,
        secondary_text: str,
        secondary_danger: bool = False,
    ) -> bool:
        """Show a custom frameless themed modal returning True for primary, False for secondary."""
        t = self.theme
        chose_primary = tk.BooleanVar(value=True)
        accent_color = t["danger_fg"] if secondary_danger else t["accent"]

        def choose(val: bool) -> None:
            chose_primary.set(val)
            dialog.destroy()

        dialog, wrap = self._build_frameless_modal(
            title, accent_color, lambda: choose(True)
        )

        header_row = tk.Frame(wrap, bg=t["card_bg"])
        header_row.pack(fill="x")

        badge_bg = t["danger_bg"] if secondary_danger else t["pill_bg"]
        badge_fg = t["danger_fg"] if secondary_danger else t["accent"]
        tk.Label(
            header_row,
            text=badge,
            font=("Segoe UI", 13, "bold"),
            bg=badge_bg,
            fg=badge_fg,
            width=3,
            pady=4,
        ).pack(side="left", padx=(0, 12))

        tk.Label(
            header_row,
            text=heading,
            font=("Segoe UI", 13, "bold"),
            bg=t["card_bg"],
            fg=t["text"],
        ).pack(side="left")

        tk.Label(
            wrap,
            text=body,
            font=("Segoe UI", 10),
            bg=t["card_bg"],
            fg=t["muted"],
            justify="left",
            wraplength=370,
        ).pack(anchor="w", pady=(12, 18))

        btn_row = tk.Frame(wrap, bg=t["card_bg"])
        btn_row.pack(fill="x")

        tk.Button(
            btn_row,
            text=primary_text,
            command=lambda: choose(True),
            font=("Segoe UI", 10, "bold"),
            bg=t["accent"],
            fg="#ffffff",
            activebackground=t["accent_hover"],
            activeforeground="#ffffff",
            relief="flat",
            cursor="hand2",
            padx=16,
            pady=8,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        sec_bg = t["danger_bg"] if secondary_danger else t["pill_bg"]
        sec_fg = t["danger_fg"] if secondary_danger else t["text"]
        sec_hover = t["danger_hover"] if secondary_danger else t["cell_hover"]
        tk.Button(
            btn_row,
            text=secondary_text,
            command=lambda: choose(False),
            font=("Segoe UI", 9, "bold"),
            bg=sec_bg,
            fg=sec_fg,
            activebackground=sec_hover,
            activeforeground=sec_fg,
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=8,
        ).pack(side="right")

        dialog.bind("<Escape>", lambda _e: choose(True))
        self._present_modal(dialog)
        return chose_primary.get()

    def _animate_reveal_step(
        self, pending: list[str], word_idx: int, char_count: int
    ) -> None:
        if not self.revealing or word_idx >= len(pending):
            self.revealing = False
            self.reveal_job = None
            self.drag_cells = []
            self._refresh_highlights()
            self.status_label.config(fg=self.theme["revealed_text"])
            self.status_var.set(
                "All hidden words revealed! Click New Board or Change Setup to try again."
            )
            return

        word = pending[word_idx]
        coords = self.placements[word]

        if char_count <= len(coords):
            self.drag_cells = coords[:char_count]
            self._refresh_highlights()
            self.status_var.set(f"Finding: {word[:char_count]}...")
            self.reveal_job = self.root.after(
                55,
                lambda: self._animate_reveal_step(pending, word_idx, char_count + 1),
            )
            return

        self.drag_cells = []
        self.remaining_words.discard(word)
        self.revealed_words.add(word)
        self.found_cells.update(coords)
        self.found_lines.append((coords, None))

        self._draw_pill(coords, self.theme["revealed_pill"], "found")
        self._refresh_highlights()
        self._refresh_word_labels()
        revealed_total = self.total_words - len(self.remaining_words)
        self.progress_var.set(f"{revealed_total} / {self.total_words}")
        self._update_progress_bar(revealed_total)

        self.status_var.set(f"Revealed: {word}")
        self.reveal_job = self.root.after(
            220, lambda: self._animate_reveal_step(pending, word_idx + 1, 1)
        )

    def _draw_grid(self) -> None:
        self.canvas.delete("all")
        self.cell_rects = []
        self.cell_texts = []
        t = self.theme
        gap = 2 if self.grid_size <= 15 else 1
        for r in range(self.grid_size):
            row_rects: list[int] = []
            row_texts: list[int] = []
            for c in range(self.grid_size):
                x1 = c * self.cell_size + gap
                y1 = r * self.cell_size + gap
                x2 = (c + 1) * self.cell_size - gap
                y2 = (r + 1) * self.cell_size - gap
                rect = self.canvas.create_rectangle(
                    x1,
                    y1,
                    x2,
                    y2,
                    fill=t["cell_bg"],
                    outline="",
                    tags=("cell",),
                )
                txt = self.canvas.create_text(
                    c * self.cell_size + self.cell_size / 2,
                    r * self.cell_size + self.cell_size / 2,
                    text=self.grid[r][c],
                    font=("Segoe UI", self.letter_font_size, "bold"),
                    fill=t["text"],
                    tags=("letter",),
                )
                row_rects.append(rect)
                row_texts.append(txt)
            self.cell_rects.append(row_rects)
            self.cell_texts.append(row_texts)

    def _draw_pill(self, cells: list[tuple[int, int]], color: str, tag: str) -> None:
        if not cells:
            return
        pill_w = max(12, int(self.cell_size * 0.72))
        r1, c1 = cells[0]
        r2, c2 = cells[-1]
        x1 = c1 * self.cell_size + self.cell_size / 2
        y1 = r1 * self.cell_size + self.cell_size / 2
        x2 = c2 * self.cell_size + self.cell_size / 2
        y2 = r2 * self.cell_size + self.cell_size / 2

        if len(cells) == 1:
            rad = pill_w / 2
            self.canvas.create_oval(
                x1 - rad, y1 - rad, x1 + rad, y1 + rad, fill=color, outline="", tags=(tag,)
            )
        else:
            self.canvas.create_line(
                x1,
                y1,
                x2,
                y2,
                width=pill_w,
                capstyle=tk.ROUND,
                fill=color,
                tags=(tag,),
            )

    def _redraw_canvas_styles(self) -> None:
        t = self.theme
        for r in range(self.grid_size):
            for c in range(self.grid_size):
                self.canvas.itemconfig(self.cell_rects[r][c], fill=t["cell_bg"])
                self.canvas.itemconfig(self.cell_texts[r][c], fill=t["text"])

        self.canvas.delete("found")
        palette = t["palette"]
        for cells, color_idx in self.found_lines:
            color = (
                t["revealed_pill"]
                if color_idx is None
                else palette[color_idx % len(palette)]
            )
            self._draw_pill(cells, color, "found")
        self._refresh_highlights()

    def _draw_word_list(self, words: list[str]) -> None:
        for widget in self.words_frame.winfo_children():
            widget.destroy()
        self.word_labels = {}

        columns = 2 if len(words) > 12 else 1
        rows_per_col = (len(words) + columns - 1) // columns
        for col in range(2):
            self.words_frame.columnconfigure(col, weight=1 if col < columns else 0)

        for idx, word in enumerate(words):
            row_idx = idx % rows_per_col
            col_idx = idx // rows_per_col
            lbl = tk.Label(
                self.words_frame,
                anchor="w",
                padx=10,
                pady=5,
            )
            lbl.grid(
                row=row_idx,
                column=col_idx,
                sticky="ew",
                padx=(0, 8 if col_idx == 0 and columns == 2 else 0),
                pady=3,
            )
            self.word_labels[word] = lbl

        self._refresh_word_labels()

    def _refresh_word_labels(self) -> None:
        t = self.theme
        show = self.show_words_var.get()
        for word, lbl in self.word_labels.items():
            if word in self.revealed_words:
                lbl.config(
                    text=f"★  {word}",
                    bg=t["revealed_chip_bg"],
                    fg=t["revealed_text"],
                    font=("Segoe UI", 9, "bold"),
                )
            elif word not in self.remaining_words:
                lbl.config(
                    text=f"✓  {word}",
                    bg=t["found_chip_bg"],
                    fg=t["found_text"],
                    font=("Segoe UI", 9, "overstrike"),
                )
            elif show:
                lbl.config(
                    text=f"•  {word}",
                    bg=t["word_chip_bg"],
                    fg=t["text"],
                    font=("Segoe UI", 9, "bold"),
                )
            else:
                lbl.config(
                    text=f"•  {mask_word(word)}",
                    bg=t["word_chip_bg"],
                    fg=t["muted"],
                    font=("Segoe UI", 9),
                )

    def _update_progress_bar(self, count: int | None = None) -> None:
        self.progress_canvas.delete("all")
        self.progress_canvas.update_idletasks()
        width = max(120, self.progress_canvas.winfo_width())
        t = self.theme
        self.progress_canvas.config(bg=t["track_bg"])
        done = self.found_count if count is None else count
        if self.total_words > 0 and done > 0:
            fill_w = width * (done / self.total_words)
            self.progress_canvas.create_rectangle(
                0, 0, fill_w, 6, fill=t["accent"], outline=""
            )

    def _coords_to_cell(self, x: int, y: int) -> tuple[int, int] | None:
        col = x // self.cell_size
        row = y // self.cell_size
        if 0 <= row < self.grid_size and 0 <= col < self.grid_size:
            return (row, col)
        return None

    def _refresh_highlights(self) -> None:
        if not self.game_started:
            return
        t = self.theme
        for r in range(self.grid_size):
            for c in range(self.grid_size):
                cell = (r, c)
                is_hover = (
                    not self.game_over
                    and not self.revealing
                    and self.start_cell is None
                    and cell == self.hover_cell
                    and cell not in self.found_cells
                )
                fill = t["cell_hover"] if is_hover else t["cell_bg"]
                self.canvas.itemconfig(self.cell_rects[r][c], fill=fill)

        self.canvas.delete("drag")
        if self.drag_cells:
            self._draw_pill(self.drag_cells, t["drag_pill"], "drag")

        self.canvas.tag_lower("cell")
        self.canvas.tag_raise("drag")
        self.canvas.tag_raise("letter")

    def _on_hover(self, event: tk.Event) -> None:
        if (
            not self.game_started
            or self.game_over
            or self.revealing
            or self.start_cell is not None
        ):
            return
        cell = self._coords_to_cell(event.x, event.y)
        if cell != self.hover_cell:
            self.hover_cell = cell
            self._refresh_highlights()

    def _on_leave(self, _event: tk.Event) -> None:
        if not self.game_started or self.game_over or self.revealing:
            return
        if self.hover_cell is not None:
            self.hover_cell = None
            self._refresh_highlights()

    def _on_press(self, event: tk.Event) -> None:
        if not self.game_started or self.game_over or self.revealing:
            return
        cell = self._coords_to_cell(event.x, event.y)
        if cell is None:
            return
        self.start_cell = cell
        self.hover_cell = None
        self.drag_cells = [cell]
        self._refresh_highlights()

    def _on_drag(self, event: tk.Event) -> None:
        if (
            not self.game_started
            or self.game_over
            or self.revealing
            or self.start_cell is None
        ):
            return
        cell = self._coords_to_cell(event.x, event.y)
        self.drag_cells = get_line_cells(self.start_cell, cell) if cell else []
        self._refresh_highlights()

    def _on_release(self, event: tk.Event) -> None:
        if (
            not self.game_started
            or self.game_over
            or self.revealing
            or self.start_cell is None
        ):
            return
        cell = self._coords_to_cell(event.x, event.y)
        line = get_line_cells(self.start_cell, cell) if cell else []
        self.start_cell = None
        self.drag_cells = []
        self.hover_cell = cell

        if line:
            selected = "".join(self.grid[r][c] for r, c in line)
            matched = None
            if selected in self.remaining_words:
                matched = selected
            elif selected[::-1] in self.remaining_words:
                matched = selected[::-1]

            if matched:
                self._mark_word_found(matched, line)

        self._refresh_highlights()

    def _mark_word_found(self, word: str, line: list[tuple[int, int]]) -> None:
        self.remaining_words.remove(word)
        color_idx = self.found_count
        self.found_count += 1
        self.found_cells.update(line)
        self.found_lines.append((line, color_idx))

        palette = self.theme["palette"]
        self._draw_pill(line, palette[color_idx % len(palette)], "found")

        self._refresh_word_labels()
        self.progress_var.set(f"{self.found_count} / {self.total_words}")
        self._update_progress_bar()

        if not self.remaining_words:
            self._handle_win()
        else:
            self.status_label.config(fg=self.theme["found_text"])
            self.status_var.set(f"Word found: {word}")

    def _handle_win(self) -> None:
        self._stop_timer()
        self.game_over = True
        self.give_up_btn.config(state="disabled")
        self.canvas.config(cursor="arrow")

        elapsed = int(time.monotonic() - self.start_time)
        formatted = format_time(elapsed)
        self.timer_var.set(f"⏱ {formatted}")

        key = self._record_key()
        prev_best = self.best_times.get(key)
        is_new_best = prev_best is None or elapsed < prev_best
        self.status_label.config(fg=self.theme["found_text"])
        if is_new_best:
            self.best_times[key] = elapsed
            self._save_best_times()
            self._update_best_label()
            self.status_var.set(f"You win! New best time: {formatted}!")
            best_str = formatted
        else:
            self.status_var.set(f"You win! Completed in {formatted}.")
            best_str = format_time(prev_best)

        self._start_confetti()
        self.win_dialog_job = self.root.after(
            450, lambda: self._show_win_dialog(formatted, best_str, is_new_best)
        )

    def _start_confetti(self) -> None:
        size = self.grid_size * self.cell_size
        colors = (
            "#4ade80",
            "#60a5fa",
            "#f472b6",
            "#facc15",
            "#a78bfa",
            "#34d399",
        )
        particles: list[tuple[int, float, float]] = []
        for _ in range(36):
            x = random.uniform(10, size - 10)
            y = random.uniform(-20, size * 0.35)
            w = random.randint(5, 9)
            h = random.randint(4, 7)
            item = self.canvas.create_rectangle(
                x,
                y,
                x + w,
                y + h,
                fill=random.choice(colors),
                outline="",
                tags=("confetti",),
            )
            particles.append((item, random.uniform(-2.2, 2.2), random.uniform(4.5, 8.5)))
        self._animate_confetti(particles, 0)

    def _animate_confetti(
        self, particles: list[tuple[int, float, float]], frame: int
    ) -> None:
        if not self.game_started or frame >= 40:
            self.confetti_job = None
            self.canvas.delete("confetti")
            return
        for item, vx, vy in particles:
            self.canvas.move(item, vx, vy + frame * 0.12)
        self.confetti_job = self.root.after(
            35, lambda: self._animate_confetti(particles, frame + 1)
        )

    def _show_win_dialog(
        self, elapsed_str: str, best_str: str, is_new_best: bool
    ) -> None:
        """Show the celebratory You Win! summary modal."""
        self.win_dialog_job = None
        if not self.game_started or not self.game_over:
            return
        t = self.theme
        action = tk.StringVar(value="close")

        def pick(choice: str) -> None:
            action.set(choice)
            dialog.destroy()

        dialog, wrap = self._build_frameless_modal(
            "Puzzle Complete!", t["found_text"], lambda: pick("close")
        )

        header_row = tk.Frame(wrap, bg=t["card_bg"])
        header_row.pack(fill="x")

        tk.Label(
            header_row,
            text="★",
            font=("Segoe UI", 15, "bold"),
            bg=t["found_chip_bg"],
            fg=t["found_text"],
            width=3,
            pady=4,
        ).pack(side="left", padx=(0, 12))

        title_col = tk.Frame(header_row, bg=t["card_bg"])
        title_col.pack(side="left")

        tk.Label(
            title_col,
            text="You Win!",
            font=("Segoe UI", 16, "bold"),
            bg=t["card_bg"],
            fg=t["text"],
        ).pack(anchor="w")

        sub_msg = (
            "New personal best record!"
            if is_new_best
            else "All hidden words found!"
        )
        tk.Label(
            title_col,
            text=sub_msg,
            font=("Segoe UI", 9, "bold"),
            bg=t["card_bg"],
            fg=t["found_text"],
        ).pack(anchor="w")

        stats_box = tk.Frame(
            wrap,
            bg=t["pill_bg"],
            highlightbackground=t["pill_border"],
            highlightthickness=1,
            padx=16,
            pady=12,
        )
        stats_box.pack(fill="x", pady=(14, 18))

        names_mode = "Shown" if self.show_words_var.get() else "Hidden"
        rows = (
            ("Category", f"{self.genre_var.get()} • {self.difficulty_var.get()}"),
            ("Word Names", names_mode),
            ("Words Found", f"{self.total_words} / {self.total_words}"),
            ("Your Time", elapsed_str),
            ("Best Time", f"{best_str}  (NEW!)" if is_new_best else best_str),
        )
        for idx, (label, val) in enumerate(rows):
            row = tk.Frame(stats_box, bg=t["pill_bg"])
            row.pack(fill="x", pady=2)
            tk.Label(
                row,
                text=label,
                font=("Segoe UI", 9),
                bg=t["pill_bg"],
                fg=t["muted"],
            ).pack(side="left")
            val_color = t["found_text"] if idx >= 3 and is_new_best else t["text"]
            tk.Label(
                row,
                text=val,
                font=("Segoe UI", 9, "bold"),
                bg=t["pill_bg"],
                fg=val_color,
            ).pack(side="right", padx=(24, 0))

        btn_row = tk.Frame(wrap, bg=t["card_bg"])
        btn_row.pack(fill="x")

        tk.Button(
            btn_row,
            text="Play Again",
            command=lambda: pick("play"),
            font=("Segoe UI", 10, "bold"),
            bg=t["accent"],
            fg="#ffffff",
            activebackground=t["accent_hover"],
            activeforeground="#ffffff",
            relief="flat",
            cursor="hand2",
            padx=18,
            pady=8,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        tk.Button(
            btn_row,
            text="Change Setup",
            command=lambda: pick("setup"),
            font=("Segoe UI", 9, "bold"),
            bg=t["pill_bg"],
            fg=t["text"],
            activebackground=t["cell_hover"],
            activeforeground=t["text"],
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=8,
        ).pack(side="right")

        dialog.bind("<Escape>", lambda _e: pick("close"))
        self._present_modal(dialog)

        if action.get() == "play":
            self.start_game()
        elif action.get() == "setup":
            self.show_opening_screen()


if __name__ == "__main__":
    root = tk.Tk()
    WordSearchApp(root)
    root.mainloop()

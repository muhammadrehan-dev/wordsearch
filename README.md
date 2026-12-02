# Word Search (Python + tkinter)

A word search game built with Python's standard library (`tkinter`).

## Requirements

- Python 3.10+ (no external packages required)

## Features

- **Opening Setup Screen**: Choose Category, Difficulty, and Show/Hide Word Names before starting a game (visibility locks once the game starts)
- **15 Categories**: `Animals`, `Fruits`, `Vegetables`, `Countries`, `Sports`, `Space`, `Colors`, `Music`, `Ocean`, `Food`, `Science`, `Nature`, `Vehicles`, `Jobs`, `Tech` (50 words each)
- **4 Difficulty Levels**:
  - `Easy (10x10)` — 8 words
  - `Medium (15x15)` — 12 words
  - `Hard (20x20)` — 16 words
  - `Expert (25x25)` — 20 words
- **Give Up + Motivation & Reveal Animation**: Clicking **Give Up** shows an encouraging prompt; confirming animates finding every remaining hidden word one by one
- **Light / Dark Theme**, smooth rounded pill highlights, and progress bar
- **All 8 Directions** (horizontal, vertical, and all diagonals, forward or backward)
- **Live Timer & JSON Best Times**: Saves best times per difficulty, category, and visibility mode in `best_times.json`

## How to Run

Start the game by double-clicking `run.bat` or running:

```bash
python main.py
```

Run the grid generation checks:

```bash
python grid.py
```

# git-heatmap 🗺️🔥

**Generate beautiful GitHub-style contribution heatmaps from any Git repository — right in your terminal.**

Tired of opening a browser to check project activity? `git-heatmap` takes your local Git history and turns it into an instant, colorful heatmap visualization. Filter by author, date range, output as HTML — it's your commit history, your way.

![Demo concept](https://img.shields.io/badge/GitHub_Style-Heatmap-blue?logo=github)

## ✨ Features

- 🎨 **Terminal output** — Beautiful ANSI-colored heatmaps right in your shell
- 📊 **HTML & SVG export** — Generate standalone files you can share or embed
- 👤 **Author filtering** — See contributions from specific people
- 📅 **Date ranges** — Focus on a quarter, a month, a sprint, or any window
- 🌍 **Multi-language labels** — Month/day names in EN, ES, FR, DE, JA, ZH
- 📊 **Summary statistics** — Active days, commit totals, top contributors
- ⚡ **Author comparison** — Side-by-side mini heatmaps for your top 5 contributors
- 🔥 **Streak tracking** — Current and longest commit streaks at a glance
- 📋 **Config file support** — Save defaults in `.git-heatmap.toml` (repo or home)
- 📤 **JSON export** — Machine-readable output for CI/CD, dashboards, and scripting
- 🎨 **Color themes** — Dark and light themes for HTML/SVG output
- 🔄 **Inverted mode** — Darker blocks = fewer commits (for effect)
- 🔌 **Zero dependencies** — Pure Python 3.7+, no pip installs needed
- 🖥️ **Works anywhere Git works** — Any platform, any shell

## 📦 Installation

### Quick run (no install)
```bash
git clone https://github.com/IndraTensei/git-heatmap.git
cd git-heatmap
python3 git_heatmap.py /path/to/your/repo
```

### Install globally
```bash
git clone https://github.com/IndraTensei/git-heatmap.git
cd git-heatmap
pip install -e .
# Now use from anywhere:
git-heatmap ~/projects/my-app
```

### Via pip (when published)
```bash
pip install git-heatmap
```

## 🚀 Quick Start

```bash
# Basic — heatmap of current directory's git repo
git-heatmap .

# Heatmap of a specific repo
git-heatmap ~/projects/large-project

# Show with stats and legend
git-heatmap --stats --legend .

# Filter by author
git-heatmap --author "Jane" --stats ./my-repo

# Last 30 days only
git-heatmap --since "30 days ago" .

# Compare top 5 contributors
git-heatmap --compare ./my-repo

# Export to HTML
git-heatmap --output html --title "My Project Activity" . > heatmap.html

# Export raw data as CSV
git-heatmap --output csv . > commits.csv

# Export structured JSON (with streaks, authors, cells)
git-heatmap --output json --stats . > heatmap.json

# Show with streak stats
git-heatmap --stats --legend .

# Light theme HTML export
git-heatmap --output html --theme light . > heatmap_light.html

# Use config file settings (reads .git-heatmap.toml or ~/.git-heatmap.toml)
git-heatmap .
```

## 📖 Usage

```
git-heatmap [OPTIONS] [PATH]

Arguments:
    PATH                    Path to git repository (default: current directory)

Options:
    -a, --author TEXT       Filter by author name or email (regex)
    -s, --since TEXT        Start date (e.g. "2024-01-01", "1 year ago")
    -u, --until TEXT        End date (e.g. "2024-12-31")
    -o, --output FORMAT     Output: term, html, svg, csv, json [default: term]
        --width INT         Number of weeks to display [default: 53]
        --title TEXT        Custom title for the heatmap
        --lang TEXT         Language: en, es, fr, de, ja, zh [default: en]
        --no-labels         Hide month and day labels
        --legend            Show the color legend
        --invert            Invert color intensity
        --stats             Show summary statistics (includes streaks!)
        --compare           Compare top 5 authors side-by-side
        --theme THEME       Color theme for HTML/SVG: dark, light [default: dark]
    -h, --help              Show help
        --version           Show version

    Config file:
        Settings are loaded from .git-heatmap.toml (repo directory or ~/.git-heatmap.toml).
        CLI flags always override config file values.
```

## 🖼️ Examples

### Terminal output with stats (includes streaks!)
```
┌─ my-awesome-project ───────────────────────────┐
     Jan      Mar       May      Jul       Sep
       Mon ██ Mon ██ Mon        Mon ██ Mon ██
       Wed ██    ██ Wed        Wed ██    ██
       Fri    ██    Fri        Fri    ██    Fri
       Sun    ██ Sun ██       Sun    ██ Sun

📊 Summary
   Total commits: 347
   Date range: 2024-01-01 → 2024-12-28
   Active days: 213/371 (57.4%)
   🔥 Current streak: 12 days (since 2024-12-17)
   🏆 Longest streak: 28 days (2024-06-01 → 2024-06-28)

   Author                         Commits  Share
   ──────────────────────────────────────────────
   Alice Johnson                       187  53.9% ███████████████
   Bob Smith                           104  30.0% ████████
   Carol Davis                          56  16.1% ████
```

### JSON export
```bash
git-heatmap --output json --stats . | jq '.summary'
```
```json
{
  "total_commits": 347,
  "active_days": 213,
  "total_days": 371,
  "active_pct": 57.4,
  "current_streak": 12,
  "current_streak_start": "2024-12-17",
  "longest_streak": 28,
  "longest_streak_start": "2024-06-01",
  "longest_streak_end": "2024-06-28"
}
```

### Config file
Create `.git-heatmap.toml` in your repo root or home directory:
```toml
# .git-heatmap.toml
output = "term"
stats = true
legend = true
lang = "en"
width = 53
theme = "dark"
```

Then simply run `git-heatmap .` — all your preferences are loaded automatically!

### HTML export
Open `heatmap.html` in any browser to see a pixel-perfect SVG heatmap with hover-ready cells.

### CSV data
```csv
date,day_of_week,commits
2024-01-01,Mon,3
2024-01-02,Tue,0
2024-01-03,Wed,5
...
```

### JSON data
```json
{
  "title": "my-project",
  "date_range": { "start": "2024-01-01", "end": "2024-12-28" },
  "summary": {
    "total_commits": 347,
    "active_days": 213,
    "current_streak": 12,
    "longest_streak": 28
  },
  "authors": [...],
  "cells": [{"date": "2024-01-01", "day_of_week": "Mon", "commits": 3, "level": 1}, ...]
}
```

## 🏗️ How It Works

1. **Reads your Git log** via `git log` with date formatting
2. **Builds a weekly grid** mapping each day to its commit count
3. **Maps counts to intensity levels** (0–4) matching GitHub's color scheme
4. **Renders output** in your chosen format:
   - **Terminal**: ANSI 24-color background cells for crisp display
   - **HTML**: Inline SVG with GitHub-dark or light themed colors
   - **CSV**: Raw data for further analysis
   - **JSON**: Structured data with streaks, authors, and per-day cells
5. **Computes streaks** — current and longest commit streaks from the raw data
6. **Loads config** — reads `.git-heatmap.toml` for user defaults (CLI flags override)

## 🤝 Contributing

Contributions are welcome! Here's how to get started:

1. **Fork** the repository
2. **Create a branch**: `git checkout -b feature/your-idea`
3. **Make your changes** and test them
4. **Submit a PR** with a clear description

Ideas for contributions:
- Additional color themes (solarized, monokai, etc.)
- JSON output format
- Week-over-week trend lines
- Merge vs. commit filtering
- Support for bare repos and worktrees

Please make sure your changes:
- Work with Python 3.7+
- Pass `python3 -m py_compile git_heatmap.py`
- Include examples in the PR if adding new options

## 📄 License

MIT License — see the [LICENSE](LICENSE) file for details. Use it, modify it, share it freely.

## 🙏 Acknowledgements

- Inspired by GitHub's contribution graph
- Built to make project retrospectives more visual and fun
- ASCII block characters (░▒▓█) for beautiful terminal output

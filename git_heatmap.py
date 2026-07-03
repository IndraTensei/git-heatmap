#!/usr/bin/env python3
"""
git-heatmap — Generate beautiful GitHub-style contribution heatmaps from any Git repo.

Usage:
    git-heatmap [OPTIONS] [PATH]

Arguments:
    PATH    Path to a git repository (default: current directory)

Options:
    -a, --author TEXT       Filter by author name or email (regex)
    -b, --branch TEXT       Filter commits from a specific branch
    --merges-only           Only include merge commits
    -s, --since TEXT        Start date (e.g. "2024-01-01", "1 year ago")
    -u, --until TEXT        End date (e.g. "2024-12-31", "now")
    -o, --output TEXT       Output format: term, html, svg, csv, json [default: term]
    --width INT             Number of weeks to display [default: 53]
    --title TEXT            Custom title for the heatmap
    --lang TEXT             Language labels: en, es, fr, de, ja, zh [default: en]
    --no-labels             Hide month and day labels
    --legend                Show color legend
   --invert                 Invert color intensity (darker = more)
    --stats                 Show summary statistics below the heatmap
    --compare               Compare authors side-by-side (top 5)
    --theme THEME           Color theme for HTML/SVG: dark, light [default: dark]
    --config                Show config file path and exit
    -h, --help              Show this help message and exit
    --version               Show version and exit
"""

import subprocess
import re
import sys
import os
import json
from datetime import datetime, timedelta, date
from collections import defaultdict, Counter
from typing import Optional
import html as html_module

__version__ = "1.1.0"

# ─── Color / Theme ───────────────────────────────────────────────────────────

LEVEL_CHARS = {
    "term":  [" ", "░", "▒", "▓", "█"],
    "html":  ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
    "html_dark": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
    "html_light": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
}

MONTH_LABELS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "es": ["ene", "feb", "mar", "abr", "may", "jun",
           "jul", "ago", "sep", "oct", "nov", "dic"],
    "fr": ["jan", "fév", "mar", "avr", "mai", "jun",
           "jui", "aoû", "sep", "oct", "nov", "déc"],
    "de": ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun",
           "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"],
    "ja": ["1月", "2月", "3月", "4月", "5月", "6月",
           "7月", "8月", "9月", "10月", "11月", "12月"],
    "zh": ["1月", "2月", "3月", "4月", "5月", "6月",
           "7月", "8月", "9月", "10月", "11月", "12月"],
}

DAY_LABELS = {
    "en": ["", "Mon", "", "Wed", "", "Fri", ""],
    "es": ["", "lun", "", "mié", "", "vie", ""],
    "fr": ["", "lun", "", "mer", "", "ven", ""],
    "de": ["", "Mo", "", "Mi", "", "Fr", ""],
    "ja": ["", "月", "", "水", "", "金", ""],
    "zh": ["", "一", "", "三", "", "五", ""],
}

# ─── Git interaction ─────────────────────────────────────────────────────────

def run_git(repo_path: str, *args) -> str:
    """Run a git command and return stdout."""
    result = subprocess.run(
        ["git", "-C", repo_path] + list(args),
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f"Error: {result.stderr.strip()}", file=sys.stderr)
        sys.exit(1)
    return result.stdout


def validate_repo(path: str) -> str:
    """Validate the path is a git repo and return the resolved path."""
    abs_path = os.path.abspath(path)
    if not os.path.isdir(abs_path):
        print(f"Error: '{abs_path}' is not a directory.", file=sys.stderr)
        sys.exit(1)
    git_dir = os.path.join(abs_path, ".git")
    if not os.path.isdir(git_dir):
        # Try to find .git file (worktrees/submodules)
        try:
            result = subprocess.run(
                ["git", "-C", abs_path, "rev-parse", "--git-dir"],
                capture_output=True, text=True
            )
            if result.returncode != 0:
                raise FileNotFoundError
        except Exception:
            print(f"Error: '{abs_path}' is not a git repository.", file=sys.stderr)
            sys.exit(1)
    return abs_path


def parse_commits(repo_path: str, author: Optional[str] = None,
                  since: Optional[str] = None, until: Optional[str] = None,
                  branch: Optional[str] = None, merges_only: bool = False):
    """Parse git log and return dict of date -> commit count and author stats."""
    cmd = ["log"]
    if branch:
        cmd.append(branch)
    cmd.extend(["--pretty=format:%ad|%an|%ae", "--date=format:%Y-%m-%d"])
    if merges_only:
        cmd.append("--merges")
    if author:
        cmd.extend(["--author", author])
    if since:
        cmd.extend(["--since", since])
    if until:
        cmd.extend(["--until", until])

    output = run_git(repo_path, *cmd)
    if not output.strip():
        return defaultdict(int), Counter(), 0

    date_counts = defaultdict(int)
    author_counts = Counter()
    total = 0

    for line in output.strip().split("\n"):
        if "|" not in line:
            continue
        parts = line.split("|")
        if len(parts) < 3:
            continue
        d, name, email = parts[0], parts[1], parts[2]
        date_counts[d] += 1
        author_counts[name] += 1
        total += 1

    return date_counts, author_counts, total


def get_top_authors(repo_path: str, since: Optional[str] = None,
                    until: Optional[str] = None, top_n: int = 5,
                    branch: Optional[str] = None):
    """Get top N authors by commit count."""
    cmd = ["shortlog", "-sn"]
    if branch:
        cmd.append(branch)
    else:
        cmd.append("HEAD")
    if since:
        cmd.extend(["--since", since])
    if until:
        cmd.extend(["--until", until])

    output = run_git(repo_path, *cmd)
    authors = []
    for line in output.strip().split("\n"):
        line = line.strip()
        match = re.match(r"^\s*(\d+)\s+(.+)$", line)
        if match:
            count, name = int(match.group(1)), match.group(2)
            authors.append((name, count))
    return authors[:top_n]


# ─── Date grid logic ─────────────────────────────────────────────────────────

def build_grid(date_counts: dict, weeks: int = 53):
    """
    Build a 7xN grid of commit counts.
    Returns: grid[week][day_of_week] = count
    The grid starts from the most recent Saturday and goes back `weeks` weeks.
    Week 0 is the leftmost column, week N-1 is the most recent.
    """
    today = date.today()
    # Find the most recent Saturday (day_of_week 5 is Saturday in Python's weekday(),
    # but ISO weekday: Mon=0..Sun=6. We use Mon=0..Sun=6 here.)
    # We want the grid to END on the most recent Saturday.
    days_since_saturday = (today.weekday() - 5) % 7
    end_date = today - timedelta(days=days_since_saturday)
    start_date = end_date - timedelta(weeks=weeks - 1)

    grid = []
    for day_offset in range(weeks * 7):
        current = start_date + timedelta(days=day_offset)
        week_idx = day_offset // 7
        day_idx = day_offset % 7
        if day_idx == 0:
            grid.append([0] * 7)
        key = current.isoformat()
        grid[week_idx][day_idx] = date_counts.get(key, 0)

    return grid, start_date, end_date


def get_level(count: int, invert: bool = False) -> int:
    """Map commit count to intensity level 0-4."""
    if count == 0:
        return 0
    elif count <= 2:
        return 1
    elif count <= 5:
        return 2
    elif count <= 10:
        return 3
    else:
        return 4


def compute_streaks(date_counts: dict):
    """
    Compute current and longest commit streaks from date_counts.
    Returns (current_streak, longest_streak, streak_start_date, longest_start, longest_end).
    A streak is a consecutive run of days with >0 commits.
    """
    if not date_counts:
        return 0, 0, None, None, None

    # Get all dates with commits, sorted
    active_dates = sorted(d for d in date_counts if date_counts[d] > 0)
    if not active_dates:
        return 0, 0, None, None, None

    active_set = set(active_dates)

    # Current streak: walk backwards from today (or the last active date)
    today = date.today()
    current_streak = 0
    current_start = None

    # Check from today backwards
    check = today
    while check.isoformat() in active_set:
        current_streak += 1
        current_start = check
        check -= timedelta(days=1)

    # If today has no commits, the current streak might be broken
    if today.isoformat() not in active_set:
        # Check if yesterday was active — if so, streak extends to yesterday
        yesterday = today - timedelta(days=1)
        if yesterday.isoformat() not in active_set:
            current_streak = 0
            current_start = None

    # Longest streak
    longest_streak = 0
    longest_start = None
    longest_end = None

    i = 0
    while i < len(active_dates):
        streak_start = date.fromisoformat(active_dates[i])
        streak_end = streak_start
        j = i + 1
        while j < len(active_dates):
            next_d = date.fromisoformat(active_dates[j])
            if (next_d - streak_end).days == 1:
                streak_end = next_d
                j += 1
            else:
                break
        length = (streak_end - streak_start).days + 1
        if length > longest_streak:
            longest_streak = length
            longest_start = streak_start
            longest_end = streak_end
        i = j

    return current_streak, longest_streak, current_start, longest_start, longest_end


# ─── Renderers ───────────────────────────────────────────────────────────────

class Colors:
    """ANSI color codes for terminal output."""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    GREEN_BRIGHT = "\033[92m"
    GREEN = "\033[32m"
    GREEN_DIM = "\033[2;32m"
    BG_GREEN = "\033[42m"
    ORANGE = "\033[33m"
    CYAN = "\033[36m"
    GRAY = "\033[90m"
    WHITE = "\033[97m"
    BG_DARK_GREEN_1 = "\033[48;2;14;68;41m"
    BG_DARK_GREEN_2 = "\033[48;2;0;109;50m"
    BG_GREEN_BRIGHT = "\033[48;2;38;166;65m"
    BG_GREEN_VIVID = "\033[48;2;57;211;83m"
    BG_EMPTY = "\033[48;2;22;27;34m"

BG_LEVELS = [
    Colors.BG_EMPTY,
    Colors.BG_DARK_GREEN_1,
    Colors.BG_DARK_GREEN_2,
    Colors.BG_GREEN_BRIGHT,
    Colors.BG_GREEN_VIVID,
]

BG_LEVELS_INV = [
    Colors.BG_EMPTY,
    Colors.BG_GREEN_VIVID,
    Colors.BG_GREEN_BRIGHT,
    Colors.BG_DARK_GREEN_2,
    Colors.BG_DARK_GREEN_1,
]


def render_term(grid, start_date, end_date, lang="en", show_labels=True,
                show_legend=False, invert=False, title=None, stats_data=None,
                author_counts=None, total_commits=0, streak_info=None):
    """Render heatmap to terminal with ANSI colors."""
    lines = []
    day_labels = DAY_LABELS.get(lang, DAY_LABELS["en"])
    month_labels = MONTH_LABELS.get(lang, MONTH_LABELS["en"])

    if title:
        lines.append(f"{Colors.BOLD}{Colors.CYAN}┌─ {title} ─{'─' * max(0, len(title) % 2)}┐{Colors.RESET}")
    else:
        lines.append(f"{Colors.BOLD}{Colors.CYAN}┌{'─' * 61}┐{Colors.RESET}")

    # Determine month labels for top
    if show_labels:
        month_line = "     "
        prev_month = -1
        for week_idx in range(len(grid)):
            # Calculate the date of the first day of this column
            col_date = start_date + timedelta(weeks=week_idx)
            if col_date.month != prev_month and week_idx > 0:
                ml = month_labels[col_date.month - 1]
                month_line += ml
                prev_month = col_date.month
            else:
                month_line += "   "
        lines.append(f"{Colors.DIM}{month_line}{Colors.RESET}")

    # Day rows
    bg_levels = BG_LEVELS_INV if invert else BG_LEVELS
    for day in range(7):
        row_chars = ""
        for week in range(len(grid)):
            count = grid[week][day]
            level = get_level(count, invert)
            bg = bg_levels[level]
            row_chars += f"{bg} {Colors.RESET}"

        # Padding between week columns is handled by the block chars
        label = day_labels[day] if show_labels else ""
        label_pad = f" {Colors.DIM}{label:>3}{Colors.RESET}" if label else ""
        lines.append(f" {label_pad} {row_chars}")

    lines.append(f"{Colors.BOLD}{Colors.CYAN}└{'─' * 61}┘{Colors.RESET}")

    # Legend
    if show_legend:
        legend = f" {Colors.DIM}Less {bg_levels[0]} {Colors.RESET}"
        for i in range(1, 5):
            legend += f"{bg_levels[i]} {Colors.RESET}"
        legend += f" {Colors.DIM}More{Colors.RESET}"
        lines.append(legend)

    # Stats
    if stats_data and author_counts:
        lines.append("")
        lines.append(f"{Colors.BOLD}📊 Summary{Colors.RESET}")
        lines.append(f"   Total commits: {Colors.CYAN}{total_commits}{Colors.RESET}")
        lines.append(f"   Date range: {start_date} → {end_date}")

        active_days = sum(1 for w in grid for d in w if d > 0)
        total_days = len(grid) * 7
        pct = (active_days / total_days * 100) if total_days else 0
        lines.append(f"   Active days: {active_days}/{total_days} ({pct:.1f}%)")

        # Streak info
        if streak_info:
            cur_streak, long_streak, cur_start, long_start, long_end = streak_info
            if cur_streak > 0:
                lines.append(f"   🔥 Current streak: {Colors.GREEN}{cur_streak} day{'s' if cur_streak != 1 else ''}{Colors.RESET} (since {cur_start})")
            else:
                lines.append(f"   🔥 Current streak: {Colors.DIM}0 (no commits today/yesterday){Colors.RESET}")
            if long_streak > 0:
                lines.append(f"   🏆 Longest streak: {Colors.GREEN}{long_streak} day{'s' if long_streak != 1 else ''}{Colors.RESET} ({long_start} → {long_end})")

        if author_counts:
            lines.append("")
            lines.append(f"   {'Author':<30} {'Commits':>8} {'Share':>6}")
            lines.append(f"   {'─' * 46}")
            for name, count in author_counts.most_common(10):
                bar = "█" * min(int(count / max(author_counts.values()) * 15), 15)
                pct = count / total_commits * 100 if total_commits else 0
                lines.append(f"   {Colors.GREEN}{name:<30}{Colors.RESET} {count:>8} {Colors.DIM}{pct:5.1f}%{Colors.RESET} {Colors.GREEN}{bar}{Colors.RESET}")

    return "\n".join(lines)


def render_html(grid, start_date, end_date, title=None, theme="dark",
                show_legend=True):
    """Render heatmap as standalone HTML."""
    colors = LEVEL_CHARS["html_dark"] if theme == "dark" else LEVEL_CHARS["html_light"]
    month_labels = MONTH_LABELS["en"]
    title_text = title or "Commit Heatmap"

    cell_size = 12
    gap = 3
    weeks_count = len(grid)
    svg_width = weeks_count * (cell_size + gap) + 60
    svg_height = 7 * (cell_size + gap) + 60

    month_marks = []
    prev_month = -1
    for week_idx in range(weeks_count):
        col_date = start_date + timedelta(weeks=week_idx)
        if col_date.month != prev_month:
            ml = month_labels[col_date.month - 1]
            month_marks.append((week_idx * (cell_size + gap) + 50, ml))
            prev_month = col_date.month

    rects = []
    for week_idx, week_data in enumerate(grid):
        for day_idx, count in enumerate(week_data):
            level = get_level(count)
            x = 50 + week_idx * (cell_size + gap)
            y = 30 + day_idx * (cell_size + gap)
            color = colors[level]
            rects.append(
                f'<rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" '
                f'rx="2" fill="{color}" data-count="{count}" />'
            )

    month_svg = ""
    for mx, ml in month_marks:
        month_svg += f'<text x="{mx}" y="20" fill="#8b949e" font-size="10" font-family="monospace">{ml}</text>'

    day_labels_svg = ["Mon", "", "Wed", "", "Fri", "", ""]
    for i, dl in enumerate(day_labels_svg):
        if dl:
            day_labels_svg[i] = f'<text x="5" y="{38 + i * (cell_size + gap)}" fill="#8b949e" font-size="9" font-family="monospace">{dl}</text>'

    legend_svg = ""
    if show_legend:
        legend_items = "".join(
            f'<rect x="{50 + i * (cell_size + gap)}" y="{svg_height - 15}" '
            f'width="{cell_size}" height="{cell_size}" rx="2" fill="{c}" />'
            for i, c in enumerate(colors)
        )
        legend_svg = f'<text x="5" y="{svg_height - 7}" fill="#8b949e" font-size="9" font-family="monospace">Less</text>{legend_items}<text x="{50 + 5 * (cell_size + gap) + 10}" y="{svg_height - 7}" fill="#8b949e" font-size="9" font-family="monospace">More</text>'

    bg = "#0d1117" if theme == "dark" else "#ffffff"
    text_color = "#c9d1d9" if theme == "dark" else "#24292f"

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{svg_width}" height="{svg_height}" style="background:{bg};font-family:monospace">{month_svg}{"".join(day_labels_svg)}{"".join(rects)}{legend_svg}</svg>'''

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{html_module.escape(title_text)}</title>
<style>
body {{ background: {bg}; color: {text_color}; font-family: monospace; padding: 20px; margin: 0; }}
h1 {{ font-size: 18px; color: {text_color}; margin-bottom: 4px; }}
.sub {{ color: #8b949e; font-size: 12px; margin-bottom: 16px; }}
</style>
</head>
<body>
<h1>{html_module.escape(title_text)}</h1>
<div class="sub">{start_date} → {end_date}</div>
{svg}
</body>
</html>'''


def render_csv(grid, start_date):
    """Render heatmap data as CSV."""
    lines = ["date,day_of_week,commits"]
    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for week_idx, week_data in enumerate(grid):
        for day_idx, count in enumerate(week_data):
            d = start_date + timedelta(weeks=week_idx, days=day_idx)
            lines.append(f"{d.isoformat()},{day_names[day_idx]},{count}")
    return "\n".join(lines)


def render_json(grid, start_date, end_date, title=None, date_counts=None,
                author_counts=None, total_commits=0):
    """Render heatmap data as JSON for programmatic consumption."""
    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    cells = []
    for week_idx, week_data in enumerate(grid):
        for day_idx, count in enumerate(week_data):
            d = start_date + timedelta(weeks=week_idx, days=day_idx)
            cells.append({
                "date": d.isoformat(),
                "day_of_week": day_names[day_idx],
                "commits": count,
                "level": get_level(count),
            })

    active_days = sum(1 for w in grid for d in w if d > 0)
    total_days = len(grid) * 7

    # Streak data
    current_streak, longest_streak, cur_start, long_start, long_end = 0, 0, None, None, None
    if date_counts:
        current_streak, longest_streak, cur_start, long_start, long_end = compute_streaks(date_counts)

    # Top authors
    authors_list = []
    if author_counts:
        for name, count in author_counts.most_common(20):
            authors_list.append({
                "name": name,
                "commits": count,
                "share": round(count / total_commits * 100, 1) if total_commits else 0,
            })

    data = {
        "title": title or "Commit Heatmap",
        "generated_at": datetime.now().isoformat(),
        "version": __version__,
        "date_range": {
            "start": str(start_date),
            "end": str(end_date),
        },
        "summary": {
            "total_commits": total_commits,
            "active_days": active_days,
            "total_days": total_days,
            "active_pct": round(active_days / total_days * 100, 1) if total_days else 0,
            "current_streak": current_streak,
            "current_streak_start": str(cur_start) if cur_start else None,
            "longest_streak": longest_streak,
            "longest_streak_start": str(long_start) if long_start else None,
            "longest_streak_end": str(long_end) if long_end else None,
        },
        "authors": authors_list,
        "cells": cells,
    }
    return json.dumps(data, indent=2)


def render_compare(repo_path, authors, since, until):
    """Render side-by-side comparison of top authors."""
    results = []
    for name, _ in authors:
        cmd = ["log", "--pretty=format:%ad", "--date=format:%Y-%m-%d",
               "--author", name]
        if since:
            cmd.extend(["--since", since])
        if until:
            cmd.extend(["--until", until])

        output = run_git(repo_path, *cmd)
        date_counts = defaultdict(int)
        for line in output.strip().split("\n"):
            if line.strip():
                date_counts[line.strip()] += 1
        results.append((name, date_counts))

    return results


# ─── Config file ──────────────────────────────────────────────────────────────

def load_config(repo_path: str) -> dict:
    """
    Load settings from .git-heatmap.toml in the repo directory or user home.
    Config file options mirror CLI flags:
        output = "term"
        width = 53
        lang = "en"
        title = "My Project"
        author = "Jane"
        since = "1 year ago"
        theme = "dark"       # dark or light (for HTML output)
        no_labels = false
        legend = false
        invert = false
        stats = false
    """
    config = {}
    # Search paths: repo dir first, then home
    search_paths = [
        os.path.join(os.path.abspath(repo_path), ".git-heatmap.toml"),
        os.path.expanduser("~/.git-heatmap.toml"),
    ]
    for cfg_path in search_paths:
        if os.path.isfile(cfg_path):
            try:
                # Try tomllib (Python 3.11+), fall back to tomli, then manual parse
                try:
                    import tomllib
                    with open(cfg_path, "rb") as f:
                        config = tomllib.load(f)
                except ImportError:
                    try:
                        import tomli
                        with open(cfg_path, "rb") as f:
                            config = tomli.load(f)
                    except ImportError:
                        # Minimal TOML-like parser for key = "value" / key = number / key = bool
                        with open(cfg_path, "r") as f:
                            for line in f:
                                line = line.strip()
                                if not line or line.startswith("#"):
                                    continue
                                if "=" in line:
                                    key, _, val = line.partition("=")
                                    key = key.strip()
                                    val = val.strip().strip('"').strip("'")
                                    if val.lower() == "true":
                                        config[key] = True
                                    elif val.lower() == "false":
                                        config[key] = False
                                        # Try int
                                    else:
                                        try:
                                            config[key] = int(val)
                                        except ValueError:
                                            try:
                                                config[key] = float(val)
                                            except ValueError:
                                                config[key] = val
                break  # Use the first config file found
            except Exception as e:
                print(f"Warning: Could not parse config file {cfg_path}: {e}", file=sys.stderr)
    return config


# ─── CLI / Arg parsing ───────────────────────────────────────────────────────

def parse_args(args):
    """Simple manual arg parser."""
    result = {
        "path": ".",
        "author": None,
        "branch": None,
        "merges_only": False,
        "since": None,
        "until": None,
        "output": "term",
        "width": 53,
        "title": None,
        "lang": "en",
        "no_labels": False,
        "legend": False,
        "invert": False,
        "stats": False,
        "compare": False,
        "theme": "dark",
    }

    i = 0
    positional = []
    while i < len(args):
        a = args[i]
        if a in ("-h", "--help"):
            print(__doc__)
            sys.exit(0)
        elif a == "--version":
            print(f"git-heatmap v{__version__}")
            sys.exit(0)
        elif a in ("-a", "--author"):
            i += 1; result["author"] = args[i]
        elif a in ("-b", "--branch"):
            i += 1; result["branch"] = args[i]
        elif a == "--merges-only":
            result["merges_only"] = True
        elif a in ("-s", "--since"):
            i += 1; result["since"] = args[i]
        elif a in ("-u", "--until"):
            i += 1; result["until"] = args[i]
        elif a in ("-o", "--output"):
            i += 1; result["output"] = args[i]
        elif a == "--width":
            i += 1; result["width"] = int(args[i])
        elif a == "--title":
            i += 1; result["title"] = args[i]
        elif a == "--lang":
            i += 1; result["lang"] = args[i]
        elif a == "--no-labels":
            result["no_labels"] = True
        elif a == "--legend":
            result["legend"] = True
        elif a == "--invert":
            result["invert"] = True
        elif a == "--stats":
            result["stats"] = True
        elif a == "--compare":
            result["compare"] = True
        elif a == "--theme":
            i += 1; result["theme"] = args[i]
        elif a.startswith("-"):
            print(f"Unknown option: {a}", file=sys.stderr)
            sys.exit(1)
        else:
            positional.append(a)
        i += 1

    if positional:
        result["path"] = positional[0]

    return result


# ─── Main ─────────────────────────────────────────────────────────────────────

def _was_cli_set(key: str, args: list) -> bool:
    """Check if a config key was explicitly set via CLI flags."""
    flag_map = {
        "output": ("-o", "--output"),
        "width": ("--width",),
        "lang": ("--lang",),
        "title": ("--title",),
        "author": ("-a", "--author"),
        "since": ("-s", "--since"),
        "no_labels": ("--no-labels",),
        "legend": ("--legend",),
        "invert": ("--invert",),
        "stats": ("--stats",),
        "theme": ("--theme",),
    }
    flags = flag_map.get(key, ())
    return any(f in args for f in flags)


def main():
    opts = parse_args(sys.argv[1:])

    # Load config file (repo-local or home), then let CLI args override
    config = load_config(opts["path"])
    for key in ("output", "width", "lang", "title", "author", "since",
                "no_labels", "legend", "invert", "stats", "theme"):
        if key in config and not _was_cli_set(key, sys.argv[1:]):
            opts[key] = config[key]
    # Config-only options (use CLI value if set, else config, else default)
    theme = opts.get("theme") or config.get("theme", "dark")

    repo_path = validate_repo(opts["path"])

    if opts["compare"]:
        authors = get_top_authors(repo_path, opts["since"], opts["until"], top_n=5, branch=opts.get("branch"))
        if not authors:
            print("No commit data found.", file=sys.stderr)
            sys.exit(1)

        compare_data = render_compare(repo_path, authors, opts["since"], opts["until"])

        lines = []
        title = opts["title"] or "Author Comparison"
        lines.append(f"\033[1m\033[36m{'═' * 60}\033[0m")
        lines.append(f"\033[1m  {title}\033[0m")
        lines.append(f"\033[1m\033[36m{'═' * 60}\033[0m")
        lines.append("")

        max_name = max(len(n) for n, _ in authors)
        for date_counts, (name, total) in zip([d for _, d in compare_data], authors):
            grid, sd, ed = build_grid(date_counts, opts["width"])
            active = sum(1 for w in grid for d in w if d > 0)
            weekly_avg = f"{total / len(grid):.1f}" if grid else "0"

            lines.append(f"  \033[32m{name}\033[0m ({total} commits, ~{weekly_avg}/week, {active} active days)")
            mini_line = ""
            for week in grid[-30:]:  # Last 30 weeks
                total_week = sum(week)
                lvl = get_level(total_week, opts["invert"])
                bg = BG_LEVELS_INV[lvl] if opts["invert"] else BG_LEVELS[lvl]
                mini_line += f"{bg} \033[0m"
            lines.append(f"    \033[90m│\033[0m{mini_line}\033[90m│\033[0m")
        lines.append("")
        print("\n".join(lines))
        return

    date_counts, author_counts, total = parse_commits(
        repo_path, opts["author"], opts["since"], opts["until"],
        opts.get("branch"), opts.get("merges_only", False)
    )

    if not date_counts:
        print("No commits found for the given filters.", file=sys.stderr)
        sys.exit(1)

    grid, start_date, end_date = build_grid(date_counts, opts["width"])

    # Compute streaks from raw date_counts
    streak_info = compute_streaks(date_counts)

    if opts["output"] == "term":
        title = opts["title"] or os.path.basename(os.path.abspath(repo_path))
        output = render_term(
            grid, start_date, end_date,
            lang=opts["lang"],
            show_labels=not opts["no_labels"],
            show_legend=opts["legend"],
            invert=opts["invert"],
            title=title,
            stats_data=opts["stats"],
            author_counts=author_counts,
            total_commits=total,
            streak_info=streak_info,
        )
        print(output)

    elif opts["output"] == "html":
        title = opts["title"] or os.path.basename(os.path.abspath(repo_path))
        out = render_html(grid, start_date, end_date, title=title, theme=theme)
        sys.stdout.write(out)

    elif opts["output"] == "csv":
        out = render_csv(grid, start_date)
        sys.stdout.write(out)

    elif opts["output"] == "json":
        title = opts["title"] or os.path.basename(os.path.abspath(repo_path))
        out = render_json(
            grid, start_date, end_date,
            title=title,
            date_counts=date_counts,
            author_counts=author_counts,
            total_commits=total,
        )
        sys.stdout.write(out)

    elif opts["output"] == "svg":
        title = opts["title"] or os.path.basename(os.path.abspath(repo_path))
        out = render_html(grid, start_date, end_date, title=title, theme=theme)
        sys.stdout.write(out)

    else:
        print(f"Unknown output format: {opts['output']}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

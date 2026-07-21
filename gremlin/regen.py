#!/usr/bin/env python3
"""stats-gremlin - fill the Claude Code usage dashboard with wacky (or hand-drawn)
numbers by writing fake session logs into an ISOLATED sandbox project folder.

  * Cosmetic only. The dashboard is a local view computed from local JSONL logs.
  * Does NOT touch your real transcripts and does NOT affect billing or usage
    limits (Anthropic meters tokens server-side; this only changes a local view).
  * Everything it writes lives in ONE sandbox folder you can delete anytime.

Two modes:
  RANDOM  (default, or --random) - reroll random wacky values with a varied heatmap.
  DRAWING (--config FILE)        - render an exact heatmap you painted in the web
                                   mocker (web/index.html -> "Copy for gremlin").

How the dashboard is computed (reverse-engineered, may change in future CLI versions):
  * Tokens / Messages / Sessions -> summed line-by-line across session files;
    Sessions == file count; the token tile sums TWO usage fields (shown ~= 2*field).
  * Active days / Streaks / Peak hour / Heatmap -> ONE date per session FILE (mtime).
    Heatmap color is linear vs the busiest day, and "All" is a ~183-day window.
  * Drawing mode therefore paints far above real usage so your image dominates the
    color scale (real days sink to the faintest shade). See LEVEL_MSGS / --level4.
"""
import argparse
import datetime
import glob
import json
import os
import random
import re
import shutil
import uuid

# ---------------------------------------------------------------- paths / config
def claude_home():
    # Claude Code honors CLAUDE_CONFIG_DIR; else ~/.claude
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")

def data_dir():
    # where last_run.json (and a default config.json, if used) live
    return os.environ.get("STATS_GREMLIN_DIR") or os.path.join(os.path.expanduser("~"), ".stats-gremlin")

CWD_LABEL = "stats-gremlin-sandbox"   # cosmetic 'cwd' recorded inside fake entries

# painted level -> messages that day. Deliberately FAR above typical real usage so a
# drawing dominates the heatmap's relative color scale. Override level 4 with --level4.
LEVEL_MSGS = {1: 3000, 2: 5000, 3: 6500, 4: 8000}


# ---------------------------------------------------------------- log writing
def _iso_utc(y, m, d, hour, minute, sec):
    """Local wall-clock -> UTC ISO 'Z' string, DST-correct (naive .astimezone())."""
    return datetime.datetime(y, m, d, hour, minute, sec).astimezone(
        datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def write_file(sandbox, day, pairs, model, hour, field_val=None):
    """Write one fake session file (== one 'session') dated `day`, with `pairs`
    user/assistant message pairs. `field_val` (if set) is the giant token bomb
    dropped into the first assistant turn."""
    sid = str(uuid.uuid4())
    lines = []
    for i in range(pairs):
        fv = field_val if (field_val and i == 0) else 1
        ts = _iso_utc(day.year, day.month, day.day, hour, (i * 7) % 60, (i * 13) % 60)
        u, a = str(uuid.uuid4()), str(uuid.uuid4())
        usage = {"input_tokens": fv, "cache_creation_input_tokens": fv,
                 "cache_read_input_tokens": fv, "output_tokens": fv, "service_tier": "standard"}
        lines.append({"parentUuid": None, "isSidechain": False, "userType": "external",
                      "cwd": CWD_LABEL, "sessionId": sid, "type": "user", "uuid": u,
                      "timestamp": ts, "message": {"role": "user",
                      "content": [{"type": "text", "text": "hi"}]}})
        lines.append({"parentUuid": u, "isSidechain": False, "userType": "external",
                      "cwd": CWD_LABEL, "sessionId": sid, "type": "assistant", "uuid": a,
                      "timestamp": ts, "message": {"id": "msg_" + uuid.uuid4().hex[:24],
                      "model": model, "type": "message", "role": "assistant",
                      "stop_reason": "end_turn",
                      "content": [{"type": "text", "text": "ok"}], "usage": usage}})
    path = os.path.join(sandbox, "wacky-" + uuid.uuid4().hex[:12] + ".jsonl")
    with open(path, "w", encoding="utf-8") as f:
        for o in lines:
            f.write(json.dumps(o) + "\n")
    # backdate mtime to that calendar day (DST-correct: naive .timestamp())
    epoch = datetime.datetime(day.year, day.month, day.day, hour, 0, 4).timestamp()
    os.utime(path, (epoch, epoch))


def wipe(sandbox):
    os.makedirs(sandbox, exist_ok=True)
    for old in glob.glob(os.path.join(sandbox, "*.jsonl")):
        try:
            os.remove(old)
        except OSError:
            pass


# ---------------------------------------------------------------- helpers
def parse_tokens(s):
    s = str(s or "").strip().replace(",", "")
    m = re.match(r"([\d.]+)\s*([kmbtKMBT])?", s)
    if not m:
        return 994_000_000_000
    mult = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}.get((m.group(2) or "").lower(), 1)
    return int(float(m.group(1)) * mult)


def cell_date(r, c, cols, today, rt):
    """Map heatmap cell (row r from top, col c from left) to a calendar date.
    GitHub-style: columns = weeks (left oldest, right = current), rows = weekdays
    with row 0 = Sunday; today sits at (rt, cols-1)."""
    this_week = today - datetime.timedelta(days=(rt - r))
    return this_week - datetime.timedelta(weeks=(cols - 1 - c))


# ---------------------------------------------------------------- render modes
def render_drawing(sandbox, cfg, level4):
    grid = cfg["grid"]
    rows, cols = len(grid), (len(grid[0]) if grid else 0)
    model = cfg.get("model", "claude-fable-5")
    hour = int(cfg.get("peak_hour", 2)) % 24
    field_val = parse_tokens(cfg.get("tokens", "994B")) // 2
    levels = dict(LEVEL_MSGS)
    if level4:
        # rescale so level 4 == level4, keeping lower levels proportional
        base = LEVEL_MSGS[4]
        levels = {k: max(1, round(v * level4 / base)) for k, v in LEVEL_MSGS.items()}

    today = datetime.date.today()
    rt = (today.weekday() + 1) % 7  # Mon=0..Sun=6 -> Sun=0 (top row)

    day_level = {}
    for r in range(rows):
        for c in range(cols):
            lvl = int(grid[r][c] or 0)
            if lvl <= 0:
                continue
            d = cell_date(r, c, cols, today, rt)
            if d <= today:
                day_level[d] = max(day_level.get(d, 0), lvl)

    sessions = messages = 0
    bomb = False
    for d in sorted(day_level, reverse=True):
        pairs = max(1, levels[day_level[d]] // 2)
        drop = None
        if not bomb:
            drop, bomb = field_val, True
        write_file(sandbox, d, pairs, model, hour, field_val=drop)
        sessions += 1
        messages += pairs * 2

    if not bomb:  # empty drawing still shows the token number today
        write_file(sandbox, today, 1, model, hour, field_val=field_val)
        sessions, messages = 1, 2

    return {"mode": "drawing", "model": model, "peak_hour": hour,
            "tokens_display_approx_B": round(field_val * 2 / 1e9, 1),
            "sessions_total": sessions, "messages_total": messages,
            "painted_days": len(day_level), "level4_messages": levels[4]}


def render_random(sandbox):
    model = "claude-fable-5"
    field_val = random.randint(940, 1060) * 1_000_000_000 // 2
    days = random.randint(190, 240)
    today = datetime.date.today()
    sessions = messages = 0
    bomb = False
    for d in range(days):
        day = today - datetime.timedelta(days=d)
        pairs_today = random.randint(10, 1000)          # ~20..2000 msgs/day, even spread
        files_today = min(random.randint(1, 18), pairs_today)
        split = [1] * files_today
        for _ in range(pairs_today - files_today):
            split[random.randrange(files_today)] += 1
        for k, p in enumerate(split):
            drop = field_val if (not bomb and k == 0) else None
            if drop:
                bomb = True
            write_file(sandbox, day, p, model, 2, field_val=drop)
        sessions += files_today
        messages += pairs_today * 2
    return {"mode": "random", "model": model, "peak_hour": 2,
            "tokens_display_approx_B": round(field_val * 2 / 1e9, 1),
            "sessions_total": sessions, "messages_total": messages}


# ---------------------------------------------------------------- cli
def main(argv=None):
    ap = argparse.ArgumentParser(description="Fill the Claude Code stats dashboard with wacky/drawn data.")
    ap.add_argument("--config", metavar="FILE", help="render a painted config JSON (drawing mode)")
    ap.add_argument("--random", action="store_true", help="force a random reroll (ignore any config)")
    ap.add_argument("--folder", default=CWD_LABEL, help="sandbox folder name under <claude>/projects (default: %(default)s)")
    ap.add_argument("--level4", type=int, help="messages/day for the darkest painted level (raise for more contrast)")
    ap.add_argument("--clear", action="store_true", help="delete the sandbox folder and exit (removes all fake data)")
    args = ap.parse_args(argv)

    sandbox = os.path.join(claude_home(), "projects", args.folder)

    if args.clear:
        shutil.rmtree(sandbox, ignore_errors=True)
        print("Removed sandbox:", sandbox)
        return

    cfg = None
    if not args.random and args.config:
        with open(args.config, encoding="utf-8") as f:
            cfg = json.load(f)

    wipe(sandbox)
    summary = render_drawing(sandbox, cfg, args.level4) if (cfg and cfg.get("grid")) else render_random(sandbox)
    summary["generated"] = datetime.datetime.now().isoformat(timespec="seconds")
    summary["sandbox"] = sandbox

    os.makedirs(data_dir(), exist_ok=True)
    with open(os.path.join(data_dir(), "last_run.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

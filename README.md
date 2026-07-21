# 🐦‍⬛ Claude Stats Gremlin

Make the **Claude Code usage dashboard** (the "What's up next" stats widget) show
whatever you want — trillions of tokens, a 4,000-day streak, a 2 AM peak, and even a
**picture you draw onto the activity heatmap**.

It ships in two halves:

1. **Web mocker** (`web/index.html`) — a pixel-faithful, editable clone of the dashboard.
   Type your own tile values, **paint the heatmap**, and export a config.
2. **Gremlin CLI** (`gremlin/regen.py`) — writes fake session logs into an isolated
   sandbox so those numbers (or your painted image) appear on your *real* dashboard.

> Open `web/index.html` to see it live. (Drop a `docs/screenshot.png` here and swap this
> line for `![the mocker](docs/screenshot.png)` if you want a preview image on GitHub.)

---

## ⚠️ Read this first — it's cosmetic, and that's the whole point

- **It does not affect billing or usage limits.** Anthropic meters your tokens
  server-side. This only rewrites a **local view** computed from local log files.
- **It never touches your real transcripts.** Everything it writes goes into one
  sandbox folder (`<claude-data-dir>/projects/stats-gremlin-sandbox/`) that you can
  delete anytime. Teardown is one command.
- **The numbers are fake.** Don't use screenshots of them to mislead anyone, claim
  refunds, win contests, or otherwise represent them as real usage. It's a toy.

If that's all good with you: enjoy making your dashboard ridiculous.

---

## Quick start

### 1. Draw / edit (no install needed)
Open `web/index.html` in any browser (double-click it, or host it on GitHub Pages).
Edit the tiles, paint the heatmap, then hit **Copy for gremlin** to copy a config.

### 1a. …or one-click Apply (recommended)
Run the tiny local companion server and the **Apply** button renders straight to your
real dashboard — no copy/paste, no separate command:

```bash
python gremlin/serve.py        # then open http://localhost:8765
```

The page detects the server, relabels the button **“Apply to dashboard,”** and each click
POSTs your current drawing to `regen.py`. (Opened as a plain file instead, Apply just
updates the mock and points you here.) Refresh the Claude stats view to see it.

### 2. Or drive it from the command line
Requires **Python 3**. From the repo root:

```bash
# random wacky reroll
python gremlin/regen.py --random

# render a drawing you copied from the mocker (save it to a file first)
python gremlin/regen.py --config gremlin/config.example.json --level4 8000

# check what it did
cat ~/.stats-gremlin/last_run.json
```

Then **refresh the stats view** in Claude Code.

### 3. (Optional) refresh it nightly
```powershell
# Windows
powershell -ExecutionPolicy Bypass -File scripts\install-task.ps1
```
```cron
# macOS / Linux — crontab -e
0 1 * * * /usr/bin/python3 /path/to/claude-stats-gremlin/gremlin/regen.py --random
```

### 4. Undo everything
```bash
python gremlin/regen.py --clear          # delete all fake data
# Windows also removes the task: powershell -File scripts\uninstall.ps1
```

---

## Draw on the heatmap

The mocker's heatmap is a 7×26 grid (weekdays × ~26 weeks ≈ the dashboard's ~183-day
"All" window). Pick a brush (erase + 4 intensity levels), click/drag to paint, and
**Copy for gremlin**. Feed that JSON to `regen.py --config`:

- The **drawing defines** your active-days, streaks, messages, sessions, and heatmap —
  those tiles are *outputs* of what you paint.
- **Tokens, peak hour, and model** are independent overrides you set in the tiles.
- Painted cells are written *far* above real usage (`--level4`, default 8000 msgs/day)
  so your image dominates the heatmap's relative color scale. Your real days sink to the
  faintest shade — you can't erase them (that would mean deleting real logs), but with
  enough contrast the drawing reads clearly on top. **Chunky shapes read better than
  thin lines.**

---

## How the dashboard is computed (reverse-engineered)

The widget recomputes live from the JSONL session logs in `<claude-data-dir>/projects/`:

| Tile | Source |
| --- | --- |
| Total tokens | sum of **two** usage fields across all message lines (displayed ≈ 2 × field) |
| Messages | count of message lines |
| Sessions | count of session **files** |
| Active days / Streaks / Peak hour / Heatmap | derived from **one date per file** (its mtime); heatmap color is **linear vs the busiest day**; "All" ≈ a 183-day window |
| Favorite model | most-frequent model id |

So the gremlin emits **one backdated file per day** to control the day-based tiles, and
sums line-by-line for tokens/messages. These are observations of a specific dashboard
build and may drift as Claude Code changes.

---

## Layout

```
web/index.html              the editable dashboard mocker (standalone)
gremlin/regen.py            the CLI that writes/pins/clears the fake logs
gremlin/serve.py            local server so the mocker's Apply button renders for real
gremlin/config.example.json a sample painted config (a little heart)
skill/stats-gremlin/        a Claude Code skill wrapper (/stats-gremlin)
scripts/install-task.ps1    register the nightly Windows task
scripts/uninstall.ps1       full teardown (task + data)
```

### CLI reference
```
python gremlin/regen.py [--random | --config FILE] [--level4 N] [--folder NAME] [--clear]
```

---

## Compatibility

- **CLI:** any OS with Python 3 (uses only the standard library).
- **Nightly scheduler:** `scripts/*.ps1` are Windows Task Scheduler; use `cron`/`launchd`
  elsewhere.
- Reads the Claude data dir from `CLAUDE_CONFIG_DIR` (default `~/.claude`).

## License

MIT — see [LICENSE](LICENSE). Not affiliated with Anthropic.

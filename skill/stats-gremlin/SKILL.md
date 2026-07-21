---
name: stats-gremlin
description: Reroll, apply-drawing, install, check, or remove the Claude Code stats gremlin (fills the usage dashboard with wacky or hand-drawn numbers). Use when the user says /stats-gremlin, "reroll my stats", "make my stats wacky", "apply this drawing to my stats", or wants to install/status/remove the nightly stats gremlin.
---

# Stats Gremlin (skill)

Drives the `gremlin/regen.py` CLI from this repo. Cosmetic only: it writes fake
session logs into an isolated sandbox folder under your Claude data dir so the usage
dashboard shows absurd numbers. It never touches real transcripts and does not affect
billing or usage limits.

> **Setup:** set `REPO` below to wherever you cloned this project. `regen.py` writes a
> summary to `~/.stats-gremlin/last_run.json` and reads the Claude data dir from
> `CLAUDE_CONFIG_DIR` (default `~/.claude`).

```
REPO = <path to your clone>        e.g. C:\claude-stats-gremlin  or  ~/claude-stats-gremlin
PY   = python3 (or python.exe on Windows)
```

## Actions

### reroll (default — "make it wacky", "random")
```
<PY> <REPO>/gremlin/regen.py --random
```
Report the printed summary; tell the user to refresh the stats view.

### apply-drawing ("apply this drawing", user pastes a config from web/index.html)
The user pastes JSON from the mocker's "Copy for gremlin" button. Save it verbatim to a
file, then render it. Raise `--level4` (e.g. 8000-12000) so the drawing out-contrasts the
user's real usage:
```
# save pasted JSON to <REPO>/gremlin/config.json first (use the Write tool), then:
<PY> <REPO>/gremlin/regen.py --config <REPO>/gremlin/config.json --level4 8000
```
Explain: the drawing DEFINES active-days / streaks / messages / sessions / heatmap;
tokens, peak hour, and model are independent overrides. If the image looks vertically
flipped or shifted one row on the real heatmap, the widget's weekday order differs from
the assumed Sunday-top — adjust `cell_date()` in `regen.py`.

### install ("schedule it nightly")
Windows:
```
powershell -ExecutionPolicy Bypass -File <REPO>\scripts\install-task.ps1
# pin a drawing nightly:  ... install-task.ps1 -Config <REPO>\gremlin\config.json
```
macOS/Linux: add a crontab line, e.g. `0 1 * * * <PY> <REPO>/gremlin/regen.py --random`.

### status ("is it on?")
```
cat ~/.stats-gremlin/last_run.json
# Windows task: Get-ScheduledTask -TaskName ClaudeStatsGremlin | Get-ScheduledTaskInfo
```

### remove / teardown ("turn it off", "undo everything")
```
<PY> <REPO>/gremlin/regen.py --clear      # delete all fake data
# Windows also: powershell -File <REPO>\scripts\uninstall.ps1
```

## Notes
- A reroll writes up to a few thousand small files; the stats view may load slightly
  slower afterward (it scans them). Teardown removes them.
- Tuning knobs live at the top of `regen.py` (`LEVEL_MSGS`) and via CLI flags
  (`--level4`, `--folder`, `--random`, `--config`, `--clear`).

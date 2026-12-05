# heat-pump-cycling

Small, dependency-free Python tools (standard library only) for finding out whether a heat pump is **short cycling**, and whether a
change to the weather-compensation curve, setback schedule or room-controller modulation made it better or worse.

Built around a Daikin Altherma (ESPAltherma + emoncms + Home Assistant), but nothing is Daikin-specific: it needs a time series of the
heat pump's electrical power, outdoor temperature and flow setpoint.

Worked example and findings: [field notes](https://github.com/swalsh11/heat-pump-guardian/blob/main/docs/field-notes-curve-and-setback.md).
Related: [heat-pump-guardian](https://github.com/swalsh11/heat-pump-guardian),
[heat-pump-foresight](https://github.com/swalsh11/heat-pump-foresight),
[heat-pump-design-skill](https://github.com/swalsh11/heat-pump-design-skill).

## What it does

| Script | Purpose |
|---|---|
| `scripts/fetch_emoncms.py` | Download feeds from emoncms (30 s resolution) into `data/` |
| `scripts/analyze.py` | Daily table of compressor starts, share of short runs, mean run length, plus starts by 3-hour block |
| `scripts/fetch_ha_outdoor.py` | Download outdoor temperature history from Home Assistant (more frequent than most emoncms feeds) |
| `scripts/compare.py` | Compare settings periods **at matched outdoor temperature**: starts per 24 h, short-run share and mean run per outdoor bin |
| `scripts/flow_check.py` | Three-way heat check on long steady runs: heat meter vs a second flow reading vs electricity x design COP, with the flow-scale each implies |
| `scripts/design_compare.py` | Measured heat output, electricity and COP against the manufacturer's ecodesign curve (`design/`), by outdoor temperature |
| `scripts/offset.py` | Reconstruct the room controller's modulation: `offset = flow setpoint - curve(outdoor temp)` |
| `scripts/ha_snapshot.py` | Print current values of chosen Home Assistant entities |

A compressor **run** is a period where the power feed is above `compressor_on_w`; hot-water runs are excluded. A **short** run is
`short_run_min` minutes or less. Mild days cycle more whatever you change, so compare days with similar outdoor temperature.

## Requirements

- Python 3.9+ (no packages to install)
- An [emoncms](https://emoncms.org) account with feeds for: heat pump electrical power (`pw`), outdoor temperature (`od`), flow setpoint (`sp`),
  DHW-active flag (`dhw`) and a space-heating-active flag (`state`). `hp`, `ft`, `rt`, `room` are optional.
- Optional: Home Assistant with a long-lived access token, for `ha_snapshot.py`.

## Setup

```bash
git clone https://github.com/swalsh11/heat-pump-cycling.git
cd heat-pump-cycling
cp .env.example .env              # then edit: emoncms READ key, HA URL + token (optional)
cp config.example.json config.json
cp changelog.example.md changelog.md
chmod 600 .env
```

`.env`, `config.json`, `changelog.md` and `data/` are git-ignored, so your keys, feed ids and settings stay local.

### `config.json`

| Key | Meaning |
|---|---|
| `emoncms.url` | emoncms server (default `https://emoncms.org`) |
| `emoncms.feeds` | Map of short name -> your emoncms feed id (see Requirements) |
| `compressor_on_w` | Power above this means the compressor is running. Pick a value above your circulation-pump-only draw (about 500 W here; check a quiet period of your own data) |
| `short_run_min` | Runs this long or shorter count as short (default 5) |
| `ha_outdoor_entity` | HA entity for outdoor temperature. If `data/ha_od_*.json` exists, all scripts use it instead of the emoncms `od` feed |
| `periods` | Settings periods for `compare.py`: list of `{name, from}` (UTC), oldest first. Start a new period each time you change something |
| `curves` | History of your weather-compensation curve, oldest first. `cold_at_minus10` is the flow target at -10 C outdoors, `warm_at_plus20` at +20 C. `from` is the UTC time that curve took effect. Add an entry every time you change the curve |
| `ha_entities` | Home Assistant entity ids for `ha_snapshot.py` |

### `changelog.md`

Keep a dated note for every change you make (curve, setback, modulation, schedules). Lines that start with a date (`YYYY-MM-DD ...`)
are marked `<-- change` in `analyze.py` output. Without dates you cannot tell later which change caused what.

## Usage

All times are UTC. Run from the `scripts/` directory.

```bash
# 1. Download the period you want (end date is exclusive). Optionally name feeds to fetch only those.
python3 fetch_emoncms.py 2026-10-01 2026-11-19
python3 fetch_emoncms.py 2026-10-01 2026-11-19 state        # retry just one feed

# 2. Starts per day / short-run share / mean run, then starts by 3-hour block
python3 analyze.py 2026-10-01 2026-11-19

# 3. Outdoor temperature from Home Assistant (recommended: many emoncms outdoor feeds only update every few hours)
python3 fetch_ha_outdoor.py 2026-10-01 2026-11-19

# 4. Compare your settings periods at the same outdoor temperature (2 C bins)
python3 compare.py 2

# 5. Measured vs manufacturer design curve (needs the em_ft feed too).
#    Uses design_file from config.json; the default is the Daikin EBLA06E3V3 - see design/README.md for your unit
python3 design_compare.py 2 2026-10-01

# 5b. Is the flow reading right? Steady runs only: heat meter vs electricity x design COP
python3 flow_check.py 2 2026-10-01

# 6. Madoka / room-controller offset per day (uses every file in data/)
python3 offset.py

# 7. Live check of Home Assistant entities
python3 ha_snapshot.py
```

### Reading the output

- **`analyze.py`** - `starts` is compressor starts that day, `short` how many were short, `mean-run` in minutes. Aim for a mean run of 5+ minutes.
  The 3-hour table shows *when* the cycling happens (overnight = setback issue; evening = low load / curve too low).
- **`offset.py`** - mean offset and 5th/95th percentile per day, plus how often the offset is at the +/-4.5 K and +/-9.5 K limits.
  If it rarely reaches your max-modulation setting, raising that setting will change little.
- **`compare.py`** - the fair comparison. Rows with the same outdoor bin but different periods show the effect of your changes; rows in different bins mostly show weather. Cycling is strongly outdoor-temperature dependent (in the worked example runs are long below about 6 C and short above about 9 C).
- A good experiment: change **one** thing, log it in `changelog.md`, wait 3-4 days, re-fetch and compare against matched outdoor temperatures.

## Notes and limits

- Check how often your emoncms outdoor feed updates: a stale feed makes daily averages misleading. Prefer the HA history (`fetch_ha_outdoor.py`).
- Power thresholds assume a sampling interval of 30 s; very short bursts (a few seconds) are not resolved.
- `offset.py` assumes the curve is linear between -10 C and +20 C and clamped outside it. Check it against your controller; if your curve has a
  different shape or end points, edit `curve()` in `scripts/offset.py`.
- The offset is derived, not measured: rounding in the logged setpoint shifts it by a fraction of a kelvin.
- Statistics from one house over a few weeks are a worked example, not a benchmark.

## Privacy

Nothing in this repository contains keys, addresses or personal settings. Keep it that way: never commit `.env`, `config.json`, `changelog.md`
or `data/` (they are in `.gitignore`).

## Licence

MIT, see [LICENSE](LICENSE).

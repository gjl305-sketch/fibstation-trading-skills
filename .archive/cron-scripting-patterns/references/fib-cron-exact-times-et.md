# fib_cron.py `exact_times_et` Gate (2026-08-12)

The standalone Fib Station cron scheduler (`scripts/cron/fib_cron.py`, no Hermes
gateway dependency) originally only gated jobs by **hour** (`only_hours_et` —
a list of 0-23 ET hours) or a `window_et` `{start,end}`. To run a job at
*exact minute-of-day* slots (e.g. EOD flatten exactly at 15:45/15:50/15:55 and
19:45/19:50/19:55 ET), add an `exact_times_et` gate.

## The patch (in `fib_cron.py`)

`in_schedule_window()` was extended to check `exact_times_et` FIRST (takes
precedence over hours/window so the two never conflict):

```python
def in_schedule_window(job, now_et_min):
    # Exact minute-of-day gates (e.g. EOD flatten at 15:45/15:50/15:55 and
    # 19:45/19:50/19:55 ET). Takes precedence over hours windows so the two
    # can't conflict. format: ["HH:MM", ...] in ET.
    exact = job.get("exact_times_et")
    if exact:
        return now_et_min in {_et_minutes(t) for t in exact}
    window = job.get("window_et")
    if window:
        start = _et_minutes(window["start"])
        end = _et_minutes(window["end"])
        if start <= end:
            return start <= now_et_min < end
        return now_et_min >= start or now_et_min < end
    hours = job.get("only_hours_et")
    if hours:
        return int(now_et_min // 60) % 24 in hours
    return True
```

`_et_minutes("15:45")` already exists in the file and returns `hour*60+minute`.

## jobs.json usage

```json
{
  "id": "eod-flatten-alpaca-1",
  "desk": "alpaca-1",
  "enabled": true,
  "exact_times_et": ["15:45", "15:50", "15:55", "19:45", "19:50", "19:55"],
  "run_every_minutes": 1,
  "script": "eod_flatten.py",
  "args": ["--account", "alpaca-1"]
}
```

Notes:
- Scheduler polls every 30s, so `run_every_minutes=1` fires at most once per
  minute; the `exact_times_et` set controls WHICH minutes run. Keep `every=1`
  so adjacent 30s ticks don't double-fire the same job in the same minute.
- Remove/omit `only_hours_et` and `window_et` on the same job so they can't
  conflict (the exact gate short-circuits anyway, but clean config helps).
- Still subject to `weekdays_only` (default True = Mon-Fri) and `enabled`.
- Example used: EOD flatten 6×/day — 15:45/15:50/15:55 (3:45/3:50/3:55 PM) and
  19:45/19:50/19:55 (7:45/7:50/7:55 PM) ET. This straddles the RTH close (4PM)
  plus an extended-hours backstop window.

## Verification

python -c "import ast; ast.parse(open('fib_cron.py', encoding='utf-8').read())"
python -c "import json; json.load(open('jobs.json', encoding='utf-8'))"

Then mentally test the gate for the exact slots:
  15:44 ET -> skip, 15:45 -> RUN, 15:46 -> skip, 16:00 -> skip,
  19:45 -> RUN, 20:00 -> skip

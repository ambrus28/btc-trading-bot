# Research log

Every script here is a self-contained experiment. Run `python3 research/download.py` first (it saves 90 days of 1-minute candles to `research/history_90d.json`; `01_signal_search.py` expects a 30-day file, made by changing `90` to `30` in `download.py`). Then run any script from the repo root, e.g. `python3 research/04_profit_lock.py`. Each `.out` file is the output I got.

A window "passes" if it ends above 10,000 USD with at least 5 trades. From 03 onward, settings are ranked on the first 60 days (TRAIN) and checked on the last 30 (TEST).

| # | Script | Question | Answer |
|---|---|---|---|
| 01 | `01_signal_search.py` | Do standard entry signals (dip-buying, breakouts, trend filters) win most days? | No. Best ~36% on 30 days. |
| 02 | `02_limit_orders.py` | Do limit orders below the price help? | No, worse (~17%): they fill when the price keeps falling. |
| 03 | `03_walkforward_90d.py` | Does 01 hold up on 90 days with a holdout? | No: ~18% train, ~21% test. |
| 04 | `04_profit_lock.py` | Probe trades + stop for the day once ahead? | Yes: ~55-60% train, 72-82% test. |
| 05 | `05_equity_exit.py` | Also sell the moment the day is in profit? | Yes: 63-68% train, 84-87% test. |
| 06 | `06_wider_search.py` | Wider search incl. a trend filter on full-size trades | ~75% train, ~85% test. Trend filter never helped. |
| 07 | `07_probe_and_size.py` | Tinier probes, lock at any profit, half size after probes? | Similar pass rate (76% train, 89% test) with 3x smaller worst day. Final settings come from here. |
| 08 | `08_slow_decline.py` | Can a general rule rescue slow-decline days (cooldown after a loss, bounce confirmation, shorter time limit)? | No pass-rate gain. A 60-min cooldown halves the worst unseen day but passes the same days; shorter time limits and bounce confirmation are worse. Not adopted: it didn't improve the pass rate, and it still failed the slow-decline day (2026-12-11) that prompted it. |

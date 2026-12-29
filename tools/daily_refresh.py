#!/usr/bin/env python3
"""daily_refresh — 100% automatic daily/weekly fresh-cases refresh for Chase Studio.

Usage:
  python -X utf8 tools/daily_refresh.py               # default: scan last 14 days
  python -X utf8 tools/daily_refresh.py --days 21     # catch-up scan (last 21 days)
  python -X utf8 tools/daily_refresh.py --no-scan     # rebuild index, site & report only

What it runs automatically:
  1. tools/desk.py scan --days <N>   — RSS scan across all 398 verified agency & FOIA channels (zero bot-block)
  2. tools/build_index.py            — auto-tags, theme lift, analog match, A/B/C/D tier scoring
  3. tools/dedupe.py                 — cross-channel duplicate cleanup
  4. tools/audit.py                  — 6/6 hygiene gate (0 news/compiler/duplicate leaks)
  5. coverage-report.csv             — per-channel yield summary
  6. tools/desk_site.py              — refreshes offline HTML dashboard (desk/site/index.html)
  7. tools/pack_library.py           — refreshes library/.files.json manifest for sync/sharing
  8. library/FRESH-CASES-REPORT.md   — fresh Markdown report of newest unused cases + 10-channel supply
"""
import argparse
import collections
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import chlib as C


def run_step(name: str, args: list[str]) -> tuple[int, str]:
    t0 = time.time()
    print(f"\n=== [{name}] ===", flush=True)
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run(
        [sys.executable, "-X", "utf8"] + args,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    out = (p.stdout or "") + (p.stderr or "")
    for ln in out.splitlines()[-25:]:
        print("  " + ln, flush=True)
    dt = time.time() - t0
    print(f"--- [{name}] exit={p.returncode} ({dt:.1f}s) ---", flush=True)
    return p.returncode, out


def rebuild_coverage() -> dict:
    vids = C.load_csv(C.VIDEOS)
    src = {r["name"]: r for r in C.load_csv(C.SOURCES)}
    per = {}
    for v in vids:
        c = v.get("channel", "")
        d = per.setdefault(c, {"n": 0, "chase": 0, "views": 0, "dates": 0})
        d["n"] += 1
        d["chase"] += int(v.get("is_chase") or 0)
        d["views"] += int(v["views"]) if str(v.get("views") or "").isdigit() else 0
        d["dates"] += 1 if v.get("upload_date") else 0
    rows = []
    for c, d in sorted(per.items(), key=lambda kv: -kv[1]["chase"]):
        s = src.get(c, {})
        rows.append({
            "channel": c,
            "type": s.get("type", ""),
            "state": s.get("state", ""),
            "videos": d["n"],
            "chase_videos": d["chase"],
            "chase_pct": round(100 * d["chase"] / max(d["n"], 1)),
            "with_date": d["dates"],
            "total_views": d["views"],
            "avg_views": d["views"] // max(d["n"], 1),
        })
    C.save_csv(os.path.join(C.LIB, "coverage-report.csv"), rows)
    t = collections.Counter()
    for v in vids:
        t["videos"] += 1
        t["chase"] += int(v.get("is_chase") or 0)
        t["usable"] += int(v.get("is_chase") or 0) * int(v.get("duration_ok") or 0)
    print(f"coverage-report.csv: {len(rows)} channels | videos {t['videos']:,} | chase {t['chase']:,} | usable {t['usable']:,}", flush=True)
    return dict(channels=len(rows), **t)


def write_fresh_report(days: int, scan_out: str, audit_rc: int, ch_out: str) -> Path:
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    used = set(C.load_json(os.path.join(C.LIB, "used.json"), []) or [])
    idx_rows = C.load_csv(C.INDEX)
    desk_log = C.load_json(os.path.join(C.LIB, "desk-log.json"), []) or []
    last_run = desk_log[-1] if desk_log else {}

    tiers = collections.Counter(r.get("tier", "D") for r in idx_rows)
    unused_rows = [r for r in idx_rows if r.get("video_id") not in used]
    unused_ab = [r for r in unused_rows if r.get("tier") in ("A", "B")]

    # Newest unused cases (by upload_date desc, then score desc)
    def sort_key(r):
        ud = (r.get("upload_date") or "").replace("-", "")
        try:
            sc = float(r.get("score") or 0)
        except Exception:
            sc = 0.0
        return (ud, sc)

    newest = sorted(
        [r for r in unused_rows if int(r.get("age_days") or 9999) <= max(days, 30)],
        key=sort_key,
        reverse=True,
    )
    top_ab_recent = sorted(
        [r for r in unused_ab if int(r.get("age_days") or 9999) <= 60],
        key=lambda r: float(r.get("score") or 0),
        reverse=True,
    )

    lines = [
        "# Chase Studio — Fresh Cases Daily Report",
        "",
        f"**Last Updated:** {now} · **Audit Gate:** {'CLEAN (6/6)' if audit_rc == 0 else f'CHECK (exit {audit_rc})'}",
        f"**Latest RSS Scan:** `{last_run.get('at', 'n/a')}` — `{last_run.get('channels', 0)}` channels scanned → **`+{last_run.get('new', 0)}` new chase cases** (`{last_run.get('secs', 0):.0f}s`)",
        "",
        "## Library Snapshot",
        f"- **Total Usable Clips (`index.csv`):** `{len(idx_rows):,}` (Tiers: `A:{tiers['A']}` · `B:{tiers['B']}` · `C:{tiers['C']}` · `D:{tiers['D']}`)",
        f"- **Used Clips (`used.json`):** `{len(used):,}` · **Fresh Unused Clips Ready:** `{len(unused_rows):,}` (`A+B unused: {len(unused_ab):,}`)",
        f"- **Offline Visual Dashboard:** `desk/site/index.html`",
        "",
        f"## Newest Unused Cases (Last {max(days, 30)} Days — Showing Top 30 of {len(newest)})",
        "",
        "| Date | Tier | Score | Dur | Channel | Themes | Title |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in newest[:30]:
        title = (r.get("title") or "").replace("|", "-").strip()[:78]
        url = r.get("url") or f"https://www.youtube.com/watch?v={r.get('video_id')}"
        themes = (r.get("themes") or "").replace("|", ", ")[:28]
        lines.append(
            f"| {r.get('upload_date','')} | **{r.get('tier','')}** | {float(r.get('score') or 0):.0f} | "
            f"{r.get('duration','')} | {r.get('channel','')} | {themes} | [{title}]({url}) |"
        )

    if top_ab_recent:
        lines += [
            "",
            f"## Hottest Tier A/B Unused Cases (Last 60 Days — Top 15)",
            "",
            "| Date | Tier | Score | Views | Channel | Title |",
            "|---|---|---|---|---|---|",
        ]
        for r in top_ab_recent[:15]:
            title = (r.get("title") or "").replace("|", "-").strip()[:78]
            url = r.get("url") or f"https://www.youtube.com/watch?v={r.get('video_id')}"
            vws = int(r.get("views") or 0)
            lines.append(
                f"| {r.get('upload_date','')} | **{r.get('tier','')}** | {float(r.get('score') or 0):.0f} | "
                f"{vws:,} | {r.get('channel','')} | [{title}]({url}) |"
            )

    lines += [
        "",
        "## 10-Channel Supply Status (`channels.py list`)",
        "",
        "```text",
        ch_out.strip(),
        "```",
        "",
    ]

    report_path = Path(C.LIB) / "FRESH-CASES-REPORT.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")

    # Append 1-line summary to daily_refresh.log
    log_path = Path(C.LIB) / "daily_refresh.log"
    with open(log_path, "a", encoding="utf-8") as lf:
        lf.write(
            f"{now} | days={days} | new=+{last_run.get('new', 0)} | usable={len(idx_rows)} | "
            f"unused={len(unused_rows)} | ab_unused={len(unused_ab)} | audit_rc={audit_rc}\n"
        )
    print(f"\nReport written -> {report_path}", flush=True)
    return report_path


def git_auto_push():
    """Commit & push updated library/desk files to GitHub when --git-push is set."""
    paths = [
        "library/videos.csv", "library/index.csv", "library/coverage-report.csv",
        "library/desk-log.json", "library/.files.json", "library/FRESH-CASES-REPORT.md",
        "desk/site/index.html", "desk/site/clips.json",
    ]
    existing = [p for p in paths if (ROOT / p).exists()]
    if not existing:
        return
    subprocess.run(["git", "add"] + existing, cwd=str(ROOT), check=False)
    diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=str(ROOT))
    if diff.returncode == 0:
        print("\n=== [GitHub Auto-Sync] No new library changes to push ===", flush=True)
        return
    msg = f"Auto daily fresh cases refresh ({datetime.date.today().isoformat()})"
    c = subprocess.run(["git", "commit", "-m", msg], cwd=str(ROOT), capture_output=True, text=True)
    p = subprocess.run(["git", "push", "origin", "main"], cwd=str(ROOT), capture_output=True, text=True)
    print(f"\n=== [GitHub Auto-Sync] commit={c.returncode} push={p.returncode} ===", flush=True)
    if p.stderr:
        print("  " + p.stderr.strip().splitlines()[-1], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=14, help="Look back N days on RSS feeds (default 14)")
    ap.add_argument("--no-scan", action="store_true", help="Skip RSS scan, rebuild index/site/report only")
    ap.add_argument("--workers", type=int, default=6, help="Parallel channel scan workers (default 6)")
    ap.add_argument("--git-push", action="store_true", help="Auto-commit & push refreshed library/report to GitHub")
    a = ap.parse_args()

    t0 = time.time()
    scan_out = ""
    if not a.no_scan:
        _, scan_out = run_step("1/6 Fresh Uploads Scan (Active Verified Channels)", [
            str(HERE / "desk.py"), "scan", "--days", str(a.days),
            "--active-only", "--workers", str(a.workers)
        ])

    run_step("2/6 Rebuild Index + Scores + Tiers", [str(HERE / "build_index.py")])
    run_step("3/6 Cross-Channel Dedupe", [str(HERE / "dedupe.py")])
    audit_rc, _ = run_step("4/6 Hygiene Audit (6/6 Gate)", [str(HERE / "audit.py")])
    rebuild_coverage()
    run_step("5/6 Refresh Offline Dashboard", [str(HERE / "desk_site.py")])
    run_step("6/6 Refresh Library Manifest", [str(HERE / "pack_library.py")])

    _, ch_out = run_step("Channel Supply Check", [str(HERE / "channels.py"), "list"])
    report_path = write_fresh_report(a.days, scan_out, audit_rc, ch_out)
    if a.git_push and audit_rc == 0:
        git_auto_push()
    print(f"\nDAILY REFRESH COMPLETE in {time.time() - t0:.1f}s -> {report_path}", flush=True)
    return 0 if audit_rc == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

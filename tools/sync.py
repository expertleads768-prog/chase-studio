#!/usr/bin/env python3
"""sync — Conflict-free GitHub sync for Chase Studio (pulls daily fresh cases without losing your local used.json).

Usage:
  python -X utf8 tools/sync.py
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USED = ROOT / 'library' / 'used.json'


def load_used():
    if not USED.exists():
        return []
    try:
        d = json.loads(USED.read_text(encoding='utf-8'))
        return list(d.keys()) if isinstance(d, dict) else list(d)
    except Exception:
        return []


def main():
    local_used = load_used()
    print(f"Local used.json saved ({len(local_used)} IDs). Pulling latest fresh cases from origin/main...", flush=True)

    # Restore library/used.json temporarily so git pull never conflicts on it
    subprocess.run(['git', 'checkout', '--', 'library/used.json'], cwd=str(ROOT), capture_output=True)
    p = subprocess.run(['git', 'pull', '--ff-only', 'origin', 'main'], cwd=str(ROOT), text=True, capture_output=True)
    if p.stdout:
        print(p.stdout.strip())
    if p.stderr:
        print(p.stderr.strip())

    # Preserve local used.json (union with remote so neither side loses tracked clips)
    remote_used = load_used()
    merged = list(dict.fromkeys(local_used + remote_used))
    USED.write_text(json.dumps(merged, indent=2) + '\n', encoding='utf-8')
    print(f"Done! library/used.json preserved ({len(merged)} IDs total). Check library/FRESH-CASES-REPORT.md for today's cases.")
    return p.returncode


if __name__ == '__main__':
    sys.exit(main())

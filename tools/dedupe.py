#!/usr/bin/env python3
"""dedupe â€” ek hi chase jo kai FOIA channels par hai, usko mark karo (taake 2 slots waste na hon).

  python tools/dedupe.py                 # index.csv par (columns: dupe_of, unique)
  python tools/dedupe.py --threshold .72
  python tools/dedupe.py --report        # sirf dikhao, likho nahi

Kaise: title tokens ka Jaccard + state match + duration Â±40%. Har cluster mein sab se zyada score wali
row "asli" rehti hai, baqi `dupe_of=<id>` + `unique=0` ho jati hain. Rows delete NAHI hoti â€”
find_clip/plan_compile default `unique=1` par chalta hai (--all-dupes se sab).
"""
import argparse, collections, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chlib as C


class UF:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def jac(a, b):
    if not a or not b:
        return 0.0
    inter = len(a & b)
    return inter / (len(a) + len(b) - inter)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--threshold', type=float, default=0.72)
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--max-df', type=int, default=250)
    a = ap.parse_args()

    rows = C.load_csv(C.INDEX)
    if not rows:
        print('index.csv khali â€” pehle build_index.py'); return 1
    toks = [set(C.tokens(r.get('title', ''))) for r in rows]
    dur = [int(r.get('duration_sec') or 0) for r in rows]
    st = [r.get('state', '') for r in rows]

    # inverted index (common tokens chhod kar) — sirf candidate pairs nikaalne ke liye
    post = collections.defaultdict(list)
    for i, ts in enumerate(toks):
        for t in ts:
            post[t].append(i)
    post = {t: v for t, v in post.items() if len(v) <= a.max_df}

    import difflib
    rare = {t: set(v) for t, v in post.items() if len(v) <= 8}

    def norm(s):
        return ' '.join(C.tokens(s or ''))

    titles = [norm(r.get('title', '')) for r in rows]
    uf, pairs = UF(len(rows)), 0

    def close(a, b, tol):
        return (not a or not b) or (1 - tol <= a / b <= 1 + tol)

    # 1) exact normalized title + duration ±5% (sab se safe; compilers aksar same title re-upload karte hain)
    by_title = collections.defaultdict(list)
    for i, t in enumerate(titles):
        if t:
            by_title[t].append(i)
    for idxs in by_title.values():
        for x in range(len(idxs)):
            for y in range(x + 1, len(idxs)):
                i, j = idxs[x], idxs[y]
                if rows[i].get('channel') == rows[j].get('channel'):
                    continue          # ek channel ki alag videos = duplicate nahi
                if close(dur[i], dur[j], 0.05):
                    uf.union(i, j); pairs += 1
    # 2) near-exact (.95) + duration ±3% + kam az kam 2 distinctive tokens
    for i, ts in enumerate(toks):
        cand = set()
        for t in ts:
            cand.update(rare.get(t, ()))
        for j in cand:
            if j <= i or uf.find(i) == uf.find(j):
                continue
            if rows[i].get('channel') == rows[j].get('channel'):
                continue
            if st[i] and st[j] and st[i] != st[j]:
                continue
            if not close(dur[i], dur[j], 0.03):
                continue
            shared_rare = sum(1 for t in ts if t in rare and j in rare[t])
            if shared_rare < 2:
                continue
            if difflib.SequenceMatcher(None, titles[i], titles[j]).ratio() >= a.threshold:
                uf.union(i, j); pairs += 1

    clusters = collections.defaultdict(list)
    for i in range(len(rows)):
        clusters[uf.find(i)].append(i)

    dup = 0
    for root, idxs in clusters.items():
        if len(idxs) < 2:
            rows[idxs[0]]['dupe_of'] = ''
            rows[idxs[0]]['unique'] = 1
            continue
        best = max(idxs, key=lambda i: float(rows[i].get('score') or 0))
        for i in idxs:
            if i == best:
                rows[i]['dupe_of'] = ''
                rows[i]['unique'] = 1
            else:
                rows[i]['dupe_of'] = rows[best]['video_id']
                rows[i]['unique'] = 0
                dup += 1

    groups = sum(1 for idxs in clusters.values() if len(idxs) > 1)
    print(f'clusters: {len(clusters)} | duplicate groups: {groups} | pairs: {pairs} | dup rows: {dup}')
    print(f'unique: {len(rows) - dup} / {len(rows)}')
    if groups:
        print('\ntop duplicate groups:')
        for root, idxs in sorted(clusters.items(), key=lambda kv: -len(kv[1]))[:5]:
            if len(idxs) < 2:
                continue
            best = max(idxs, key=lambda i: float(rows[i].get('score') or 0))
            print(f"  [{len(idxs)}x] keep {rows[best]['channel'][:22]:22} {int(rows[best]['views'] or 0):>9,}v "
                  f"{rows[best]['title'][:52]}")
            for i in idxs:
                if i != best:
                    print(f"        dupe {rows[i]['channel'][:22]:22} {int(rows[i]['views'] or 0):>9,}v {rows[i]['title'][:52]}")

    if not a.report:
        cols = list(rows[0].keys())
        for c in ('dupe_of', 'unique'):
            if c not in cols:
                cols.append(c)
        for r in rows:
            r.setdefault('dupe_of', '')
            r.setdefault('unique', 1)
        C.save_csv(C.INDEX, rows, cols)
        print('\nwrote', C.INDEX)
    return 0


if __name__ == '__main__':
    sys.exit(main())


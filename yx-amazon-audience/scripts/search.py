#!/usr/bin/env python3
"""yx-amazon-audience: search Amazon's ready-made audience segments (English catalog).

Usage:
  python3 search.py dog "pet owner"         any word matches
  python3 search.py --all movers month      every word must match
  python3 search.py --type lifestyle dog    only one type: in-market / interest / lifestyle / life-event
  python3 search.py --cats                  list categories with counts
  python3 search.py --limit 40 coffee       rows to show (default 40, max 200)

Keywords must be English. Output: type | category | name | description | daily_reach
daily_reach is only for comparing sizes; it is not the total audience size.
License: CC BY-NC 4.0, by 公众号「于新」. Attribution required, no commercial resale.
"""
import csv
import glob
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
MAX = 200


def load():
    rows = []
    for path in sorted(glob.glob(os.path.join(DATA, "*.tsv"))):
        with open(path, encoding="utf-8", newline="") as f:
            rows.extend(csv.DictReader(f, delimiter="\t"))
    return rows


def main(argv):
    need_all, limit, only_type, words, cats = False, 40, None, [], False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--all":
            need_all = True
        elif a == "--limit":
            i += 1
            limit = min(int(argv[i]), MAX)
        elif a == "--type":
            i += 1
            only_type = argv[i].lower().replace("-", " ").replace("_", " ")
        elif a == "--cats":
            cats = True
        else:
            words.append(a.lower())
        i += 1

    rows = load()
    if cats:
        count = {}
        for r in rows:
            k = (r["type"], r["category"])
            count[k] = count.get(k, 0) + 1
        for (t, c), n in sorted(count.items(), key=lambda x: (x[0][0], -x[1])):
            print(f"{t}\t{c}\t{n}")
        return
    if not words:
        print(__doc__)
        return

    hits = []
    for r in rows:
        if only_type and only_type not in r["type"].lower().replace("-", " "):
            continue
        text = " ".join(r.values()).lower()
        ok = all(w in text for w in words) if need_all else any(w in text for w in words)
        if ok:
            hits.append(r)
    hits.sort(key=lambda r: -int(r.get("daily_reach") or 0))
    print(f"{len(hits)} matched, showing top {min(limit, len(hits))} by daily_reach.")
    for r in hits[:limit]:
        print(" | ".join([r["type"], r["category"], r["name"], r["description"], r["daily_reach"]]))


if __name__ == "__main__":
    main(sys.argv[1:])

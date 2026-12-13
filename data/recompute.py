#!/usr/bin/env python3
"""Recompute every Data Room Latency sign-in time from the raw Globalping measurements.

Standard library only. Put this file next to signin_measurements.csv and signin_time.csv
(the dataset zip already has that layout) and run:

  python3 recompute.py              # uses globalping/<id>.json when present, else the public Globalping API
  python3 recompute.py --online     # always fetch from https://api.globalping.io (checks the archive against the source)

It applies protocol v1 as published on https://dataroomlatency.com/methodology.html and compares
its result with signin_time.csv. Exit code 0 means every published figure was reproduced (within 1 ms
of rounding).

Rules, in short:
  - A round has two halves. In each half one probe per continent is picked by a neutral measurement of
    example.com (rows labelled "(probe selection)"); every vendor in that half is measured from those probes.
  - A vendor's sign-in path is a chain of redirect steps (hop 0, 1, ...). A probe's time for a vendor is the
    sum over steps of DNS + TCP + TLS + time to first byte; a step on the same host as the step before counts
    time to first byte only.
  - A probe counts only if every step answered below HTTP 400. 4xx/5xx is "blocked", no answer is "failed",
    an offline probe is left out.
  - Per round: each continent is the median of its probes; the mean of six continents is their plain average,
    given only when all six have a figure.
  - Final: each continent is the median of its round values and the mean of six continents is the median of
    the round means; both need at least 3 rounds.
"""
import csv, json, statistics as st, sys, time, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "globalping"
CONT = ["NA", "EU", "AS", "SA", "OC", "AF"]
COLS = ["north_america_ms", "europe_ms", "asia_ms", "south_america_ms", "oceania_ms", "africa_ms"]
MIN_ROUNDS = 3
ONLINE = "--online" in sys.argv


def load(mid):
    p = RAW / f"{mid}.json"
    if p.exists() and not ONLINE:
        return json.loads(p.read_text())
    req = urllib.request.Request(f"https://api.globalping.io/v1/measurements/{mid}", headers={"User-Agent": "dataroomlatency-recompute/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        out = json.loads(r.read())
    time.sleep(0.3)
    return out


def host(u):
    return urllib.parse.urlsplit(u).hostname


def main():
    rows = list(csv.DictReader(open(HERE / "signin_measurements.csv", newline="")))
    plan = {}  # round -> half -> {"anchor": id, "vendors": {vendor: [(hop, url, id)]}}
    for r in rows:
        h = plan.setdefault(r["round"], {}).setdefault(r["half"], {"anchor": None, "vendors": {}})
        if r["vendor"] == "(probe selection)":
            h["anchor"] = r["measurement_id"]
        else:
            h["vendors"].setdefault(r["vendor"], []).append((int(r["hop"]), r["url"], r["measurement_id"]))

    per_round = {}  # round -> vendor -> {"cont": {...}, "head": x}
    for rnd in sorted(plan):
        probes_by_vendor = {}
        for half, h in sorted(plan[rnd].items()):
            probes = [x["probe"] for x in load(h["anchor"])["results"]]
            for vendor, steps in h["vendors"].items():
                steps = sorted(steps)
                res = [load(mid) for _, _, mid in steps]
                for pi, p in enumerate(probes):
                    total, state = 0.0, "ok"
                    for i, m in enumerate(res):
                        if pi >= len(m["results"]):
                            state = "missing"; break
                        x = m["results"][pi]
                        rr = x["result"]
                        if rr.get("status") == "offline":
                            state = "offline"; break
                        if (x["probe"].get("city"), x["probe"].get("asn")) != (p.get("city"), p.get("asn")):
                            state = "mismatch"; break
                        code, t = rr.get("statusCode"), rr.get("timings") or {}
                        if code is not None and code >= 400:
                            state = "blocked"; break
                        if rr.get("status") != "finished" or code is None or t.get("firstByte") is None:
                            state = "failed"; break
                        same = i > 0 and host(steps[i][1]) == host(steps[i - 1][1])
                        total += t["firstByte"] if same else sum((t.get(k) or 0) for k in ("dns", "tcp", "tls", "firstByte"))
                    probes_by_vendor.setdefault(vendor, []).append((p.get("continent"), state, total if state == "ok" else None))
        per_round[rnd] = {}
        for vendor, ps in probes_by_vendor.items():
            cont = {c: st.median([ms for cc, s, ms in ps if cc == c and s == "ok"]) for c in CONT if any(cc == c and s == "ok" for cc, s, _ in ps)}
            per_round[rnd][vendor] = {"cont": cont, "head": sum(cont.values()) / len(CONT) if len(cont) == len(CONT) else None}

    final = {}
    for vendor in sorted({v for r in per_round.values() for v in r}, key=str.lower):
        rs = [per_round[r][vendor] for r in sorted(per_round) if vendor in per_round[r]]
        heads = [r["head"] for r in rs if r["head"] is not None]
        cont = {}
        for c in CONT:
            vals = [r["cont"][c] for r in rs if c in r["cont"]]
            if len(vals) >= MIN_ROUNDS:
                cont[c] = st.median(vals)
        final[vendor] = {"cont": cont, "head": st.median(heads) if len(heads) >= MIN_ROUNDS else None}

    def same(a, b):
        return (a in ("", None) and b is None) or (a not in ("", None) and b is not None and abs(float(a) - b) <= 1)

    bad, checked = [], 0
    for r in csv.DictReader(open(HERE / "signin_time.csv", newline="")):
        got = final.get(r["vendor"]) if r["basis"].startswith("median") else per_round.get(r["basis"], {}).get(r["vendor"])
        if got is None:
            bad.append(f"{r['basis']} {r['vendor']}: not recomputed"); continue
        for col, c in zip(COLS, CONT):
            checked += 1
            if not same(r[col], got["cont"].get(c)):
                bad.append(f"{r['basis']} {r['vendor']} {c}: published {r[col] or 'blank'}, recomputed {got['cont'].get(c)}")
        checked += 1
        if not same(r["mean_of_six_continents_ms"], got["head"]):
            bad.append(f"{r['basis']} {r['vendor']} mean: published {r['mean_of_six_continents_ms'] or 'blank'}, recomputed {got['head']}")

    print(f"{len(rows)} measurements read, {checked} published figures checked, {len(bad)} differ")
    for b in bad:
        print("  " + b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

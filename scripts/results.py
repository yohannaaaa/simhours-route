"""Build RESULTS.md tables from Harbor job folders, and copy each counted run's
evidence (route trace, receipt, Pi session, Harbor result) into evidence/runs/.

Usage: python3 scripts/results.py
Counts runs started after the thought-signature fix (2026-12-12 00:41 local).
For each config x task: the earliest run that reached Pi and was not stopped by a
provider error; if every run was stopped (quota), the earliest of those.
"""
import glob, json, os, re, shutil

HELDOUT = ["copier-org__copier-2646", "nesquena__hermes-webui-330_interface",
           "pyinfra-dev__pyinfra-1679_interface", "olofk__fusesoc-776_interface",
           "sigma67__ytmusicapi-909_interface"]
CONFIG = {"pin-a": "A", "pin-b": "B", "route": "Best"}
SINCE = "2026-12-12__00-41-00"
KEYPAT = re.compile(r"AIza[0-9A-Za-z_\-]{20,}|sk-or-[0-9A-Za-z\-]{20,}")


def trial_info(td):
    cfg = json.load(open(td + "config.json"))
    ag = cfg.get("agent", {})
    mode = (ag.get("kwargs") or {}).get("route_mode")
    task = os.path.basename(td.rstrip("/")).rsplit("__", 1)[0]
    for h in HELDOUT:  # Harbor truncates trial folder names
        if h.startswith(task) or task.startswith(h[:30]):
            task = h
    info = dict(dir=td, mode=mode, config=CONFIG.get(mode), task=task, ran=False)
    rp = td + "agent/route/route-receipt.json"
    tp_ = td + "agent/route/route-trace.jsonl"
    if os.path.exists(rp):
        r = json.load(open(rp))
        info.update(ran=True, receipt=r)
    elif os.path.exists(tp_):
        # Killed before the receipt was written (e.g. Harbor's 50-minute agent
        # timeout): rebuild the same numbers from the trace's turn events.
        pol = json.load(open("router/policy.json"))
        tok = {k: dict(input=0, output=0, cacheRead=0) for k in "AB"}
        req = {"A": 0, "B": 0}; sw = []; turns = 0; status = {"A": {}, "B": {}}
        for line in open(tp_):
            ev = json.loads(line)
            if ev["kind"] == "request": req[ev["model"]] += 1
            elif ev["kind"] == "switch" and ev.get("ok"): sw.append(ev)
            elif ev["kind"] == "provider_error":
                d = status[ev["model"]]; d[str(ev["status"])] = d.get(str(ev["status"]), 0) + 1
            elif ev["kind"] == "turn":
                turns = max(turns, ev["turn"])
                u = ev.get("usage") or {}
                for k in ("input", "output", "cacheRead"):
                    tok[ev["model"]][k] += u.get(k) or 0
        price = lambda m, t: (t["input"] * pol["prices"][m]["input"] + t["cacheRead"] * pol["prices"][m]["cacheRead"] + t["output"] * pol["prices"][m]["output"]) / 1e6
        allA = price("A", {k: tok["A"][k] + tok["B"][k] for k in tok["A"]})
        r = dict(turns=turns, requests=req, httpStatus=status, tokens=tok, switches=sw,
                 referenceCostUsd=dict(A=price("A", tok["A"]), B=price("B", tok["B"]), total=price("A", tok["A"]) + price("B", tok["B"])),
                 sameTokensAllOnAUsd=allA, rebuiltFromTrace=True)
        info.update(ran=True, receipt=r)
    rw = td + "verifier/reward.txt"
    info["reward"] = open(rw).read().strip() if os.path.exists(rw) else None
    tests = ""
    tp = td + "verifier/test-stdout.txt"
    if os.path.exists(tp):
        m = re.findall(r"=+ (.*?) in [\d.]+s", open(tp).read())
        tests = m[-1] if m else ""
    info["tests"] = tests
    # quota / provider errors seen in the Pi session
    errs, last_stop = [], None
    for sp in glob.glob(td + "agent/pi/sessions/*.jsonl"):
        for line in open(sp):
            try:
                m = json.loads(line).get("message", {})
            except Exception:
                continue
            if m.get("role") == "assistant":
                last_stop = m.get("stopReason")
            if m.get("stopReason") == "error":
                e = m.get("errorMessage", "")
                code = re.search(r'"code":\s*(\d{3})', e)
                errs.append(code.group(1) if code else e[:60])
    info["errors"] = errs
    info["last_stop"] = last_stop
    ex = td + "exception.txt"
    info["exception"] = open(ex).read().strip().splitlines()[-1][:160] if os.path.exists(ex) else ""
    return info


runs = {}
for jd in sorted(glob.glob("jobs/2026-12-12__*/")):
    if os.path.basename(jd.rstrip("/")) < SINCE:
        continue
    for td in glob.glob(jd + "*/"):
        if not os.path.exists(td + "config.json"):
            continue
        i = trial_info(td)
        if not i["config"]:
            continue
        key = (i["config"], i["task"])
        # Prefer a run that reached Pi; then one not stopped by a provider error
        # (quota); then the earliest such run (later duplicates are not counted).
        def rank(x):
            stopped = x["ran"] and x.get("last_stop") == "error"
            return (x["ran"], not stopped)
        if key not in runs or rank(i) > rank(runs[key]):
            runs[key] = i


def money(x):
    return f"${x:.4f}" if isinstance(x, (int, float)) else "–"


rows, totals = [], {}
for cfg in ["A", "B", "Best"]:
    for t in HELDOUT:
        i = runs.get((cfg, t))
        tot = totals.setdefault(cfg, dict(solved=0, ran=0, req_a=0, req_b=0, inp=0, out=0, cache=0, ref=0.0, allA=0.0, sw=0))
        if not i:
            rows.append((cfg, t, "not run", "", "", "", "", "", "", ""))
            continue
        if not i["ran"]:
            rows.append((cfg, t, "infra failure (before any model call)", "", "", "", "", "", "", i["exception"][:70]))
            continue
        r = i["receipt"]
        tok = r["tokens"]
        inp = tok["A"]["input"] + tok["B"]["input"]
        cache = tok["A"]["cacheRead"] + tok["B"]["cacheRead"]
        out = tok["A"]["output"] + tok["B"]["output"]
        q = [e for e in i["errors"] if e in ("429", "503", "413")]
        note = []
        if q and i["last_stop"] == "error" and i["reward"] == "1":
            note.append("solved; the run then ended on a provider error (" + ",".join(sorted(set(q))) + ")")
        elif q and i["last_stop"] == "error":
            note.append("stopped by provider error (" + ",".join(sorted(set(q))) + ") = quota-limited")
        elif q:
            note.append(f"{len(q)} provider errors ({','.join(sorted(set(q)))}), retried by Pi")
        if "AgentTimeoutError" in i["exception"]:
            note.append("Harbor agent timeout (50 min) on a slow network; numbers rebuilt from the trace")
        if r["turns"] >= (6 if cfg == "B" else 40):
            note.append("hit turn cap")
        solved = i["reward"] == "1"
        tot["solved"] += solved; tot["ran"] += 1
        tot["req_a"] += r["requests"]["A"]; tot["req_b"] += r["requests"]["B"]
        tot["inp"] += inp; tot["out"] += out; tot["cache"] += cache
        tot["ref"] += r["referenceCostUsd"]["total"]; tot["allA"] += r["sameTokensAllOnAUsd"]
        tot["sw"] += len(r["switches"])
        rows.append((cfg, t, "solved" if solved else "not solved", i["tests"],
                     f'{r["requests"]["A"]}/{r["requests"]["B"]}', f"{inp:,}/{cache:,}/{out:,}",
                     len(r["switches"]), money(r["referenceCostUsd"]["total"]), money(r["sameTokensAllOnAUsd"]),
                     "; ".join(note)))
        # evidence copy
        ev = f"evidence/runs/{cfg}-{t}"
        os.makedirs(ev, exist_ok=True)
        for src, dst in [("agent/route/route-trace.jsonl", "route-trace.jsonl"),
                         ("agent/route/route-receipt.json", "route-receipt.json"),
                         ("result.json", "harbor-result.json"),
                         ("verifier/test-stdout.txt", "test-stdout.txt")]:
            if os.path.exists(i["dir"] + src):
                shutil.copy(i["dir"] + src, f"{ev}/{dst}")
        for sp in glob.glob(i["dir"] + "agent/pi/sessions/*.jsonl"):
            shutil.copy(sp, f"{ev}/pi-session.jsonl")
        open(f"{ev}/SOURCE.txt", "w").write(f"Harbor job folder: {i['dir']}\n")
        for f in glob.glob(ev + "/*"):
            s = open(f, errors="ignore").read()
            if KEYPAT.search(s):
                open(f, "w").write(KEYPAT.sub("[REDACTED]", s))

out = ["| Config | Task | Result | Tests | Requests A/B | Tokens in / cache-read / out | Switches | Reference cost | Same tokens all on A | Notes |",
       "|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    out.append("| " + " | ".join(str(x) for x in r) + " |")
summ = ["| Config | Solved | Runs that reached Pi | Requests A / B | Tokens in / cache-read / out | Switches | Reference cost | Actual spend |",
        "|---|---|---|---|---|---|---|---|"]
for cfg, t in totals.items():
    summ.append(f"| {cfg} | {t['solved']}/5 | {t['ran']}/5 | {t['req_a']} / {t['req_b']} | {t['inp']:,} / {t['cache']:,} / {t['out']:,} | {t['sw']} | {money(t['ref'])} | $0 |")
open("results/summary.md", "w").write("\n".join(summ) + "\n")
open("results/per-task.md", "w").write("\n".join(out) + "\n")
json.dump(totals, open("results/totals.json", "w"), indent=1)
print("\n".join(summ)); print(); print("\n".join(out))


# ---- Required figures per configuration (brief: "How you prove it") ----------
import statistics, datetime
def ts(x):
    return datetime.datetime.fromisoformat(x.replace("Z", "+00:00"))
pol = json.load(open("router/policy.json"))
fig = ["| Figure | A | B | Best |", "|---|---|---|---|"]
F = {}
for cfg in ["A", "B", "Best"]:
    lat, wall, passed, n = [], [], 0, 0
    cached = {"A": 0, "B": 0}; uncached = {"A": 0, "B": 0}; outp = {"A": 0, "B": 0}; sw = 0
    for t in HELDOUT:
        i = runs.get((cfg, t))
        if not i or not i["ran"]:
            continue
        n += 1
        passed += i["reward"] == "1"
        r = i["receipt"]
        for m in "AB":
            cached[m] += r["tokens"][m]["cacheRead"]; uncached[m] += r["tokens"][m]["input"]; outp[m] += r["tokens"][m]["output"]
        sw += len(r["switches"])
        tr = i["dir"] + "agent/route/route-trace.jsonl"
        if os.path.exists(tr):
            last = None
            for line in open(tr):
                ev = json.loads(line)
                if ev["kind"] == "request":
                    last = ts(ev["t"])
                elif ev["kind"] == "turn" and last is not None and (ev.get("usage") or {}).get("output"):
                    lat.append((ts(ev["t"]) - last).total_seconds()); last = None
        hr = i["dir"] + "result.json"
        if os.path.exists(hr):
            h = json.load(open(hr))
            try:
                ae = h.get("agent_execution") or {}
                a, b = ae.get("started_at"), ae.get("finished_at")
                if a and b:
                    wall.append((ts(a) - ts(b)).total_seconds() * -1 / 60)
            except Exception:
                pass
    price = lambda m, k: pol["prices"][m][k] / 1e6
    c_cached = sum(cached[m] * price(m, "cacheRead") for m in "AB")
    c_unc = sum(uncached[m] * price(m, "input") for m in "AB")
    c_out = sum(outp[m] * price(m, "output") for m in "AB")
    tot_in = sum(cached.values()) + sum(uncached.values())
    per = (lambda x: f"${x / passed:.4f}") if passed else (lambda x: f"n/a (0 passed; total ${x:.4f})")
    F[cfg] = [
        f"{passed}/5 (runs that reached Pi: {n}/5)",
        "$0 (free tiers)",
        per(c_cached + c_unc + c_out),
        per(c_cached), per(c_unc), per(c_out),
        f"{100 * sum(cached.values()) / tot_in:.1f}%" if tot_in else "–",
        f"{statistics.median(lat):.1f} s ({len(lat)} calls)" if lat else "–",
        f"{statistics.median(wall):.1f} min" if wall else "–",
        str(sw),
    ]
labels = ["Tasks passed (of 5 held-out)", "Cost actually paid", "Reference cost per passed task",
          "  of which cached input", "  of which uncached input", "  of which output",
          "Cache hit rate (cache-read / all input tokens)", "Median latency per LLM call",
          "Median wall-clock per task (agent execution)", "Switches"]
for k, lab in enumerate(labels):
    fig.append(f"| {lab} | {F['A'][k]} | {F['B'][k]} | {F['Best'][k]} |")
open("results/figures.md", "w").write("\n".join(fig) + "\n")
print("\n".join(fig))

# RESULTS.md = written analysis (template) + the generated tables
tpl = open("results/RESULTS.template.md").read()
open("RESULTS.md", "w").write(tpl.replace("{{FIGURES}}", "\n".join(fig)).replace("{{SUMMARY}}", "\n".join(summ)).replace("{{PER_TASK}}", "\n".join(out)))
print("\nwrote RESULTS.md")

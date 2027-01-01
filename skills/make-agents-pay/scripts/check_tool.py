#!/usr/bin/env python3
"""Check a finished tool the way a buyer, an agent and Apify's daily robot will use it.

  check_tool.py --dir my-tool            files and real runs
  check_tool.py --dir my-tool --files    files only, takes a second

Reads my-tool/tool and tool/tests.json. Runs the tool on this computer, sells nothing, sends nothing to Apify.
Writes my-tool/test-report.json and test-report.md. Python 3.9+, and Node 22.15+ for the runs.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time

HYPE = r"\b(best|ultimate|most (powerful|advanced|effective)|#1|number one|world-class|leading|trusted by|guaranteed)\b"
KEYS = r"(apify_api_\w{20,}|sk-[\w-]{20,}|AKIA[0-9A-Z]{16}|gh[pousr]_\w{30,}|xox[abp]-\w{10,}|-----BEGIN [A-Z ]*PRIVATE KEY)"
TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as e:
        sys.exit(f"STOP: {path} isn't valid JSON (line {e.lineno}).")


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def fields_of(tool):
    return ((load(f"{tool}/.actor/dataset_schema.json") or {}).get("fields") or {})


def files(tool, base):
    out = []

    def check(ok, says, fix=""):
        out.append({"ok": bool(ok), "check": says, "fix": "" if ok else fix})
    actor = load(f"{tool}/.actor/actor.json") or {}
    inp = load(f"{tool}/.actor/input_schema.json") or {}
    fields, tests = fields_of(tool), load(f"{tool}/tests.json") or {}
    page = read(f"{tool}/README.md")
    code = "\n".join(read(os.path.join(r, n)) for r, d, ns in os.walk(f"{tool}/src") for n in ns if n.endswith((".js", ".mjs", ".ts", ".py")))
    name, title, says = actor.get("name", ""), actor.get("title", ""), actor.get("description", "")

    check(re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", name) and name not in ("my-actor", "name-me"),
          "The address is a real name", f"\"{name}\": use 3 to 63 lowercase letters, numbers and hyphens. It can't change later.")
    check(10 <= len(title) <= 50 and title != "TITLE", "The title fits", f"{len(title)} characters now. Apify advises 40 to 50.")
    check(80 <= len(says) <= 300, "The description is 80 to 300 characters", f"{len(says)} now. Agents read this first: what comes back, from where, what it doesn't cover.")
    check(not re.search(HYPE, f"{title} {says} {page}", re.I), "No boasting", "Cut: " + ", ".join(sorted({m.group(0) for m in re.finditer(HYPE, f'{title} {says} {page}', re.I)})))
    words = len(re.findall(r"\w+", re.sub(r"```.*?```", "", page, flags=re.S)))
    check(words >= 300, "The page has 300 words or more", f"{words} now. Apify's own minimum advice is 300.")
    check(not re.search(r"(?m)^# ", re.sub(r"```.*?```", "", page, flags=re.S)), "The page starts at the second heading size", "Use ## and ###. Apify adds the title itself.")
    low = page.lower()
    check(all(w in low for w in ("you send", "you get", "you pay")), "The page says what you send, get and pay", "Put the three lines \"You send\", \"You get\", \"You pay\" at the top.")
    check("doesn't" in low or "does not" in low or "not covered" in low, "The page says what it doesn't do", "Add what's missing, so agents don't buy it for the wrong job.")
    allowed = [h.lower() for h in tests.get("links_ok", [])]
    hosts = {h.lower() for h in re.findall(r"https?://([^/\s)\"'`>]+)", page)}
    bad = sorted(h for h in hosts if not (h == "apify.com" or h.endswith(".apify.com") or h in allowed))
    check(not bad, "No links to other products", f"{', '.join(bad)}. Apify forbids promoting anything outside it. The data source itself? Add it to links_ok in tests.json.")

    props, need = inp.get("properties") or {}, inp.get("required") or []
    check(props and all(p.get("title") and p.get("description") and p.get("type") for p in props.values()), "Every input is explained", "Give each one a title, a type and a description with an example.")
    check(all(len(p.get("description", "")) <= 500 for p in props.values()), "Input texts are under 500 characters", "Agents get them cut at 500.")
    check(all("prefill" in props.get(n, {}) and "default" not in props.get(n, {}) for n in need), "Required inputs have an example filled in", "Required: add prefill, no default. Optional: a default, not required.")
    check(not any(w in n.lower() for n in props for w in ("password", "cookie", "apikey", "token", "login")), "The buyer needs no login or key", "Agents skip tools that ask for one.")
    most = (props.get("maxResults") or {}).get("default")
    longest = max([len(v) for v in (tests.get("full") or {}).values() if isinstance(v, list)] or [0])
    longest = max([longest] + [p.get("maxItems", 0) for p in props.values() if p.get("type") == "array"])
    check(not most or longest <= most, "A long list isn't cut short", f"It takes lists of {longest}, and gives back {most} unless told otherwise. Raise the default of maxResults to {longest}.")
    f = fields.get("properties") or {}
    check(f and all(v.get("description") and "example" in v and v.get("type") for v in f.values()), "Every output field is explained", "Fill fields in dataset_schema.json: type, title, description, example. Without it agents can't see what they get.")
    check(load(f"{tool}/.actor/output_schema.json"), "The output file is there", "Apify won't list the tool without output_schema.json.")
    check(actor.get("maxMemoryMbytes"), "Memory has a limit", "Set maxMemoryMbytes, or a buyer can run it at your cost with far more than it needs.")
    twice = re.search(r"Actor\.charge\(|pushData\([^)]*,\s*['\"]|push_data\([^)]*,\s*['\"]", code)
    check(not twice, "One charge for each result", "The code charges, and Apify already charges for every saved row. Remove yours.")
    whole = code + page + json.dumps([actor, inp, tests])
    check(not re.search(KEYS, whole), "No key or password in the files", "Take it out and make a new one: treat it as leaked.")
    left = [w for w in ("NAME-ME", "TITLE", "DESCRIPTION") if w in (name, title, says)] + [w for w in ("example.com", "example.json") if w in code + json.dumps(fields)]
    check(not left, "Nothing left from the template", ", ".join(left))
    price = load(f"{base}/price.json")
    if price:
        dollars = f"{price['price_per_result']:.6f}".rstrip("0")
        dollars += "0" * max(0, 2 - len(dollars.split(".")[1]))
        check("$" + dollars in page, "The page shows the price you set", f"The page has to say ${dollars} for each result.")
    return out


def run(tool, given, **env):
    """One run in an empty storage folder. Returns what a buyer would see."""
    box = tempfile.mkdtemp(prefix="tool-run-")
    try:
        os.makedirs(f"{box}/key_value_stores/default")
        with open(f"{box}/key_value_stores/default/INPUT.json", "w") as f:
            json.dump(given, f)
        clean = {k: v for k, v in os.environ.items() if not k.startswith(("APIFY_", "ACTOR_", "CRAWLEE_", "TEST_"))}
        clean.update(CRAWLEE_STORAGE_DIR=box, APIFY_LOCAL_STORAGE_DIR=box, NO_COLOR="1", FORCE_COLOR="0", **env)
        start, out = time.time(), tempfile.TemporaryFile("w+")
        p = subprocess.Popen(["node", "src/main.js"], cwd=tool, env=clean, stdout=out, stderr=subprocess.STDOUT, text=True)
        peak, timed_out = None, False
        while p.poll() is None:
            if time.time() - start > 300:
                p.kill()
                timed_out = True
            try:
                with open(f"/proc/{p.pid}/status") as s:
                    m = re.search(r"VmHWM:\s+(\d+)", s.read())
                    peak = int(m.group(1)) // 1024 if m else peak
            except OSError:
                pass
            time.sleep(.05)
        out.seek(0)
        text = re.sub(r"\x1b\[[\d;]*m", "", out.read())
        folder, rows = f"{box}/datasets/default", []
        if os.path.isdir(folder):
            rows = [load(f"{folder}/{n}") for n in sorted(os.listdir(folder)) if re.fullmatch(r"\d+\.json", n)]
        said = re.findall(r"\[(?:Terminal )?[Ss]tatus message\]: (.*)", text)
        return {"ok": p.returncode == 0, "rows": rows, "said": said[-1] if said else "", "seconds": round(time.time() - start, 1),
                "memory_mb": peak, "timed_out": timed_out, "log": text[-1500:]}
    finally:
        shutil.rmtree(box, ignore_errors=True)


def misfits(rows, fields):
    """Rows that break the promise made in dataset_schema.json."""
    props, need, bad = fields.get("properties") or {}, fields.get("required") or [], []
    for i, row in enumerate(rows, 1):
        for k in need:
            if row.get(k) in (None, ""):
                bad.append(f"row {i} has no {k}")
        for k, v in row.items():
            if k not in props:
                bad.append(f"row {i} has {k}, which the page never mentions")
                continue
            kinds = props[k]["type"] if isinstance(props[k]["type"], list) else [props[k]["type"]]
            if v is None:
                if "null" not in kinds:
                    bad.append(f"row {i}: {k} is empty, allow null or leave the field out")
            elif not any(isinstance(v, TYPES[t]) and not (t in ("integer", "number") and isinstance(v, bool)) for t in kinds if t in TYPES):
                bad.append(f"row {i}: {k} isn't {' or '.join(kinds)}")
    return sorted(set(bad), key=bad.index)[:5]


def runs(tool):
    tests, fields, out = load(f"{tool}/tests.json") or {}, fields_of(tool), []
    missing = [k for k in ("example", "nothing", "wrong", "full") if k not in tests]
    if missing:
        sys.exit(f"STOP: tests.json needs {', '.join(missing)}. references/build-it.md says what each one is.")
    pre = {k: v["prefill"] for k, v in (load(f"{tool}/.actor/input_schema.json") or {}).get("properties", {}).items() if "prefill" in v}

    def check(ok, says, fix, r):
        out.append({"ok": bool(ok), "check": says, "fix": "" if ok else fix, "said": r["said"], "rows": len(r["rows"]), "seconds": r["seconds"]})
    a = run(tool, pre)
    check(a["ok"] and a["rows"] and not a["timed_out"], "The filled-in example gives results", f"{len(a['rows'])} rows. Apify runs this every day and hides the tool when it keeps failing. {a['log'][-300:] if not a['ok'] else ''}", a)
    check(a["seconds"] <= 30, "The example is done in 30 seconds", f"It took {a['seconds']}. An agent waits 30 seconds before it has to come back and ask.", a)
    f = run(tool, tests["full"])
    check(f["ok"] and len(f["rows"]) >= len(a["rows"]), "A big order works too", f"{len(f['rows'])} rows. {f['log'][-300:] if not f['ok'] else ''}", f)
    bad = misfits(a["rows"] + f["rows"], fields)
    check(not bad and a["rows"], "Every row has what the page promises", "; ".join(bad) or "no rows", f)
    same = [json.dumps(r, sort_keys=True) for r in f["rows"]]
    check(len(same) == len(set(same)), "Nothing is sold twice", f"{len(same) - len(set(same))} rows are copies.", f)
    n = run(tool, tests["nothing"])
    check(n["ok"] and not n["rows"] and n["said"], "Nothing found: says so, charges for no results", f"{len(n['rows'])} rows, it said \"{n['said']}\".", n)
    w = run(tool, tests["wrong"])
    check(not w["ok"] and not w["rows"] and w["said"], "Wrong input: says how to fix it, charges for no results", f"{len(w['rows'])} rows, it said \"{w['said']}\".", w)
    if tests.get("own_data"):
        d = None
    else:
        d = run(tool, tests["example"], TEST_SOURCE_DOWN="1")
        check(not d["ok"] and not d["rows"] and d["said"], "Source is down: admits it, charges for no results", f"{len(d['rows'])} rows, it said \"{d['said']}\". Read the source with getSource. No source, only your own files? Set own_data to true in tests.json.", d)
    if len(f["rows"]) > 1:
        b = run(tool, tests["full"], ACTOR_TEST_PAY_PER_EVENT="true", ACTOR_MAX_TOTAL_CHARGE_USD="1")
        check(b["ok"] and len(b["rows"]) == 1, "Stops at the buyer's spending limit", f"The limit paid for 1 row, it gave {len(b['rows'])}.", b)
    return out, {"sample": (a["rows"] or f["rows"])[:10], "example_seconds": a["seconds"], "full_seconds": f["seconds"], "full_rows": len(f["rows"]),
                 "memory_mb": max([m for m in (a["memory_mb"], f["memory_mb"]) if m] or [0]) or None}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dir", default="my-tool")
    p.add_argument("--files", action="store_true")
    a = p.parse_args()
    tool = os.path.join(a.dir, "tool")
    if not os.path.isdir(tool):
        sys.exit(f"STOP: {tool} doesn't exist yet.")
    report = {"files": files(tool, a.dir)}
    if not a.files:
        if not shutil.which("node"):
            sys.exit("STOP: Node is missing. Install version 22.15 or newer from nodejs.org, then run this again.")
        if not os.path.exists(f"{tool}/node_modules"):
            r = subprocess.run(["npm", "install", "--no-audit", "--no-fund", "--silent"], cwd=tool, capture_output=True, text=True)
            if r.returncode:
                sys.exit("STOP: npm install failed. " + r.stderr[-400:])
        report["runs"], report["measured"] = runs(tool)
        with open(f"{a.dir}/test-report.json", "w") as f:
            json.dump(report, f, indent=1, ensure_ascii=False)
    rows = report["files"] + report.get("runs", [])
    good = sum(r["ok"] for r in rows)
    lines = [f"# {good} of {len(rows)} checks passed", ""]
    lines += [f"- {'OK ' if r['ok'] else 'FIX'} {r['check']}." + (f" {r['fix']}" if r["fix"] else "") for r in rows]
    if report.get("measured"):
        m = report["measured"]
        lines += ["", f"A big order: {m['full_rows']} rows in {m['full_seconds']} seconds" + (f", {m['memory_mb']} MB of memory." if m["memory_mb"] else ".")]
    text = "\n".join(lines) + "\n"
    if not a.files:
        with open(f"{a.dir}/test-report.md", "w") as f:
            f.write(text)
    print(text)
    sys.exit(0 if good == len(rows) else 1)


if __name__ == "__main__":
    main()

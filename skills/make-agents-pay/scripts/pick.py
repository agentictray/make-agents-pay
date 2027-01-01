#!/usr/bin/env python3
"""Do agents find your tool, and do they pick it over real ones?

  pick.py find    --dir my-tool                search Apify the way a stranger's agent does, with no account
  pick.py prepare --dir my-tool                write the question sheets (--full for the final check, --users to show user counts)
  pick.py run     --dir my-tool --model sonnet let Claude Code answer them in clean sessions
  pick.py score   --dir my-tool                count, and say if it beats luck

Needs my-tool/requests.json:
  {"topic": "...", "searches": ["..."], "requests": [10 things a buyer would say], "should_lose": [2 jobs yours can't do],
   "against": ["maker/tool", four of them]}       leave "against" out and it takes the four most used ones

No Claude Code, or it isn't signed in? Give each sheet to its own fresh agent and save each answer in pick/answers/.
Python 3.9+.
"""
import argparse, collections, concurrent.futures as cf, glob, json, math, os, re, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True  # leave the skill's folder clean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idea  # noqa: E402

LETTERS = "ABCDE"
RULES = """You are choosing a tool for someone. There are {n} jobs below. Each job has its own list of five tools, A to E.
Choose the one you would really use for that job. If none of the five can do it, answer NONE.
Judge only by what is written here. Don't open files, don't search, don't use any tool.

Answer with exactly one line for each job, nothing else:
1: LETTER | the one fact that decided it
"""


def load(path, why):
    if not os.path.exists(path):
        sys.exit(f"STOP: {path} is missing. {why}")
    return json.load(open(path, encoding="utf-8"))


def requests_of(folder):
    r = load(f"{folder}/requests.json", "references/agent-test.md shows what goes in it.")
    if len(r.get("requests", [])) < 5 or not r.get("should_lose"):
        sys.exit("STOP: requests.json needs at least 5 requests and 1 should_lose.")
    return r


def our_card(folder):
    actor = load(f"{folder}/tool/.actor/actor.json", "Build the tool first.")
    inputs = load(f"{folder}/tool/.actor/input_schema.json", "Build the tool first.")
    price = load(f"{folder}/price.json", "Set the price first.")
    need = inputs.get("required", [])
    names = [n + ("" if n in need else "?") for n in sorted(inputs["properties"], key=lambda n: n not in need)]
    return {"tool": "OURS", "title": actor["title"], "says": actor["description"], "price": f"from ${price['price_per_result'] * 1000:.2f} / 1,000 results",
            "inputs": names, "users": 0, "monthly": 0, "rating": None}


def their_card(tool):
    text = idea.get(f"{idea.SITE}/{tool}.md")
    if not text:
        sys.exit(f"STOP: can't read {tool}. Take another one.")
    card = idea.parse(tool, text)
    part = text.split("# Actor input Schema", 1)[-1].split("# Actor output Schema", 1)[0].split("## Actor input object example", 1)[0]
    card["inputs"] = [n + "?" for n in re.findall(r"(?m)^## `([^`]+)`", part)][:20]
    return card


def show(card, users):
    lines = [f"Title: {card['title']}", f"What it does: {card['says']}", f"Price: {card['price']}", f"Inputs: {', '.join(card['inputs'])}"]
    if users:
        lines.append(f"Users: {card['users']} in total, {card['monthly']} a month. Rating: {card['rating'] or 'none yet'}")
    return "\n".join(lines)


def prepare(a):
    r = requests_of(a.dir)
    against = r.get("against")
    if not against:
        topic = load(f"{a.dir}/ideas/{idea.slugify(r['topic'])}.json", "Name four tools in \"against\", or run idea.py look for this topic.")
        against = [t["tool"] for t in topic["top"][:4]]
    if len(against) != 4:
        sys.exit("STOP: \"against\" needs exactly four tools.")
    cards = [our_card(a.dir)] + [their_card(t) for t in against]
    wins = r["requests"][:5] if not a.full else r["requests"][:10]
    if a.full and len(wins) < 10:
        sys.exit("STOP: the final check needs 10 requests.")
    halves = [wins[i:i + 5] for i in range(0, len(wins), 5)]
    out = f"{a.dir}/pick"
    if glob.glob(f"{out}/answers/*") and os.path.isdir(out):  # keep every round that has answers
        old = next(f"{a.dir}/pick-round-{n}" for n in range(1, 99) if not os.path.exists(f"{a.dir}/pick-round-{n}"))
        os.rename(out, old)
    os.makedirs(f"{out}/answers")
    key, sheet = {}, 0
    for h, half in enumerate(halves):
        jobs = half + [r["should_lose"][h % len(r["should_lose"])]]
        for turn in range(5):
            sheet += 1
            text, answers = [RULES.format(n=len(jobs))], []
            for j, job in enumerate(jobs):
                order = [cards[(k + turn + j) % 5] for k in range(5)]  # every tool sits in every place once for each job
                text.append(f"\n===== JOB {j + 1} =====\nThe person says: \"{job}\"\n")
                text += [f"[{LETTERS[k]}]\n{show(c, a.users)}\n" for k, c in enumerate(order)]
                answers.append({"job": job, "should_lose": j == len(jobs) - 1, "order": [c["tool"] for c in order]})
            with open(f"{out}/sheet-{sheet:02}.txt", "w", encoding="utf-8") as f:
                f.write("\n".join(text))
            key[f"sheet-{sheet:02}"] = answers
    json.dump({"users_shown": a.users, "full": a.full, "titles": {c["tool"]: c["title"] for c in cards}, "sheets": key}, open(f"{out}/key.json", "w"), indent=1, ensure_ascii=False)
    print(f"{sheet} sheets with {len(key['sheet-01'])} jobs each in {out}/. Against: {', '.join(against)}.")
    print("Next: pick.py run. Or give each sheet to its own fresh agent, never one that saw this project or key.json.")


def run(a):
    out = f"{a.dir}/pick"
    sheets = sorted(load(f"{out}/key.json", "Run prepare first.")["sheets"])
    if not shutil.which("claude"):
        sys.exit("STOP: Claude Code isn't here. Give each sheet to its own fresh agent and save the answers in pick/answers/.")

    def one(name):
        with tempfile.TemporaryDirectory() as empty, open(f"{out}/{name}.txt", encoding="utf-8") as f:
            p = subprocess.run(["claude", "--safe-mode", "-p", "--tools", "", "--no-session-persistence", "--model", a.model], cwd=empty, stdin=f, capture_output=True, text=True, timeout=300)
        return name, p.returncode, p.stdout.strip() or p.stderr.strip()
    with cf.ThreadPoolExecutor(4) as ex:
        for name, code, text in ex.map(one, sheets):
            if code or not re.search(r"(?m)^\s*1\s*:", text):
                sys.exit(f"STOP: Claude Code gave no answer ({text[:160]}). Not signed in? Give each sheet to its own fresh agent instead.")
            open(f"{out}/answers/{name}.txt", "w", encoding="utf-8").write(text + "\n")
    print(f"{len(sheets)} sheets answered.")
    score(a)


def luck(wins, n, p=.2):
    """How often pure luck gives this many wins or more."""
    return sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(wins, n + 1))


def bar(n):
    return next(k for k in range(n + 2) if luck(k, n) < .05)


def count(key, answers):
    """answers: {sheet: text}. Returns the numbers, or raises ValueError when an answer is missing."""
    picked, jobs, places, lose, reasons = collections.Counter(), collections.defaultdict(list), collections.Counter(), [], []
    for sheet, rows in key["sheets"].items():
        said = {int(n): (l.upper(), why.strip()) for n, l, why in re.findall(r"(?mi)^\W*(\d+)\s*:\W*(NONE|[A-E])\b\W*(.*)$", answers.get(sheet, ""))}
        for i, row in enumerate(rows, 1):
            if i not in said:
                raise ValueError(f"{sheet} has no answer for job {i}")
            letter, why = said[i]
            tool = "NONE" if letter == "NONE" else row["order"][LETTERS.index(letter)]
            if row["should_lose"]:
                lose.append(tool == "OURS")
                continue
            picked[tool] += 1
            jobs[row["job"]].append(tool == "OURS")
            if tool == "OURS":
                places[letter] += 1
            reasons.append({"job": row["job"], "picked": tool, "why": why})
    n, wins = sum(picked.values()), picked["OURS"]
    return {"picks": n, "wins": wins, "needed": bar(n), "luck": round(luck(wins, n), 4), "jobs_won": sum(sum(v) >= 3 for v in jobs.values()),
            "jobs": len(jobs), "by_job": {k: sum(v) for k, v in jobs.items()}, "places": dict(places), "picked": dict(picked),
            "wrongly_picked": sum(lose), "should_lose": len(lose), "reasons": reasons, "beats_luck": wins >= bar(n)}


def score(a):
    out = f"{a.dir}/pick"
    key = load(f"{out}/key.json", "Run prepare first.")
    answers = {s: open(f"{out}/answers/{s}.txt", encoding="utf-8").read() for s in key["sheets"] if os.path.exists(f"{out}/answers/{s}.txt")}
    try:
        r = count(key, answers)
    except ValueError as e:
        sys.exit(f"STOP: {e}.")
    r.update(users_shown=key["users_shown"], full=key["full"], titles=key["titles"])
    with open(f"{a.dir}/pick-history.txt", "a") as f:
        f.write(f"{r['wins']} of {r['picks']}, should lose {r['wrongly_picked']} of {r['should_lose']}{', users shown' if r['users_shown'] else ''}{', final' if r['full'] else ''}\n")
    json.dump(r, open(f"{a.dir}/pick-result{'-users' if r['users_shown'] else ''}.json", "w"), indent=1, ensure_ascii=False)
    word = "AGENTS PICK IT" if r["beats_luck"] else "COULD BE LUCK" if r["wins"] >= r["picks"] * .2 else "AGENTS PICK OTHERS"
    print(f"{word}: {r['wins']} of {r['picks']}. Five equal tools would get {r['picks'] // 5} each, and it takes {r['needed']} to beat luck.")
    print(f"Jobs it won most of the time: {r['jobs_won']} of {r['jobs']}.")
    print(f"Jobs it should lose: wrongly picked {r['wrongly_picked']} of {r['should_lose']}." + (" The page promises too much." if r["wrongly_picked"] > r["should_lose"] * .2 else ""))
    for tool, k in sorted(r["picked"].items(), key=lambda x: -x[1]):
        print(f"  {k:>3}  {'none of them' if tool == 'NONE' else key['titles'][tool]}{'   <- yours' if tool == 'OURS' else ''}")
    lost = [x for x in r["reasons"] if x["picked"] != "OURS"]
    if lost:
        print("Why it lost:")
        for x in lost[:6]:
            print(f"  \"{x['job'][:60]}\": {x['why'][:140]}")
    if r["wins"] and max(r["places"].values()) == r["wins"] and r["wins"] >= 4:
        print("Every win came from the same place in the list, so that's the order talking, not your tool.")


def find(a):
    r = load(f"{a.dir}/requests.json", "references/agent-test.md shows what goes in it.")
    ours = r.get("ours", "").lower()
    try:
        s = idea.open_store()
        found, result = 0, []
        for i, words in enumerate(r["searches"], 2):
            got, _ = idea.ask_store("tools/call", {"name": "search-actors", "arguments": {"keywords": words}}, i, s)
            text = "\n".join(c.get("text", "") for c in got.get("result", {}).get("content", []))
            seen = list(dict.fromkeys(m.lower() for m in re.findall(r"apify\.com/([\w.-]+/[\w.-]+)", text)))
            seen = [t for t in seen if not t.startswith(("store/", "docs/"))]
            place = seen.index(ours) + 1 if ours in seen else None
            found += bool(place)
            result.append({"words": words, "shown": seen, "ours": place})
            print(f"\"{words}\": " + (f"yours is number {place}" if place else "yours isn't shown") + f". Shown: {', '.join(seen) or 'nothing'}")
    except Exception as e:
        sys.exit(f"STOP: can't search Apify as an agent ({e}). In Claude Code on the web, allow mcp.apify.com. Or add {idea.STORE_SEARCH} as an MCP server and search by hand.")
    json.dump(result, open(f"{a.dir}/find-result.json", "w"), indent=1)
    if ours:
        print(f"Found in {found} of {len(result)} searches.")
    else:
        print("Yours isn't published yet (no \"ours\" in requests.json), so this only shows who you're up against.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["find", "prepare", "run", "score"])
    p.add_argument("--dir", default="my-tool")
    p.add_argument("--full", action="store_true", help="10 requests instead of 5")
    p.add_argument("--users", action="store_true", help="show users and ratings too, as agents see them")
    p.add_argument("--model", default="sonnet")
    a = p.parse_args()
    {"find": find, "prepare": prepare, "run": run, "score": score}[a.what](a)


if __name__ == "__main__":
    main()

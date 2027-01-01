#!/usr/bin/env python3
"""Find out if a tool idea already sells, before anything is built.

  idea.py used  --words "real estate,rent prices,property tax"     what people already use in a trade, in seconds
  idea.py scan  --file my-tool/topics.json --dir my-tool     15 topics in one go, best first
  idea.py look  --topic "Product recalls" --words "product-recall,recall-check,recalls" --dir my-tool
  idea.py gap   --topic "Product recalls" --words "barcode,gtin" --dir my-tool     who already does what yours would
  idea.py score --dir my-tool

used   asks the search that agents use on Apify, and sorts what it finds by users a month
scan   topics.json is a list like [{"topic": "Product recalls", "words": "product-recall,recalls"}]
look   reads the public page of every tool on the Apify Store whose address has one of the words,
       at the start or after a hyphen: "ukri" finds ukri-grants, not naukri.
       No account, no key. Pages come from apify.com, which asks AI agents to read them as text (.md).
score  turns ideas.json plus what look found into points and a verdict. A point needs a link.

Python 3.9+, nothing to install.
"""
import argparse, concurrent.futures as cf, datetime as dt, gzip, json, os, random, re, statistics, sys, tempfile, time
import urllib.error, urllib.request

SITE = "https://apify.com"
CACHE = os.path.join(tempfile.gettempdir(), "make-agents-pay")
DAY = 86400
# Areas where Apify hides tools without users from its search since 19 Nov 2026
# https://blog.apify.com/apify-store-search-update/
CROWDED = ["social media", "creator", "viral", "online conversations", "google", "e-commerce", "shopify", "classifieds",
           "marketplace", "vehicle listings", "app stores", "software markets", "github", "company registries",
           "compliance", "yellow pages", "news", "financial markets", "website changes"]


def get(url, tries=3):
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "make-agents-pay (free skill)", "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=40) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return raw.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return ""
            if n == tries - 1:
                raise
        except (urllib.error.URLError, OSError):
            if n == tries - 1:
                raise
        time.sleep(1.5 * (n + 1))


def fail(msg):
    sys.exit("STOP: " + msg)


def all_tools():
    """Every tool address on the Store, kept for a day."""
    path = os.path.join(CACHE, "tools.txt")
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < DAY:
        return open(path).read().split()
    os.makedirs(CACHE, exist_ok=True)
    try:
        index = get(SITE + "/sitemap.xml")
    except Exception as e:
        fail(f"can't reach apify.com ({e}). In Claude Code on the web, allow apify.com and *.apify.com in the "
             "environment's network settings. Or run this on your own computer.")
    maps = re.findall(r"<loc>(https://apify\.com/sitemap/actors\d+\.xml)</loc>", index or "")
    if not maps:
        fail("apify.com changed how it lists tools. Count the competitors by hand (references/find-the-idea.md).")
    found = set()
    with cf.ThreadPoolExecutor(4) as ex:
        for text in ex.map(get, maps):
            found.update(re.findall(r"<loc>https://apify\.com/([^/<]+/[^/<]+)</loc>", text or ""))
    tools = sorted(found)
    with open(path, "w") as f:
        f.write("\n".join(tools))
    return tools


def number(text):
    return int(text.replace(",", "")) if text else None


def parse(tool, text):
    """The facts at the top of a tool's page."""
    head = text[:6000]

    def one(pattern):
        m = re.search(pattern, head)
        return m.group(1).strip() if m else None
    price = re.search(r"## Pricing\s+(.+)", head)
    rate = one(r"Stats:.*?([\d.]+)% runs succ")
    return {"tool": tool, "url": f"{SITE}/{tool}", "title": one(r"(?m)^# (.*?)\s*\(`"),
            "says": (re.search(r"(?ms)^# .*?\n\n(.+?)\n\n", head) or [None, ""])[1].strip()[:400],
            "category": one(r"\*\*Category:\*\* (.*)") or "", "users": number(one(r"Stats:\*\* ([\d,]+) total users")),
            "monthly": number(one(r"Stats:.*?([\d,]+) monthly users")), "runs_ok": float(rate) if rate else None,
            "rating": one(r"User rating\*\*: ([\d.]+) out"), "price": price.group(1).strip() if price else ""}


def price_per_1000(text):
    m = re.search(r"\$([\d.,]+)\s*/\s*1,000", text or "")
    return float(m.group(1).replace(",", "")) if m else None


def made_on(tool):
    text = (get(f"{SITE}/{tool}/reviews") or "").replace('\\"', '"')
    m = re.search(r'"notice":"[^"]*","createdAt":"\$?D?([\d-]{10})', text)
    return m.group(1) if m else None


def share(rows):
    return round(sum(r["monthly"] >= 5 for r in rows) / len(rows), 3) if rows else None


def summary(topic, words, tools, today, dated_all):
    tools = sorted(tools, key=lambda t: (-t["monthly"], -(t["users"] or 0)))
    months = lambda t: (today - dt.date.fromisoformat(t["made"])).days / 30.4
    dated = [t for t in tools if t.get("made")]
    recent = [t for t in dated if 1 <= months(t) < 6]
    new = [t for t in dated if months(t) < 1]
    prices = [p for p in (price_per_1000(t["price"]) for t in tools) if p]
    cats = [c for t in tools[:10] for c in t["category"].split(", ") if any(w in c.lower() for w in CROWDED)]
    crowded = sorted(c for c in set(cats) if cats.count(c) >= min(3, len(tools)))  # one odd label isn't an area
    return {"topic": topic, "words": words, "read_on": today.isoformat(), "tools": len(tools),
            "used": sum(t["monthly"] >= 5 for t in tools), "best_monthly_users": tools[0]["monthly"] if tools else 0,
            "newcomers": {"made_1_to_6_months_ago": len(recent), "with_5_users": sum(t["monthly"] >= 5 for t in recent),
                          "share": share(recent), "every_date_read": dated_all},
            "made_this_month": len(new), "dates_read": len(dated),
            "median_price_per_1000": statistics.median(prices) if prices else None,
            "crowded_areas": crowded, "top": tools[:8],
            "all": [{"tool": t["tool"], "title": t["title"], "monthly": t["monthly"], "made": t.get("made")} for t in tools]}


def look(a):
    out = read_topic(a.topic, a.words, a.skip, a.max, a.dir)
    show(out)
    if a.titles:
        for t in out["all"][8:]:
            print(f"  {t['monthly']:>5} a month  {t['title'] or t['tool']}  |  {t['tool']}")
    print(f"\nSaved to {a.dir}/ideas/{slugify(a.topic)}.json")


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def scan(a):
    topics = json.load(open(a.file))
    all_tools()
    rows, skipped = [], []
    for t in topics:
        try:
            rows.append(read_topic(t["topic"], t["words"], t.get("skip"), a.max, a.dir))
        except SystemExit as e:
            skipped.append(f"Not read: {t['topic']}. {str(e).replace('STOP: ', '')}")
    rows.sort(key=lambda o: (o["best_monthly_users"] < 5, -((o["newcomers"]["share"] or 0) > .05), -o["best_monthly_users"]))
    print(f"{'':32}{'tools':>6}{'used':>6}{'best':>6}   newcomers with users")
    for o in rows:
        n = o["newcomers"]
        new = f"{n['with_5_users']} of {n['made_1_to_6_months_ago']}" if n["made_1_to_6_months_ago"] else "none made"
        flag = "drop, nobody uses them" if o["best_monthly_users"] < 5 else "crowded area" if o["crowded_areas"] else ""
        print(f"{o['topic'][:31]:32}{o['tools']:>6}{o['used']:>6}{o['best_monthly_users']:>6}   {new:<14}{flag}")
    print("\n".join([""] + skipped) if skipped else "")
    print("used = tools with 5 or more users a month. best = users a month of the best one. "
          "newcomers = made 1 to 6 months ago.\nRead the titles of the best ones with look before you trust a row.")


def read_topic(topic, words, skip, limit, folder):
    words = [w.strip().lower() for w in words.split(",") if w.strip()]
    if not words:
        fail("give at least one word with --words")
    pattern = re.compile("(?:^|-)(?:" + "|".join(re.escape(w) for w in words) + ")")
    left_out = set(x.strip() for x in (skip or "").split(",") if x.strip())
    saved = os.path.join(folder, "ideas", slugify(topic) + ".json")
    if not left_out and os.path.exists(saved):  # strays you took out before stay out
        left_out = set(json.load(open(saved)).get("left_out") or [])
    names = [t for t in all_tools() if pattern.search(t.split("/")[1].lower()) and t not in left_out]
    if len(names) > limit:
        fail(f"{len(names)} tools match. That's either a huge crowd or words that are too wide. Use narrower words, "
             f"or add --max {len(names)} to read them all.")
    tools, unread = [], 0
    with cf.ThreadPoolExecutor(5) as ex:
        for name, text in zip(names, ex.map(lambda n: safe(get, f"{SITE}/{n}.md"), names)):
            row = parse(name, text) if text else None
            if row and row["monthly"] is not None:
                tools.append(row)
            else:
                unread += 1
    used = [t for t in tools if t["monthly"] >= 5]
    rest = [t for t in tools if t["monthly"] < 5]
    dated_all = len(tools) <= 150
    pick = tools if dated_all else used + random.Random(7).sample(rest, min(80, len(rest)))
    with cf.ThreadPoolExecutor(5) as ex:
        for t, d in zip(pick, ex.map(lambda t: safe(made_on, t["tool"]), pick)):
            t["made"] = d
    out = summary(topic, words, tools, dt.date.today(), dated_all)
    if not dated_all and out["newcomers"]["share"] is not None:
        # the used ones were all dated, the unused ones sampled: weigh the sample back up
        low = [t for t in pick if t["monthly"] < 5 and t.get("made")]
        rec = lambda t: 1 <= (dt.date.today() - dt.date.fromisoformat(t["made"])).days / 30.4 < 6
        hits = sum(rec(t) for t in used if t.get("made"))
        others = sum(rec(t) for t in low) / max(1, len(low)) * len(rest)
        out["newcomers"].update(share=round(hits / (hits + others), 3) if hits + others else None,
                                made_1_to_6_months_ago=round(hits + others), with_5_users=hits)
    out["pages_not_read"] = unread
    out["left_out"] = sorted(left_out)
    os.makedirs(os.path.join(folder, "ideas"), exist_ok=True)
    with open(os.path.join(folder, "ideas", slugify(topic) + ".json"), "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    return out


def safe(fn, *args):
    try:
        return fn(*args)
    except Exception:
        return None


def show(o):
    n = o["newcomers"]
    print(f"{o['topic']}: {o['tools']} tools, {o['used']} have 5 or more users a month. Best one: {o['best_monthly_users']} a month.")
    if n["made_1_to_6_months_ago"]:
        about = "" if n["every_date_read"] else "about "
        print(f"Made 1 to 6 months ago: {about}{n['made_1_to_6_months_ago']}. Of those, {n['with_5_users']} have 5 or more users a month ({n['share']:.0%}).")
    else:
        print("Nothing made 1 to 6 months ago, or no dates could be read.")
    if o["made_this_month"] >= 10:
        print(f"A rush is on: {o['made_this_month']} were made in the last month.")
    if o["median_price_per_1000"]:
        print(f"Middle price: ${o['median_price_per_1000']:.2f} for 1,000 results.")
    if o["crowded_areas"]:
        print("Crowded area on Apify, new tools are hidden from its search until they have users: " + ", ".join(o["crowded_areas"]))
    if o.get("pages_not_read"):
        print(f"{o['pages_not_read']} pages could not be read, so the count is a minimum.")
    for t in o["top"]:
        print(f"  {t['monthly']:>5} a month  {t['title'] or t['tool']}  |  {t['price'][:45]}  |  {t['url']}")
    print("Read the titles. One that isn't about this topic? Run again with --skip maker/tool.")


def gap(a):
    """Search every page of a topic for the words of the job yours would do."""
    path = os.path.join(a.dir, "ideas", slugify(a.topic) + ".json")
    if not os.path.exists(path):
        fail(f"run look for \"{a.topic}\" first")
    seen = json.load(open(path))
    words = [w.strip().lower() for w in a.words.split(",") if w.strip()]
    short = [w for w in words if len(w) < 3]
    if short or not words:
        fail(f"{', '.join(short) or 'nothing'} is too short to search for. A comma splits words, so write 41,700 as 41700.")
    names = [t["tool"] for t in seen["all"]]
    with cf.ThreadPoolExecutor(5) as ex:
        pages = list(ex.map(lambda n: safe(get, f"{SITE}/{n}.md"), names))
    hits = []
    for t, text in zip(seen["all"], pages):
        own = (text or "").split("# README", 1)[-1].split("\n# API", 1)[0].lower()
        found = [w for w in words if w in own or w in (t["title"] or "").lower()]
        if found:
            hits.append({"tool": t["tool"], "monthly": t["monthly"], "says": found})
    seen["gap"] = {"words": words, "read": sum(bool(p) for p in pages), "mention_it": len(hits), "tools": hits[:15]}
    with open(path, "w") as f:
        json.dump(seen, f, indent=1, ensure_ascii=False)
    print(f"{len(hits)} of {seen['gap']['read']} tools have one of these words on their page: {', '.join(words)}.")
    for h in hits[:15]:
        print(f"  {h['monthly']:>5} a month  {SITE}/{h['tool']}  says: {', '.join(h['says'])}")
    print("Open these and read if they really do it. Nobody? Then that's your difference." if hits else "Nobody says it. Try two other words for the same thing before you believe that.")


# ---------------------------------------------------------------- what agents find

STORE_SEARCH = "https://mcp.apify.com/?tools=search-actors,fetch-actor-details"


def ask_store(method, params, n, session=None):
    head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "User-Agent": "make-agents-pay (free skill)"}
    if session:
        head["Mcp-Session-Id"] = session
    body = {"jsonrpc": "2.0", "method": method, "params": params}
    if n:
        body["id"] = n
    with urllib.request.urlopen(urllib.request.Request(STORE_SEARCH, json.dumps(body).encode(), head), timeout=40) as r:
        text = r.read().decode("utf-8", "replace")
        data = re.findall(r"(?m)^data: (.*)$", text)
        return (json.loads(data[-1] if data else text) if (data or text.strip()) else {}), r.headers.get("Mcp-Session-Id") or session


def open_store():
    _, s = ask_store("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "make-agents-pay", "version": "1"}}, 1)
    ask_store("notifications/initialized", {}, None, s)
    return s


def cards(result):
    """The tools in one answer of the store's search."""
    got = result.get("result") or {}
    if got.get("isError"):
        raise RuntimeError(" ".join(c.get("text", "") for c in got.get("content", []))[:200])
    for c in got.get("content", []):
        try:
            return json.loads(c.get("text", "")).get("actors") or []
        except ValueError:
            continue
    return []


def used(a):
    words = [w.strip() for w in a.words.split(",") if w.strip()]
    try:
        s = open_store()
        with cf.ThreadPoolExecutor(4) as ex:
            answers = list(ex.map(lambda p: cards(ask_store("tools/call", {"name": "search-actors", "arguments": {"keywords": p[1], "limit": 10}}, p[0], s)[0]), enumerate(words, 2)))
    except Exception as e:
        fail(f"can't search Apify as an agent ({e}). In Claude Code on the web, allow mcp.apify.com in the environment's network settings.")
    best = {}
    for word, found in zip(words, answers):
        for t in found:
            stats = t.get("stats") or {}
            row = best.setdefault(t["fullName"], {"tool": t["fullName"], "title": t["title"], "monthly": stats.get("monthlyUsers") or 0,
                                                  "says": (t.get("description") or "")[:200], "url": t["url"], "found_with": []})
            row["found_with"].append(word)
    rows = sorted(best.values(), key=lambda r: -r["monthly"])
    if not rows:
        fail("nothing came back. Use simpler words, one or two each.")
    print(f"{len(rows)} tools, most used first. Users a month:\n")
    for r in rows[:a.top]:
        print(f"{r['monthly']:>6}  {r['title'][:70]}  |  {r['url']}\n        {r['says'][:150]}")
    os.makedirs(a.dir, exist_ok=True)
    with open(os.path.join(a.dir, "used.json"), "w") as f:
        json.dump({"read_on": dt.date.today().isoformat(), "words": words, "tools": rows}, f, indent=1, ensure_ascii=False)
    print(f"\nSaved to {a.dir}/used.json. Apify counts users, not payments, and doesn't say which are agents.")


# ---------------------------------------------------------------- score

QUESTIONS = ["Used now", "Newcomers get in", "Room left", "Paid for elsewhere", "Allowed to use", "Changes often"]


def rushed(seen, part=.25):
    return seen["made_this_month"] >= 20 and seen["made_this_month"] > seen["tools"] * part


def points(idea, seen):
    """Six answers, 0 to 2 points each. Returns (points, reasons, drops)."""
    drops, why = [], []
    best = seen["best_monthly_users"]
    p1 = 2 if best >= 20 else 1 if best >= 5 else 0
    why.append(f"the best tool has {best} users a month")
    if p1 == 0:
        drops.append("nobody uses the tools that already do this")
    n = seen["newcomers"]
    s, few = n["share"], n["made_1_to_6_months_ago"]
    p2 = 0 if s is None else 2 if s > .10 else 1 if s >= .05 else 0
    if p2 == 2 and n["with_5_users"] < 2:
        p2 = 1  # one lucky tool is not a pattern
    why.append("no dates could be read" if s is None else f"{n['with_5_users']} of {few} tools made 1 to 6 months ago have users")
    p3 = 2 if seen["tools"] <= 40 else 1 if seen["tools"] <= 150 else 0
    rush = rushed(seen)
    p3 = max(0, p3 - 1) if rush else p3
    why.append(f"{seen['tools']} tools do this" + (f", {seen['made_this_month']} of them made in the last month" if rush else ""))

    def told(key, scale, own=False):
        got = idea.get(key) or {}
        answer, link = str(got.get("answer", "")).lower(), str(got.get("link", ""))
        if answer not in scale:
            fail(f"{idea['topic']}: \"{key}\" needs an answer, one of: {', '.join(scale)}")
        ok = link.startswith("http") or own and bool(got.get("why"))
        return (scale[answer] if ok else 0), (got.get("why") or answer) + ("" if ok else " (no link, no points)"), answer
    p4, w4, _ = told("paid_elsewhere", {"yes": 2, "some": 1, "nothing found": 0})
    free = idea.get("free_elsewhere") or {}
    if str(free.get("answer", "")).lower() not in ("yes", "no"):
        fail(f"{idea['topic']}: \"free_elsewhere\" needs yes or no. Does a website already do this whole job for free?")
    if free["answer"].lower() == "yes":
        p4, w4 = max(0, p4 - 1), w4 + f". One point off: it's free at {free.get('link') or 'another site'}"
    p5, w5, a5 = told("allowed", {"yes": 2, "not clear": 1, "no": 0})
    p6, w6, _ = told("changes", {"daily": 2, "weekly": 2, "monthly": 1, "yearly": 0, "never": 0}, str(idea.get("own_data", "")).lower() == "yes")
    if a5 == "no":
        drops.append("the source doesn't allow it")
    return [p1, p2, p3, p4, p5, p6], why + [w4, w5, w6], drops


def verdict(idea, seen):
    same = str(idea.get("same_job", "")).lower()
    if same not in ("yes", "no"):
        fail(f"{idea['topic']}: \"same_job\" needs yes or no. Do the tools with 5 or more users a month do the job yours would do?")
    p, why, drops = points(idea, seen)
    total = sum(p)
    if total < 6 and not drops:
        drops.append(f"{total} points, it needs 6 for a small bet and 8 to build")
    settle = []
    if not drops:
        if str(idea["allowed"].get("answer", "")).lower() == "not clear" or p[4] < 2:
            settle.append("find the licence or the terms that allow selling this, before any code")
        if same == "no":
            settle.append("score the exact job. The used tools here do another one, so run look with words for yours and score that")
        if not idea.get("different"):
            settle.append("write the one line that says what yours does and the top three don't")
        else:
            g = seen.get("gap")
            if not g:
                settle.append("check that nobody does it yet: idea.py gap with two or three words for what makes yours different")
            elif g["mention_it"] > max(2, g["read"] * .1):
                settle.append(f"{g['mention_it']} of {g['read']} tools already talk about \"{', '.join(g['words'])}\". Read them, then pick another difference or narrower words")
        if rushed(seen, .5) and not idea.get("first_user"):
            settle.append(f"find one person who says they'd use it. {seen['made_this_month']} of {seen['tools']} tools were made in the last month, so nobody will find yours by itself")
        if not idea.get("buyers"):
            settle.append("name two people or companies who would use it")
    word = "DON'T BUILD" if drops else "NOT YET" if settle else "BUILD" if total >= 8 and p[1] else "SMALL BET"
    notes = []
    if word == "SMALL BET":
        weak = [q.lower() for q, x in zip(QUESTIONS, p) if x == 0]
        notes.append("People use tools like this, but something is against it" + (": " + ", ".join(weak) if weak else "") +
                     ". Build the smallest version, give it 30 days, and close it if nobody uses it.")
    less = json.loads(json.dumps(seen))
    hits, few = less["newcomers"]["with_5_users"], less["newcomers"]["made_1_to_6_months_ago"]
    if not drops and hits:
        less["newcomers"].update(with_5_users=hits - 1, share=(hits - 1) / few)
        fewer = sum(points(idea, less)[0])
        if fewer < 6 or fewer < 8 <= total:
            notes.append(f"Close call: with one used tool fewer, this {'drops' if fewer < 6 else 'is only a small bet'}. Tell them.")
    if seen["crowded_areas"]:
        notes.append("Apify hides new tools in this area from its search until they have users. You bring the first ones.")
    if 10 <= seen["made_this_month"]:
        notes.append(f"{seen['made_this_month']} tools like this were made in the last month.")
    return {"topic": idea["topic"], "verdict": word, "points": total, "each": p, "why": why, "drops": drops, "settle": settle,
            "notes": notes, "buyers": idea.get("buyers") or [], "different": idea.get("different") or "",
            "one_line": idea.get("one_line") or ""}


def score(a):
    path = os.path.join(a.dir, "ideas.json")
    if not os.path.exists(path):
        fail(f"{path} is missing. references/find-the-idea.md shows what goes in it.")
    ideas = json.load(open(path))
    results = []
    for idea in ideas:
        seen = os.path.join(a.dir, "ideas", slugify(idea["topic"]) + ".json")
        if not os.path.exists(seen):
            fail(f"run look for \"{idea['topic']}\" first")
        results.append(verdict(idea, json.load(open(seen))))
    order = {"BUILD": 0, "SMALL BET": 1, "NOT YET": 2, "DON'T BUILD": 3}
    results.sort(key=lambda r: (order[r["verdict"]], -r["points"]))
    with open(os.path.join(a.dir, "verdict.json"), "w") as f:
        json.dump(results, f, indent=1, ensure_ascii=False)
    lines = ["# Which tool to build", "", "| Idea | Verdict | Points of 12 | " + " | ".join(QUESTIONS) + " |",
             "|---|---|---|" + "---|" * 6]
    for r in results:
        lines.append(f"| {r['topic']} | {r['verdict']} | {r['points']} | " + " | ".join(map(str, r["each"])) + " |")
    for r in results:
        lines += ["", f"## {r['topic']}: {r['verdict']}", ""]
        lines += [f"- {q}: {w} ({p} of 2)." for q, w, p in zip(QUESTIONS, r["why"], r["each"])]
        lines += [f"- Dropped because {d}." for d in r["drops"]] + [f"- First: {s}." for s in r["settle"]] + [f"- Note: {n}" for n in r["notes"]]
    text = "\n".join(lines) + "\n"
    with open(os.path.join(a.dir, "verdict.md"), "w") as f:
        f.write(text)
    print(text)
    if results and results[0]["verdict"] == "DON'T BUILD":
        print("Nothing passed. Say so, and look at another trade or country. Don't lower the bar.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("used")
    u.add_argument("--words", required=True, help="comma list, what an agent would search for in this trade")
    u.add_argument("--top", type=int, default=25)
    u.add_argument("--dir", default="my-tool")
    l = sub.add_parser("look")
    l.add_argument("--topic", required=True)
    l.add_argument("--words", required=True, help="comma list, matched inside the tool's address")
    l.add_argument("--skip", help="comma list of maker/tool to leave out")
    l.add_argument("--titles", action="store_true", help="print every title, to find strays")
    l.add_argument("--max", type=int, default=450)
    l.add_argument("--dir", default="my-tool")
    c = sub.add_parser("scan")
    c.add_argument("--file", required=True)
    c.add_argument("--max", type=int, default=450)
    c.add_argument("--dir", default="my-tool")
    g = sub.add_parser("gap")
    g.add_argument("--topic", required=True)
    g.add_argument("--words", required=True)
    g.add_argument("--dir", default="my-tool")
    s = sub.add_parser("score")
    s.add_argument("--dir", default="my-tool")
    a = p.parse_args()
    {"used": used, "look": look, "scan": scan, "gap": gap, "score": score}[a.cmd](a)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:  # someone cut the output short with head
        os._exit(0)

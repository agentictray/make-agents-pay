#!/usr/bin/env python3
"""Put everything on one page, and write the values to paste into Apify.

  report.py --dir my-tool      writes my-tool/report.html and my-tool/paste-this.md

Works at any point: parts that aren't done yet say so. Python 3.9+.
"""
import argparse, html, json, os, sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from price import money  # noqa: E402

CSS = """*{box-sizing:border-box;margin:0}:root{color-scheme:light}body{background:#e6cfba linear-gradient(180deg,#344b9e 150px,#8f94bd 620px,#e6cfba 1100px) no-repeat;color:#14161f;font:17px/1.5 "SF Pro Text",-apple-system,BlinkMacSystemFont,Inter,"Segoe UI",sans-serif;padding:0 16px;-webkit-font-smoothing:antialiased}
h1,h2{font-family:"SF Pro Display",-apple-system,BlinkMacSystemFont,Inter,"Segoe UI",sans-serif;letter-spacing:-.015em}h1{font-size:44px;line-height:1.1}h2{font-size:26px;line-height:1.2;margin-bottom:12px}
main{background:#fff;position:relative;max-width:1060px;margin:136px auto 64px;padding:48px 52px}.bot{position:absolute;left:36px;top:-94px;width:104px;height:104px;transform:rotate(-4deg)}
section{padding:30px 0;border-top:1px solid #dfe2ee;overflow-x:auto}section:first-of-type{border:0;padding-top:0}.lead{font-size:20px;margin-top:10px;max-width:44em}
table{width:100%;border-collapse:collapse}td,th{border-top:1px solid #e4e6ee;padding:10px 14px 10px 0;text-align:left;vertical-align:top}tr:first-child>*{border:0}th{font-weight:400}.n{text-align:right;padding-right:0;white-space:nowrap;font-variant-numeric:tabular-nums}
.row{display:grid;grid-template-columns:minmax(0,300px) 1fr 74px;gap:16px;align-items:center;padding:7px 0}.bar{height:26px;background:#c9cee0;min-width:3px}.bar.us{background:#12a594}.us{font-weight:600}.ok{color:#0b7a4b;font-weight:600}.no{color:#b3261e;font-weight:600}
dl{display:grid;grid-template-columns:minmax(120px,230px) 1fr;gap:8px 20px}dd{margin:0;overflow-wrap:anywhere}dt{font-weight:600}ol{padding-left:22px}li{margin:6px 0}a{color:#2b3ae6}
.ideas td:nth-child(2){white-space:nowrap;padding-right:18px}
@media(max-width:640px){body{padding:0 10px}main{margin-top:108px;padding:30px 20px}.bot{left:16px;top:-75px;width:84px;height:84px}h1{font-size:33px}.row{grid-template-columns:minmax(0,130px) 1fr 58px;gap:10px}dl{grid-template-columns:1fr;gap:2px}dd{margin-bottom:10px}.order tr{display:grid;grid-template-columns:1fr auto;gap:0 12px;padding:10px 0;border-top:1px solid #e3e6ef}.order tr:first-child{border:0}.order td,.order th{border:0;padding:0}.order td:nth-child(1){font-weight:600}.order td:nth-child(3){grid-column:1/-1}.order th:nth-child(3){display:none}.ideas tr{display:grid;grid-template-columns:1fr auto;gap:2px 12px;padding:12px 0;border-top:1px solid #e3e6ef}.ideas tr:first-child{border:0}.ideas td{border:0;padding:0}.ideas td:nth-child(1){order:1;font-weight:600}.ideas td:nth-child(4){order:2}.ideas td:nth-child(2){order:3;grid-column:1/-1}.ideas td:nth-child(3){order:4;grid-column:1/-1}.money td,.money th{padding-left:10px}.money td:first-child{padding-left:0}}
@media print{body{background:#fff}.bot{display:none}main{margin:0;padding:0}}"""
BOT = """<svg class=bot viewBox="0 0 18 18" aria-hidden=true><defs><linearGradient id=g x1=".2" x2=".75" y2="1"><stop stop-color="#ffc6a6"/><stop offset=".52" stop-color="#ff8b5e"/><stop offset="1" stop-color="#d4542b"/></linearGradient></defs><path fill="url(#g)" d="M2.6 6.6h12.8v8.3a1.9 1.9 0 0 1-1.9 1.9h-9a1.9 1.9 0 0 1-1.9-1.9Z"/><path fill="#fff" d="M3 1.6h12l1.7 4.1a2 2 0 0 1-3.85.9 2 2 0 0 1-3.85 0 2 2 0 0 1-3.85 0 2 2 0 0 1-3.85-.9Z"/><path fill="#d4542b" d="M5.4 1.6h2.4L7.3 7.9A2 2 0 0 1 5.15 6.6Zm4.8 0h2.4l.25 5A2 2 0 0 1 10.7 7.9Z"/><g fill="#15131c"><circle cx="6.5" cy="11.6" r="1.25"/><circle cx="11.5" cy="11.6" r="1.25"/></g></svg>"""


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


e = lambda x: html.escape(str(x))


def plain(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    if v in (None, "", []):
        return "nothing"
    return ", ".join(map(plain, v)) if isinstance(v, list) else str(v)


def bars(rows, top):
    return "".join(f"<div class='row{' us' if us else ''}'><span>{e(name)}</span><div class='bar{' us' if us else ''}' style='width:{max(.5, 100 * k / max(top, 1)):.1f}%'></div><span class=n>{k}</span></div>" for name, k, us in rows)


def page(d):
    actor = load(f"{d}/tool/.actor/actor.json") or {}
    ideas, test, price = load(f"{d}/verdict.json") or [], load(f"{d}/test-report.json"), load(f"{d}/price.json")
    words, users = load(f"{d}/pick-result.json"), load(f"{d}/pick-result-users.json")
    checks = (test or {}).get("files", []) + (test or {}).get("runs", [])
    good = sum(c["ok"] for c in checks)
    built = [i for i in ideas if i["verdict"] in ("BUILD", "SMALL BET")]
    title = actor.get("title") or (built[0]["topic"] if built else "Nothing to build yet")
    out = [f"<section><h1>{e(title)}</h1><p class=lead>{e(actor.get('description') or 'None of the ideas passed. That just saved you a few weeks.')}</p></section>"]
    topic = (load(f"{d}/requests.json") or {}).get("topic")
    mine = next((i for i in ideas if i["topic"] == topic), ideas[0] if ideas else None)
    stop = mine if actor and mine and mine["verdict"] not in ("BUILD", "SMALL BET") else None
    if stop:
        why = (stop["drops"] or stop["settle"]) if stop["topic"] == topic else ["none of the ideas passed"]
        out.append(f"<section><h2>It works, but it’s practice. Don’t publish it yet</h2><p>{'<br>'.join(e(w[0].upper() + w[1:]) + '.' for w in why)}</p></section>")
    if actor and mine and mine["verdict"] == "SMALL BET":
        out.append(f"<section><h2>This one is a small bet</h2><p>{e(mine['notes'][0])}</p></section>")
    if ideas:
        rows = "".join(f"<tr><td>{e(i['topic'])}<td><span class={'ok' if i['verdict'] in ('BUILD', 'SMALL BET') else 'no'}>{e({'BUILD': 'Build it', 'SMALL BET': 'Small bet', 'NOT YET': 'Not yet'}.get(i['verdict'], 'Don’t build it'))}</span>"
                       f"<td>{'<br>'.join(e(w[0].upper() + w[1:]) + '.' for w in i['drops'] or i['settle'] or i['why'][:2])}<td class=n>{i['points']} of 12" for i in ideas)
        out.append(f"<section><h2>Which idea is worth building</h2><table class=ideas>{rows}</table></section>")
    if test and test.get("measured", {}).get("sample"):
        names = ((load(f"{d}/tool/.actor/dataset_schema.json") or {}).get("fields") or {}).get("properties", {})
        rows = test["measured"]["sample"]
        row = rows[0]
        texts = [k for k, v in row.items() if isinstance(v, str) and v and not v.startswith("http") and any(r.get(k) != v for r in rows)]
        heads = {k: names.get(k, {}).get("title", k) for k in texts}
        if len(rows) > 2 and len(texts) > 1:
            body = "".join("<tr>" + "".join(f"<td>{e(plain(r.get(k)))}" for k in texts[:3]) for r in rows[:10])
            out.append(f"<section><h2>A real order</h2><table class=order><tr>{''.join(f'<th>{e(heads[k])}' for k in texts[:3])}{body}</table></section>")
        cells = "".join(f"<dt>{e(names.get(k, {}).get('title', k))}<dd>{e(plain(v))}" for k, v in row.items())
        out.append(f"<section><h2>What one sale gives the buyer</h2><dl>{cells}</dl></section>")
    if price:
        rows = [("The buyer pays", price["price_per_result"]), ("Apify keeps 20%", price["apify"]), ("Running it", price["running"])] + ([("Others charge you", price["outside"])] if price["outside"] else [])
        body = "<tr><th><th class=n>One result<th class=n>1,000" + "".join(f"<tr><td>{a}<td class=n>{money(b).replace('under ', '&lt;')}<td class=n>{money(b * 1000)}" for a, b in rows)
        body += f"<tr class=us><td>Left for you<td class=n>{money(price['left'])}<td class=n>{money(price['left'] * 1000)}"
        pay = f"<p>Apify’s first payout comes after about {price['results_to_first_payout']:,} paid results. People on its free plan bring you $0.</p>" if price["results_to_first_payout"] else ""
        out.append(f"<section><h2>What you keep</h2><table class=money>{body}</table>{pay}</section>")
    if actor and not words and not users:
        out.append("<section><h2>Not tested yet: do agents pick it?</h2><p>Nobody has asked an agent to choose between this tool and the others."
                   + ("" if stop else " Do that before you publish.") + "</p></section>")
    for r, head in ((words, "Which tool agents picked"), (users, "The same test, with user counts showing")):
        if r:
            rows = [("None of them" if t == "NONE" else r["titles"][t], k, t == "OURS") for t, k in sorted(r["picked"].items(), key=lambda x: -x[1])]
            rows += [(t, 0, k == "OURS") for k, t in r["titles"].items() if k not in r["picked"]]
            out.append(f"<section><h2>{head}</h2>{bars(rows, max(r['picked'].values()))}<p style='margin-top:14px'>{r['picks']} picks between five tools. {r['needed']} is what it takes to beat luck. "
                       f"On jobs it can’t do, agents wrongly picked it {r['wrongly_picked']} of {r['should_lose']} times.</p></section>")
    if actor and not price:
        out.append("<section><h2>No price yet</h2></section>")
    if actor and not checks:
        out.append("<section><h2>Not checked yet</h2><p>The tool hasn’t been run from start to finish.</p></section>")
    if checks:
        fix = "".join(f"<li>{e(c['check'])}: {e(c['fix'])}" for c in checks if not c["ok"])
        out.append(f"<section><h2>{good} of {len(checks)} checks passed</h2>" + (f"<ol>{fix}</ol>" if fix else "<p>It gives results, stops at the buyer’s limit, and doesn’t charge for results when it breaks.</p>") + "</section>")
    if actor and not stop:
        out.append("<section><h2>What only you can do</h2><ol><li>Make a free Apify account and verify your ID. Agents can’t find your tool before that.<li>Add your PayPal or bank details.<li>Say yes to putting the tool on Apify, and try it there once.<li>Paste the values from paste-this.md, set the price and press Publish.<li>Send it to the first people who need it.</ol></section>")
    return f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{e(title)}</title><style>{CSS}</style><main>{BOT}{''.join(out)}</main></html>"


def paste(d):
    actor, price = load(f"{d}/tool/.actor/actor.json"), load(f"{d}/price.json")
    if not actor or not price:
        return None
    test = load(f"{d}/test-report.json") or {}
    sample = json.dumps((test.get("measured", {}).get("sample") or [{}])[0], indent=2, ensure_ascii=False)
    per = money(price["price_per_result"])
    return f"""# Paste this into Apify

Apify Console > Development > My Actors > your tool > Publishing

**Display information**
- Name: {actor['title']}
- Description: {actor['description']}
- Logo: your own picture. Not the logo of the website the data comes from.

**Monetization > Set up monetization**
- Pricing: one price for everyone
- Primary event: apify-default-dataset-item
- Name of that event: Result
- Its description: One row added to your results, whatever it says. No row, no charge for results.
- Its price: {per}
- Actor start: leave it at $0.00005
- Additional events: none. A second one would charge people twice.
- Platform costs: leave it on you, the price already covers it

**Sample output**
```json
{sample}
```

**Actor permissions**
- Limited permissions. It's the default, check that it says so.

Then press **Publish on Store**, and open https://apify.com/YOUR-NAME/{actor['name']} in a private window.
"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dir", default="my-tool")
    d = p.parse_args().dir
    if not os.path.isdir(d):
        sys.exit(f"STOP: {d} doesn't exist.")
    with open(f"{d}/report.html", "w", encoding="utf-8") as f:
        f.write(page(d))
    text = paste(d)
    if text:
        with open(f"{d}/paste-this.md", "w", encoding="utf-8") as f:
            f.write(text)
    print(f"{d}/report.html" + (f" and {d}/paste-this.md" if text else ". No paste-this.md yet: it needs the tool and the price."))


if __name__ == "__main__":
    main()

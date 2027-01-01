#!/usr/bin/env python3
"""What is left for you at a price, from a measured run.

  price.py --price 0.01 --dir my-tool
  price.py --price 0.01 --dir my-tool --outside-cost 0.002     you pay someone else for each result, for example an AI model

Writes my-tool/price.json and price.md. Python 3.9+.
"""
import argparse, glob, json, math, os, sys

APIFY_CUT = .20       # https://docs.apify.com/actors/monetize/pay-per-event
GB_HOUR = .20         # Free and Starter plan, https://apify.com/pricing
CLOUD_FACTOR = 4      # a small cloud machine has a fraction of your computer's speed; our cautious guess, replaced by --cloud-cost
FIRST_PAYOUT = 20     # PayPal, https://docs.apify.com/actors/monetize/monthly-payouts


def money(x):
    if x >= 1:
        return f"${x:,.2f}"
    if 0 < x < .00001:
        return "under $0.00001"
    text = f"{x:.5f}".rstrip("0")
    return "$" + text + "0" * max(0, 2 - len(text.split(".")[1]))


def work_out(price, rows, seconds, memory_mb, outside=0.0, cloud_cost=None):
    run_cost = cloud_cost if cloud_cost is not None else memory_mb / 1024 * seconds * CLOUD_FACTOR / 3600 * GB_HOUR
    running = run_cost / max(rows, 1)
    apify = price * APIFY_CUT
    left = price - apify - running - outside
    return {"price_per_result": price, "apify": round(apify, 6), "running": round(running, 7), "outside": outside, "left": round(left, 6),
            "share_left": round(left / price, 3), "results_to_first_payout": math.ceil(FIRST_PAYOUT / left) if left > 0 else None,
            "rows_measured": rows, "measured_in_the_cloud": cloud_cost is not None, "ok": left / price >= .5}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--price", type=float, required=True, help="dollars for one result")
    p.add_argument("--dir", default="my-tool")
    p.add_argument("--outside-cost", type=float, default=0.0, help="what you pay others for one result")
    p.add_argument("--cloud-cost", type=float, help="what one big order really cost on Apify, from the run's page")
    a = p.parse_args()
    if a.price <= 0:
        sys.exit("STOP: the price has to be above 0.")
    path = f"{a.dir}/test-report.json"
    if not os.path.exists(path):
        sys.exit("STOP: run check_tool.py first. The price starts from a measured run, not a guess.")
    m = json.load(open(path)).get("measured") or {}
    if not m.get("full_rows"):
        sys.exit("STOP: the big order gave no results, so there's nothing to price.")
    memory = json.load(open(f"{a.dir}/tool/.actor/actor.json")).get("maxMemoryMbytes") or 1024
    r = work_out(a.price, m["full_rows"], m["full_seconds"], memory, a.outside_cost, a.cloud_cost)
    asked = f"{a.dir}/requests.json"
    built = [json.load(open(asked))["topic"]] if os.path.exists(asked) else []
    built = built or [v["topic"] for v in (json.load(open(f"{a.dir}/verdict.json")) if os.path.exists(f"{a.dir}/verdict.json") else []) if v["verdict"] in ("BUILD", "SMALL BET")]
    others = []
    for f in sorted(glob.glob(f"{a.dir}/ideas/*.json")):
        o = json.load(open(f))
        if o.get("median_price_per_1000") and (not built or o["topic"] == built[0]):
            others.append((o["topic"], o["median_price_per_1000"] / 1000))
    r["others"] = [{"topic": t, "middle_price": round(x, 6)} for t, x in others]
    json.dump(r, open(f"{a.dir}/price.json", "w"), indent=1)
    lines = [f"# {money(a.price)} for each result", "", "| | One result | 1,000 results |", "|---|---|---|"]
    for name, x in (("The buyer pays", a.price), ("Apify keeps", r["apify"]), ("Running it costs about", r["running"])):
        lines.append(f"| {name} | {money(x)} | {money(x * 1000)} |")
    if a.outside_cost:
        lines.append(f"| Others charge you | {money(a.outside_cost)} | {money(a.outside_cost * 1000)} |")
    lines.append(f"| **Left for you** | **{money(max(0, r['left']))}** | **{money(max(0, r['left'] * 1000))}** |")
    lines += ["", f"{'OK' if r['ok'] else 'TOO LOW'}: you keep {r['share_left']:.0%} of the price." + ("" if r["ok"] else " Under half. Raise the price or make it cheaper to run.")]
    if r["results_to_first_payout"]:
        lines.append(f"You need {r['results_to_first_payout']:,} paid results before Apify's first payout of ${FIRST_PAYOUT} by PayPal.")
    lines.append("This counts buyers on a paid Apify plan. People on the free plan bring you $0.")
    lines.append("The running cost was measured " + ("on Apify." if a.cloud_cost is not None else "on this computer and rounded up for a slower machine. Check it once the tool ran on Apify."))
    for t, x in others:
        lines.append(f"Middle price of the tools for \"{t}\": {money(x)} a result."
                     + (f" Yours is {a.price / x:.0f} times that. Right only if one result does more work than one of theirs." if a.price > 4 * x else ""))
    text = "\n".join(lines) + "\n"
    open(f"{a.dir}/price.md", "w").write(text)
    print(text)
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()

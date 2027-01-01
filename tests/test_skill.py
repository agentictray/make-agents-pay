"""python3 -m unittest discover tests        no internet, no account"""
import json, os, re, subprocess, sys, tempfile, unittest, warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "make-agents-pay")
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import check_tool, idea, pick, report  # noqa: E402

LINK = "https://example.org/page"
warnings.simplefilter("ignore", ResourceWarning)


def seen(**k):
    o = {"topic": "T", "tools": 20, "best_monthly_users": 30, "made_this_month": 2, "crowded_areas": [],
         "newcomers": {"made_1_to_6_months_ago": 10, "with_5_users": 3, "share": .3}, "gap": {"words": ["x"], "read": 20, "mention_it": 0}}
    o.update(k)
    return o


def plan(**k):
    o = {"topic": "T", "buyers": ["Shops"], "different": "Checks a list.", "same_job": "yes", "free_elsewhere": {"answer": "no"},
         "paid_elsewhere": {"answer": "yes", "link": LINK}, "allowed": {"answer": "yes", "link": LINK}, "changes": {"answer": "daily", "link": LINK}}
    o.update(k)
    return o


class Ideas(unittest.TestCase):
    def says(self, p=None, **s):
        return idea.verdict(p or plan(), seen(**s))

    def test_good_idea_passes(self):
        self.assertEqual(self.says()["verdict"], "BUILD")

    def test_nobody_uses_it(self):
        self.assertEqual(self.says(best_monthly_users=3)["verdict"], "DON'T BUILD")

    def test_used_for_another_job_waits(self):
        r = self.says(plan(same_job="no"))
        self.assertEqual(r["verdict"], "NOT YET")
        self.assertIn("exact job", r["settle"][0])

    def test_small_bet(self):
        low = dict(tools=160, newcomers={"made_1_to_6_months_ago": 60, "with_5_users": 1, "share": .02})
        r = self.says(plan(paid_elsewhere={"answer": "some", "link": LINK}), **low)
        self.assertEqual((r["points"], r["verdict"]), (7, "SMALL BET"))
        self.assertIn("30 days", r["notes"][0])
        r = self.says(plan(paid_elsewhere={"answer": "nothing found"}, changes={"answer": "never"}), **low)
        self.assertEqual(r["verdict"], "DON'T BUILD")

    def test_store_search_is_read(self):
        text = json.dumps({"actors": [{"fullName": "a/b"}]})
        self.assertEqual(idea.cards({"result": {"content": [{"text": text}]}})[0]["fullName"], "a/b")
        with self.assertRaises(RuntimeError):
            idea.cards({"result": {"isError": True, "content": [{"text": "bad limit"}]}})

    def test_no_newcomer_gets_in(self):
        r = self.says(newcomers={"made_1_to_6_months_ago": 90, "with_5_users": 0, "share": 0})
        self.assertEqual((r["points"], r["verdict"]), (10, "SMALL BET"))

    def test_own_files_need_no_link_for_changes(self):
        mine = {"answer": "weekly", "why": "a shop adds products"}
        self.assertEqual(self.says(plan(own_data="yes", changes=mine))["each"][5], 2)
        self.assertEqual(self.says(plan(changes=mine))["each"][5], 0)

    def test_forbidden_source_always_drops(self):
        self.assertEqual(self.says(plan(allowed={"answer": "no", "link": LINK}))["verdict"], "DON'T BUILD")

    def test_no_link_no_points(self):
        r = self.says(plan(paid_elsewhere={"answer": "yes", "link": ""}))
        self.assertEqual(r["each"][3], 0)

    def test_free_site_costs_a_point(self):
        r = self.says(plan(free_elsewhere={"answer": "yes", "link": LINK}))
        self.assertEqual(r["each"][3], 1)

    def test_unclear_terms_wait(self):
        self.assertEqual(self.says(plan(allowed={"answer": "not clear", "link": LINK}))["verdict"], "NOT YET")

    def test_rush_waits_for_a_first_user(self):
        rush = dict(tools=100, made_this_month=60)
        self.assertEqual(self.says(**rush)["verdict"], "NOT YET")
        self.assertEqual(self.says(plan(first_user="Ana, by email"), **rush)["verdict"], "BUILD")

    def test_others_do_it_already(self):
        self.assertEqual(self.says(gap={"words": ["x"], "read": 20, "mention_it": 9})["verdict"], "NOT YET")
        s = seen()
        del s["gap"]
        self.assertEqual(idea.verdict(plan(), s)["verdict"], "NOT YET")

    def test_close_call_is_said(self):
        tight = dict(tools=160, newcomers={"made_1_to_6_months_ago": 60, "with_5_users": 3, "share": .05})
        r = self.says(plan(paid_elsewhere={"answer": "some", "link": LINK}), **tight)
        self.assertEqual(r["points"], 8)
        self.assertTrue(any("Close call" in n for n in r["notes"]))

    def test_words_match_from_the_start(self):
        old, idea.all_tools = idea.all_tools, lambda: ["a/naukri-jobs", "a/uk-ukri-grants"]
        get, idea.get = idea.get, lambda url, tries=3: "# T (`x`)\n\nSays.\n\n**Stats:** 9 total users, 6 monthly users\n"
        try:
            with tempfile.TemporaryDirectory() as d:
                out = idea.read_topic("T", "ukri", None, 450, d)
                self.assertEqual([t["tool"] for t in out["all"]], ["a/uk-ukri-grants"])
                idea.read_topic("T", "ukri", "a/uk-ukri-grants", 450, d)
                self.assertEqual(idea.read_topic("T", "ukri", None, 450, d)["tools"], 0)  # strays stay out
        finally:
            idea.all_tools, idea.get = old, get


class Picks(unittest.TestCase):
    def test_luck(self):
        self.assertEqual((pick.bar(25), pick.bar(50)), (9, 16))

    def test_count(self):
        order = ["OURS", "a", "b", "c", "d"]
        key = {"sheets": {"s": [{"job": "1", "should_lose": False, "order": order}, {"job": "2", "should_lose": True, "order": order}]}}
        r = pick.count(key, {"s": "1: A | yes\n2: B | no"})
        self.assertEqual((r["wins"], r["picks"], r["wrongly_picked"]), (1, 1, 0))
        with self.assertRaises(ValueError):
            pick.count(key, {"s": "1: A | yes"})


class Price(unittest.TestCase):
    def go(self, *extra):
        with tempfile.TemporaryDirectory() as d:
            json.dump({"measured": {"full_rows": 100, "full_seconds": 5, "memory_mb": 100}}, open(f"{d}/test-report.json", "w"))
            os.makedirs(f"{d}/tool/.actor")
            json.dump({"maxMemoryMbytes": 512}, open(f"{d}/tool/.actor/actor.json", "w"))
            p = subprocess.run([sys.executable, os.path.join(SKILL, "scripts", "price.py"), "--dir", d, *extra], capture_output=True, text=True)
            return p.returncode, json.load(open(f"{d}/price.json")) if os.path.exists(f"{d}/price.json") else {}

    def test_cent(self):
        code, r = self.go("--price", "0.01")
        self.assertEqual((code, r["apify"]), (0, .002))

    def test_too_expensive_to_run(self):
        code, r = self.go("--price", "0.01", "--outside-cost", "0.006")
        self.assertNotEqual(code, 0)


class Report(unittest.TestCase):
    def test_plain_words(self):
        self.assertEqual([report.plain(x) for x in (True, None, [], ["a", 1], 0)], ["yes", "nothing", "nothing", "a, 1", "0"])

    def test_untested_tool_says_so(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(f"{d}/tool/.actor")
            json.dump({"title": "T", "description": "D"}, open(f"{d}/tool/.actor/actor.json", "w"))
            page = report.page(d)
            self.assertIn("Not tested yet", page)
            self.assertIn("Not checked yet", page)


class Files(unittest.TestCase):
    def test_cut_list_is_caught(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(f"{d}/.actor")
            json.dump({"properties": {"maxResults": {"type": "integer", "default": 20}}}, open(f"{d}/.actor/input_schema.json", "w"))
            json.dump({"full": {"names": ["a"] * 200}}, open(f"{d}/tests.json", "w"))
            row = next(c for c in check_tool.files(d, d) if c["check"].startswith("A long list"))
            self.assertFalse(row["ok"])

    def test_links_in_the_skill_work(self):
        text = open(f"{SKILL}/SKILL.md").read()
        for path in re.findall(r"\]\(((?:references|scripts|assets)/[^)]+)\)", text):
            self.assertTrue(os.path.exists(f"{SKILL}/{path}"), path)
        self.assertLess(len(re.search(r"(?m)^description: (.*)$", text)[1]), 1024)
        self.assertNotIn(": ", re.search(r"(?m)^description: (.*)$", text)[1])  # the installer can't read it

    def test_json_files_open(self):
        for base, _, names in os.walk(ROOT):
            if "node_modules" in base:
                continue
            for n in names:
                if n.endswith(".json"):
                    json.load(open(os.path.join(base, n)))


if __name__ == "__main__":
    unittest.main(warnings="ignore")

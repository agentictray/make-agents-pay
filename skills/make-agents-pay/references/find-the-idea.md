# Steps 1 and 2: find the idea, then try to kill it

Contents: what to ask, what people already use, 10 jobs, scan, can you use the source, ideas.json, the verdict, sources that allow it, sites that don't.

Most tools on the Apify Store have nobody: the middle one has 1 user a month, and 95 of 100 have fewer than 10 (our count of 800 random tools, 31 December 2026). Building is the easy part. So start from what people already use and stay close to it.

## Ask once

One message, only what you don't know yet:

1. Which job or trade do you know from the inside, and in which country?
2. Is there a list or a website you, or people there, check by hand?

They gave an idea already? Skip the questions, and put that idea in the scan next to 7 others close to it. Said "you choose"? Take their country and trade from what you know about them, say which you took, and go on.

## Show what people already use

```
python3 SKILL_DIR/scripts/idea.py used --words "real estate,rent prices,property tax,mortgage,building permits" --dir my-tool
```

It takes seconds. It asks the same search that agents use, and sorts the answer by users a month. Give it 5 to 8 searches of one or two words: the things, lists and websites of their trade, not "scraper" or "best". Half of it from another trade? Leave those out and try other words once. Then search the news for a rule or a deadline that hits this trade in the next six months: a date is the best reason to buy now.

Show them the ten most used as a small table, with the users a month and the link. This is the part they came for, so show it before you judge anything.

## Turn it into 8 to 12 jobs

Go down that list. For each tool ask: what is the buyer doing with this? Then find the same job, or the one right before or after it, with data you're allowed to use. In this order:

1. **The buyer's own things.** Their website, their list, their files. Ask for the file they can export, don't read their shop with a program: Shopify and similar platforms limit or block that, even for the owner. Example: people pay for tools that read other shops' product pages. The job next to it is checking an export of 500 of their own products for missing barcodes or wrong prices.
2. **An official source behind the same need.** Registers, recalls, tenders, permits, rates, filings. Only where the list shows people use something like it: an official source nobody asks for is how most of these tools end up with no users.
3. **A website that allows it**, in its own terms.

Copying the most used tool is rarely the answer. The big ones read Instagram, TikTok, Amazon or Google Maps, those sites forbid it, and the makers took that risk.

An agent should need the tool: it has to read hundreds of things, compare a long list, or see what changed since yesterday. One web search does it? Leave it out.

Write `my-tool/topics.json`:

```json
[{"topic": "Check a shop's own product pages", "words": "product-feed,merchant-center,product-audit,feed-check"}]
```

`words` are pieces of the address a maker would choose, lowercase with hyphens. Include the source's short name ("ungm", "kvk") and the local word for it. Three to five pieces each, matched from the start of a word. Over 450 tools match? The scan lists the topic as "not read": use narrower words.

## Scan

```
python3 SKILL_DIR/scripts/idea.py scan --file my-tool/topics.json --dir my-tool
```

About 10 to 30 seconds a job. More than 6: split the file and run the parts at the same time. It reads the public page of every matching tool.

Then run `look` on the best three and read the titles. Words that caught other things? Narrow them or use `--skip`, and do it before you score, not after: the words decide the count. `--titles` prints every one. Never judge a row you haven't looked at: one tool about jobs in the US can make a UK topic look alive.

What the numbers say:

- **best under 5 users a month**: nobody wants it as a tool, however good the source. Drop.
- **newcomers with users**: the number that matters most. About 5 of 100 new tools normally get there. 2 or more, and above 10%, means the door is open.
- **over 150 tools**: you'd be one in a crowd.
- **crowded area**: since 19 November 2026 Apify hides new tools there from its search until they have users. They have to bring the first ones.
- **nobody does it at all**: a gamble, not a gap. Say that.

All of them under 5 users? Don't give up on the trade yet: go back to the list, take the next five tools, and write new jobs closer to them. Once.

Apify counts users, not payments. It doesn't show what a tool earns, or how many users are agents. Say so when you give numbers.

## Can you use the source?

For each of the best three, before any score. Open the pages, don't remember them.

| Look for | Go | Stop |
|---|---|---|
| An official download or API | Use it, and leave the website alone | |
| The licence | Public domain, CC0, CC BY, Open Government Licence, "commercial use allowed" | "Personal use", "non-commercial", "no resale" |
| The terms: search for robot, scrape, automated, resell, database | They allow it, or an open licence covers it | They forbid it |
| `/robots.txt` | Your page isn't blocked | It is |
| The page without signing in | It opens | Needs a login, a CAPTCHA or a trick |
| One real record | Facts about things and companies | It's a list of people, their phones or emails |
| Who made the list | A public body | A private company that lives from it |

- Save the exact sentence and its link. The licence page won't open? The licence line on the source's own page is enough. Can't open the page? Write "not clear", never "yes".
- Names of people, emails and phones in the data: leave those fields out.
- No licence and no ban is "not clear": an official source stays in, but find the answer before you build.
- Other tools for that site on the Store prove nothing. Their makers took that risk.
- This is a check, not legal advice. Unsure and serious about it? They ask a lawyer.

## Write ideas.json

The best three. Every answer needs a link, or it counts as zero.

```json
[{
  "topic": "French product recalls",
  "one_line": "Send product barcodes, get which ones were recalled in France and why.",
  "buyers": ["Second-hand marketplaces", "Shops that check their stock"],
  "same_job": "yes | no",
  "own_data": "yes | no",
  "different": "The others list new recalls. This one checks the buyer's own 500 barcodes.",
  "paid_elsewhere": {"answer": "yes | some | nothing found", "link": "https://...", "why": "..."},
  "free_elsewhere": {"answer": "yes | no", "link": "https://...", "why": "..."},
  "allowed": {"answer": "yes | not clear | no", "link": "https://...", "why": "the sentence from the licence"},
  "changes": {"answer": "daily | weekly | monthly | yearly | never", "link": "https://...", "why": "..."}
}]
```

- **topic** is the exact job, not the field. "Fuel prices" looks alive because of apps for drivers, while "check a haulage invoice's fuel surcharge" has one user. Score the second. Run `look` again with narrower words if you have to.
- **same_job**: open the used ones. Do they do your job, for your buyer? "no" and it stays NOT YET until you score the exact job.
- **own_data**: "yes" when the buyer sends their own file or list. Then "changes" needs no link, only a reason.
- **paid_elsewhere**: "yes" is a job ad with a budget (Upwork, Freelancer) or a product with a public price. "some" is people searching for it.
- **free_elsewhere**: a website that does this whole job for free, for a whole list, costs a point. Search for one.
- The link has to show what you say. A page that only mentions the topic isn't proof, and neither is a product next to yours that doesn't do this job.
- **different**: read the pages of the top three first (`https://apify.com/MAKER/TOOL.md`). A job they don't do, not "better" or "cheaper". Then let the script read all of them: `idea.py gap --topic "..." --words "barcode,gtin,ean"`, with the words another maker would use for it. Several do it already? Find another difference. Can't write the line? Leave it empty and the score will say so.
- **first_user**: add `"first_user": "who, and where they said it"` only when more than half of the tools are a month old. One real person who said they'd use it, and where they said it. Never invent one: without it the verdict stays NOT YET.
- **buyers**: real kinds of people who need it this month. They know someone by name? Even better.

```
python3 SKILL_DIR/scripts/idea.py score --dir my-tool
```

## Give the verdict

In the chat: the best idea in one sentence, the two numbers that decided it, and what could still go wrong. Then one question: build it? They said "just do it" or "choose for me" at the start? Then don't ask, build the best one that passed, a small bet included.

- **BUILD**: 8 points or more, and new tools do get users there. Go to step 3.
- **SMALL BET**: 6 or 7 points, or more with no new tool getting in. People use tools like it and the source is allowed, but something is against it, and the verdict says what. Building takes an hour and listing is free, so it can be worth trying. Say it's a bet, build the smallest version, and close it after 30 days without users.
- **NOT YET**: do what it lists, then score again. Can't settle it today, because a page won't open or someone has to answer? Park it, tell them what's missing, and take the next one that passes.
- **Close call** in the notes: say it. One tool more or less decided it.
- **It's outside their trade**: fine, but tell them before you build. They'll have to find its first users in a field they don't know.
- **DON'T BUILD**: all three dropped? Say it in one line with the reason. Take the next ones from the scan. After two rounds with nothing, stop and tell them: "I'd not build any of these", and name the two most used tools in their trade whose makers they could learn from. Did they say "do it all"? Then build the best one the source allows, as practice: they get to see a tool work. Say in the first line, now and at the end, that it's practice and not for sale. Never lower the bar, and never build one that dropped unless they say they want it anyway.

## Sources with an open licence, to start from

Licence read on 31 December 2026. Open it again before you build.

| Source | What | Licence |
|---|---|---|
| gov.uk registers and data files | Licences, prices, statistics | [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) unless the page says otherwise |
| [Contracts Finder](https://www.contractsfinder.service.gov.uk) | UK public contracts | Open Government Licence, named in every answer |
| [openFDA](https://open.fda.gov/terms/) | US recalls of food, drugs, devices | CC0 |
| [RappelConso](https://www.data.gouv.fr) | French product recalls | Licence Ouverte 2.0 |
| [TED](https://ted.europa.eu/en/legal-notice) | EU tenders | Reuse allowed, commercial too. 418 tools |
| [Companies House](https://developer.company-information.service.gov.uk) | UK companies | No rules on reuse. Leave the directors out |

More: data.gov, data.gov.uk, data.europa.eu, data.gouv.fr, open.canada.ca, data.gov.sg. A good licence doesn't make an idea good: scan it first.

## Sites that forbid it

Idealista, Google Maps, Instagram and LinkedIn forbid collecting their pages with a program, and the UN's tender site (UNGM) forbids commercial use. Amazon's terms do too, according to sites that quote them. Asked for one of these? Say it forbids this, and offer an official source for the same buyer.

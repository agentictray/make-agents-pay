# Step 3: build the smallest version

Contents: start, the files, the rules, tests.json, run the checks, when it breaks.

One input, one kind of result, one source. A second source only when the thing that makes yours different needs it. Everything else waits until a stranger has paid.

## Before any code

Search the news for the source and for the rules your answers depend on: "NAME change", "NAME closed", "new rules" with this month and year. An official page can stay up for weeks after its rule ended, so a tool can match it perfectly and still be wrong. Found a change? Build on the new rule, and put the date on the page.

## Start

```
cp -R SKILL_DIR/assets/tool-template my-tool/tool
```

It's a small working tool in JavaScript. Node 22.15 or newer runs it here; the person needs nothing from Apify yet.

| File | You |
|---|---|
| `src/source.js` | Rewrite it. The only code you change |
| `src/main.js` | Leave it. It checks the input, stops at the buyer's limit, retries, and never charges for nothing |
| `.actor/actor.json` | Address, title, description, memory |
| `.actor/input_schema.json` | What the buyer sends |
| `.actor/dataset_schema.json` | What the buyer gets, field by field |
| `tests.json` | Four inputs for the checks |
| `package.json` | The name. Add a package only if you can't do without it |
| `data/` | Delete it, or put your own data there |
| `README.md` | Comes in step 4 |

Look at the real source first: fetch it once, read the first rows and the odd ones. Count the rows. Then write the code for what's really there.

## Rules for source.js

- **Every row you yield is sold.** No error rows, no "nothing found" rows, no copies. A buyer sent 200 names and 30 aren't there? That answer is worth something: then "not on the list" is a real row, and the page says it costs the same.
- Use `getSource(url)` for everything you download. It waits half a second between two requests to the same website, tries three times and gives a clear message.
- Download the official file, not the pages made from it. Its address changes every day? Read it from the page or the API that links to it, every run.
- Yield the newest or best match first. Agents take the first 20.
- `checkInput` answers in plain words: what was wrong, what's allowed, an example. Agents read it and fix their own input.
- A source that changed its columns has to stop the tool with a clear error. Check that the columns you need are there.
- Fields: short everyday names, dates as 2027-01-31, numbers as numbers. Something is missing? Use null and allow it in the schema, don't drop the field.
- Every row carries the source's link and its date when there is one.
- Compare names without capitals, punctuation and "Ltd"/"Limited". A close match is never called a match: give it its own field.
- No people's names, emails or phones unless the whole point needs them, and then ask first.
- No key and no login from the buyer. No memory between runs in the first version.

## Rules for the schemas

- Take lists: 200 names in one order, not one name each.
- Needed: `required` plus `prefill`, no default. Has a sensible value: `default`, not required. Keep `maxResults`. The buyer sends a list? Then its default is the longest list you take, or 200 names come back as 20.
- Each description: what it is, the format, the limits, an example. Under 500 characters.
- `prefill` is what Apify's robot runs every day. Choose one that always finds something, in seconds.
- `fields` in dataset_schema.json is the only way an agent sees what it gets before paying. Fill every one with a real example. Show the same fields in `views`.
- Memory: 256 is enough for most. A file over 20 MB: 512 or 1024.

## tests.json

```json
{
  "example": {"barcodes": ["3250391991235"]},
  "nothing": {"barcodes": ["0000000000000"]},
  "wrong": {"barcodes": []},
  "full": {"barcodes": ["...", "50 or more"]},
  "links_ok": ["rappel.conso.gouv.fr"]
}
```

- **nothing**: fine input, no results. Your tool always gives a row for each name? Then use an input where nothing can come back, or a filter that leaves nothing.
- **full**: as big as the page promises. Add `"own_data": true` only if the tool never goes online.
- **links_ok**: the source's own websites. Everything else on the page has to stay inside Apify.

## Check it

```
python3 SKILL_DIR/scripts/check_tool.py --dir my-tool
```

The page isn't written yet, so the lines about it fail for now. Everything about the tool has to pass. Then do what no script can: take three odd rows, the ones most likely to be wrong, and compare them with the source by hand. The script can't see a wrong answer. One is wrong? Nothing else matters until it's right. The tool calculates something? Find one worked example made by somebody else, from the source or an official calculator, and get the same number. Three right rows don't show a wrong formula. People use more than one formula? The page says which one you use.

Show the person one real row in plain words and ask nothing. They'll say so if it's not worth paying for.

## When it breaks

Say what broke, what you tried and what's next, in one sentence. No error text. Three tries on the same problem, then stop and tell them, or go back to the next idea.

Apify isn't this computer: some websites block it. Official files rarely do. It gets checked when you publish, before anyone can buy.

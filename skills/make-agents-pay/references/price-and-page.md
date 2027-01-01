# Step 4: the price and the page

## Price

```
python3 SKILL_DIR/scripts/price.py --price 0.01 --dir my-tool
```

Start at 1 cent a result when each one saves somebody real work: a checked company, a finished file, an answer. A plain list with thousands of rows goes lower, near the middle price the script shows, which is often a fifth of a cent. Used and unused tools cost the same on the Store, so cheaper isn't what gets you picked.

- It fails when less than half is left after Apify's 20% and the running cost.
- You use an AI model or a paid API for each result? Put that in `--outside-cost`. You pay it for people on the free plan too.
- Once it ran on Apify, take the real cost of one big order from the run's page and run it again with `--cloud-cost`.
- Start at the real price. Going down is instant. Going up takes 14 days and a message to everyone, once you have buyers.

The price needs a test report, and the last check needs the price. So: `check_tool.py`, then `price.py`, write the page, then `check_tool.py` again.

Show the person the table, not the script.

## The page: my-tool/tool/README.md

Agents see the **title and description** when they search, and read the page after that. Put what decides it in the description.

- **Title**, 40 to 50 characters: the source or the thing, then what you get. "French Product Recalls: Check Your Barcodes".
- **Description**, up to 300 characters, three sentences: what comes back and from where. What you send. What it doesn't do.
- Use the words a buyer would type. Write it for someone who has the problem, not for someone who knows the source.

Then the page, 300 words or more, in this order. Headings start at `##`.

```markdown
**You send:** a list of product barcodes, up to 500.
**You get:** one row for each recalled product: why, since when, and what to do with it.
**You pay:** $0.01 for each row. 100 rows cost $1. Nothing found, no charge for results. Apify adds $0.00005 each time it starts.

## When to use it
Two or three real requests, in the buyer's words.

## What you send
A table: name, what it is, example.

## What you get
One real row as JSON, then what each field means, and what empty means.

## What it doesn't do
Three or four honest lines. What's missing, how old the data can be, what a "no" doesn't prove.

## Where the data comes from
The source, its licence, the credit it asks for, how often it changes. Say you aren't part of it.
```

Only what the tests proved. No "best", no "trusted by", no user numbers, no promise. No links to a shop, a newsletter, a profile or another product: Apify can take the tool down for it. Don't copy a line from another tool's page.

A test for every sentence: could a stranger check it? If not, cut it.

Run `check_tool.py --dir my-tool` again. All of it has to pass now.

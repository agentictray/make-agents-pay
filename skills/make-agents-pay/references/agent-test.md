# Step 5: does an agent pick it?

Two questions. Is it **shown** when an agent searches? Is it **picked** when it's shown? You can test the second one before it's public, and who you're up against.

## Write requests.json before you look at your own page again

```json
{
  "topic": "French product recalls",
  "searches": ["france product recall", "rappelconso", "recall barcode"],
  "requests": ["I sell used toys in France. Here are 300 barcodes, was any of this recalled?", "nine more"],
  "should_lose": ["Email me every morning with new car recalls in Germany", "one more"],
  "against": ["maker/tool", "maker/tool", "maker/tool", "maker/tool"]
}
```

- **topic**: word for word the one you scored, or the report can't show its verdict.
- **requests**: what ten different buyers would type. Short, long, vague, expert. Write the problem, never your own title's words: that rigs it.
- **should_lose**: jobs close to yours that you truly don't do and one of the others does. Being picked there is a mistake.
- **searches**: one to three words, the way agents search.
- **against**: run `find` first. Take the four that show up most and do the same job. Not weak ones. The search brings back strays? Take the most used ones from `idea.py look`.

```
python3 SKILL_DIR/scripts/pick.py find --dir my-tool
```

This searches Apify as a stranger's agent, with no account. In your own account you'd always see your own tool, so that proves nothing.

## The test

```
python3 SKILL_DIR/scripts/pick.py prepare --dir my-tool
python3 SKILL_DIR/scripts/pick.py run --dir my-tool --model sonnet
```

25 picks plus 5 that should lose. Each tool sits in each place once for every request, because agents favor some places in a list. Maker names are hidden.

`run` uses Claude Code in empty sessions. It isn't signed in, or you're somewhere else? Start one fresh agent for each sheet. Give it only this: "Read the file SHEET and do what it says. Open nothing else." Save its answer, word for word, as `pick/answers/sheet-01.txt`, then run `pick.py score`. Can't start agents either? Leave the sheets where they are, tell them this part is untested and how to finish it. Never answer a sheet yourself: you wrote the page, so you already know which one is yours.

## Read it

- Five equal tools get 5 of 25 each. It takes 9 to beat luck. 7 is luck.
- **Lost, always for the same reason**: that's missing in the tool. Build it, don't write around it.
- **Lost, and the reason is wrong**: that sentence on the page isn't clear.
- **Lost on two requests only**: those people aren't yours. Or change the words.
- **Picked where it should lose**: the description promises too much. Say what it doesn't do.
- **NONE often**: nobody does this job as asked. That can be your opening.

Change one thing, run it again. Every round is kept in `pick-history.txt`. Three rounds at most: after many tries one of them wins by luck.

Then the real one, once: `prepare --full` with all ten requests, 50 picks, 16 to beat luck. Did you change the page because of the first five? Then only the other five tell the truth, look at those. This is the number you give them.

Want to see what the missing users cost you? `prepare --users`, then `run`. Lost there but not without users? Words won't fix that, real users will.

## After it's listed

Add `"ours": "maker/tool"` to requests.json and run `find` again. Not shown for the obvious words? Check in this order: ID verified, limited permissions, status Listed, a crowded area with no users yet. Only then the title.

## What this doesn't prove

That agents will find it, that anyone will pay, or that the results are right. It's one model on one day. Say so.

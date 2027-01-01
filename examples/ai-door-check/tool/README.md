**You send:** a list of websites, up to 100.
**You get:** one row for each site: may ChatGPT, Claude and Perplexity open it, and may ChatGPT, Claude and Gemini learn from it.
**You pay:** $0.01 for each row. 100 rows cost $1. A site that couldn't be read isn't in the results and costs nothing. Apify adds $0.00005 each time it starts.

## When to use it

- "Here are 80 online shops. Which ones keep ChatGPT out?"
- "May I read this page for my user, or does the site say no?"
- "Does our own site block Claude by mistake?"

## What you send

| Name | What it is | Example |
|---|---|---|
| sites | 1 to 100 websites. A full address checks that page, a name alone checks the home page | `["www.amazon.com", "www.nike.com/shoes"]` |
| only | Which ones to return: all, open, mixed or closed. You only pay for those | `closed` |
| maxResults | The most rows to return, 1 to 100 | `100` |

## What you get

This is a real row, read on 1 January 2027:

```json
{
  "site": "www.amazon.com",
  "page": "/",
  "verdict": "closed",
  "reason": "It keeps out ChatGPT, Claude and Perplexity.",
  "chatGPT": false,
  "claude": false,
  "perplexity": false,
  "chatGPTLearns": false,
  "claudeLearns": false,
  "geminiLearns": false,
  "hasRulesForAI": true,
  "robotsUrl": "https://www.amazon.com/robots.txt",
  "readOn": "2027-01-01"
}
```

- **verdict**: open means all three may open the page for their search. Closed means none may. Mixed means some may, and `reason` says which.
- **chatGPT, claude, perplexity**: the robots that find pages for answers: OAI-SearchBot, Claude-SearchBot and PerplexityBot.
- **chatGPTLearns, claudeLearns, geminiLearns**: GPTBot, ClaudeBot and Google-Extended, which decide if the text may be used to train a model. `geminiLearns` says nothing about Google Search.
- **hasRulesForAI**: false means the site never mentions these robots, so its general rules count.

## What it doesn't do

- It reads what the site says. It doesn't test if a firewall stops a robot anyway.
- When a person asks ChatGPT or Perplexity to open one page, these may open it even if the file says no. Both companies say so themselves.
- A site without a robots.txt has no rules, so it counts as open.
- www.nike.com and nike.com can have different rules. Send the one you mean.
- It isn't legal advice on what you may do with a page.

## Where the data comes from

The robots.txt of each site, read when you ask. It's a public file made for robots. What each robot does comes from [OpenAI](https://developers.openai.com/api/docs/bots), [Anthropic](https://support.claude.com/en/articles/8896518), [Perplexity](https://docs.perplexity.ai/docs/resources/perplexity-crawlers) and [Google](https://developers.google.com/crawling/docs/google-extended), read on 1 January 2027. This tool isn't part of any of them, or of the sites it checks.

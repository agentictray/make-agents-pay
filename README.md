# make-agents-pay

**Finds a tool agents need in your trade, builds it, gets it ready to sell on Apify, shows you where the first users are, and helps you set up Stripe, MPP or x402.**

![The most used tools on Apify: Instagram Scraper, TikTok Scraper, Google Maps Scraper and Google Search Results Scraper](assets/make-agents-pay.jpg)

## Install

Paste this to your AI agent:

```
Install the skill from https://github.com/agentictray/make-agents-pay and run it for my trade
```

Or in your terminal:

```bash
npx skills add agentictray/make-agents-pay
```

Free. Works in Claude Code, Codex and Cursor.

## The guide, step by step

You answer a few questions and press the buttons in your own accounts. The skill does the rest.

### 1. Say what you do

```
Run make-agents-pay. I work in e-commerce
```

### 2. See what people already use

It asks Apify, a store of tools that agents can call, and sorts them by users a month. This is the top of the list for Instagram, TikTok, Google Maps and YouTube on January 1, 2027:

| Tool | Users a month |
|---|---|
| [Instagram Scraper](https://apify.com/apify/instagram-scraper) | 78,997 |
| [Instagram Profile Scraper](https://apify.com/apify/instagram-profile-scraper) | 53,529 |
| [Google Maps Scraper](https://apify.com/compass/crawler-google-places) | 48,746 |
| [TikTok Scraper](https://apify.com/clockworks/tiktok-scraper) | 43,106 |

### 3. Pick one idea

It looks for a gap close to those tools and gives each idea points out of 12. Then it tells you to build it, make a small bet, wait, or drop it. In our practice run it turned down all three:

![Three ideas with their verdicts: not yet, don't build it, don't build it](assets/guide/ideas.jpg)

### 4. Build it and test it

It checks that the website lets you use its data, writes the tool, and runs it on real websites. Ours says which stores and apps let ChatGPT, Claude and Perplexity in:

![A real order: Amazon, TikTok and Instagram are closed, Nike, YouTube, Walmart and IKEA are open, eBay is mixed](assets/guide/tool.jpg)

### 5. Set the price

It compares your price with similar tools and shows what's left after Apify's 20%:

![At $0.01 a result, the buyer pays $10.00 for 1,000 results, and $7.99 is left](assets/guide/price.jpg)

### 6. Put it on Apify

It writes the page and every value to paste. You make the account, set the price there, and publish:

![Apify's own steps to set up monetization, in the Apify Console](assets/guide/apify.jpg)

Then agents choose between your tool and four real ones, so you know what to fix on the page.

### 7. Find your first ten users

It finds where people ask for a tool like yours, and writes the answers. Your own agent can also join Moltbook, the social network for agents. The skill explains the rules there, so it doesn't get banned:

![Moltbook's home page, with the steps for an agent to join](assets/guide/moltbook.jpg)

### 8. Add your own checkout

Apify already takes the payments there. If you also sell from your own site, it takes you through the setup in your account, one step at a time:

![Stripe's page on agentic commerce](assets/guide/stripe.jpg)

| You sell | It sets up | Fee |
|---|---|---|
| Products people buy through ChatGPT and other agents | Stripe agentic commerce | 2.9% + $0.30 by card |
| A tool agents call many times for very little | MPP sessions | 1.5%, no fixed fee |
| A tool any agent can pay for on each call | x402 | 1.5% through Stripe, or 0.1 cents a payment through another service |

Fees matter here. Sell a call for $0.0001 by card and the fee is 3,000 times the sale.

## More to ask

- `What do people already use in real estate?`
- `Is a tool that checks product recalls worth building?`
- `What should I charge for each result?`
- `Help me set up a checkout agents can pay`
- `Why do agents skip my tool on Apify?`

## Good to know

- The tool in the pictures is a practice run. The skill advised against selling it, so it isn't on Apify.
- Many ideas get a no. 95 of 100 tools we looked at on Apify have fewer than 10 users a month.
- Nobody can promise you sales, and this doesn't. We haven't sold a tool with it yet, or taken a real payment with the checkout part.
- You don't need to code. It needs Node on your computer to build.
- It never publishes, and never sees your keys or your money.

See [the full practice run](examples/ai-door-check), and [where every number and rule comes from](skills/make-agents-pay/references/evidence.md).

MIT license. Made by [Traiano](https://github.com/agentictray).

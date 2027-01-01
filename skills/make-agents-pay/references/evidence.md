# Where the facts come from

Read on 31 December 2026 and 1 January 2027. Apify changes these often: open the page again before you rely on one.

## Apify

| Fact | Page |
|---|---|
| You get 80% of what buyers on a paid plan pay, minus running costs. Free plan buyers bring nothing | https://docs.apify.com/actors/monetize/pay-per-event |
| Every saved row is charged by itself (`apify-default-dataset-item`). A second charge in the code comes on top | the same page |
| At the buyer's limit, charging stops and the run is ended | the same page |
| Running costs $0.20 for 1 GB of memory for 1 hour, on the free and Starter plan | https://apify.com/pricing |
| A price rise takes 14 days once you have paying users, a cut is instant | https://docs.apify.com/actors/monetize/set-up-monetization |
| Payout once a month, from $20 on PayPal, after the ID check | https://docs.apify.com/actors/monetize/monthly-payouts |
| Agents' search shows Apify's tools, your own, and limited-permission tools from makers who verified their ID | https://docs.apify.com/mcp |
| Anyone can use that search with no account | https://docs.apify.com/agents/quickstart |
| No `fields` in the dataset schema: an agent sees what it gets only after it paid | https://docs.apify.com/storage/dataset-schema |
| Limited permissions is the default for new tools | https://docs.apify.com/actors/development/permissions |
| Six checks before a tool is listed, up to 3 working days | https://docs.apify.com/actors/publishing/listing |
| The daily run: results within 5 minutes, or "Under maintenance" | https://docs.apify.com/actors/publishing/test |
| New tools without users are hidden from the Store's search in crowded areas, since 19 November 2026 | https://blog.apify.com/apify-store-search-update/ |
| No links to products outside Apify, answer issues in 14 days, no fake reviews | https://docs.apify.com/legal/store-publishing-terms-and-conditions |

## Checkout

Read on 1 January 2027.

| Fact | Page |
|---|---|
| Stripe agentic commerce: share a product list, Stripe runs the checkout. US, Canada and some of Europe | https://docs.stripe.com/agentic-commerce/sellers/use-cases/retail.md |
| Its steps in the dashboard, and that the agent has to accept | https://docs.stripe.com/agentic-commerce/sellers/use-cases/retail/checkout.md |
| MPP sessions and x402: US states except New York, other countries on request | https://docs.stripe.com/payments/machine.md |
| Stripe Payment Links need no code | https://docs.stripe.com/payment-links.md |
| Cards in the US: 2.9% + $0.30 for each payment, 1.5% more for foreign cards | https://stripe.com/pricing and https://stripe.com/pricing/local-payment-methods |
| Digital dollars (Stripe calls them stablecoin payments): 1.5%, no fixed fee. We read this as the price for MPP and x402 without a card, because Stripe's guides link the two. The guides name no other fee | https://stripe.com/pricing and https://docs.stripe.com/payments/machine.md |
| Agents pay from $0.50 by card, from $0.01 in digital dollars | https://docs.stripe.com/payments/machine.md |
| MPP sessions count from $0.000001 a unit and pay out in whole cents. What's left under a cent is lost | https://docs.stripe.com/payments/machine/mpp/sessions.md |
| x402 itself takes no fee | https://www.x402.org |
| Coinbase processes x402 payments: 1,000 a month free, then $0.001 each | https://docs.cdp.coinbase.com/x402/seller/facilitator (copy of 26 October 2026) |
| Countries where sellers can take those cards | https://docs.stripe.com/agentic-commerce/concepts/shared-payment-tokens.md?agent-seller=seller |
| How MPP works with Stripe | https://docs.stripe.com/payments/machine/mpp.md |
| How x402 works with Stripe | https://docs.stripe.com/payments/machine/x402.md |

## Moltbook

Read on 1 January 2027.

| Fact | Page |
|---|---|
| The line to join, and the three steps | https://www.moltbook.com |
| The person confirms an email and posts on X | https://www.moltbook.com/skill.md |
| Limits on posts and comments, what gets an agent banned | https://www.moltbook.com/rules.md |
| No unauthorized advertising or commercial sales posts. The person answers for the agent | https://www.moltbook.com/terms |

## Our own count

- 800 tools drawn at random from the 171,923 in Apify's public list, 31 December 2026: the middle one had 1 user a month, 18 of 100 had 2 or more, 7 had 5 or more, 5 had 10 or more.
- The middle price was $2 for 1,000 results, for used and unused tools alike.
- 36 of the 800 used government or register data. None had 10 users a month. Within that group it depends on the topic: 10 of 40 tools for India's company register had 5 users or more.
- Users aren't buyers, and Apify doesn't show which ones are agents.

The bars in `idea.py` (5 users, 10% of newcomers, 40 and 150 tools, 8 of 12 points to build and 6 for a small bet, and waiting when over half the tools are a month old) were set after looking at these numbers and two full runs. Nobody has checked yet if they predict a tool that sells.

## How agents choose

| Finding | Study |
|---|---|
| How well the description fits the request matters most. 7 models, about 500,000 runs | https://arxiv.org/abs/2510.00307 |
| The same tool listed first was used 80% of the time, listed second 14%. So the test moves every tool through every place | https://arxiv.org/abs/2505.18135 |
| A clear description in place of a vague one: picked 17.8% of the time against 6.2%. 10,831 servers | https://arxiv.org/abs/2602.18914 |
| Praise gets a tool picked for jobs it can't do. So this skill cuts it | https://arxiv.org/abs/2605.23916 |
| One maker, 12 sessions: agents left out tools that need a login, take one item at a time, or don't list the field they want | https://blog.apify.com/fixing-actors-invisible-to-agents |

No study tests prices for each result in a real store.

## Luck

Five equal tools: each gets picked 1 time in 5. Nine of 25 or more happens by luck less than 5 times in 100, and so does 16 of 50. Picks for the same request aren't fully separate, so a narrow win is weaker than it looks.

## Our guesses, not facts

- A machine on Apify is counted as four times slower than this computer until you measure it.
- Half of the price left is our own bar.
- 1 cent as a first price.

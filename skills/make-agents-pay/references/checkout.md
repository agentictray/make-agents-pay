# Step 7: set up your own checkout

Selling on Apify only? There's nothing to set up. Apify takes the payment, keeps 20% and pays you once a month, with no fixed fee on each result. Skip this.

This is for people who also sell from their own website, shop or API. You pick the option that fits, then take them through the setup one step at a time. They do everything that needs their name, their account or a key. You write the files and the code.

## Pick one

| They sell | Set up | It costs | Official guide |
|---|---|---|---|
| Normal products, in a shop | **Stripe agentic commerce**. They share their product list, Stripe shows it to agents and runs the checkout | Stripe's card fee. Ask Stripe if there's more: the guide names no other fee | [Sell products through agents](https://docs.stripe.com/agentic-commerce/sellers/use-cases/retail.md) |
| An API or tool, $0.50 or more at once | **MPP** with Stripe, by card. The agent pays inside the call, no checkout page | 2.9% + $0.30 | [MPP](https://docs.stripe.com/payments/machine/mpp.md) |
| An API or tool, fractions of a cent, many calls in a row | **MPP sessions**. The agent sets a limit once, each call counts toward it, and it's paid in one go | 1.5%, no fixed fee. Paid out in whole cents | [Sessions](https://docs.stripe.com/payments/machine/mpp/sessions.md) |
| An API or tool, 1 cent or more a call, and buyers ask for it | **x402** | No fee of its own. Stripe takes 1.5%. The service that confirms each payment takes $0.001 after the first 1,000 a month | [x402](https://docs.stripe.com/payments/machine/x402.md) |
| Anything, to people | A **Stripe Payment Link**, no code | 2.9% + $0.30 | [Payment Links](https://docs.stripe.com/payment-links/create.md) |

Set up one, not two. Their site is a Shopify shop? It has a checkout already. Use that one for people.

MPP sessions and x402 pay in digital dollars, not by card. Say that before they choose, and that they ask their accountant first. They don't want that? MPP by card, and sell in packs.

## Why the size of a sale decides

A fixed fee on every payment eats a small sale. Sell one call for $0.0001, pay $0.30 to take the money, and the fee is 3,000 times the sale.

| Sale | Left by card | Left at 1.5% |
|---|---|---|
| $0.0001 | less than nothing | $0.0000985 |
| $0.01 | less than nothing | $0.00985 |
| $0.50 | $0.19 | $0.49 |
| $5 | $4.56 | $4.93 |
| $20 | $19.12 | $19.70 |

**The simplest fix is to sell small things in packs.** 50,000 calls at $0.0001 are one $5 payment by card, and the fee is 9% of it. One by one, they'd cost $15,000 in fees.

Fees are for US accounts and US cards. Foreign cards cost 1.5% more. Open [Stripe's prices](https://stripe.com/pricing) for their country.

## Set it up together

Open the official guide first: screens and code change, and the guide wins over this page. Give one step, wait until they say it's done, then the next. A step fails? Ask what the screen says.

**First, for every option.** They make a [Stripe account](https://dashboard.stripe.com/register), confirm their business and bank, and make a [Stripe profile](https://dashboard.stripe.com/profiles). Cards from agents work for sellers in the US, Canada and part of Europe: check their country on [this list](https://docs.stripe.com/agentic-commerce/concepts/shared-payment-tokens.md?agent-seller=seller) before anything else.

**Stripe agentic commerce**

1. They export their products from the shop and give you the file. You turn it into the product list Stripe asks for, with the columns in [the field list](https://docs.stripe.com/agentic-commerce/concepts/catalog-feed.md). Something required is missing, like a return policy or a tax code? Ask, don't fill it in.
2. In Stripe: Agentic commerce, Feeds, Start setup, Seller. They add their terms, privacy and return policy, and set up tax.
3. Upload feed, with your file. You read the errors with them and fix the file.
4. On the same page they pick an agent, read its terms and press Request connection. The agent has to accept, so it can take a while.
5. Orders show up in Stripe. Agree how they'll see and ship them, and how often the list is renewed: prices and stock that are out of date make checkouts fail.

**MPP by card**

1. They store the secret key and the profile ID as `STRIPE_SECRET_KEY` and `STRIPE_PROFILE_ID` in their host's settings, test ones first. Never in the chat, never in a file.
2. You add the payment to the one address of their API that costs money, from the guide's code. The price is at least $0.50, so one payment buys a pack.
3. The code in the guide stopped for us until we gave it a `store`, which keeps a payment from being used twice (mppx 0.26.0, 1 January 2027). `Store.memory()` is for trying it on one computer. Live, use their database, as the error message explains.
4. Ask the address without paying. It has to answer 402 with the price. Then they run `npx mppx@latest validate` with their test key, where no real money moves.
5. Everything passes? They switch to the live keys.

**MPP sessions**

Everything above, plus: they ask Stripe to turn on the payment method the guide names, and wait for the yes (US states except New York, other countries by email). The guide has one step that makes a key for their server. They run it and store it themselves. You write the code from the guide.

**x402**

They ask Stripe for the same payment method, and make the second account the guide names. They create the receiving address and the keys themselves, from the guide, and store them in their host's settings. You write the code and check that the address answers 402 with the price.

**Payment Link**

In Stripe: Payment Links, New, Add a new product, name and price, Create link. You write the name, the text and what the buyer gets. They put the link on their site.

## What you never do

Open an account, see or type a key, make a wallet, hold or send money, or ask anyone for money, test money included. Someone wants to try a real payment? They do it, with their own.

## Write my-tool/checkout.md

One page: what you set up and why in one sentence, what's left of one sale at their price, which steps are done, which are still open and who does them, and what a buyer sees: the price, what they get, who to ask when it breaks.

They aren't there to answer? Then write the steps so they can follow them alone, with your files ready next to it.

Say what was tested and what wasn't. We checked that an MPP address answers with its price. We haven't taken a real payment with any of these, or uploaded a product list.

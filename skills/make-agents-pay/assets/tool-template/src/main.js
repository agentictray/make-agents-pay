// Runs the tool. You shouldn't need to change this file.
// One row saved = one result sold: Apify's own event (apify-default-dataset-item) charges for it. Don't add another charge.
import { Actor, log } from 'apify';
import { checkInput, find, nothingFound } from './source.js';

const SOLD = 'apify-default-dataset-item';
const WAIT_MS = 500; // between two requests to the same source
const last = new Map();

async function getSource(url, options = {}) {
    let problem;
    const { host } = new URL(url);
    for (let attempt = 1; attempt <= 3; attempt++) {
        const pause = (last.get(host) ?? 0) + WAIT_MS - Date.now();
        last.set(host, Math.max(Date.now(), (last.get(host) ?? 0) + WAIT_MS));
        if (pause > 0) await new Promise((r) => { setTimeout(r, pause); });
        try {
            if (process.env.TEST_SOURCE_DOWN) throw new Error('test: the source is down');
            const answer = await fetch(url, { signal: AbortSignal.timeout(30_000), ...options });
            if (answer.ok) return answer;
            problem = `it answered ${answer.status}`;
            if (answer.status < 500 && answer.status !== 429) break; // asking again won't help
        } catch (error) {
            problem = error.message;
        }
        if (attempt < 3) await new Promise((r) => { setTimeout(r, attempt * 2000); });
    }
    throw new Error(`The source could not be read (${problem}). Try again later.`);
}

await Actor.init();
const input = (await Actor.getInput()) ?? {};
const wrong = checkInput(input);
if (wrong) await Actor.fail(`${wrong} Nothing was delivered.`);

const budget = Actor.getChargingManager();
const most = input.maxResults ?? 20;
let saved = 0;
let stoppedByBudget = false;
let more = false;
try {
    for await (const row of find(input, { getSource })) {
        if (saved >= most) { more = true; break; }
        if (budget.calculateMaxEventChargeCountWithinLimit(SOLD) < 1) { stoppedByBudget = true; break; }
        await Actor.pushData(row);
        saved++;
    }
} catch (error) {
    log.error(error.message);
    await Actor.fail(`${error.message} ${saved} results were saved before that.`);
}

const results = `${saved} ${saved === 1 ? 'result' : 'results'}`;
if (stoppedByBudget) await Actor.exit(`Stopped at your spending limit with ${results}. Raise the limit to get more.`);
else if (more) await Actor.exit(`Done: ${results}, the most you asked for. There are more: raise maxResults to get them.`);
else await Actor.exit(saved ? `Done: ${results}.` : nothingFound(input));

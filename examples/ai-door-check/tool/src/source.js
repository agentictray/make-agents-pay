// Reads the robots.txt of each site, the public file where a site tells robots what they may open.
const WHO = {
    chatGPT: { bot: 'OAI-SearchBot', name: 'ChatGPT' },
    claude: { bot: 'Claude-SearchBot', name: 'Claude' },
    perplexity: { bot: 'PerplexityBot', name: 'Perplexity' },
};
const LEARN = { chatGPTLearns: 'GPTBot', claudeLearns: 'ClaudeBot', geminiLearns: 'Google-Extended' };
const MOST = 100;

/** "Nike.com/shoes" or "https://www.nike.com/shoes" gives the site and the page. Null when it isn't a public website. */
export function readSite(text) {
    if (typeof text !== 'string' || !text.trim()) return null;
    let url;
    try { url = new URL(/^https?:\/\//i.test(text.trim()) ? text.trim() : `https://${text.trim()}`); } catch { return null; }
    const host = url.hostname.toLowerCase();
    if (url.port || url.username || !/^([a-z0-9-]+\.)+[a-z][a-z0-9-]*[a-z0-9]$/.test(host) || /\.(local|internal|localhost|lan|home|test)$/.test(host)) return null;
    return { host, page: url.pathname + url.search };
}

export function checkInput(input) {
    const { sites, only = 'all', maxResults = MOST } = input;
    if (!Array.isArray(sites) || !sites.length) return `"sites" has to be a list of websites, 1 to ${MOST}. Example: ["amazon.com", "nike.com"].`;
    if (sites.length > MOST) return `"sites" has ${sites.length} websites. Send ${MOST} at most, and the rest in a second order.`;
    const wrong = sites.find((s) => !readSite(s));
    if (wrong !== undefined) return `${JSON.stringify(wrong)} isn't a public website. Write it like "amazon.com" or "https://www.nike.com/shoes".`;
    if (!['all', 'open', 'mixed', 'closed'].includes(only)) return `"only" was ${JSON.stringify(only)}. Use all, open, mixed or closed.`;
    if (!Number.isInteger(maxResults) || maxResults < 1 || maxResults > MOST) return `"maxResults" was ${JSON.stringify(maxResults)}. Use a whole number from 1 to ${MOST}.`;
    return null;
}

/** The rules of a robots.txt as groups: which robots, and what each may or may not open. */
export function readRules(text) {
    const groups = [];
    let group = null;
    let naming = false;
    for (const raw of text.replace(/^\uFEFF/, '').split(/\r\n|\r|\n/)) {
        const line = raw.replace(/#.*/, '').trim();
        const cut = line.indexOf(':');
        if (cut < 0) continue;
        const key = line.slice(0, cut).trim().toLowerCase();
        const value = line.slice(cut + 1).trim();
        if (key === 'user-agent') {
            if (!naming) { group = { bots: [], rules: [] }; groups.push(group); }
            group.bots.push(value.toLowerCase());
            naming = true;
        } else if (key === 'allow' || key === 'disallow') {
            naming = false;
            if (group && value) group.rules.push({ open: key === 'allow', path: value });
        }
    }
    return groups;
}

const fits = (rule, page) => new RegExp(`^${rule.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*+/g, '.*').replace(/\\\$$/, '$')}`).test(page);

/** May this robot open this page? The longest rule wins, and a tie goes to "allow" (RFC 9309). */
export function mayOpen(groups, bot, page) {
    const named = groups.filter((g) => g.bots.includes(bot.toLowerCase()));
    const mine = named.length ? named : groups.filter((g) => g.bots.includes('*'));
    const hits = mine.flatMap((g) => g.rules).filter((r) => fits(r.path, page));
    hits.sort((a, b) => b.path.length - a.path.length || b.open - a.open);
    return { open: hits.length ? hits[0].open : true, named: named.length > 0 };
}

const list = (names) => (names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`);

export async function* find(input, { getSource }) {
    const done = new Set();
    let unread = 0;
    let why;
    const wanted = input.sites.map(readSite).filter(({ host, page }) => !done.has(host + page) && done.add(host + page));
    const read = async ({ host }) => {
        try {
            const answer = await getSource(`https://${host}/robots.txt`);
            const body = await answer.text();
            if (/^\s*<(!doctype|html)/i.test(body)) return { problem: 'It sent a web page instead of its rules.' };
            return { rules: readRules(body) };
        } catch (error) {
            // No such file means no rules: everybody may come in. Anything else means we don't know, so it isn't sold.
            return /answered (404|410)/.test(error.message) ? { rules: [] } : { problem: error.message };
        }
    };
    for (let i = 0; i < wanted.length; i += 10) {
        const batch = wanted.slice(i, i + 10);
        const files = await Promise.all(batch.map(read));
        for (const [n, { host, page }] of batch.entries()) {
            const { rules, problem } = files[n];
            if (!rules) { unread++; why = problem; continue; }
            const open = Object.entries(WHO).map(([key, { bot, name }]) => ({ key, name, ...mayOpen(rules, bot, page) }));
            const out = open.filter((o) => !o.open).map((o) => o.name);
            const inside = open.filter((o) => o.open).map((o) => o.name);
            const verdict = !out.length ? 'open' : inside.length ? 'mixed' : 'closed';
            if (![undefined, 'all', verdict].includes(input.only)) continue;
            yield {
                site: host,
                page,
                verdict,
                reason: !out.length ? 'ChatGPT, Claude and Perplexity may all open it for their search.'
                    : inside.length ? `It keeps out ${list(out)}, and lets in ${list(inside)}.` : 'It keeps out ChatGPT, Claude and Perplexity.',
                ...Object.fromEntries(open.map((o) => [o.key, o.open])),
                ...Object.fromEntries(Object.entries(LEARN).map(([key, bot]) => [key, mayOpen(rules, bot, page).open])),
                hasRulesForAI: [...Object.values(WHO).map((w) => w.bot), ...Object.values(LEARN)].some((bot) => mayOpen(rules, bot, page).named),
                robotsUrl: `https://${host}/robots.txt`,
                readOn: new Date().toISOString().slice(0, 10),
            };
        }
    }
    if (unread && unread === done.size) throw new Error(`None of the sites could be read. ${why}`);
}

export const nothingFound = (input) => `None of these sites is ${input.only}. You were not charged for results.`;

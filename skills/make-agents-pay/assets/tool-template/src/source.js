// The only code file you change. It knows one source and gives back rows.
// This version is a small working example: it lists the public holidays in data/example.json.
import { readFile } from 'node:fs/promises';

// Say what's wrong, what's allowed, and give an example. Agents fix their own input when you do.
export function checkInput(input) {
    const { year, maxResults = 20 } = input;
    if (!Number.isInteger(year) || year < 2026 || year > 2027) return `"year" was ${JSON.stringify(year)}. Use 2026 or 2027, for example 2027.`;
    if (!Number.isInteger(maxResults) || maxResults < 1 || maxResults > 1000) return `"maxResults" was ${JSON.stringify(maxResults)}. Use a whole number from 1 to 1000, for example 20.`;
    return null;
}

// Yield one finished row at a time. Every row is one sale, so never yield an error or a "nothing found" row.
// Reading a website? Use getSource(url) instead of fetch: it waits, retries and says plainly what failed.
export async function* find(input, { getSource }) {
    void getSource;
    const days = JSON.parse(await readFile(new URL('../data/example.json', import.meta.url), 'utf8'));
    for (const day of days) {
        if (day.date.startsWith(String(input.year))) yield { date: day.date, name: day.name, sourceUrl: 'https://example.com/holidays' };
    }
}

export const nothingFound = (input) => `No holidays found for ${input.year}. You were not charged for results.`;

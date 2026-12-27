// Builds docs/daily/<date>.html for /eod (see .claude/skills/eod/SKILL.md). Node only, no packages.
//   node tools/claude/eod_day.mjs facts [YYYY-MM-DD]
//   node tools/claude/eod_day.mjs page <notes.json> <board.tsv | board.json[,page2.json]> [YYYY-MM-DD]
// board.tsv: one ticket per line in board order, key<TAB>status<TAB>priority<TAB>title.
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..', '..');
const JIRA = 'https://@@JIRA_SITE@@/browse/';
// JQL reads times in the Jira user's time zone, which may not be this computer's.
const JIRA_TZ = process.env.JIRA_TZ || '@@JIRA_TZ@@';
const COLUMNS = ['Backlog', 'Ready for Claude', 'In Progress (Claude)', 'Needs Owner', 'In Review', @@if final@@'@@FINAL_COLUMN@@', @@end@@'Done'];
const LISTS = { did: 'Done today', needsOwner: 'Needs you', next: 'Next' };

function fail(message) {
  console.error(`eod_day: ${message}`);
  process.exit(1);
}

function dayOf(arg) {
  const now = new Date();
  const local = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(n => String(n).padStart(2, '0')).join('-');
  const day = arg || local;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || Number.isNaN(Date.parse(day))) fail(`not a date: ${day}`);
  const [y, m, d] = day.split('-').map(Number);
  return { day, start: new Date(y, m - 1, d), end: new Date(y, m - 1, d + 1) };
}

const git = (...args) => execFileSync('git', args, { cwd: root, encoding: 'utf8' }).trim();
const jiraTime = date => new Intl.DateTimeFormat('sv-SE', { timeZone: JIRA_TZ, dateStyle: 'short', timeStyle: 'short' }).format(date);

function facts({ day, start, end }) {
  const log = git('log', 'HEAD', '--no-merges', `--since=${start.toISOString()}`, `--until=${end.toISOString()}`, '--format=%h%x09%s');
  const commits = log ? log.split('\n').map(line => {
    const [hash, subject] = line.split('\t');
    return { hash, subject, ticket: subject.match(/@@PROJECT_KEY@@-\d+/)?.[0] ?? null };
  }) : [];
  const testsDir = join(root, 'docs', 'playtests');
  const tests = existsSync(testsDir) ? readdirSync(testsDir).filter(name => name.startsWith(day)).sort() : [];
  const uncommitted = git('status', '--porcelain').split('\n').filter(Boolean).length;
  const from = jiraTime(start), to = jiraTime(end);
  const real = 'project = @@PROJECT_KEY@@ AND issuetype != Epic';
  return {
    day, branch: git('branch', '--show-current'), commits, tests, uncommitted,
    jql: {
      board: `${real} ORDER BY Rank ASC`,
      moved: `${real} AND (status changed DURING ("${from}", "${to}") OR (created >= "${from}" AND created < "${to}")) ORDER BY Rank ASC`,
    },
  };
}

function readIssues(paths) {
  return paths.split(',').flatMap(path => {
    if (path.endsWith('.tsv')) {
      return readFileSync(path, 'utf8').split('\n').filter(Boolean).map((line, i) => {
        const [key, status, priority, summary] = line.split('\t');
        if (!/^@@PROJECT_KEY@@-\d+$/.test(key) || !summary) fail(`${path} line ${i + 1} is not key, status, priority, title`);
        return { key, fields: { status: { name: status }, priority: { name: priority }, summary } };
      });
    }
    const doc = JSON.parse(readFileSync(path, 'utf8'));
    const issues = (doc.data ?? doc).issues;
    const list = Array.isArray(issues) ? issues : issues?.nodes;
    return list ?? fail(`no issues in ${path}`);
  });
}

function readNotes(path) {
  const notes = JSON.parse(readFileSync(path, 'utf8'));
  for (const key of ['headline', 'message']) if (typeof notes[key] !== 'string' || !notes[key].trim()) fail(`notes.${key} is missing`);
  for (const key of Object.keys(LISTS)) if (!Array.isArray(notes[key])) fail(`notes.${key} must be a list`);
  if (!Array.isArray(notes.moved)) fail('notes.moved must be a list of ticket keys');
  return notes;
}

const esc = text => String(text).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const linkTickets = html => html.replace(/\b@@PROJECT_KEY@@-\d+\b/g, key => `<a href="${JIRA}${key}">${key}</a>`);
const rich = text => linkTickets(esc(text));

function listHtml(title, items) {
  const rows = items.length ? items.map(item => `<li>${rich(item)}</li>`).join('') : '<li class="none">Nothing</li>';
  return `<section class="list"><h2>${title}</h2><ul>${rows}</ul></section>`;
}

function cardHtml(issue, moved) {
  const { summary, priority } = issue.fields;
  const urgent = ['Highest', 'High'].includes(priority?.name) ? `<span class="tag urgent">${priority.name}</span>` : '';
  const today = moved ? '<span class="tag today">Today</span>' : '';
  return `<a class="card${moved ? ' moved' : ''}" href="${JIRA}${issue.key}"><span class="meta"><span>${issue.key}</span>${urgent}${today}</span>${esc(summary)}</a>`;
}

function boardHtml(issues, movedKeys) {
  const unknown = issues.filter(i => !COLUMNS.includes(i.fields.status.name));
  if (unknown.length) fail(`unknown status: ${unknown.map(i => `${i.key} ${i.fields.status.name}`).join(', ')}`);
  return COLUMNS.map(name => {
    const cards = issues.filter(i => i.fields.status.name === name);
    return `<section class="column"><h3>${name}<span>${cards.length}</span></h3><div class="cards">${cards.map(i => cardHtml(i, movedKeys.has(i.key))).join('')}</div></section>`;
  }).join('');
}

function page(range, notesPath, boardPaths) {
  const notes = readNotes(notesPath);
  const issues = readIssues(boardPaths);
  const movedKeys = new Set(notes.moved);
  const missing = notes.moved.filter(key => !issues.some(i => i.key === key));
  if (missing.length) fail(`moved but not on the board: ${missing.join(', ')}`);
  const { day, branch, commits, tests, uncommitted } = facts(range);
  const inColumn = name => issues.filter(i => i.fields.status.name === name).length;
  const stats = [[commits.length, 'commits'], [movedKeys.size, 'tickets new or moved'], [inColumn('Needs Owner') + inColumn('In Review')@@if final@@ + inColumn('@@FINAL_COLUMN@@')@@end@@, 'waiting for you'], [`${inColumn('Done')}/${issues.length}`, 'tickets done']];
  const values = {
    DATE: new Intl.DateTimeFormat('en-GB', { dateStyle: 'full' }).format(range.start),
    HEADLINE: rich(notes.headline),
    STATS: stats.map(([n, label]) => `<div><b>${n}</b>${label}</div>`).join(''),
    LISTS: Object.entries(LISTS).map(([key, title]) => listHtml(title, notes[key])).join(''),
    MESSAGE: esc(notes.message),
    BOARD: boardHtml(issues, movedKeys),
    COMMITS: listHtml(`Commits on ${esc(branch)}`, commits.map(c => `${c.hash} ${c.subject}`)),
    TESTS: `<section class="list"><h2>Play tests</h2><ul>${tests.map(t => `<li><a href="../playtests/${encodeURIComponent(t)}/report.md">${esc(t)}</a></li>`).join('') || '<li class="none">None today</li>'}</ul></section>`,
    FOOTER: `${uncommitted} uncommitted files when this page was made, ${new Date().toLocaleTimeString('en-GB', { timeStyle: 'short' })}`,
  };
  const html = readFileSync(join(here, 'eod_page.html'), 'utf8').replace(/\{\{([A-Z]+)\}\}/g, (_, key) => values[key] ?? fail(`eod_page.html asks for ${key}`));
  const out = join(root, 'docs', 'daily', `${day}.html`);
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, html);
  console.log(`written docs/daily/${day}.html · ${issues.length} tickets · ${movedKeys.size} new or moved · ${commits.length} commits`);
}

const [command, ...args] = process.argv.slice(2);
if (command === 'facts') console.log(JSON.stringify(facts(dayOf(args[0])), null, 2));
else if (command === 'page' && args.length >= 2) page(dayOf(args[2]), args[0], args[1]);
else fail('use: facts [date] | page <notes.json> <board.tsv> [date]');

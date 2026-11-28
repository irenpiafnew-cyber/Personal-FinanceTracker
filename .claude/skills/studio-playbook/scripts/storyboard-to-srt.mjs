// Розкадровка (markdown-таблиця «Час | … | Голос …») → субтитри .srt
// Запуск: node .claude/skills/studio-playbook/scripts/storyboard-to-srt.mjs projects/videos/<файл>.md
import { readFileSync, writeFileSync } from 'node:fs';
const file = process.argv[2];
if (!file) { console.error('Вкажи шлях до .md з розкадровкою'); process.exit(2); }
const lines = readFileSync(file, 'utf8').split('\n');
const cells = (l) => l.trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim());
const hIdx = lines.findIndex(l => /^\|\s*Час\s*\|/i.test(l) && /Голос/i.test(l));
if (hIdx < 0) { console.error('Не знайшла таблицю з колонками «Час» і «Голос»'); process.exit(1); }
const head = cells(lines[hIdx]);
const tCol = 0, vCol = head.findIndex(h => /Голос/i.test(h));
const ts = (s) => { const ms = Math.round(s * 1000); const p = (n, w = 2) => String(n).padStart(w, '0');
  return `${p(Math.floor(ms / 3600000))}:${p(Math.floor(ms / 60000) % 60)}:${p(Math.floor(ms / 1000) % 60)},${p(ms % 1000, 3)}`; };
// Субтитр ≤ 42 символів на рядок, ≤ 2 рядки; довгу репліку ділимо на шматки, час — пропорційно довжині
const chunk = (text) => { const words = text.split(/\s+/); const out = []; let cur = '';
  for (const w of words) { if ((cur + ' ' + w).trim().length > 42) { out.push(cur.trim()); cur = w; } else cur += ' ' + w; }
  if (cur.trim()) out.push(cur.trim());
  const pairs = []; for (let i = 0; i < out.length; i += 2) pairs.push(out.slice(i, i + 2).join('\n')); return pairs; };
const subs = [];
for (let i = hIdx + 2; i < lines.length && lines[i].trim().startsWith('|'); i++) {
  const c = cells(lines[i]);
  const m = c[tCol].match(/([\d.]+)\s*[–-]\s*([\d.]+)/);
  const voice = (c[vCol] || '').replace(/[«»"*]/g, '').replace(/\.\.\./g, '…').trim();
  if (!m || !voice || voice === '—') continue;
  const [a, b] = [+m[1], +m[2]]; const parts = chunk(voice); const total = parts.reduce((s, p) => s + p.length, 0);
  let t = a; for (const p of parts) { const d = (b - a) * p.length / total; subs.push([t, t + d, p]); t += d; }
}
const srt = subs.map(([a, b, t], i) => `${i + 1}\n${ts(a)} --> ${ts(b)}\n${t}\n`).join('\n');
const out = file.replace(/\.md$/, '.srt'); writeFileSync(out, srt);
console.log(`✅ ${subs.length} субтитрів → ${out}`);

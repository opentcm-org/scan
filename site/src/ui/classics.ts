// Classics search: symptom -> points prescribed in pre-1912 acupuncture books, highlighted on the body.
// Data: public/classics/rx.json  [book, symptom_zh, quote, pattern, codes[], names[]]
//       public/classics/syn.json { "english term": ["classical term", ...] }
import type { Atlas } from '../data';
import { url } from '../data';
import type { Explorer } from './explorer';

type Rx = [string, string, string, string, string[], string[]];
interface Group { rx: Rx; books: string[] }
interface Hit { code: string; n: number; srcs: Set<string>; cites: { g: Group; name: string }[]; w: number }

const BOOK: Record<string, string> = {
  '针灸甲乙经': 'Jin, c. 259', '扁鹊神应针灸玉龙经': 'Yuan, c. 1329', '神应经': 'Ming, 1425', '针灸大成': 'Ming, 1601',
  '刺灸心法要诀': 'Qing, 1742', '针灸易学': 'Qing, 1798', '针灸集成': 'Qing, 1874',
};
const AMB: Record<string, string> = {
  '临泣': 'GB41 or GB15', '通谷': 'BL66 or KI20', '三里': 'ST36 or LI10', '百劳': 'EX-HN15 or GV14',
  '丹田': 'CV4, CV5 or CV6', '窍阴': 'GB44 or GB11', '五里': 'LI13 or LR10',
};
const PREG = new Set(['LI4', 'SP6', 'BL60', 'BL67', 'GB21']);
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!);
const norm = (s: string) => s.replace(/[^一-鿿]/g, '');
function has(text: string, t: string) {
  let i = text.indexOf(t);
  while (i !== -1) { if (t[0] === '不' || i === 0 || text[i - 1] !== '不') return true; i = text.indexOf(t, i + 1); }
  return false;
}

export class Classics {
  private rx: Rx[] = [];
  private syn: Record<string, string[]> = {};
  private hits: Hit[] = [];
  private el: HTMLElement;

  constructor(private ex: Explorer, private atlas: Atlas, panel: HTMLElement) {
    this.el = document.createElement('section');
    this.el.className = 'psec classics';
    this.el.innerHTML = `<h3><span>Classics · 古籍取穴</span><button type="button" data-clear hidden>Clear</button></h3>
      <form class="cl-q"><input type="search" placeholder="Symptom, e.g. low back pain or 腰痛" aria-label="Search the classics by symptom" autocomplete="off"></form>
      <div class="cl-chips"></div><p class="cl-meta">Loading…</p><ol class="cl-list"></ol><div class="cl-det" aria-live="polite"></div>
      <p class="cl-note">Pre-1912 texts, original wording. Historical sources, not medical advice; needling is for practitioners.</p>`;
    panel.querySelector('.panel-head')!.after(this.el);
    this.el.querySelector('form')!.addEventListener('submit', (e) => { e.preventDefault(); this.run(); });
    this.el.querySelector('[data-clear]')!.addEventListener('click', () => this.clear());
    this.el.querySelector('.cl-list')!.addEventListener('click', (e) => {
      const li = (e.target as HTMLElement).closest('li[data-c]') as HTMLElement | null; if (li) this.pick(li.dataset.c!);
    });
    this.load();
  }

  private get input() { return this.el.querySelector('input')!; }

  private async load() {
    try {
      const [rx, syn] = await Promise.all([fetch(url('classics/rx.json')).then((r) => r.json()), fetch(url('classics/syn.json')).then((r) => r.json())]);
      this.rx = rx; this.syn = syn;
      const chips = this.el.querySelector('.cl-chips')!;
      chips.innerHTML = Object.keys(syn).map((k) => `<button type="button" data-k="${esc(k)}">${esc(k)}</button>`).join('');
      chips.addEventListener('click', (e) => {
        const b = (e.target as HTMLElement).closest('button[data-k]') as HTMLElement | null; if (!b) return;
        this.input.value = b.dataset.k!; this.run();
      });
      this.meta(`${rx.length.toLocaleString()} passages from ${new Set(rx.map((r: Rx) => r[0])).size} books. Pick a symptom.`);
    } catch (e) { console.error(e); this.meta('Could not load the classics data.'); }
  }
  private meta(s: string) { this.el.querySelector('.cl-meta')!.textContent = s; }

  run() {
    const raw = this.input.value.trim(); if (!raw) { this.clear(); return; }
    const terms = this.syn[raw.toLowerCase()] || raw.split(/[\s,，]+/).filter(Boolean);
    this.el.querySelectorAll<HTMLElement>('.cl-chips button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.k === raw.toLowerCase())));
    const groups = new Map<string, Group>();
    for (const r of this.rx) {
      if (!terms.some((t) => has(r[1], t))) continue;
      const key = `${norm(r[1]).slice(0, 12)}|${[...new Set(r[4])].sort().join(',')}`;
      const g = groups.get(key) || { rx: r, books: [] };
      if (!g.books.includes(r[0])) g.books.push(r[0]);
      groups.set(key, g);
    }
    const map = new Map<string, Hit>();
    for (const g of groups.values()) g.rx[4].forEach((code, i) => {
      const h = map.get(code) || { code, n: 0, srcs: new Set<string>(), cites: [], w: 0 };
      h.n++; h.srcs.add(g.books[0]); h.cites.push({ g, name: g.rx[5][i] }); map.set(code, h);
    });
    this.hits = [...map.values()].map((h) => ({ ...h, w: Math.log1p(h.n) * (1 + 0.5 * (h.srcs.size - 1)) })).sort((a, b) => b.w - a.w);
    this.meta(this.hits.length ? `${groups.size} independent passages for ${terms.join(' · ')}` : `Nothing found for ${terms.join(' · ')}. Try a chip or a classical term.`);
    const max = this.hits[0]?.w || 1;
    this.el.querySelector('.cl-list')!.innerHTML = this.hits.slice(0, 25).map((h) => {
      const c = this.atlas.codes.find((x) => x.code === h.code);
      const name = c ? `<i lang="zh-Hans">${esc(c.zh)}</i> ${esc(c.pinyin)}` : `<i lang="zh-Hans">${esc(h.cites[0].name)}</i>`;
      return `<li data-c="${esc(h.code)}"><span class="cl-name">${name} <b>${esc(h.code)}</b>${c ? '' : ' <em>not on model</em>'}${PREG.has(h.code) ? ' <em class="w">pregnancy</em>' : ''}</span>
        <span class="cl-bar"><span style="width:${Math.round((h.w / max) * 100)}%"></span></span>
        <span class="cl-sub">${h.n} passage${h.n > 1 ? 's' : ''} · ${h.srcs.size} source${h.srcs.size > 1 ? 's' : ''}</span></li>`;
    }).join('');
    (this.el.querySelector('[data-clear]') as HTMLElement).hidden = false;
    this.ex.setFocusCodes(new Set(this.hits.map((h) => h.code)));
    if (this.hits[0]) this.pick(this.hits[0].code); else (this.el.querySelector('.cl-det') as HTMLElement).innerHTML = '';
  }

  private pick(code: string) {
    const h = this.hits.find((x) => x.code === code); if (!h) return;
    this.el.querySelectorAll<HTMLElement>('.cl-list li').forEach((li) => li.setAttribute('aria-current', String(li.dataset.c === code)));
    this.ex.selectCode(code);
    const warn: string[] = [];
    if (PREG.has(code)) warn.push('Traditionally avoided in pregnancy.');
    const amb = [...new Set(h.cites.map((c) => AMB[c.name]).filter(Boolean))];
    if (amb.length) warn.push(`The books' name is ambiguous: ${amb.join('; ')}.`);
    if (!this.atlas.codes.some((x) => x.code === code)) warn.push('Extra point or tender spot: not on the 3D model yet.');
    (this.el.querySelector('.cl-det') as HTMLElement).innerHTML = `${warn.length ? `<p class="cl-warn">${esc(warn.join(' '))}</p>` : ''}<ul>${h.cites.map(({ g }) => {
      const b = g.books[0];
      return `<li><span lang="zh-Hans">${esc(g.rx[2])}</span><small>${esc(b)}${BOOK[b] ? ` · ${esc(BOOK[b])}` : ''}${g.books.length > 1 ? ` · also in ${esc(g.books.slice(1).join(', '))}` : ''}</small></li>`;
    }).join('')}</ul>`;
  }

  clear() {
    this.input.value = ''; this.hits = [];
    this.el.querySelector('.cl-list')!.innerHTML = '';
    (this.el.querySelector('.cl-det') as HTMLElement).innerHTML = '';
    (this.el.querySelector('[data-clear]') as HTMLElement).hidden = true;
    this.el.querySelectorAll('.cl-chips button').forEach((b) => b.setAttribute('aria-pressed', 'false'));
    this.meta('Pick a symptom.');
    this.ex.setFocusCodes(null);
  }
}

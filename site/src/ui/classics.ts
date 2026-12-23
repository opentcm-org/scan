// Classics search: symptom -> points prescribed in pre-1912 acupuncture books, highlighted on the body.
// Data: public/classics/rx.json  [book, symptom_zh, quote, pattern, codes[], names[]]
//       public/classics/methods.json { code: { book: {needle, moxa, noNeedle, noMoxa, quote} } }
//       public/classics/concepts.json { concepts: {id: [classical terms]}, phrases: {"english phrase": [concept ids]} }
import type { Atlas } from '../data';
import { url } from '../data';
import type { Explorer } from './explorer';

type Rx = [string, string, string, string, string[], string[]];
interface Group { rx: Rx; books: string[]; cov: number }
interface Method { needle?: string; moxa?: string; noNeedle?: boolean; noMoxa?: boolean; quote: string }
type Mode = 'all' | 'moxa' | 'needle';
interface Hit { code: string; n: number; srcs: Set<string>; cites: { g: Group; name: string }[]; w: number }

const BOOK: Record<string, string> = {
  '针灸甲乙经': 'Jin, c. 259', '扁鹊神应针灸玉龙经': 'Yuan, c. 1329', '神应经': 'Ming, 1425', '针灸大成': 'Ming, 1601',
  '刺灸心法要诀': 'Qing, 1742', '针灸易学': 'Qing, 1798', '针灸集成': 'Qing, 1874',
};
const AMB: Record<string, string> = {
  '临泣': 'GB41 or GB15', '通谷': 'BL66 or KI20', '三里': 'ST36 or LI10', '百劳': 'EX-HN15 or GV14',
  '丹田': 'CV4, CV5 or CV6', '窍阴': 'GB44 or GB11', '五里': 'LI13 or LR10',
};
// Cautions for women in the classics (quoted), plus the two that only later texts add.
const WOMEN: Record<string, { tag: string; zh: string; en: string; src: string }[]> = {
  LI4: [{ tag: 'pregnancy', zh: '孕妇不宜针', en: 'not to be needled in pregnancy', src: '针灸大成' },
    { tag: 'pregnancy', zh: '妇人妊娠可泻不可补，补即堕胎', en: 'in pregnancy it may be drained, never tonified; tonifying causes miscarriage', src: '针灸大成' }],
  SP6: [{ tag: 'pregnancy', zh: '故今言妊妇不可针此穴', en: 'so it is now said this point must not be needled in pregnancy (after the story of 徐文伯)', src: '针灸大成' }],
  BL60: [{ tag: 'pregnancy', zh: '妊妇刺之落胎', en: 'needling it in pregnancy brings down the foetus', src: '针灸大成' }],
  CV4: [{ tag: 'pregnancy', zh: '娠妇禁针，若针而落胎', en: 'no needling in pregnancy; needling can cause miscarriage', src: '针灸大成 (citing 明堂)' }],
  CV5: [{ tag: 'women', zh: '女子禁不可刺灸中央，不幸使人绝子', en: 'in women, no needling or moxa at the centre; it can cause infertility', src: '针灸甲乙经' },
    { tag: 'women', zh: '妇人禁针、禁灸，犯之绝子', en: 'women: no needling, no moxa; breaking this causes infertility', src: '针灸大成 (citing 素问注)' }],
  GB21: [{ tag: 'pregnancy', zh: '', en: 'cautioned in pregnancy in modern teaching; 针灸大成 itself uses it after a miscarriage (堕胎后)', src: 'modern' }],
  BL67: [{ tag: 'pregnancy', zh: '', en: 'cautioned in pregnancy in modern teaching; 针灸大成 uses it to hasten labour (催孕妊)', src: 'modern' }],
};
const STOP = new Set('i have a an the my with and or of for to been diagnosed am is it in on at me feel feeling really very some what which points point help helpful would be that this from since got get suffer suffering from illness condition problem problems issue issues bad'.split(' '));
const EXAMPLES = ['low back pain', 'insomnia', 'I have a cold damp illness', "anxiety and can't sleep", 'headache on one side', 'diagnosed with IBS', 'period pain', 'cold stomach with diarrhoea'];
const CN: Record<string, number> = { 一: 1, 二: 2, 三: 3, 四: 4, 五: 5, 六: 6, 七: 7, 八: 8, 九: 9, 十: 10, 百: 100 };
function cnNum(t: string): string {
  if (t === '半') return '½';
  const m = t.match(/^([二三四五六七八九])七$/); if (m) return String(CN[m[1]] * 7);
  let n = 0, cur = 0;
  for (const ch of t) { const v = CN[ch]; if (v === undefined) continue; if (v >= 10) { n += (cur || 1) * v; cur = 0; } else cur = v; }
  return String(n + cur || t);
}
const needleEn = (v: string) => { const u = v.slice(-1); return `${cnNum(v.slice(0, -1))} ${u === '寸' ? 'cun' : 'fen'} deep`; };
const moxaEn = (v: string) => v === '随年壮' ? 'cones = your age' : `${cnNum(v.replace('壮', ''))} cones`;
const fixText = (s: string) => s.replace(/香港脚/g, '脚气');
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!);
const norm = (s: string) => s.replace(/[^一-鿿]/g, '');
function has(text: string, t: string) {
  let i = text.indexOf(t);
  while (i !== -1) { if (t[0] === '不' || i === 0 || text[i - 1] !== '不') return true; i = text.indexOf(t, i + 1); }
  return false;
}

export class Classics {
  private rx: Rx[] = [];
  private concepts: Record<string, string[]> = {};
  private phrases: Record<string, string[]> = {};
  private hits: Hit[] = [];
  private methods: Record<string, Record<string, Method>> = {};
  private mode: Mode = 'all';
  private cur: string | null = null;
  private syncing = false;
  private el: HTMLElement;

  constructor(private ex: Explorer, private atlas: Atlas, panel: HTMLElement) {
    this.el = document.createElement('section');
    this.el.className = 'psec classics';
    this.el.innerHTML = `<h3><span>Classics · 古籍取穴</span><button type="button" data-clear hidden>Clear</button></h3>
      <form class="cl-q"><input type="search" placeholder="Describe it, e.g. cold stomach with loose stools" aria-label="Describe your symptoms" autocomplete="off"></form><p class="cl-read"></p>
      <div class="cl-chips"></div><div class="cl-mode" role="group" aria-label="Method"><button type="button" data-m="all" aria-pressed="true">All</button><button type="button" data-m="moxa" aria-pressed="false">Moxa 灸</button><button type="button" data-m="needle" aria-pressed="false">Needle 针</button></div><p class="cl-meta">Loading…</p><ol class="cl-list"></ol><div class="cl-det" aria-live="polite"></div>
      <p class="cl-note">Pre-1912 texts, original wording. Historical sources, not medical advice; needling is for practitioners.</p>`;
    panel.querySelector('.panel-head')!.after(this.el);
    this.el.querySelector('form')!.addEventListener('submit', (e) => { e.preventDefault(); this.run(); });
    this.el.querySelector('[data-clear]')!.addEventListener('click', () => this.clear());
    this.el.querySelector('.cl-list')!.addEventListener('click', (e) => {
      const li = (e.target as HTMLElement).closest('li[data-c]') as HTMLElement | null; if (li) this.pick(li.dataset.c!);
    });
    this.el.querySelector('.cl-mode')!.addEventListener('click', (e) => {
      const b = (e.target as HTMLElement).closest('button[data-m]') as HTMLElement | null; if (!b) return;
      this.mode = b.dataset.m as Mode;
      this.el.querySelectorAll<HTMLElement>('.cl-mode button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      if (this.hits.length) this.render();
    });
    ex.onSelect = (pt) => {
      if (this.syncing || !pt || pt.code === this.cur) return;
      if (this.visible().some((h) => h.code === pt.code)) this.show(pt.code);
    };
    this.load();
  }

  /** Aggregate the books' instructions for one point. */
  private method(code: string) {
    const m = this.methods[code] || {}; const books = Object.values(m);
    const first = <K extends keyof Method>(k: K) => (m['甲乙经']?.[k] ?? m['针灸大成']?.[k]) as Method[K] | undefined;
    return { needle: first('needle') as string | undefined, moxa: first('moxa') as string | undefined,
      noNeedle: books.some((b) => b.noNeedle), noMoxa: books.some((b) => b.noMoxa), any: books.length > 0 };
  }
  private visible() {
    if (this.mode === 'all') return this.hits;
    return this.hits.filter((h) => { const m = this.method(h.code);
      return this.mode === 'moxa' ? !m.noMoxa && !!m.moxa : !m.noNeedle && !!m.needle; });
  }

  private get input() { return this.el.querySelector('input')!; }

  private async load() {
    try {
      const get = (f: string) => fetch(url(`classics/${f}`)).then((r) => r.json());
      const [rx, cp, mt] = await Promise.all([get('rx.json'), get('concepts.json'), get('methods.json').catch(() => ({}))]);
      this.rx = rx; this.concepts = cp.concepts; this.phrases = cp.phrases; this.methods = mt;
      const chips = this.el.querySelector('.cl-chips')!;
      chips.innerHTML = EXAMPLES.map((k) => `<button type="button" data-k="${esc(k)}">${esc(k)}</button>`).join('');
      chips.addEventListener('click', (e) => {
        const b = (e.target as HTMLElement).closest('button[data-k]') as HTMLElement | null; if (!b) return;
        this.input.value = b.dataset.k!; this.run();
      });
      this.meta(`${rx.length.toLocaleString()} passages from ${new Set(rx.map((r: Rx) => r[0])).size} books. Describe what's going on in your own words, or try an example.`);
    } catch (e) { console.error(e); this.meta('Could not load the classics data.'); }
  }
  private meta(s: string) { this.el.querySelector('.cl-meta')!.textContent = s; }

  /** English (or Chinese) free text -> concept groups of classical terms. */
  private parse(q: string) {
    const groups = new Map<string, string[]>(); const unknown: string[] = [];
    for (const zh of q.match(/[\u4e00-\u9fff]+/g) || []) groups.set(zh, [zh]);
    const words = q.toLowerCase().replace(/[’]/g, "'").match(/[a-z']+(?:-[a-z]+)?/g) || [];
    for (let i = 0; i < words.length;) {
      let hit = false;
      for (let n = 4; n >= 1 && !hit; n--) {
        const ph = words.slice(i, i + n).join(' ');
        const ids = this.phrases[ph] || (n === 1 && ph.endsWith('s') ? this.phrases[ph.slice(0, -1)] : undefined);
        if (ids) { for (const id of ids) groups.set(id, this.concepts[id]); i += n; hit = true; }
      }
      if (!hit) { if (!STOP.has(words[i])) unknown.push(words[i]); i++; }
    }
    return { groups, unknown };
  }

  run() {
    const raw = this.input.value.trim(); if (!raw) { this.clear(); return; }
    const { groups: G, unknown } = this.parse(raw);
    this.el.querySelectorAll<HTMLElement>('.cl-chips button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.k === raw)));
    const read = [...G.entries()].map(([k, ts]) => `<span class="cl-c"><b>${esc(k)}</b> <i lang="zh-Hans">${esc(ts.slice(0, 4).join(' '))}</i></span>`).join('');
    (this.el.querySelector('.cl-read') as HTMLElement).innerHTML = G.size
      ? `Read as: ${read}${unknown.length ? `<span class="cl-unk">not understood: ${esc(unknown.join(', '))}</span>` : ''}`
      : unknown.length ? `<span class="cl-unk">Not understood: ${esc(unknown.join(', '))}. Try a body part or symptom, e.g. stomach, cold, can't sleep.</span>` : '';
    const all = new Map<string, Group>();
    for (const r of this.rx) {
      let cov = 0; for (const ts of G.values()) if (ts.some((t) => has(r[1], t))) cov++;
      if (!cov) continue;
      const key = `${norm(r[1]).slice(0, 12)}|${[...new Set(r[4])].sort().join(',')}`;
      const g = all.get(key) || { rx: r, books: [], cov };
      if (!g.books.includes(r[0])) g.books.push(r[0]);
      all.set(key, g);
    }
    const best = Math.max(0, ...[...all.values()].map((g) => g.cov));
    let tier = [...all.values()].filter((g) => g.cov >= best);
    if (tier.length < 5) tier = [...all.values()].filter((g) => g.cov >= Math.max(1, best - 1));
    const groups = new Map(tier.map((g, i) => [String(i), g]));
    const map = new Map<string, Hit>();
    for (const g of groups.values()) g.rx[4].forEach((code, i) => {
      const h = map.get(code) || { code, n: 0, srcs: new Set<string>(), cites: [], w: 0 };
      h.n++; h.srcs.add(g.books[0]); h.cites.push({ g, name: g.rx[5][i] }); map.set(code, h);
    });
    this.hits = [...map.values()].map((h) => ({ ...h, w: Math.log1p(h.n) * (1 + 0.5 * (h.srcs.size - 1)) })).sort((a, b) => b.w - a.w);
    this.meta(this.hits.length ? `${groups.size} independent passage${groups.size > 1 ? 's' : ''}${G.size > 1 ? `, matching ${best} of ${G.size} things you described` : ''}.` : G.size ? 'No passages match that combination. Try fewer words.' : 'Describe a symptom or body part.');
    (this.el.querySelector('[data-clear]') as HTMLElement).hidden = false;
    this.render();
  }

  private badges(code: string) {
    const m = this.method(code); const b: string[] = [];
    if (m.noNeedle) b.push('<em class="w">no needle</em>'); else if (m.needle) b.push(`<em>针 ${esc(cnNum(m.needle.slice(0, -1)))}${m.needle.endsWith('寸') ? ' cun' : ' fen'}</em>`);
    if (m.noMoxa) b.push('<em class="w">no moxa</em>'); else if (m.moxa) b.push(`<em>灸 ${esc(m.moxa === '随年壮' ? 'by age' : cnNum(m.moxa.replace('壮', '')))}</em>`);
    if (WOMEN[code]) b.push(`<em class="w">${WOMEN[code][0].tag === 'women' ? 'women' : 'pregnancy'}</em>`);
    if (!this.atlas.codes.some((x) => x.code === code)) b.push('<em>not on model</em>');
    return b.join(' ');
  }

  private render() {
    const vis = this.visible();
    const max = vis[0]?.w || 1;
    this.el.querySelector('.cl-list')!.innerHTML = vis.length ? vis.slice(0, 25).map((h) => {
      const c = this.atlas.codes.find((x) => x.code === h.code);
      const name = c ? `<i lang="zh-Hans">${esc(c.zh)}</i> ${esc(c.pinyin)}` : `<i lang="zh-Hans">${esc(h.cites[0].name)}</i>`;
      return `<li data-c="${esc(h.code)}"><span class="cl-name">${name} <b>${esc(h.code)}</b></span><span class="cl-badges">${this.badges(h.code)}</span>
        <span class="cl-bar"><span style="width:${Math.round((h.w / max) * 100)}%"></span></span>
        <span class="cl-sub">${h.n} passage${h.n > 1 ? 's' : ''} · ${h.srcs.size} source${h.srcs.size > 1 ? 's' : ''}</span></li>`;
    }).join('') : `<li class="cl-empty">${this.mode === 'all' ? '' : `No ${this.mode === 'moxa' ? 'moxa' : 'needling'} points for this in the books' point entries.`}</li>`;
    this.ex.setFocusCodes(new Set(vis.map((h) => h.code)));
    if (vis[0]) this.pick(vis[0].code); else (this.el.querySelector('.cl-det') as HTMLElement).innerHTML = '';
  }

  private pick(code: string) {
    this.syncing = true; this.ex.selectCode(code); this.syncing = false;
    this.show(code);
  }

  private show(code: string) {
    const h = this.hits.find((x) => x.code === code); if (!h) return;
    this.cur = code;
    this.el.querySelectorAll<HTMLElement>('.cl-list li').forEach((li) => li.setAttribute('aria-current', String(li.dataset.c === code)));
    const warn: string[] = [];
    const amb = [...new Set(h.cites.map((c) => AMB[c.name]).filter(Boolean))];
    if (amb.length) warn.push(`The books' name is ambiguous: ${amb.join('; ')}.`);
    if (!this.atlas.codes.some((x) => x.code === code)) warn.push('Extra point or tender spot: not on the 3D model yet.');
    const books = Object.entries(this.methods[code] || {});
    const how = books.length ? `<div class="cl-how"><b>How the books treat this point</b>${books.map(([b, m]) => {
      const parts = [m.noNeedle ? '<span class="w">needling forbidden</span>' : m.needle ? `needle ${esc(needleEn(m.needle))}` : '',
        m.noMoxa ? '<span class="w">moxa forbidden</span>' : m.moxa ? `moxa ${esc(moxaEn(m.moxa))}` : ''].filter(Boolean).join(' · ');
      return `<details><summary><span lang="zh-Hans">${esc(b)}</span>${BOOK[b] ? ` (${esc(BOOK[b])})` : b === '甲乙经' ? ' (Jin, c. 259)' : ''}: ${parts || 'no instruction found'}</summary><p lang="zh-Hans">${esc(fixText(m.quote).slice(0, 260))}${m.quote.length > 260 ? '…' : ''}</p></details>`;
    }).join('')}<small>Prohibitions can be conditional (for example 妇人, women only): open each line to read the text.</small></div>` : '';
    const tag = (q: string) => [/灸/.test(q) ? '<em>moxa named</em>' : '', /(?<!针灸)针(?!灸大成)|刺(?!痛)/.test(q) ? '<em>needle named</em>' : ''].join(' ');
    const wm = WOMEN[code] ? `<div class="cl-women"><b>For women</b>${WOMEN[code].map((w) => `<p>${w.zh ? `<span lang="zh-Hans">${esc(w.zh)}</span> · ` : ''}${esc(w.en)} <small>${esc(w.src)}</small></p>`).join('')}</div>` : '';
    (this.el.querySelector('.cl-det') as HTMLElement).innerHTML = `${wm}${warn.length ? `<p class="cl-warn">${esc(warn.join(' '))}</p>` : ''}${how}<ul>${h.cites.map(({ g }) => {
      const b = g.books[0];
      return `<li><span lang="zh-Hans">${esc(fixText(g.rx[2]))}</span> ${tag(g.rx[2])}<small>${esc(b)}${BOOK[b] ? ` · ${esc(BOOK[b])}` : ''}${g.books.length > 1 ? ` · also in ${esc(g.books.slice(1).join(', '))}` : ''}</small></li>`;
    }).join('')}</ul>`;
  }

  clear() {
    this.input.value = ''; this.hits = []; this.cur = null;
    this.el.querySelector('.cl-list')!.innerHTML = '';
    (this.el.querySelector('.cl-det') as HTMLElement).innerHTML = '';
    (this.el.querySelector('[data-clear]') as HTMLElement).hidden = true;
    this.el.querySelectorAll('.cl-chips button').forEach((b) => b.setAttribute('aria-pressed', 'false'));
    (this.el.querySelector('.cl-read') as HTMLElement).innerHTML = '';
    this.meta('Describe what is going on, or try an example.');
    this.ex.setFocusCodes(null);
  }
}

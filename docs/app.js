(() => {
  const host = location.hostname;
  const OWNER = host.endsWith('.github.io') ? host.split('.')[0] : 'cnj247-debug';
  const REPO = host.endsWith('.github.io') ? (location.pathname.split('/')[1] || 'chumpchange-growth') : 'chumpchange-growth';
  const GH = `https://github.com/${OWNER}/${REPO}`;
  const run = f => `${GH}/actions/workflows/${f}`;
  const JOBS = {
    audit: { file: 'audit.yml', name: 'Site audit', when: 'Mondays 6 AM CT' },
    keywords: { file: 'keywords.yml', name: 'Keyword finder', when: 'Mondays 7 AM CT' },
    blog: { file: 'blog.yml', name: 'Blog draft', when: 'Tuesdays 6 AM CT' },
    social: { file: 'social.yml', name: 'Social posts', when: 'Wednesdays 6 AM CT' },
    reddit: { file: 'reddit.yml', name: 'Reddit finder', when: 'Every 2 days, 8 AM CT' },
    digest: { file: 'digest.yml', name: 'Weekly digest email', when: 'Sundays 6 PM CT' },
    publish: { file: 'publish-draft.yml', name: 'Publish a draft', when: 'Only when you tap it' },
  };
  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const D = {};
  const COPY = [];
  const copyBtn = (text, label = 'Copy') => { COPY.push(text); return `<button class="btn sm" data-copy="${COPY.length - 1}">📋 ${label}</button>`; };
  const runBtn = k => `<a class="btn sm alt" href="${run(JOBS[k].file)}" target="_blank" rel="noopener">▶ Run now</a>`;
  const ago = iso => { if (!iso) return 'never'; const s = (Date.now() - new Date(iso)) / 1000; if (s < 3600) return Math.max(1, Math.round(s / 60)) + ' min ago'; if (s < 86400) return Math.round(s / 3600) + ' h ago'; return Math.round(s / 86400) + ' days ago'; };
  const ls = { get: k => { try { return JSON.parse(localStorage.getItem('ccg:' + k)); } catch { return null; } }, set: (k, v) => localStorage.setItem('ccg:' + k, JSON.stringify(v)) };
  const toast = m => { const t = $('#toast'); t.textContent = m; t.classList.add('show'); clearTimeout(t._t); t._t = setTimeout(() => t.classList.remove('show'), 1400); };

  async function load(n) { try { const r = await fetch(`data/${n}.json?t=${Date.now()}`); return r.ok ? r.json() : null; } catch { return null; } }

  const V = {};
  V.overview = () => {
    const a = D.audit, k = D.keywords, d = D.drafts, r = D.reddit, s = D.social;
    const bl = window.BACKLINKS || [], st = ls.get('backlinks') || {};
    const done = bl.filter(b => st[b.id] === 'done').length;
    const sc = a ? a.score : 0, col = sc >= 80 ? 'var(--lime)' : sc >= 50 ? 'var(--gold)' : 'var(--red)';
    const drafts = (d?.drafts || []).filter(x => x.status === 'draft');
    const ai = [s?.writer, d?.drafts?.[0]?.writer].includes('ai');
    return `
    <div class="card score"><div class="ring" style="--p:${sc};--c:${col}"><span>${a ? sc : '–'}</span></div>
      <div><h3>SEO health score</h3><div class="muted small">${a ? `${a.counts.high} high · ${a.counts.medium} medium · ${a.counts.low} low · checked ${ago(a.generated)}` : 'No audit yet'}</div>
      <div class="btns"><button class="btn sm" data-go="audit">See fixes</button>${runBtn('audit')}</div></div></div>
    <div class="grid">
      <div class="stat"><div class="n">${k?.suggestions ?? '–'}</div><div class="l">Real keywords</div></div>
      <div class="stat"><div class="n">${k?.topics?.length ?? '–'}</div><div class="l">Blog topics</div></div>
      <div class="stat"><div class="n">${drafts.length}</div><div class="l">Drafts to review</div></div>
      <div class="stat"><div class="n">${done}/${bl.length}</div><div class="l">Backlinks done</div></div>
    </div>
    ${!ai ? `<div class="card warn"><h3>⚡ Turn on the free AI writer (optional)</h3><div class="small">Everything runs without it, using templates built from your real casino data. Add a free Google AI Studio key as the repo secret <code>AI_API_KEY</code> and the blog posts, social posts and Reddit replies get written fresh by AI every week. <a href="${GH}#readme" target="_blank" rel="noopener">How (2 min)</a></div></div>` : ''}
    <h2>Top 3 fixes this week</h2>
    ${(a?.issues || []).slice(0, 3).map(issue).join('') || '<p class="muted">Run the audit.</p>'}
    <h2>Best blog topics</h2>
    <div class="card">${(k?.topics || []).slice(0, 5).map(t => `<div style="margin:6px 0"><b>${esc(t.title)}</b> <span class="muted small">· volume: unknown</span></div>`).join('') || 'Run the keyword finder.'}<div class="btns"><button class="btn sm" data-go="keywords">All topics</button></div></div>
    <h2>Reddit</h2>
    <div class="card">${r ? (r.status === 'ok' ? `${r.threads.filter(t => t.new).length} new questions to answer · ${r.threads.length} total` : `<span class="pill p-warn">blocked</span> Reddit blocked the robot this run; one-tap searches are ready.`) : 'Not run yet'} <div class="btns"><button class="btn sm" data-go="reddit">Open</button></div></div>
    <h2>Autopilot schedule</h2>
    <div class="card">${Object.entries(JOBS).map(([key, j]) => `<div class="row" style="padding:6px 0;border-bottom:1px solid rgba(255,255,255,.06)"><div><b>${j.name}</b><div class="muted small">${j.when} · last: ${ago(D[key === 'blog' ? 'drafts' : key]?.generated)}</div></div><a class="btn sm alt" href="${run(j.file)}" target="_blank" rel="noopener">▶ Run</a></div>`).join('')}
    <p class="muted small">"Run" opens GitHub; tap <b>Run workflow</b> there. Results land here in ~2-5 minutes.</p></div>`;
  };

  const issue = i => `<div class="card"><div class="row"><div><span class="pill p-${i.priority}">${i.priority}</span> <b>${esc(i.area)}</b></div><span class="muted small">#${i.rank ?? ''}</span></div>
    <div style="margin-top:6px">${esc(i.problem)}</div><div class="muted small">Page: ${esc(i.page)}</div>
    <div class="fix small"><b>Fix:</b> ${esc(i.fix).replace(/`([^`]+)`/g, '<code>$1</code>')}</div>
    ${i.detail ? `<details class="small"><summary>Details</summary><pre class="code">${esc(JSON.stringify(i.detail, null, 1))}</pre></details>` : ''}
    <div class="btns">${copyBtn(`${i.problem}\nPage: ${i.page}\nFix: ${i.fix}`, 'Copy fix')}</div></div>`;

  V.audit = () => {
    const a = D.audit; if (!a) return `<p>No audit yet. ${runBtn('audit')}</p>`;
    return `<div class="row"><h2>Site audit · ${a.score}/100</h2>${runBtn('audit')}</div>
    <p class="muted small">${a.pages_crawled} pages crawled · ${a.links_checked} links checked · ${a.broken_links.length} broken · ${ago(a.generated)}. ${esc(a.note)}</p>
    ${a.issues.map(issue).join('')}
    ${a.bot_blocked_links.length ? `<details class="card"><summary>${a.bot_blocked_links.length} links that block robots (probably fine, click to check by hand)</summary><ul class="clean small">${a.bot_blocked_links.map(b => `<li><a href="${esc(b.url)}" target="_blank" rel="noopener">${esc(b.url)}</a> (${b.status || esc(b.error)}) · ${esc(b.found_on.join(', '))}</li>`).join('')}</ul></details>` : ''}
    <details class="card"><summary>Pages crawled</summary>${a.pages.map(p => `<div class="small" style="margin:8px 0"><b>${esc(p.url)}</b> · ${p.status}<br>Title (${p.title_len ?? 0}): ${esc(p.title)}<br>Description (${p.desc_len ?? 0}): ${esc(p.desc)}<br>H1: ${esc((p.h1 || []).join(' | '))}</div>`).join('')}</details>`;
  };

  V.keywords = () => {
    const k = D.keywords; if (!k) return `<p>No keywords yet. ${runBtn('keywords')}</p>`;
    const q = ls.get('kwq') || '';
    const list = k.topics.filter(t => !q || (t.title + ' ' + t.keywords.join(' ')).toLowerCase().includes(q.toLowerCase()));
    return `<div class="row"><h2>Keyword & topic ideas</h2>${runBtn('keywords')}</div>
    <p class="muted small">${k.suggestions} real Google Autocomplete suggestions from ${k.seeds} seeds · ${k.new_this_week} new · ${ago(k.generated)}<br>${esc(k.volume_note)}</p>
    <div class="filters"><input type="search" id="kwq" placeholder="Filter (e.g. legit, myprize, alabama)" value="${esc(q)}"></div>
    ${list.slice(0, 60).map(t => `<div class="card"><div class="row"><b>${esc(t.title)}</b>${t.already_drafted ? '<span class="pill p-ok">drafted</span>' : ''}${t.has_referral ? '<span class="pill p-new">💰 your referral</span>' : ''}</div>
      <div class="muted small">volume: unknown · ${t.keywords.length} related searches · intent: ${esc(t.intent)}</div>
      <div class="small" style="margin:6px 0">${esc(t.ai_pick || t.why)}</div>
      <div>${t.keywords.slice(0, 10).map(w => `<span class="kw">${esc(w)}</span>`).join('')}</div>
      <div class="btns">${copyBtn(t.title, 'Copy topic')}<a class="btn sm alt" href="${run('blog.yml')}" target="_blank" rel="noopener">✍️ Write this (paste topic)</a></div></div>`).join('')}
    ${list.length > 60 ? `<p class="muted small">+${list.length - 60} more, filter to find them.</p>` : ''}`;
  };

  V.blog = () => {
    const d = D.drafts?.drafts || [];
    return `<div class="row"><h2>Blog drafts</h2>${runBtn('blog')}</div>
    <p class="muted small">A new draft lands every Tuesday from the top topic. Nothing goes on chumpchange.win until you publish it, and publishing only opens a pull request you approve.</p>
    ${d.map(x => `<div class="card"><div class="row"><b>${esc(x.title)}</b><span class="pill ${x.status === 'draft' ? 'p-medium' : 'p-ok'}">${esc(x.status)}</span></div>
      <div class="muted small">${x.words} words · ${x.writer === 'ai' ? 'AI written' : 'template'} · ${ago(x.created)}</div>
      <div class="small" style="margin-top:6px">${esc(x.description)}</div>
      <div class="btns"><a class="btn sm" href="${esc(x.file)}" target="_blank" rel="noopener">👀 Preview</a>${copyBtn(x.slug, 'Copy slug')}<a class="btn sm alt" href="${run('publish-draft.yml')}" target="_blank" rel="noopener">🚀 Publish (paste slug)</a></div></div>`).join('') || '<p class="muted">No drafts yet.</p>'}
    <details class="card small"><summary>How publishing works</summary><ol class="clean"><li>Preview the draft. Want changes? Edit <code>docs/drafts/&lt;slug&gt;.html</code> on GitHub (pencil icon).</li><li>Tap Publish → Run workflow → paste the slug → Run.</li><li>It opens a pull request on your ChumpChange repo adding <code>blog/&lt;slug&gt;.html</code>, the blog index and sitemap entry. Merge it and it's live.</li></ol></details>`;
  };

  V.reddit = () => {
    const r = D.reddit; if (!r) return `<p>Not run yet. ${runBtn('reddit')}</p>`;
    const th = r.threads || [];
    return `<div class="row"><h2>Reddit questions</h2>${runBtn('reddit')}</div>
    <p class="muted small">${ago(r.generated)} · ${esc(r.rules)}</p>
    ${r.status !== 'ok' ? `<div class="card warn small"><b>Heads up:</b> ${esc(r.blocked_note)}</div>` : ''}
    ${th.map(t => `<div class="card"><div class="row"><a href="${esc(t.url)}" target="_blank" rel="noopener"><b>${esc(t.title)}</b></a>${t.new ? '<span class="pill p-new">new</span>' : ''}</div>
      <div class="muted small">r/${esc(t.sub)} · ${t.age_days ?? '?'} days old · ${t.comments ?? '?'} comments · ${esc(t.type)}</div>
      <details class="small"><summary>Suggested reply</summary><div class="post" style="margin-top:6px">${esc(t.reply)}</div></details>
      <div class="btns">${copyBtn(t.reply, 'Copy reply')}<a class="btn sm alt" href="${esc(t.url)}" target="_blank" rel="noopener">Open thread</a></div></div>`).join('')}
    <h2>One-tap searches (newest first)</h2>
    <div class="card">${r.search_links.map(l => `<div style="margin:6px 0"><a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.label)}</a></div>`).join('')}</div>
    <h2>Reply templates</h2>
    ${Object.entries(r.templates).map(([k, v]) => `<div class="card"><b>${esc(k)}</b><div class="post small" style="margin-top:6px">${esc(v)}</div><div class="btns">${copyBtn(v)}</div></div>`).join('')}`;
  };

  V.backlinks = () => {
    const bl = window.BACKLINKS || [], st = ls.get('backlinks') || {};
    const done = bl.filter(b => st[b.id] === 'done').length;
    const cats = [...new Set(bl.map(b => b.cat))];
    return `<h2>Backlinks & listings</h2>
    <div class="card"><div class="row"><b>${done} of ${bl.length} done</b><span class="muted small">saved on this phone</span></div><div class="bar" style="margin-top:8px"><i style="width:${bl.length ? done / bl.length * 100 : 0}%"></i></div>
    <p class="small muted">All free and legit. No link swaps, no PBNs, no paid links: Google's spam policy can bury your site for those.</p></div>
    ${cats.map(c => `<h2>${esc(c)}</h2>` + bl.filter(b => b.cat === c).map(b => `<div class="card"><div class="row"><a href="${esc(b.url)}" target="_blank" rel="noopener"><b>${esc(b.name)}</b></a><span class="muted small">${esc(b.effort)}</span></div>
      <div class="small" style="margin-top:6px">${esc(b.how)}</div>
      <div class="status" data-id="${b.id}">${['todo', 'doing', 'done', 'skip'].map(s => `<button data-s="${s}" class="${(st[b.id] || 'todo') === s ? 'on' : ''}">${{ todo: 'To do', doing: 'Doing', done: '✅ Done', skip: 'Skip' }[s]}</button>`).join('')}</div></div>`).join('')).join('')}
    <h2>Outreach email templates</h2>
    ${(window.OUTREACH || []).map(o => `<div class="card"><b>${esc(o.name)}</b><div class="muted small">Subject: ${esc(o.subject)}</div><details class="small"><summary>Show email</summary><div class="post" style="margin-top:6px">${esc(o.body)}</div></details><div class="btns">${copyBtn(o.subject, 'Copy subject')}${copyBtn(o.body, 'Copy email')}</div></div>`).join('')}`;
  };

  V.social = () => {
    const s = D.social; if (!s) return `<p>Not run yet. ${runBtn('social')}</p>`;
    const P = s.posts;
    return `<div class="row"><h2>This week's posts</h2>${runBtn('social')}</div>
    <p class="muted small">${s.writer === 'ai' ? 'AI written' : 'Template'} · ${ago(s.generated)} · nothing is posted automatically</p>
    <h2>Facebook</h2>${(P.facebook || []).map(p => `<div class="card"><div class="post">${esc(p)}</div><div class="btns">${copyBtn(p)}<a class="btn sm alt" href="https://www.facebook.com/" target="_blank" rel="noopener">Open Facebook</a></div></div>`).join('')}
    <h2>X</h2>${(P.x || []).map(p => `<div class="card"><div class="post">${esc(p)}</div><div class="muted small">${p.length}/280</div><div class="btns">${copyBtn(p)}<a class="btn sm alt" href="https://x.com/intent/post?text=${encodeURIComponent(p)}" target="_blank" rel="noopener">Post on X</a></div></div>`).join('')}
    <h2>Pinterest</h2>${(P.pinterest || []).map(p => `<div class="card"><b>${esc(p.title)}</b><div class="small" style="margin-top:6px">${esc(p.description)}</div><div class="muted small">Board: ${esc(p.board)} · Link: ${esc(p.link)} · Image idea: ${esc(p.image_idea)}</div><div class="btns">${copyBtn(p.title, 'Copy title')}${copyBtn(p.description, 'Copy description')}<a class="btn sm alt" href="https://www.pinterest.com/pin-creation-tool/" target="_blank" rel="noopener">Make pin</a></div></div>`).join('')}
    <div class="card small"><b>Hashtags</b><div>${esc(s.hashtags)}</div><div class="btns">${copyBtn(s.hashtags)}</div></div>`;
  };

  let tab = (location.hash || '#overview').slice(1);
  function render() {
    if (!V[tab]) tab = 'overview';
    COPY.length = 0;
    document.querySelectorAll('#tabs button').forEach(b => { b.classList.toggle('on', b.dataset.tab === tab); if (b.dataset.tab === tab) b.scrollIntoView({ block: 'nearest', inline: 'center' }); });
    $('#main').innerHTML = V[tab]();
    const q = $('#kwq');
    if (q) q.addEventListener('input', e => { ls.set('kwq', e.target.value); const pos = e.target.selectionStart; render(); const n = $('#kwq'); n.focus(); n.setSelectionRange(pos, pos); });
  }
  document.addEventListener('click', async e => {
    const t = e.target.closest('[data-tab],[data-go],[data-copy],.status button');
    if (!t) return;
    if (t.dataset.tab || t.dataset.go) { tab = t.dataset.tab || t.dataset.go; history.replaceState(null, '', '#' + tab); render(); scrollTo(0, 0); return; }
    if (t.dataset.copy !== undefined) {
      const text = COPY[+t.dataset.copy];
      try { await navigator.clipboard.writeText(text); } catch { const ta = document.createElement('textarea'); ta.value = text; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove(); }
      toast('Copied!'); return;
    }
    if (t.dataset.s) { const id = t.parentElement.dataset.id, st = ls.get('backlinks') || {}; st[id] = t.dataset.s; ls.set('backlinks', st); render(); }
  });
  Promise.all(['audit', 'keywords', 'drafts', 'reddit', 'social', 'history'].map(async n => D[n] = await load(n))).then(render);
})();

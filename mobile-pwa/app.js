(function () {
  'use strict';

  const PAYLOAD = window.BF6_DATA || { meta: {}, weapons: [] };
  const WEAPONS = PAYLOAD.weapons || [];
  const YMETA = PAYLOAD.yield_meta || null;
  const YINSIGHTS = PAYLOAD.yield_insights || null;
  const WMAP = {};
  WEAPONS.forEach((w) => { WMAP[w.key] = w; });

  const FAV_STORAGE_KEY = 'bf6_hub_favs_v1';
  const THEME_STORAGE_KEY = 'bf6_hub_theme_v1';

  function loadFavs() {
    try {
      const raw = localStorage.getItem(FAV_STORAGE_KEY);
      const arr = raw ? JSON.parse(raw) : [];
      return Array.isArray(arr) ? arr : [];
    } catch (_) {
      return [];
    }
  }
  function saveFavs(list) {
    try { localStorage.setItem(FAV_STORAGE_KEY, JSON.stringify(list)); } catch (_) {}
  }

  (function initTheme() {
    try {
      const saved = localStorage.getItem(THEME_STORAGE_KEY);
      if (saved === 'light' || saved === 'dark') {
        document.documentElement.setAttribute('data-theme', saved);
      }
    } catch (_) {}
  })();

  const BANDS = [
    { id: 'all', label: '全部距离' },
    { id: '近', label: '近距 0–15m' },
    { id: '中近', label: '中近 15–35m' },
    { id: '中', label: '中距 35–60m' },
    { id: '远', label: '远距 60m+' }
  ];
  const CLASSES = [
    { id: 'all', label: '全部枪种' },
    { id: 'ar', label: '突击步枪' },
    { id: 'carbine', label: '卡宾枪' },
    { id: 'smg', label: '冲锋枪' },
    { id: 'lmg', label: '机枪' },
    { id: 'dmr', label: '射手步枪' },
    { id: 'sniper', label: '狙击步枪' },
    { id: 'shotgun', label: '霰弹枪' },
    { id: 'sidearm', label: '副武器' }
  ];

  const TERRAIN_GUIDE = {
    ar: ['街区掩体带、据点外围中距通道', '依托掩体在核心区间接敌，打完换位', '室内贴脸拼冲锋/霰弹，或开阔地对狙'],
    carbine: ['建筑边缘、楼梯走廊、巷战推进线', '跟队推进抢近中距先手，衔接轻快', '长视野开阔地持续对枪'],
    smg: ['室内房区、地下通道、窄巷据点内', '绕侧翼抢先手，10m 内腰射横移速撤', '40m 以上长直道正面拼步枪与机枪'],
    lmg: ['长走廊尽头、防守据点、窗口高台', '提前架枪封锁，靠大弹容压制换弹空档', '无预瞄冲点或在窄转角被贴身'],
    dmr: ['中远距高点、二线掩体后、开阔侧翼', '控速单点留回正间隔，压制步枪衰减区外', '近身遭遇战（腰射容错低）'],
    sniper: ['远端制高点、侧翼观察位、长封锁线', '卡胸口甜区选位，开几枪主动换位', '同点久留或中近距拼全自动'],
    shotgun: ['室内门框、楼梯拐角、必经窄口', '卡近身盲区一击脱离，掩体遮挡间隙', '缺乏掩体的开阔地带'],
    sidearm: ['主武器打空救急、转角补残血', '来不及换弹时切出收尾，退回掩体', '满血正面抗线或中远距对枪']
  };

  const state = {
    nav: 'hall',
    band: 'all',
    cls: 'all',
    tier: 'all',
    q: '',
    ttkMode: YMETA ? 'ettk' : 'raw',
    ttkBand: '中近',
    openKey: null,
    sheetMode: 'yield',
    openRole: null,
    yieldRoleIdx: -1,
    allFlipped: false,
    flippedKeys: {},
    favs: loadFavs()
  };

  function esc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function fmt(v, digits) {
    if (v == null || !isFinite(v)) return '—';
    return Number(v).toFixed(digits || 0);
  }

  function getTier(w, band) {
    const t = (w.meta && w.meta.tier) || {};
    return band === 'all' ? (t[w.meta.best] || 'T2') : (t[band] || null);
  }

  function sortScore(w, band) {
    const order = { T0: 0, T1: 1, T2: 2, T3: 3 };
    const t = getTier(w, band) || 'T9';
    const rk = (w.meta && w.meta.rank && (band === 'all' ? w.meta.rank[w.meta.best] : w.meta.rank[band])) || 99;
    return (order[t] !== undefined ? order[t] : 9) * 100 + rk;
  }

  function yieldBandMs(w, bandId) {
    if (!YMETA || !w.yield || !w.yield.c1) return Infinity;
    const bDef = YMETA.bands.find((b) => b[0] === bandId);
    if (!bDef) return w.yield.s1;
    let sum = 0;
    let wt = 0;
    for (let i = 0; i < YMETA.d.length; i++) {
      const d = YMETA.d[i];
      if (d >= bDef[1] && d < bDef[2]) {
        sum += w.yield.c1[i] * YMETA.prior[i];
        wt += YMETA.prior[i];
      }
    }
    return wt > 0 ? sum / wt : Infinity;
  }

  function filterList(source) {
    const q = state.q.trim().toLowerCase();
    return source.filter((w) => {
      if (state.cls !== 'all' && w.clsId !== state.cls) return false;
      if (state.band !== 'all' && !getTier(w, state.band)) return false;
      const t = getTier(w, state.band) || 'T3';
      if (state.tier === 'T0' && t !== 'T0') return false;
      if (state.tier === 'T0T1' && t !== 'T0' && t !== 'T1') return false;
      if (q) {
        const hay = (w.name + ' ' + w.en + ' ' + w.key + ' ' + w.cls + ' ' + ((w.meta && w.meta.arch) || '')).toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    }).sort((a, b) => sortScore(a, state.band) - sortScore(b, state.band));
  }

  function buildQuickCopyText(w) {
    if (w.yield) {
      const y = w.yield;
      const title = '优势区间(' + ((y.pf && y.pf.best_band) || '') + ')';
      return '【战地6配装参考】' + w.name + ' · ' + title + ' (eTTK ' + fmt(y.s0) + '→' + fmt(y.s1) + 'ms, 缩短' + fmt(y.g, 1) + '%)\n' +
        '推荐配件：' + ((y.it || []).map((x) => x[0] + '-' + x[1] + '(' + fmt(x[2]) + ')').join(' / ') || '保留原厂') + '\n' +
        '过渡顺序：' + ((y.path || []).map((p, i) => '#' + (i + 1) + ' ' + p[0] + '→' + p[1]).join('，') || '保留原厂');
    }
    const rk = (w.meta && w.meta.primary_role) || Object.keys(w.builds)[0];
    const bd = w.builds[rk];
    return '【战地6配装参考】' + w.name + ' · ' + bd.rc + ' (' + bd.c + '/' + w.budget + '点)\n' +
      '推荐配件：' + (bd.it || []).map((x) => x.slot_cn + '-' + x.cn + '(' + x.cost + ')').join(' / ');
  }

  function jumpToPeerBand(bandId, clsId) {
    state.openKey = null;
    renderSheet();
    state.nav = 'hall';
    state.q = '';
    const sb = document.getElementById('search-box');
    if (sb) sb.value = '';
    if (bandId && BANDS.some((b) => b.id === bandId)) state.band = bandId;
    if (clsId) state.cls = clsId;
    renderAll();
    window.scrollTo(0, 0);
  }

  function jumpToWeaponByNameOrKey(token) {
    const found = WEAPONS.find((w) => w.key === token || w.name === token);
    if (!found) return;
    state.nav = 'hall';
    state.band = 'all';
    state.cls = 'all';
    state.q = '';
    const sb = document.getElementById('search-box');
    if (sb) sb.value = '';
    renderAll();
    openWeaponSheet(found.key);
  }

  function cardHtml(w, bandForTier) {
    const t = getTier(w, bandForTier) || 'T2';
    const y = w.yield;
    const bp0 = w.bp && w.bp[0];
    let rightInfo = '';
    let speedPct = 65;
    if (w.clsId === 'sniper') {
      rightInfo = '甜区 ' + (w.sweet_spot || '无') + (y ? ' · ' + Math.round(y.s1) + 'ms' : '');
      speedPct = 78;
    } else if (y) {
      rightInfo = Math.round(y.s1) + 'ms · -' + fmt(y.g, 1) + '%';
      speedPct = Math.max(24, Math.min(96, Math.round(108 - (y.s1 - 450) / 14)));
    } else {
      rightInfo = Math.round(w.base.rpm) + 'RPM · ' + (bp0 ? bp0.btk + '枪/' + bp0.ttk + 'ms' : '');
    }
    const bestBand = (y && y.pf && y.pf.best_band) || ((w.meta && w.meta.best) || '近');
    const coreTxt = (y && y.pf && y.pf.core && y.pf.core[0] != null) ? (y.pf.core[0] + '–' + y.pf.core[1] + 'm') : ((w.meta && w.meta.arch) || '');
    const isFav = state.favs.indexOf(w.key) !== -1;
    const isFlipped = !!(state.allFlipped || state.flippedKeys[w.key]);

    let backSlotsHtml = '';
    let backPrioTxt = '原厂配置已较均衡，按需选配瞄具';
    let costLabel = '';
    if (y) {
      const nonStock = (y.it || []).filter((it) => !it[3]);
      const showItems = (nonStock.length ? nonStock : (y.it || [])).slice(0, 5);
      backSlotsHtml = showItems.map((it) => '<span class="back-slot-tag">' + esc(it[0] + '·' + it[1]) + '</span>').join('');
      if (y.path && y.path.length) {
        backPrioTxt = '先换：' + y.path.slice(0, 2).map((p, i) => '#' + (i + 1) + ' ' + p[0] + '→' + p[1]).join(' · ');
      }
      costLabel = fmt(y.cost) + '/' + fmt(y.bud) + '点';
    } else {
      const rk = (w.meta && w.meta.primary_role) || Object.keys(w.builds)[0];
      const bd = w.builds[rk];
      backSlotsHtml = (bd.it || []).slice(0, 5).map((it) => '<span class="back-slot-tag">' + esc(it.slot_cn + '·' + it.cn) + '</span>').join('');
      costLabel = bd.c + '/' + w.budget + '点';
    }

    return '<div class="w-flip-scene">' +
      '<div class="w-flip-card' + (isFlipped ? ' is-flipped' : '') + '" data-fcard="' + esc(w.key) + '">' +
        '<div class="w-face w-face-front" data-open-key="' + esc(w.key) + '">' +
          '<div class="w-card-head">' +
            '<div class="w-title-group">' +
              '<span class="tier-pill tier-' + esc(t) + '">' + esc(t) + '</span>' +
              '<span class="w-name">' + esc(w.name) + '</span>' +
              (isFav ? '<span class="fav-dot">已藏</span>' : '') +
              '<span class="w-cls">' + esc(w.cls) + '</span>' +
            '</div>' +
            '<div class="w-title-group">' +
              '<span class="dist-tag">优：' + esc(bestBand) + '</span>' +
              '<button type="button" class="flip-chip-btn" data-flip-key="' + esc(w.key) + '" aria-label="翻面速览配件">翻面</button>' +
            '</div>' +
          '</div>' +
          '<div class="w-card-sub">' +
            '<span>核心 ' + esc(coreTxt) + '</span>' +
            '<span class="mono pos">' + esc(rightInfo) + '</span>' +
          '</div>' +
          '<svg class="bar-svg" viewBox="0 0 100 5" preserveAspectRatio="none" aria-hidden="true"><rect class="bar-mod" x="0" y="0" width="' + speedPct + '" height="5"/></svg>' +
        '</div>' +

        '<div class="w-face w-face-back">' +
          '<div class="w-card-head">' +
            '<div class="w-title-group">' +
              '<span class="w-name">' + esc(w.name) + '</span>' +
              '<span class="badge-meta">' + esc(costLabel) + '</span>' +
            '</div>' +
            '<button type="button" class="flip-chip-btn" data-flip-key="' + esc(w.key) + '">正面</button>' +
          '</div>' +
          '<div class="back-slots">' + backSlotsHtml + '</div>' +
          '<div class="back-prio">' + esc(backPrioTxt) + '</div>' +
          '<div class="back-actions">' +
            '<button type="button" class="back-btn" data-qcopy="' + esc(w.key) + '">复制</button>' +
            '<button type="button" class="back-btn" data-qpeer="' + esc(bestBand) + '">同距竞品</button>' +
            '<button type="button" class="back-btn primary" data-open-key="' + esc(w.key) + '">曲线与弹匣</button>' +
          '</div>' +
        '</div>' +
      '</div>' +
    '</div>';
  }

  function openWeaponSheet(key) {
    state.openKey = key;
    state.openRole = null;
    state.yieldRoleIdx = -1;
    renderSheet();
  }

  function bindCards(container) {
    container.querySelectorAll('[data-flip-key]').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const k = btn.getAttribute('data-flip-key');
        const card = container.querySelector('[data-fcard="' + k + '"]');
        if (card) {
          const next = !card.classList.contains('is-flipped');
          card.classList.toggle('is-flipped', next);
          state.flippedKeys[k] = next;
        }
      });
    });

    container.querySelectorAll('[data-qcopy]').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const w = WMAP[btn.getAttribute('data-qcopy')];
        if (!w) return;
        const txt = buildQuickCopyText(w);
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(() => {
            btn.textContent = '已复制';
            setTimeout(() => { btn.textContent = '复制'; }, 1300);
          });
        }
      });
    });

    container.querySelectorAll('[data-qpeer]').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        jumpToPeerBand(btn.getAttribute('data-qpeer'), 'all');
      });
    });

    container.querySelectorAll('[data-open-key]').forEach((el) => {
      el.addEventListener('click', () => { openWeaponSheet(el.getAttribute('data-open-key')); });
    });

    container.querySelectorAll('[data-wkey]').forEach((el) => {
      el.addEventListener('click', () => { openWeaponSheet(el.getAttribute('data-wkey')); });
    });
  }

  function renderChips() {
    const bEl = document.getElementById('band-chips');
    bEl.innerHTML = BANDS.map((b) =>
      '<button type="button" class="chip' + (state.band === b.id ? ' active' : '') + '" data-band="' + b.id + '">' + esc(b.label) + '</button>'
    ).join('');
    bEl.querySelectorAll('button').forEach((btn) => {
      btn.addEventListener('click', () => { state.band = btn.getAttribute('data-band'); renderAll(); });
    });

    const cEl = document.getElementById('cls-chips');
    cEl.innerHTML = CLASSES.map((c) =>
      '<button type="button" class="chip' + (state.cls === c.id ? ' active' : '') + '" data-cls="' + c.id + '">' + esc(c.label) + '</button>'
    ).join('');
    cEl.querySelectorAll('button').forEach((btn) => {
      btn.addEventListener('click', () => { state.cls = btn.getAttribute('data-cls'); renderAll(); });
    });
  }

  function renderHall() {
    const list = filterList(WEAPONS);
    document.getElementById('count-label').textContent = '匹配 ' + list.length + ' 把武器';
    const flipAllBtn = document.getElementById('flip-all-btn');
    if (flipAllBtn) {
      flipAllBtn.textContent = state.allFlipped ? '恢复正面' : '全部翻面';
      flipAllBtn.classList.toggle('active', state.allFlipped);
    }
    const wrap = document.getElementById('weapon-cards');
    wrap.innerHTML = list.length ? list.map((w) => cardHtml(w, state.band)).join('') : '<div class="mini-box">无匹配武器，请调整上方距离或枪种条件</div>';
    bindCards(wrap);
  }

  function renderTtk() {
    const mChips = document.getElementById('ttk-mode-chips');
    if (YMETA) {
      const modes = [
        { id: 'ettk', label: '推荐配置期望 eTTK（含散布/点射/换弹）' },
        { id: 'raw', label: '素体纯理论 TTK（100% 命中）' }
      ];
      mChips.innerHTML = modes.map((m) =>
        '<button type="button" class="chip' + (state.ttkMode === m.id ? ' active' : '') + '" data-tm="' + m.id + '">' + esc(m.label) + '</button>'
      ).join('');
      mChips.querySelectorAll('button').forEach((btn) => {
        btn.addEventListener('click', () => { state.ttkMode = btn.getAttribute('data-tm'); renderTtk(); });
      });
    } else {
      mChips.innerHTML = '';
    }

    document.getElementById('ttk-desc').textContent = state.ttkMode === 'ettk'
      ? '全自动推荐配置期望耗时（60% 压枪基准 · 越低越快 · 点击查看单枪配件）'
      : '全自动素体 100 血上胸理论耗时（仅计射速与初速延迟）';

    const tChips = document.getElementById('ttk-chips');
    const tbands = [
      { id: '近', label: '近距 0–15m' },
      { id: '中近', label: '中近 15–35m' },
      { id: '中', label: '中距 35–60m' },
      { id: '远', label: '远距 60m+' }
    ];
    tChips.innerHTML = tbands.map((b) =>
      '<button type="button" class="chip' + (state.ttkBand === b.id ? ' active' : '') + '" data-tb="' + b.id + '">' + esc(b.label) + '</button>'
    ).join('');
    tChips.querySelectorAll('button').forEach((btn) => {
      btn.addEventListener('click', () => { state.ttkBand = btn.getAttribute('data-tb'); renderTtk(); });
    });

    const valOf = (w) => state.ttkMode === 'ettk' ? yieldBandMs(w, state.ttkBand) : w.bands[state.ttkBand];
    const autos = WEAPONS.filter((w) => ['ar', 'carbine', 'smg', 'lmg'].indexOf(w.clsId) !== -1)
      .sort((a, b) => valOf(a) - valOf(b));
    const minV = valOf(autos[0]);
    const maxV = valOf(autos[autos.length - 1]);
    const listEl = document.getElementById('ttk-list');
    listEl.innerHTML = autos.map((w, idx) => {
      const val = valOf(w);
      const wPct = Math.round(100 - ((val - minV) / Math.max(1, maxV - minV)) * 75);
      const t = w.meta.tier[state.ttkBand];
      return '<div class="w-card" data-wkey="' + esc(w.key) + '">' +
        '<div class="w-card-head">' +
          '<div class="w-title-group">' +
            '<span class="mono w-cls">#' + (idx + 1) + '</span>' +
            '<span class="tier-pill tier-' + esc(t) + '">' + esc(t) + '</span>' +
            '<span class="w-name">' + esc(w.name) + '</span>' +
            '<span class="w-cls">' + esc(w.cls) + '</span>' +
          '</div>' +
          '<span class="mono"><strong>' + Math.round(val) + ' ms</strong></span>' +
        '</div>' +
        '<svg class="bar-svg" viewBox="0 0 100 5" preserveAspectRatio="none"><rect class="bar-mod" x="0" y="0" width="' + wPct + '" height="5"/></svg>' +
      '</div>';
    }).join('');
    bindCards(listEl);
  }

  function renderFavs() {
    const favWeapons = state.favs.map((k) => WMAP[k]).filter(Boolean);
    document.getElementById('fav-count').textContent = '已收藏 ' + favWeapons.length + ' 把武器（仅存本机）';
    const wrap = document.getElementById('fav-cards');
    wrap.innerHTML = favWeapons.length
      ? favWeapons.map((w) => cardHtml(w, 'all')).join('')
      : '<div class="mini-box">暂无收藏武器。打开任意武器详情后点击右上角「收藏」即可收纳于此。</div>';
    bindCards(wrap);
  }

  /* ---------- Progressive Bento Flip Cards for Data Guide Tab ---------- */
  function renderRules() {
    const el = document.getElementById('rules-content');
    if (!YINSIGHTS) {
      el.innerHTML = '<div class="rule-card"><h3>配装参考说明</h3><p>常规配件不改变伤害衰减分段，建议围绕原厂优势射程优先配置握把与弹匣。</p></div>';
      return;
    }
    const I = YINSIGHTS;
    const T = I.types || { top: [], worst: [], free: [], has_free: 0, n_auto: 44 };
    const F = I.facts || {};
    const dim = I.dim || {};
    const mg = I.mags || {};

    const allocBars = (I.alloc || []).slice(0, 6).map((a) => {
      const bud = a.budget || 100;
      const segs = [['瞄具预留', a.reserved]].concat(a.parts || []);
      let x = 0;
      const rects = segs.map((s, idx) => {
        const w = (100 * s[1]) / bud;
        if (w <= 0.3) return '';
        const r = '<rect class="seg-c' + (idx % 8) + '" x="' + x.toFixed(2) + '" y="0" width="' + w.toFixed(2) + '" height="10"/>';
        x += w;
        return r;
      }).join('');
      const top2 = (a.parts || []).slice(0, 2).map((p) => p[0] + Math.round(p[1])).join(' · ');
      return '<div class="mini-box">' +
        '<div class="mini-box-row"><strong>' + esc(a.cls_name) + '</strong><span class="w-cls mono">' + esc(top2) + '</span></div>' +
        '<svg class="alloc-svg" viewBox="0 0 100 10" preserveAspectRatio="none">' + rects + '</svg>' +
      '</div>';
    }).join('');

    const topPills = (T.top || []).slice(0, 6).map((item) =>
      '<span class="pill pill-good mono">' + esc(item[0][1]) + ' ' + fmt(item[1], 1) + 'ms/点</span>'
    ).join(' ');
    const freeStr = (T.free || []).slice(0, 4).map((x) => x[0][0] + '·' + x[0][1] + '(' + x[1] + '把)').join('、');
    const worstStr = (T.worst || []).slice(0, 4).map((x) => x[0][1] + '(+' + Math.round(x[1]) + 'ms)').join('、');

    const ratio = (a, b) => (F[a] && F[b]) ? Math.round(F[a] / F[b]) + '×' : '—';
    const pctDelta = (a, b) => (F[a] && F[b]) ? ((F[a] / F[b] >= 1 ? '+' : '') + Math.round((F[a] / F[b] - 1) * 100) + '%') : '—';

    const clsJumpBoxes = (I.rules || []).slice(0, 6).map((r) => {
      const core = (r.core && r.core[0] != null) ? (r.core[0] + '–' + r.core[1] + 'm') : '甜区';
      const topBtns = (r.top || []).slice(0, 2).map((wn) =>
        '<button type="button" class="jump-tag-btn" data-jweapon="' + esc(wn) + '">' + esc(wn) + '</button>'
      ).join(' ');
      return '<div class="mini-box">' +
        '<div class="mini-box-row"><button type="button" class="jump-tag-btn" data-jcls="' + esc(r.cls) + '">' + esc(r.cls_name) + ' ↗</button><span class="w-cls mono">' + esc(core) + '</span></div>' +
        '<div class="prio-steps">' + topBtns + '</div>' +
      '</div>';
    }).join('');

    const terrainBack = (I.rules || []).slice(0, 4).map((r) => {
      const tr = TERRAIN_GUIDE[r.cls] || ['—', '—', '—'];
      return '<li><strong>' + esc(r.cls_name) + '：</strong>' + esc(tr[0]) + '；' + esc(tr[1]) + '。</li>';
    }).join('');

    el.innerHTML =
      // Flip Card 1: Budget Allocation
      '<div class="w-flip-scene"><div class="w-flip-card" data-rcard="1">' +
        '<div class="w-face w-face-front rule-card">' +
          '<h3><span>1. 100 点预算主要去向</span><button type="button" class="flip-chip-btn" data-rflip="1">翻面看要点</button></h3>' +
          '<div class="grid-2">' + allocBars + '</div>' +
        '</div>' +
        '<div class="w-face w-face-back rule-card">' +
          '<h3><span>1. 预算分配三条参考</span><button type="button" class="flip-chip-btn" data-rflip="1">返回分布</button></h3>' +
          '<ul>' +
            '<li><strong>下挂占比最高（均 30–34 点）：</strong>握把同时改善连射后坐与开镜衔接。</li>' +
            '<li><strong>弹匣看跑图节奏：</strong>' + (mg.n || 44) + ' 把全自动中 ' + (mg.bigger || 30) + ' 把中远推荐扩容；0–15m 近战图 ' + (mg.compact_close || 42) + ' 把小弹匣更快。</li>' +
            '<li><strong>栓狙留空余点：</strong>换出 30 点直拉枪栓后余点无需强凑负面枪口。</li>' +
          '</ul>' +
        '</div>' +
      '</div></div>' +

      // Flip Card 2: High-Yield & Swaps
      '<div class="w-flip-scene"><div class="w-flip-card" data-rcard="2">' +
        '<div class="w-face w-face-front rule-card">' +
          '<h3><span>2. 高性价比配件与前段收益</span><button type="button" class="flip-chip-btn" data-rflip="2">平替与提醒</button></h3>' +
          '<p>单点缩短毫秒靠前类型：</p><div class="back-slots">' + topPills + '</div>' +
          '<div class="mag-mini-box"><span>0点平替拿 <strong>' + (dim['0'] || 26) + '%</strong> · 一半预算拿 <strong>' + (dim['50'] || 71) + '%</strong> 提升</span><span class="pill pill-good">前段集中</span></div>' +
        '</div>' +
        '<div class="w-face w-face-back rule-card">' +
          '<h3><span>2. 零成本平替与高代价提醒</span><button type="button" class="flip-chip-btn" data-rflip="2">返回排行</button></h3>' +
          '<ul>' +
            '<li><strong>0 点同价提速（' + T.has_free + '/' + T.n_auto + ' 把可用）：</strong>' + esc(freeStr) + '。</li>' +
            '<li><strong>高代价功能件：</strong>' + esc(worstStr) + '（正面交火变慢，按隐蔽需求取舍）。</li>' +
            '<li><strong>控枪通用件：</strong>约 ' + ((I.stab && I.stab.stable_pct) || 56) + '% 推荐件在三档压枪下均占优。</li>' +
          '</ul>' +
        '</div>' +
      '</div></div>' +

      // Flip Card 3: Stance Spread & Fire Rhythm
      '<div class="w-flip-scene"><div class="w-flip-card" data-rcard="3">' +
        '<div class="w-face w-face-front rule-card">' +
          '<h3><span>3. 开火姿态与散布倍数</span><button type="button" class="flip-chip-btn" data-rflip="3">射击节奏</button></h3>' +
          '<div class="grid-2">' +
            '<div class="mini-box"><span class="w-cls">静止开镜</span><div class="kpi-val mono">' + fmt(F.ads_stand, 2) + '°</div><span class="pill pill-muted">精准基准</span></div>' +
            '<div class="mini-box"><span class="w-cls">移动开镜</span><div class="kpi-val mono warn-txt">' + fmt(F.ads_move, 2) + '°</div><span class="pill pill-warn">放大 ' + esc(ratio('ads_move', 'ads_stand')) + '</span></div>' +
            '<div class="mini-box"><span class="w-cls">跳跃开镜</span><div class="kpi-val mono neg">' + fmt(F.ads_jump, 2) + '°</div><span class="pill pill-bad">放大 ' + esc(ratio('ads_jump', 'ads_stand')) + '</span></div>' +
            '<div class="mini-box"><span class="w-cls">蹲/趴腰射</span><div class="kpi-val mono pos">' + fmt(F.hip_crouch, 2) + '°</div><span class="pill pill-good">' + esc(pctDelta('hip_crouch', 'hip_stand')) + ' / ' + esc(pctDelta('hip_prone', 'hip_stand')) + '</span></div>' +
          '</div>' +
        '</div>' +
        '<div class="w-face w-face-back rule-card">' +
          '<h3><span>3. 各距离开火节奏参考</span><button type="button" class="flip-chip-btn" data-rflip="3">返回角度</button></h3>' +
          '<ul>' +
            '<li><strong>0–10m 腰射横移/滑蹲：</strong>省去 200ms+ 开镜动作，近身快于开镜。</li>' +
            '<li><strong>10–40m 停步或秒蹲开镜：</strong>规避移动开镜 ' + esc(ratio('ads_move', 'ads_stand')) + ' 首发散布放大。</li>' +
            '<li><strong>40–50m+ 短点射：</strong>约 0.18–0.22s/发控速回正，远距快于按住连射。</li>' +
          '</ul>' +
        '</div>' +
      '</div></div>' +

      // Flip Card 4: Class Direct Jump & Terrain
      '<div class="w-flip-scene"><div class="w-flip-card" data-rcard="4">' +
        '<div class="w-face w-face-front rule-card">' +
          '<h3><span>4. 枪种代表（点击直跳配装）</span><button type="button" class="flip-chip-btn" data-rflip="4">地形参考</button></h3>' +
          '<div class="grid-2">' + clsJumpBoxes + '</div>' +
        '</div>' +
        '<div class="w-face w-face-back rule-card">' +
          '<h3><span>4. 主力枪种地形与隐私说明</span><button type="button" class="flip-chip-btn" data-rflip="4">返回跳转</button></h3>' +
          '<ul>' + terrainBack + '<li><strong>零权限离线：</strong>无外链与统计脚本，添加到主屏幕可断网秒查。</li></ul>' +
        '</div>' +
      '</div></div>';

    el.querySelectorAll('[data-rflip]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = btn.getAttribute('data-rflip');
        const c = el.querySelector('[data-rcard="' + id + '"]');
        if (c) c.classList.toggle('is-flipped');
      });
    });
    el.querySelectorAll('[data-jcls]').forEach((btn) => {
      btn.addEventListener('click', () => { jumpToPeerBand('all', btn.getAttribute('data-jcls')); });
    });
    el.querySelectorAll('[data-jweapon]').forEach((btn) => {
      btn.addEventListener('click', () => { jumpToWeaponByNameOrKey(btn.getAttribute('data-jweapon')); });
    });
  }

  function renderEttkChartSvg(w, y) {
    if (!YMETA || !y || !y.c0 || !y.c1) return '';
    const W = 520;
    const H = 162;
    const pl = 38;
    const pr = 14;
    const pt = 10;
    const pb = 24;
    const ds = YMETA.d;
    const cap = 3000;
    const ref = (YMETA.ref && YMETA.ref[w.clsId]) || [];
    const xOf = (d) => pl + ((W - pl - pr) * Math.log(d / ds[0])) / Math.log(ds[ds.length - 1] / ds[0]);
    const allVals = y.c0.concat(y.c1, ref);
    const ymax = Math.min(cap, Math.max.apply(null, allVals) * 1.06);
    const yOf = (v) => pt + (H - pt - pb) * (1 - Math.min(v, ymax) / Math.max(1, ymax));
    const mkPath = (arr) => arr.map((v, i) => (i ? 'L' : 'M') + xOf(ds[i]).toFixed(1) + ',' + yOf(v).toFixed(1)).join('');
    const areaPath = mkPath(y.c1) + ' L' + xOf(ds[ds.length - 1]).toFixed(1) + ',' + (H - pb).toFixed(1) + ' L' + xOf(ds[0]).toFixed(1) + ',' + (H - pb).toFixed(1) + ' Z';

    const ticks = [0, 0.5, 1].map((f) => Math.round((ymax * f) / 100) * 100);
    const grid = ticks.map((t) =>
      '<line class="ettk-grid" x1="' + pl + '" x2="' + (W - pr) + '" y1="' + yOf(t).toFixed(1) + '" y2="' + yOf(t).toFixed(1) + '"/>' +
      '<text class="ettk-txt" x="' + (pl - 5) + '" y="' + (yOf(t) + 3).toFixed(1) + '" text-anchor="end">' + t + '</text>'
    ).join('');
    const xticks = [3, 10, 20, 30, 50, 75, 110, 150].filter((d) => ds.indexOf(d) !== -1).map((d) =>
      '<text class="ettk-txt" x="' + xOf(d).toFixed(1) + '" y="' + (H - 7) + '" text-anchor="middle">' + d + 'm</text>'
    ).join('');
    const dots = y.c1.map((v, i) =>
      '<circle class="ettk-dot" data-mdi="' + i + '" cx="' + xOf(ds[i]).toFixed(1) + '" cy="' + yOf(v).toFixed(1) + '" r="2.7"/>'
    ).join('');
    const hits = ds.map((d, i) => {
      const x0 = i ? (xOf(ds[i - 1]) + xOf(d)) / 2 : pl;
      const x1 = i < ds.length - 1 ? (xOf(d) + xOf(ds[i + 1])) / 2 : W - pr;
      return '<rect class="ettk-hit" data-midx="' + i + '" x="' + x0.toFixed(1) + '" y="' + pt + '" width="' + (x1 - x0).toFixed(1) + '" height="' + (H - pt - pb) + '"/>';
    }).join('');

    return '<div id="m-chart-hud" class="chart-hud-mini mono"><span>轻触或停留在距离节点看原厂/推荐差值</span><span>实线:推荐 · 虚线:原厂</span></div>' +
      '<svg id="m-ettk-svg" class="ettk-svg" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="各距离 eTTK 曲线">' +
        '<defs><linearGradient id="mBestGrad" x1="0" y1="0" x2="0" y2="1">' +
          '<stop offset="0%" stop-color="#3b82f6" stop-opacity="0.24"/>' +
          '<stop offset="100%" stop-color="#3b82f6" stop-opacity="0"/>' +
        '</linearGradient></defs>' +
        grid + xticks +
        '<path class="ettk-area" d="' + areaPath + '"/>' +
        (ref.length ? '<path class="ettk-ref" d="' + mkPath(ref) + '"/>' : '') +
        '<path class="ettk-stock" d="' + mkPath(y.c0) + '"/>' +
        '<path class="ettk-best" d="' + mkPath(y.c1) + '"/>' +
        '<line id="m-xhair" class="ettk-xhair hidden" x1="0" x2="0" y1="' + pt + '" y2="' + (H - pb) + '"/>' +
        dots + hits +
      '</svg>';
  }

  function bindSheetChart(w) {
    const svg = document.getElementById('m-ettk-svg');
    const hud = document.getElementById('m-chart-hud');
    const xline = document.getElementById('m-xhair');
    if (!svg || !hud || !YMETA || !w || !w.yield) return;
    const ds = YMETA.d;
    const y = w.yield;
    const ref = (YMETA.ref && YMETA.ref[w.clsId]) || [];

    const showAt = (idx) => {
      const d = ds[idx];
      const s0 = y.c0[idx];
      const s1 = y.c1[idx];
      const delta = s1 - s0;
      svg.querySelectorAll('.ettk-dot.hot').forEach((n) => n.classList.remove('hot'));
      const dot = svg.querySelector('[data-mdi="' + idx + '"]');
      if (dot && xline) {
        dot.classList.add('hot');
        const cx = dot.getAttribute('cx');
        xline.setAttribute('x1', cx);
        xline.setAttribute('x2', cx);
        xline.classList.remove('hidden');
      }
      const dHtml = delta <= 0 ? '<span class="pos">' + delta + 'ms</span>' : '<span class="neg">+' + delta + 'ms</span>';
      const refHtml = ref[idx] != null ? (' · 同类中位 ' + ref[idx] + 'ms') : '';
      hud.innerHTML = '<span><strong>' + d + 'm</strong></span>' +
        '<span>推荐 <strong>' + s1 + 'ms</strong> / 原厂 ' + s0 + 'ms (' + dHtml + ')' + refHtml + '</span>';
    };

    svg.querySelectorAll('[data-midx]').forEach((col) => {
      const idx = parseInt(col.getAttribute('data-midx'), 10);
      col.addEventListener('mouseenter', () => showAt(idx));
      col.addEventListener('click', () => showAt(idx));
    });
  }

  function statBoxHtml(label, bVal, mVal) {
    if (bVal == null) return '';
    const b = Math.round(bVal);
    const m = mVal != null ? Math.round(mVal) : b;
    const d = m - b;
    const dHtml = d > 0 ? ' <span class="pos">+' + d + '</span>' : (d < 0 ? ' <span class="neg">' + d + '</span>' : '');
    const bPct = Math.min(100, Math.max(2, b));
    const mPct = Math.min(100, Math.max(2, m));
    return '<div class="mini-box">' +
      '<div class="mini-box-row"><span class="w-cls">' + esc(label) + '</span><span class="mono">' + b + '→<strong>' + m + '</strong>' + dHtml + '</span></div>' +
      '<svg class="bar-svg" viewBox="0 0 100 6" preserveAspectRatio="none">' +
        '<rect class="bar-base" x="0" y="0" width="' + bPct + '" height="6"/>' +
        '<rect class="bar-mod" x="0" y="0" width="' + mPct + '" height="6"/>' +
      '</svg>' +
    '</div>';
  }

  /* ---------- Focused Progressive Sheet Body ---------- */
  function renderYieldSheetBody(w, modeSwitchHtml) {
    const y = w.yield;
    const pf = y.pf || {};
    const fxTxt = (y.fx || []).map((f) => f[0] + '(' + f[1] + '点)').join('、');

    const roles = y.ro || [];
    const curRole = (state.yieldRoleIdx >= 0 && roles[state.yieldRoleIdx]) ? roles[state.yieldRoleIdx] : null;
    const roleChips = '<button type="button" class="chip' + (!curRole ? ' active' : '') + '" data-yrole="-1">优势默认</button>' +
      roles.map((r, i) => '<button type="button" class="chip' + (state.yieldRoleIdx === i ? ' active' : '') + '" data-yrole="' + i + '">' + esc(r[0]) + '</button>').join('');

    const activeItems = curRole ? (curRole[5] || []) : (y.it || []);
    const attCapsules = activeItems.map((it, idx) => {
      const c = (!curRole && y.ct && y.ct[it[5]]) || null;
      const yBadge = it[3] ? '原厂保留' : (c && c[1] != null ? (fmt(c[1], 1) + ' ms/点') : (c ? ('-' + fmt(c[0]) + 'ms') : (fmt(it[2]) + '点')));
      const stab = it[3] ? '原厂自带实用件，无需花点数拆换' : (it[4] ? '三档压枪假设下均稳居最优' : '可随个人控枪手感微调');
      const detailTxt = it[0] + ' · ' + it[1] + '（' + fmt(it[2]) + '点）：' +
        (c ? ('拆回原厂变慢 ' + fmt(c[0]) + 'ms' + (c[1] != null ? ('，单点收益 ' + fmt(c[1], 1) + ' ms/点') : '（同点数平替）') + '；') : '') + stab;
      return '<div class="m-att-pill" data-att-info="' + esc(detailTxt) + '" data-att-idx="' + idx + '">' +
        '<div><span class="m-att-slot">' + esc(it[0]) + ' · ' + fmt(it[2]) + '点</span><span class="m-att-name">' + esc(it[1]) + '</span></div>' +
        '<div class="m-att-meta mono"><strong class="' + (it[3] ? '' : 'pos') + '">' + esc(yBadge) + '</strong></div>' +
      '</div>';
    }).join('');

    // Sub-Flip A: Top 3 Upgrade Path <-> Free & Penalty Swaps
    const top3Path = (y.path || []).slice(0, 3).map((p, idx) => {
      const yTxt = p[4] == null ? '同点平替' : (fmt(p[4], 1) + 'ms/点');
      return '<div class="prio-item"><div class="mini-box-row">' +
        '<span><strong>#' + (idx + 1) + ' ' + esc(p[0]) + '</strong>→' + esc(p[1]) + '</span>' +
        '<span class="pos mono">-' + fmt(p[3]) + 'ms · ' + esc(yTxt) + '</span></div></div>';
    }).join('') || '<div class="mini-box">原厂配件已契合优势区间，按需换瞄具即可。</div>';

    const freeLine = (y.free && y.free.length)
      ? y.free.slice(0, 3).map((s) => esc(s[0] + '→' + s[1] + '(' + fmt(s[3]) + 'ms)')).join('、')
      : '当前素体无 0 点同价提速项';
    const badLine = (y.bad && y.bad.length)
      ? y.bad.slice(0, 3).map((s) => esc(s[1] + '(+' + fmt(s[3]) + 'ms)')).join('、')
      : '无明显正点数负收益陷阱';

    // Sub-Flip B: Magazine Verdict <-> Mini Distance Table
    let magCardHtml = '';
    if (y.mg && y.mg.length > 1 && YMETA) {
      const mBands = ['近', '中近', '中', '远'].filter((b) => y.mg.some((m) => m[4] && m[4][b] != null));
      const bestByBand = {};
      mBands.forEach((b) => {
        bestByBand[b] = Math.min.apply(null, y.mg.map((m) => (m[4] && m[4][b] != null) ? m[4][b] : 1e9));
      });
      const chosenM = y.mg.find((m) => m[5]) || y.mg[0];
      const closeM = y.mg.reduce((a, b) => (((b[4] && b[4]['近']) || 1e9) < ((a[4] && a[4]['近']) || 1e9) ? b : a), y.mg[0]);
      const magRows = y.mg.slice(0, 4).map((m) => {
        const cells = mBands.map((b) => {
          const v = m[4] ? m[4][b] : null;
          const cls = (v != null && v === bestByBand[b]) ? 'r mono pos' : 'r mono';
          return '<td class="' + cls + '">' + (v != null ? v : '—') + '</td>';
        }).join('');
        return '<tr class="' + (m[5] ? 'row-on' : '') + '"><td><strong>' + esc(m[0]) + '</strong></td>' + cells + '</tr>';
      }).join('');

      magCardHtml = '<div class="w-flip-scene"><div class="w-flip-card" data-sflip="mag">' +
        '<div class="w-face w-face-front sub-flip-face">' +
          '<div class="mini-box-row"><strong>弹匣选型结论</strong><button type="button" class="flip-chip-btn" data-sflip-btn="mag">各距小表</button></div>' +
          '<div class="mag-mini-box"><span>中远连战：<strong>' + esc(chosenM[0]) + '</strong> (' + chosenM[1] + '发)</span><span class="mono w-cls">' + fmt(chosenM[2], 2) + 's</span></div>' +
          '<div class="mag-mini-box cqb"><span>0–15m冲点：<strong>' + esc(closeM[0]) + '</strong></span><span class="mono pos">' + ((closeM[4] && closeM[4]['近']) || '—') + 'ms</span></div>' +
        '</div>' +
        '<div class="w-face w-face-back sub-flip-face">' +
          '<div class="mini-box-row"><strong>弹匣各距离耗时</strong><button type="button" class="flip-chip-btn" data-sflip-btn="mag">返回结论</button></div>' +
          '<div class="table-wrap"><table class="data-tbl"><thead><tr><th>弹匣</th>' + mBands.map((b) => '<th class="r">' + esc(b) + '</th>').join('') + '</tr></thead><tbody>' + magRows + '</tbody></table></div>' +
        '</div>' +
      '</div></div>';
    } else {
      magCardHtml = '<div class="sub-flip-face"><strong>供弹与功能件</strong>' +
        '<div class="mag-mini-box"><span>固定弹仓规格</span><span class="w-cls">无弹匣分支</span></div>' +
        '<div class="prio-steps">' + (y.q && y.q.length ? ('可选机制件：' + esc(y.q.join('、'))) : '瞄具预留点数可自由更换倍率') + '</div></div>';
    }

    const s0Val = curRole ? curRole[2] : y.s0;
    const s1Val = curRole ? curRole[1] : y.s1;
    const gVal = curRole ? curRole[3] : y.g;
    const costTxt = (curRole ? fmt(curRole[4]) : fmt(y.cost)) + '/' + fmt(y.bud) + '点' + (fxTxt ? (' · 预留' + fxTxt) : '');

    return modeSwitchHtml +
      '<div>' +
        '<div class="grid-3">' +
          '<div class="mini-box"><span class="w-cls">优势核心</span><div class="kpi-val mono">' + esc(pf.best_band || '—') + '</div></div>' +
          '<div class="mini-box"><span class="w-cls">推荐 eTTK</span><div class="kpi-val mono pos">' + fmt(s1Val) + ' ms</div></div>' +
          '<div class="mini-box"><span class="w-cls">较原厂 ' + fmt(s0Val) + 'ms</span><div class="kpi-val mono pos">-' + fmt(gVal, 1) + '%</div></div>' +
        '</div>' +
      '</div>' +
      '<div>' +
        '<div class="mini-box-row"><span class="section-title">推荐配件胶囊（' + esc(costTxt) + '）</span></div>' +
        '<div class="chip-strip">' + roleChips + '</div>' +
        '<div class="m-att-grid">' + attCapsules + '</div>' +
        '<div id="m-att-inspect" class="att-inspect-box">停留或轻点上方任意配件胶囊，查看单件缩短毫秒数与通用性拆解</div>' +
      '</div>' +
      '<div>' + renderEttkChartSvg(w, y) + '</div>' +
      '<div class="sheet-bento-2">' +
        '<div class="w-flip-scene"><div class="w-flip-card" data-sflip="upg">' +
          '<div class="w-face w-face-front sub-flip-face">' +
            '<div class="mini-box-row"><strong>优先解锁前 3 步</strong><button type="button" class="flip-chip-btn" data-sflip-btn="upg">平替与提醒</button></div>' +
            '<div class="card-list">' + top3Path + '</div>' +
          '</div>' +
          '<div class="w-face w-face-back sub-flip-face">' +
            '<div class="mini-box-row"><strong>平替与高代价提醒</strong><button type="button" class="flip-chip-btn" data-sflip-btn="upg">返回过渡</button></div>' +
            '<div class="notice-box notice-good"><strong>0点平替：</strong>' + freeLine + '</div>' +
            '<div class="notice-box notice-bad"><strong>高代价提醒：</strong>' + badLine + '</div>' +
          '</div>' +
        '</div></div>' +
        magCardHtml +
      '</div>' +
      '<div class="sheet-actions-row">' +
        '<button id="copy-loadout-btn" type="button" class="copy-btn">复制推荐配装</button>' +
        '<button id="jump-peer-btn" type="button" class="peer-jump-btn" data-pband="' + esc(pf.best_band || 'all') + '">筛选同距竞品 ↗</button>' +
      '</div>';
  }

  function renderClassicSheetBody(w, modeSwitchHtml) {
    const roleMap = { '近': 'cqb', '中近': 'mid', '中': 'mid', '远': 'long' };
    const defaultRole = (state.band !== 'all' && w.builds[roleMap[state.band]]) ? roleMap[state.band] : ((w.meta && w.meta.primary_role) || Object.keys(w.builds)[0]);
    const curRole = (state.openRole && w.builds[state.openRole]) ? state.openRole : defaultRole;
    const bd = w.builds[curRole];
    const b = w.base;
    const st = bd.st;

    const roleChips = Object.keys(w.builds).map((rk) =>
      '<button type="button" class="chip' + (rk === curRole ? ' active' : '') + '" data-srole="' + esc(rk) + '">' +
      esc(w.builds[rk].rc) + ' (' + w.builds[rk].c + '点)</button>'
    ).join('');

    const itemsBoxes = (bd.it || []).map((it) =>
      '<div class="mini-box mini-box-row"><span><span class="w-cls">' + esc(it.slot_cn) + '：</span><strong>' + esc(it.cn) + '</strong></span><span class="badge-meta">' + it.cost + '点</span></div>'
    ).join('');

    return modeSwitchHtml +
      '<div class="chip-strip">' + roleChips + '</div>' +
      '<div class="grid-2">' +
        statBoxHtml('后坐控制', b.control, st.control) +
        statBoxHtml('连射精准', b.precision_est, st.precision_est) +
        statBoxHtml('腰射表现', b.hipfire, st.hipfire) +
        statBoxHtml('机动响应', b.mobility, st.mobility) +
      '</div>' +
      '<div><div class="section-title">面板预设配件（' + bd.c + '/' + w.budget + '点 · 初速 ' + Math.round(b.v0) + '→' + Math.round(st.v0) + 'm/s）</div><div class="grid-2">' + itemsBoxes + '</div></div>' +
      '<button id="copy-loadout-btn" type="button" class="copy-btn">复制当前面板预设</button>';
  }

  function renderSheet() {
    const backdrop = document.getElementById('detail-backdrop');
    const w = state.openKey ? WMAP[state.openKey] : null;
    if (!w) {
      backdrop.classList.remove('is-open');
      backdrop.setAttribute('aria-hidden', 'true');
      return;
    }
    backdrop.classList.add('is-open');
    backdrop.setAttribute('aria-hidden', 'false');
    document.getElementById('d-name').textContent = w.name;
    document.getElementById('d-cls').textContent = w.cls + ' · ' + w.fire;
    document.getElementById('d-arch').textContent = ((w.meta && w.meta.arch) || '') + (w.sweet_spot ? ' · 甜区 ' + w.sweet_spot : '');

    const favBtn = document.getElementById('d-fav-btn');
    const isFav = state.favs.indexOf(w.key) !== -1;
    favBtn.textContent = isFav ? '已收藏' : '收藏';
    favBtn.classList.toggle('fav-on', isFav);

    const hasYield = !!w.yield;
    const effMode = (hasYield && state.sheetMode === 'yield') ? 'yield' : 'classic';
    const modeSwitchHtml = hasYield
      ? '<div class="mode-switch">' +
          '<button type="button" class="mode-btn' + (effMode === 'yield' ? ' active' : '') + '" data-smode="yield">重点配装 · 曲线与取舍</button>' +
          '<button type="button" class="mode-btn' + (effMode === 'classic' ? ' active' : '') + '" data-smode="classic">面板四维对照</button>' +
        '</div>'
      : '';

    const body = document.getElementById('detail-body');
    body.innerHTML = effMode === 'yield'
      ? renderYieldSheetBody(w, modeSwitchHtml)
      : renderClassicSheetBody(w, modeSwitchHtml);

    if (effMode === 'yield') {
      bindSheetChart(w);
      const inspectEl = document.getElementById('m-att-inspect');
      body.querySelectorAll('[data-att-info]').forEach((pill) => {
        const showInfo = () => {
          body.querySelectorAll('.m-att-pill.is-active').forEach((p) => p.classList.remove('is-active'));
          pill.classList.add('is-active');
          if (inspectEl) inspectEl.textContent = pill.getAttribute('data-att-info');
        };
        pill.addEventListener('mouseenter', showInfo);
        pill.addEventListener('click', showInfo);
      });
      body.querySelectorAll('[data-sflip-btn]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const target = body.querySelector('[data-sflip="' + btn.getAttribute('data-sflip-btn') + '"]');
          if (target) target.classList.toggle('is-flipped');
        });
      });
      const peerBtn = document.getElementById('jump-peer-btn');
      if (peerBtn) {
        peerBtn.addEventListener('click', () => {
          jumpToPeerBand(peerBtn.getAttribute('data-pband'), 'all');
        });
      }
    }

    body.querySelectorAll('[data-smode]').forEach((btn) => {
      btn.addEventListener('click', () => { state.sheetMode = btn.getAttribute('data-smode'); renderSheet(); });
    });
    body.querySelectorAll('[data-yrole]').forEach((btn) => {
      btn.addEventListener('click', () => { state.yieldRoleIdx = parseInt(btn.getAttribute('data-yrole'), 10); renderSheet(); });
    });
    body.querySelectorAll('[data-srole]').forEach((btn) => {
      btn.addEventListener('click', () => { state.openRole = btn.getAttribute('data-srole'); renderSheet(); });
    });

    const copyBtn = document.getElementById('copy-loadout-btn');
    if (copyBtn) {
      copyBtn.addEventListener('click', (e) => {
        const text = buildQuickCopyText(w);
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(() => {
            e.target.classList.add('copied');
            e.target.textContent = '已复制到剪贴板';
          });
        }
      });
    }
  }

  function renderNav() {
    document.querySelectorAll('.nav-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.getAttribute('data-nav') === state.nav);
    });
    document.getElementById('filter-area').classList.toggle('hidden', state.nav !== 'hall');
    document.getElementById('tab-hall').classList.toggle('hidden', state.nav !== 'hall');
    document.getElementById('tab-ttk').classList.toggle('hidden', state.nav !== 'ttk');
    document.getElementById('tab-fav').classList.toggle('hidden', state.nav !== 'fav');
    document.getElementById('tab-rules').classList.toggle('hidden', state.nav !== 'rules');
  }

  function renderAll() {
    renderNav();
    renderChips();
    if (state.nav === 'hall') renderHall();
    if (state.nav === 'ttk') renderTtk();
    if (state.nav === 'fav') renderFavs();
    if (state.nav === 'rules') renderRules();
  }

  if (PAYLOAD.meta && PAYLOAD.meta.date) {
    document.getElementById('meta-tag').textContent = '数据 ' + PAYLOAD.meta.date + ' · 离线零权限';
  }
  if (location.protocol === 'http:' || location.protocol === 'https:') {
    const link = document.getElementById('web-hall-link');
    if (link) link.classList.remove('hidden');
  }

  const themeBtn = document.getElementById('theme-toggle');
  if (themeBtn) {
    themeBtn.addEventListener('click', () => {
      const root = document.documentElement;
      const curAttr = root.getAttribute('data-theme');
      const isLight = curAttr ? curAttr === 'light' : (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches);
      const next = isLight ? 'dark' : 'light';
      root.classList.add('theme-anim');
      root.setAttribute('data-theme', next);
      try { localStorage.setItem(THEME_STORAGE_KEY, next); } catch (_) {}
      setTimeout(() => { root.classList.remove('theme-anim'); }, 380);
    });
  }

  const flipAllBtn = document.getElementById('flip-all-btn');
  if (flipAllBtn) {
    flipAllBtn.addEventListener('click', () => {
      state.allFlipped = !state.allFlipped;
      state.flippedKeys = {};
      renderHall();
    });
  }

  document.getElementById('search-box').addEventListener('input', (e) => { state.q = e.target.value; renderHall(); });
  document.getElementById('tier-sel').addEventListener('change', (e) => { state.tier = e.target.value; renderHall(); });
  document.querySelectorAll('.nav-btn').forEach((btn) => {
    btn.addEventListener('click', () => { state.nav = btn.getAttribute('data-nav'); renderAll(); });
  });
  document.getElementById('d-close-btn').addEventListener('click', () => { state.openKey = null; renderSheet(); });
  document.getElementById('detail-backdrop').addEventListener('click', (e) => {
    if (e.target.id === 'detail-backdrop') { state.openKey = null; renderSheet(); }
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && state.openKey) {
      state.openKey = null;
      renderSheet();
    }
  });
  document.getElementById('d-fav-btn').addEventListener('click', () => {
    if (!state.openKey) return;
    const i = state.favs.indexOf(state.openKey);
    if (i === -1) state.favs.push(state.openKey);
    else state.favs.splice(i, 1);
    saveFavs(state.favs);
    renderSheet();
    renderAll();
  });

  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
    navigator.serviceWorker.register('./sw.js').catch(() => {});
  }

  renderAll();
})();

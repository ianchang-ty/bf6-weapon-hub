(function () {
  'use strict';

  const PAYLOAD = window.BF6_DATA || { meta: {}, weapons: [] };
  const WEAPONS = PAYLOAD.weapons || [];
  const YMETA = PAYLOAD.yield_meta || null;
  const YINSIGHTS = PAYLOAD.yield_insights || null;
  const WMAP = {};
  WEAPONS.forEach((w) => { WMAP[w.key] = w; });

  const FAV_STORAGE_KEY = 'bf6_hub_favs_v1';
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

  const BANDS = [
    { id: 'all', label: '全部距离' },
    { id: '近', label: '近战 0–15m' },
    { id: '中近', label: '中近 15–35m' },
    { id: '中', label: '中距 35–60m' },
    { id: '远', label: '远距 60m+' }
  ];
  const CLASSES = [
    { id: 'all', label: '全部' },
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
    ar: ['街区、半开阔地、据点外围中距通道', '先占掩体，在核心距离内开火，打完换位', '室内贴脸硬拼冲锋/霰弹；开阔地与狙对枪'],
    carbine: ['建筑群边缘、楼梯口、巷战推进路线', '跟队推进抢先手，近中距离灵活接敌', '长视野无掩体开阔地'],
    smg: ['室内、隧道、窄巷、据点内部', '绕侧翼抢先手，10m内腰射横移，打完立撤', '40m以上开阔长直道对枪'],
    lmg: ['走廊长街尽头、防守据点、高台窗口', '提前架枪封锁通道，靠大弹链拖垮对手换弹', '无准备冲点或被侧翼贴脸'],
    dmr: ['中远距高点、二线侧翼掩体后', '控速稳定点射（留回正间隔），压制步枪射程外', '近距遭遇战（无腰射优势）'],
    sniper: ['制高点、侧翼远端观察位', '卡准胸口一枪死甜区，开几枪即换位防反狙', '同点久趴或中近距硬刚全自动'],
    shotgun: ['室内、门口、拐角、楼梯转角', '卡必经门口贴脸一击脱离', '任何开阔地带'],
    sidearm: ['主武器打空急救、转角补枪', '来不及换弹时切出收残血', '当作主武器正面抗线']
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

  function cardHtml(w, bandForTier) {
    const t = getTier(w, bandForTier) || 'T2';
    const y = w.yield;
    const bp0 = w.bp && w.bp[0];
    let rightInfo = '';
    if (w.clsId === 'sniper') {
      rightInfo = '甜区 ' + (w.sweet_spot || '无') + (y ? ' · eTTK ' + Math.round(y.s1) + 'ms' : '');
    } else if (y) {
      rightInfo = '满配 ' + Math.round(y.s1) + 'ms (快' + fmt(y.g, 1) + '%)';
    } else {
      rightInfo = Math.round(w.base.rpm) + 'RPM · ' + (bp0 ? bp0.btk + '枪/' + bp0.ttk + 'ms' : '');
    }
    const bestBand = (y && y.pf && y.pf.best_band) || ((w.meta && w.meta.best) || '近');
    const coreTxt = (y && y.pf && y.pf.core && y.pf.core[0] != null) ? (' · 核心 ' + y.pf.core[0] + '–' + y.pf.core[1] + 'm') : '';
    const favMark = state.favs.indexOf(w.key) !== -1 ? ' ★' : '';
    return '<div class="w-card" data-wkey="' + esc(w.key) + '">' +
      '<div class="w-card-head">' +
        '<div class="w-title-group">' +
          '<span class="tier-pill tier-' + esc(t) + '">' + esc(t) + '</span>' +
          '<span class="w-name">' + esc(w.name + favMark) + '</span>' +
          '<span class="w-cls">' + esc(w.cls) + '</span>' +
        '</div>' +
        '<span class="dist-tag">优: ' + esc(bestBand) + '</span>' +
      '</div>' +
      '<div class="w-card-sub">' +
        '<span>' + esc(((w.meta && w.meta.arch) || '') + coreTxt) + '</span>' +
        '<span class="mono">' + esc(rightInfo) + '</span>' +
      '</div>' +
    '</div>';
  }

  function bindCards(container) {
    container.querySelectorAll('[data-wkey]').forEach((el) => {
      el.addEventListener('click', () => {
        state.openKey = el.getAttribute('data-wkey');
        state.openRole = null;
        state.yieldRoleIdx = -1;
        renderSheet();
      });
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
    document.getElementById('count-label').textContent = '共匹配 ' + list.length + ' 把武器';
    const wrap = document.getElementById('weapon-cards');
    wrap.innerHTML = list.length ? list.map((w) => cardHtml(w, state.band)).join('') : '<div class="mini-box">无匹配武器，请调整上方筛选条件</div>';
    bindCards(wrap);
  }

  function renderTtk() {
    const mChips = document.getElementById('ttk-mode-chips');
    if (YMETA) {
      const modes = [
        { id: 'ettk', label: '📈 满配实战 eTTK（含脱靶/点射/换弹）' },
        { id: 'raw', label: '⚡ 素体理论纯 TTK（100%命中）' }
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
      ? '全自动满配实战 eTTK（60%压枪补偿 · 计入开镜/弹道/散布/点射/换弹，越低越快）'
      : '全自动素体 100HP 上胸理论 TTK（仅计射速与初速飞行延迟）';

    const tChips = document.getElementById('ttk-chips');
    const tbands = [
      { id: '近', label: '近战 0–15m' },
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
        '<svg class="bar-svg" viewBox="0 0 100 6" preserveAspectRatio="none"><rect class="bar-mod" x="0" y="0" width="' + wPct + '" height="6"/></svg>' +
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
      : '<div class="mini-box">暂无收藏武器。点击任意武器卡片右上角「☆ 收藏」即可加入此处，方便对局中秒查。</div>';
    bindCards(wrap);
  }

  function renderRules() {
    const el = document.getElementById('rules-content');
    if (!YINSIGHTS) {
      el.innerHTML = '<div class="rule-card"><h3>配枪法则</h3><p>常规配件不改变伤害衰减距离，优先按素体优势距离补齐握把与弹匣。</p></div>';
      return;
    }
    const I = YINSIGHTS;
    const T = I.types || { top: [], worst: [], free: [], has_free: 0, n_auto: 44 };
    const F = I.facts || {};
    const dim = I.dim || {};
    const mg = I.mags || {};

    const allocHtml = (I.alloc || []).map((a) => {
      const bud = a.budget || 100;
      const segs = [['瞄具预留', a.reserved]].concat(a.parts || []);
      let x = 0;
      const rects = segs.map((s, idx) => {
        const w = (100 * s[1]) / bud;
        if (w <= 0.3) return '';
        const r = '<rect class="seg-c' + (idx % 8) + '" x="' + x.toFixed(2) + '" y="0" width="' + w.toFixed(2) + '" height="12"/>';
        x += w;
        return r;
      }).join('');
      const top3 = (a.parts || []).slice(0, 3).map((p) => p[0] + ' ' + Math.round(p[1])).join(' · ');
      const rem = a.unused >= 3 ? (' · 平均余 ' + Math.round(a.unused) + '点') : '';
      return '<div class="mini-box">' +
        '<div class="mini-box-row"><strong>' + esc(a.cls_name) + ' (' + a.n + '把)</strong><span class="w-cls mono">' + esc(top3 + rem) + '</span></div>' +
        '<svg class="alloc-svg" viewBox="0 0 100 12" preserveAspectRatio="none">' + rects + '</svg>' +
      '</div>';
    }).join('');

    const topRows = (T.top || []).slice(0, 8).map((item) =>
      '<tr><td>' + esc(item[0][0]) + '</td><td><strong>' + esc(item[0][1]) + '</strong></td><td class="r mono pos">' + fmt(item[1], 1) + '</td><td class="r mono">' + item[2] + '</td></tr>'
    ).join('');
    const freeStr = (T.free || []).slice(0, 4).map((x) => x[0][1] + '(' + x[0][0] + '·' + x[1] + '把)').join('、');
    const worstStr = (T.worst || []).slice(0, 4).map((x) => x[0][1] + '(+' + Math.round(x[1]) + 'ms)').join('、');

    const ratio = (a, b) => (F[a] && F[b]) ? Math.round(F[a] / F[b]) + '×' : '—';
    const pctDelta = (a, b) => (F[a] && F[b]) ? ((F[a] / F[b] >= 1 ? '+' : '') + Math.round((F[a] / F[b] - 1) * 100) + '%') : '—';

    const terrainRows = (I.rules || []).map((r) => {
      const tr = TERRAIN_GUIDE[r.cls] || ['—', '—', '—'];
      const core = (r.core && r.core[0] != null) ? (r.core[0] + '–' + r.core[1] + 'm') : '—';
      return '<div class="mini-box">' +
        '<div class="mini-box-row"><strong>' + esc(r.cls_name) + ' · 核心 ' + esc(core) + '</strong><span class="pill pill-blue">' + esc((r.top || []).slice(0, 2).join(' / ')) + '</span></div>' +
        '<div class="prio-steps"><strong>地形：</strong>' + esc(tr[0]) + '<br/><strong>打法：</strong>' + esc(tr[1]) + '<br/><strong>避忌：</strong>' + esc(tr[2]) + '</div>' +
      '</div>';
    }).join('');

    el.innerHTML =
      '<div class="rule-card">' +
        '<h3><span>一、配枪逻辑与 100 点预算分配</span><span class="pill pill-blue">解包数据</span></h3>' +
        '<p>本工具将开镜、弹道飞行、后坐与散布脱靶、换弹全部折算为<strong>优势距离加权有效击杀时间 eTTK (ms)</strong>，用 <strong>ms/点</strong> 衡量每件配件的真实交换收益率：</p>' +
        '<div class="card-list">' + allocHtml + '</div>' +
        '<ul>' +
          '<li><strong>下挂是第一大头（全自动均花 30–34 点）：</strong>握把直接决定连射后坐残差与开镜过渡，是中近距压住 eTTK 的核心。</li>' +
          '<li><strong>弹匣按持续交战取舍：</strong>中远距不需频繁转点且一匣常需应对多名目标，' + (mg.n || 44) + ' 把全自动中有 <strong>' + (mg.bigger || 30) + ' 把</strong>满配优选扩容弹匣；而纯 0–15m 贴脸图有 <strong>' + (mg.compact_close || 42) + ' 把</strong>小弹匣最快。</li>' +
          '<li><strong>狙击枪余点无需强凑：</strong>核心质变件为<strong>瞄具瞄准枪栓 (DLC 枪栓，30点开镜直拉)</strong>，平均剩余约 14 点强装负面配件反而变慢。</li>' +
        '</ul>' +
      '</div>' +

      '<div class="rule-card">' +
        '<h3><span>二、高交换收益率配件榜与边际递减</span><span class="pill pill-good">ms/点</span></h3>' +
        '<div class="table-wrap"><table class="data-tbl"><thead><tr><th>槽位</th><th>配件类型</th><th class="r">平均 ms/点</th><th class="r">覆盖数</th></tr></thead><tbody>' + topRows + '</tbody></table></div>' +
        '<ul>' +
          '<li><strong>先白嫖 0 成本升级：</strong>' + T.n_auto + ' 把全自动中有 <strong>' + T.has_free + ' 把</strong>不加点即可提速，常见：' + esc(freeStr) + '。</li>' +
          '<li><strong>边际递减规律：</strong>仅做免费替换即可拿到总提升的 <strong>' + (dim['0'] || 26) + '%</strong>；花掉一半新增预算即可拿到 <strong>' + (dim['50'] || 71) + '%</strong>，未满级无需焦虑。</li>' +
          '<li><strong>常见负收益陷阱：</strong>' + esc(worstStr) + '（除非刚需隐蔽开火，否则正面交火显著拖慢 eTTK）。</li>' +
          '<li><strong>压枪灵敏度：</strong>约 <strong>' + ((I.stab && I.stab.stable_pct) || 56) + '%</strong> 非原厂毕业件在弱/中/强三档压枪下均稳居最优（标记为「稳」）。</li>' +
        '</ul>' +
      '</div>' +

      '<div class="rule-card">' +
        '<h3><span>三、腰射、移动开镜还是跳射？</span><span class="pill pill-warn">姿态散布</span></h3>' +
        '<div class="grid-3">' +
          '<div class="mini-box"><span class="w-cls">开镜 · 站定</span><div class="kpi-val mono">' + fmt(F.ads_stand, 2) + '°</div><span class="pill pill-muted">精准基准</span></div>' +
          '<div class="mini-box"><span class="w-cls">开镜 · 移动</span><div class="kpi-val mono warn-txt">' + fmt(F.ads_move, 2) + '°</div><span class="pill pill-warn">放大 ' + esc(ratio('ads_move', 'ads_stand')) + '</span></div>' +
          '<div class="mini-box"><span class="w-cls">开镜 · 跳跃</span><div class="kpi-val mono neg">' + fmt(F.ads_jump, 2) + '°</div><span class="pill pill-bad">恶化 ' + esc(ratio('ads_jump', 'ads_stand')) + '</span></div>' +
          '<div class="mini-box"><span class="w-cls">腰射 · 站定</span><div class="kpi-val mono">' + fmt(F.hip_stand, 2) + '°</div><span class="pill pill-muted">近战基准</span></div>' +
          '<div class="mini-box"><span class="w-cls">腰射 · 蹲/趴</span><div class="kpi-val mono pos">' + fmt(F.hip_crouch, 2) + '° / ' + fmt(F.hip_prone, 2) + '°</div><span class="pill pill-good">' + esc(pctDelta('hip_crouch', 'hip_stand')) + ' / ' + esc(pctDelta('hip_prone', 'hip_stand')) + '</span></div>' +
          '<div class="mini-box"><span class="w-cls">腰射 · 跳跃</span><div class="kpi-val mono neg">' + fmt(F.hip_jump, 2) + '°</div><span class="pill pill-bad">' + esc(pctDelta('hip_jump', 'hip_stand')) + '</span></div>' +
        '</div>' +
        '<ul>' +
          '<li><strong>0–10m 纯腰射 + 横移/滑蹲：</strong>省去 200–300ms 开镜时间，全部全自动武器 10m 内腰射 eTTK 均快于开镜；下蹲可再缩减 25% 腰射散布。</li>' +
          '<li><strong>10–40m 急停或蹲下开镜：</strong>移动开镜首发散布暴涨至站定的 ' + esc(ratio('ads_move', 'ads_stand')) + '，中距对枪务必停步或卡掩体小碎步急停射击。</li>' +
          '<li><strong>严禁跳着开火：</strong>跳跃开镜散布恶化 ' + esc(ratio('ads_jump', 'ads_stand')) + '、腰射恶化 ' + esc(pctDelta('hip_jump', 'hip_stand')) + '；跳跃仅用于过拐角拉扯破准星，落地瞬间再开火。</li>' +
          '<li><strong>40–50m 起改控速点射：</strong>全自动在 40–50m 外以约 0.18–0.22s/发（每秒 4–5 发）点射让后坐与散布回正，比按死连射更快击杀。</li>' +
        '</ul>' +
      '</div>' +

      '<div class="rule-card">' +
        '<h3><span>四、各枪种地形选择与交战策略</span><span class="pill pill-muted">实战法则</span></h3>' +
        '<div class="card-list">' + terrainRows + '</div>' +
        '<ul>' +
          '<li><strong>先手预瞄大于一切配件：</strong>满配平均比原厂快约 12–18%，晚开火 200ms 即可抹平全部配件优势。只在武器核心区间内主动开第一枪。</li>' +
          '<li><strong>赢下一对一后先进掩体再换弹：</strong>防第三方补枪；中远距架点保持弹匣过半。</li>' +
        '</ul>' +
      '</div>' +

      '<div class="rule-card">' +
        '<h3><span>五、最小权限与离线隐私边界</span><span class="pill pill-good">0 权限</span></h3>' +
        '<ul>' +
          '<li><strong>零系统权限：</strong>Android 版不申请 <code>INTERNET</code> 等任何系统权限；PWA 启用严格同源 CSP，无外链与统计脚本，断网/飞行模式可用。</li>' +
        '</ul>' +
      '</div>';
  }

  function renderEttkChartSvg(w, y) {
    if (!YMETA || !y || !y.c0 || !y.c1) return '';
    const W = 520;
    const H = 175;
    const pl = 38;
    const pr = 12;
    const pt = 10;
    const pb = 24;
    const ds = YMETA.d;
    const cap = 3000;
    const ref = (YMETA.ref && YMETA.ref[w.clsId]) || [];
    const xOf = (d) => pl + ((W - pl - pr) * Math.log(d / ds[0])) / Math.log(ds[ds.length - 1] / ds[0]);
    const allVals = y.c0.concat(y.c1, ref);
    const ymax = Math.min(cap, Math.max.apply(null, allVals) * 1.05);
    const yOf = (v) => pt + (H - pt - pb) * (1 - Math.min(v, ymax) / Math.max(1, ymax));
    const mkPath = (arr) => arr.map((v, i) => (i ? 'L' : 'M') + xOf(ds[i]).toFixed(1) + ',' + yOf(v).toFixed(1)).join('');

    const ticks = [0, 0.5, 1].map((f) => Math.round((ymax * f) / 100) * 100);
    const grid = ticks.map((t) =>
      '<line class="ettk-grid" x1="' + pl + '" x2="' + (W - pr) + '" y1="' + yOf(t).toFixed(1) + '" y2="' + yOf(t).toFixed(1) + '"/>' +
      '<text class="ettk-txt" x="' + (pl - 4) + '" y="' + (yOf(t) + 3).toFixed(1) + '" text-anchor="end">' + t + '</text>'
    ).join('');
    const xticks = [3, 10, 20, 30, 50, 75, 110, 150].filter((d) => ds.indexOf(d) !== -1).map((d) =>
      '<text class="ettk-txt" x="' + xOf(d).toFixed(1) + '" y="' + (H - 7) + '" text-anchor="middle">' + d + 'm</text>'
    ).join('');
    const dots = y.c1.map((v, i) =>
      '<circle class="ettk-dot" cx="' + xOf(ds[i]).toFixed(1) + '" cy="' + yOf(v).toFixed(1) + '" r="2.5"/>'
    ).join('');

    return '<svg class="ettk-svg" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="各距离 eTTK 曲线">' +
      grid + xticks +
      (ref.length ? '<path class="ettk-ref" d="' + mkPath(ref) + '"/>' : '') +
      '<path class="ettk-stock" d="' + mkPath(y.c0) + '"/>' +
      '<path class="ettk-best" d="' + mkPath(y.c1) + '"/>' +
      dots +
    '</svg>' +
    '<div class="chart-legend"><span>橙实线：满配 eTTK</span><span>灰虚线：原厂</span><span>黄点线：同类中位数（越低越快）</span></div>';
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

  function renderYieldSheetBody(w, modeSwitchHtml) {
    const y = w.yield;
    const pf = y.pf || {};
    const shareChips = Object.keys(pf.band_share || {}).filter((k) => pf.band_share[k] >= 0.05)
      .map((k) => '<span class="badge-meta">' + esc(k) + ' ' + Math.round(pf.band_share[k] * 100) + '%</span>').join(' ');
    const fxTxt = (y.fx || []).map((f) => f[0] + '(' + f[1] + '点)').join('、');

    const roles = y.ro || [];
    const curRole = (state.yieldRoleIdx >= 0 && roles[state.yieldRoleIdx]) ? roles[state.yieldRoleIdx] : null;
    const roleChips = '<button type="button" class="chip' + (!curRole ? ' active' : '') + '" data-yrole="-1">按优势距离 (推荐)</button>' +
      roles.map((r, i) => '<button type="button" class="chip' + (state.yieldRoleIdx === i ? ' active' : '') + '" data-yrole="' + i + '">' + esc(r[0]) + '</button>').join('');

    let itemRows = '';
    if (curRole) {
      itemRows = (curRole[5] || []).map((it) =>
        '<tr><td>' + esc(it[0]) + '</td><td><strong>' + esc(it[1]) + '</strong></td><td class="r mono">' + fmt(it[2]) + '</td>' +
        '<td class="r mono">—</td><td class="r mono">—</td><td>' + (it[3] ? '<span class="pill pill-muted">原厂</span>' : '') + '</td></tr>'
      ).join('');
    } else {
      itemRows = (y.it || []).map((it) => {
        const c = (y.ct && y.ct[it[5]]) || null;
        const stab = it[3] ? '<span class="pill pill-muted">原厂</span>' : (it[4] ? '<span class="pill pill-good">稳</span>' : '<span class="pill pill-warn">看打法</span>');
        return '<tr><td>' + esc(it[0]) + '</td><td><strong>' + esc(it[1]) + '</strong></td><td class="r mono">' + fmt(it[2]) + '</td>' +
          '<td class="r mono">' + (c ? fmt(c[0]) : '—') + '</td><td class="r mono pos">' + (c && c[1] != null ? fmt(c[1], 1) : '—') + '</td><td>' + stab + '</td></tr>';
      }).join('');
    }

    const pathHtml = (y.path || []).length
      ? (y.path || []).map((p, idx) => {
          const yTxt = p[4] == null ? '免费替换' : (fmt(p[4], 1) + ' ms/点');
          const dCost = (p[2] > 0 ? '+' : '') + fmt(p[2]) + '点';
          return '<div class="prio-item"><div class="mini-box-row">' +
            '<span><strong>#' + (idx + 1) + ' ' + esc(p[0]) + '</strong> → ' + esc(p[1]) + ' <span class="w-cls">(' + esc(dCost) + ' · 累计' + fmt(p[5]) + '点)</span></span>' +
            '<span class="pos mono">-' + fmt(p[3]) + 'ms · ' + esc(yTxt) + '</span></div></div>';
        }).join('')
      : '<div class="mini-box">原厂配件在优势距离上已达最优，无需额外替换。</div>';

    let magSection = '';
    if (y.mg && y.mg.length > 1 && YMETA) {
      const mBands = ['近', '中近', '中', '远'].filter((b) => y.mg.some((m) => m[4] && m[4][b] != null));
      const bestByBand = {};
      mBands.forEach((b) => {
        bestByBand[b] = Math.min.apply(null, y.mg.map((m) => (m[4] && m[4][b] != null) ? m[4][b] : 1e9));
      });
      const magRows = y.mg.map((m) => {
        const tags = [];
        if (m[5]) tags.push('<span class="pill pill-blue">满配</span>');
        if (m[6]) tags.push('<span class="pill pill-muted">原厂</span>');
        if (m[7]) tags.push('<span class="pill pill-bad">负面偏大</span>');
        if (!m[8]) tags.push('<span class="pill pill-warn">超预算</span>');
        const cells = mBands.map((b) => {
          const v = m[4] ? m[4][b] : null;
          const cls = (v != null && v === bestByBand[b]) ? 'r mono pos' : 'r mono';
          return '<td class="' + cls + '">' + (v != null ? v : '—') + '</td>';
        }).join('');
        return '<tr class="' + (m[5] ? 'row-on' : '') + '"><td><strong>' + esc(m[0]) + '</strong></td>' +
          '<td class="r mono">' + m[1] + '</td><td class="r mono">' + fmt(m[2], 2) + 's</td><td class="r mono">' + fmt(m[3], 2) + 's</td>' +
          cells + '<td>' + tags.join(' ') + '</td></tr>';
      }).join('');
      magSection = '<div><div class="section-title">弹匣取舍对比（中远距持续交战大弹匣占优 · 绿色为该距离最快）</div>' +
        '<div class="table-wrap"><table class="data-tbl"><thead><tr><th>弹匣</th><th class="r">容量</th><th class="r">开镜</th><th class="r">换弹</th>' +
        mBands.map((b) => '<th class="r">' + esc(b) + '</th>').join('') + '<th>状态</th></tr></thead><tbody>' + magRows + '</tbody></table></div></div>';
    }

    let tipsHtml = '';
    if (y.free && y.free.length) {
      tipsHtml += '<div class="notice-box notice-good"><strong>0 成本免费提速：</strong>' +
        y.free.map((s) => esc(s[0] + '→' + s[1] + '(' + fmt(s[3]) + 'ms)')).join('、') + '</div>';
    }
    if (y.bad && y.bad.length) {
      tipsHtml += '<div class="notice-box notice-bad"><strong>避坑（加点反而变慢）：</strong>' +
        y.bad.map((s) => esc(s[1] + '(+' + fmt(s[3]) + 'ms)')).join('、') + '</div>';
    }
    if (y.q && y.q.length) {
      tipsHtml += '<div class="notice-box"><strong>定性功能件（按需选配）：</strong>' + esc(y.q.join('、')) + '</div>';
    }

    const buildSubtitle = curRole
      ? (curRole[0] + '：该距离段 eTTK ' + fmt(curRole[2]) + '→' + fmt(curRole[1]) + 'ms (快' + fmt(curRole[3], 1) + '%) · ' + fmt(curRole[4]) + '/' + fmt(y.bud) + '点')
      : ('满配 ' + fmt(y.cost) + '/' + fmt(y.bud) + '点' + (fxTxt ? ' · 预留 ' + fxTxt : ''));

    return modeSwitchHtml +
      '<div><div class="section-title">素体优势距离：' + esc(pf.best_band || '') +
        (pf.core && pf.core[0] != null ? '（核心 ' + pf.core[0] + '–' + pf.core[1] + 'm）' : '') + '</div>' +
        '<div class="w-title-group">' + shareChips + '</div>' +
        '<div class="grid-3">' +
          '<div class="mini-box"><span class="w-cls">原厂加权 eTTK</span><div class="kpi-val mono">' + fmt(y.s0) + ' ms</div></div>' +
          '<div class="mini-box"><span class="w-cls">满配加权 eTTK</span><div class="kpi-val mono pos">' + fmt(y.s1) + ' ms</div></div>' +
          '<div class="mini-box"><span class="w-cls">实战提速幅度</span><div class="kpi-val mono pos">+' + fmt(y.g, 1) + '%</div></div>' +
        '</div></div>' +
      '<div><div class="section-title">各距离实战 eTTK 曲线</div>' + renderEttkChartSvg(w, y) + '</div>' +
      '<div><div class="section-title">毕业配装与单件交换收益率（' + esc(buildSubtitle) + '）</div>' +
        '<div class="chip-strip">' + roleChips + '</div>' +
        '<div class="table-wrap"><table class="data-tbl"><thead><tr><th>槽位</th><th>配件</th><th class="r">点数</th><th class="r">贡献ms</th><th class="r">ms/点</th><th>稳定性</th></tr></thead><tbody>' + itemRows + '</tbody></table></div></div>' +
      '<div><div class="section-title">未满级按收益率升级顺序（解锁到哪步装哪步）</div><div class="card-list">' + pathHtml + '</div></div>' +
      magSection +
      tipsHtml +
      '<button id="copy-loadout-btn" type="button" class="copy-btn">复制当前收益率毕业配装与升级顺序</button>';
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

    const bpBoxes = (w.bp || []).slice(0, 4).map((seg) => {
      const rng = (seg.from === 0 && seg.to == null) ? '全距离' : (seg.to == null ? seg.from + 'm+' : seg.from + '–' + seg.to + 'm');
      return '<div class="mini-box mini-box-row"><span class="w-cls mono">' + esc(rng) + '</span><strong class="mono">' + seg.btk + '枪 / ' + seg.ttk + 'ms</strong></div>';
    }).join('');

    const itemsBoxes = (bd.it || []).map((it) =>
      '<div class="mini-box mini-box-row"><span><span class="w-cls">' + esc(it.slot_cn) + '：</span><strong>' + esc(it.cn) + '</strong>' +
      (it.default ? ' <span class="badge-meta">原厂</span>' : '') + '</span><span class="badge-meta">' + it.cost + '点</span></div>'
    ).join('');

    let prioHtml = '';
    if (bd.fk && bd.fk.length) {
      prioHtml += '<div class="notice-box"><strong>Lv.1 原厂保留别拆：</strong>' +
        bd.fk.map((x) => esc(x.slot_cn + '·' + x.cn + '(' + x.cost + '点)')).join('、') + '</div>';
    }
    if (bd.pr && bd.pr.length) {
      prioHtml += bd.pr.map((p, idx) => {
        const steps = (p.steps && p.steps.length)
          ? '<div class="prio-steps">低阶过渡：' + p.steps.map((s) => esc(s.cn + '(' + s.cost + '点, ~' + s.kept + '%)')).join(' → ') + '</div>'
          : '';
        return '<div class="prio-item"><div class="mini-box-row"><span><strong>#' + (idx + 1) + ' ' + esc(p.slot_cn) + '</strong> → ' + esc(p.cn) + ' (' + p.cost + '点)</span><span class="pos mono">+' + p.loss + '</span></div>' + steps + '</div>';
      }).join('');
    } else {
      prioHtml += '<div class="mini-box">原厂默认配件已高度成型，优先更换顺手瞄具即可。</div>';
    }

    const notesHtml = (w.notes && w.notes.length)
      ? '<div class="notice-box"><strong>特殊机制配件：</strong>' + esc(w.notes.join('；')) + '</div>'
      : '';

    return modeSwitchHtml +
      '<div><div class="section-title">切换配装流派</div><div class="chip-strip">' + roleChips + '</div></div>' +
      '<div><div class="section-title">素体伤害衰减 · 初速 ' + Math.round(b.v0) + '→' + Math.round(st.v0) + 'm/s · 弹匣 ' + b.mag + '→' + st.mag + ' · 开镜 ' + (b.adsTime || 0).toFixed(2) + '→' + (st.adsTime || 0).toFixed(2) + 's</div><div class="grid-2">' + bpBoxes + '</div></div>' +
      '<div><div class="section-title">素体 vs 满配四维对比</div><div class="grid-2">' +
        statBoxHtml('后坐控制', b.control, st.control) +
        statBoxHtml('连射精准', b.precision_est, st.precision_est) +
        statBoxHtml('腰射散布', b.hipfire, st.hipfire) +
        statBoxHtml('机动性能', b.mobility, st.mobility) +
      '</div></div>' +
      '<div><div class="section-title">100点满级毕业配件（' + bd.c + '/' + w.budget + '点）</div><div class="grid-2">' + itemsBoxes + '</div></div>' +
      '<div><div class="section-title">未满级前升级替换顺序（含低点数平替阶梯）</div><div class="card-list">' + prioHtml + '</div></div>' +
      notesHtml +
      '<button id="copy-loadout-btn" type="button" class="copy-btn">复制当前配装与过渡顺序</button>';
  }

  function renderSheet() {
    const backdrop = document.getElementById('detail-backdrop');
    const w = state.openKey ? WMAP[state.openKey] : null;
    if (!w) {
      backdrop.classList.add('hidden');
      return;
    }
    backdrop.classList.remove('hidden');
    document.getElementById('d-name').textContent = w.name;
    document.getElementById('d-cls').textContent = w.cls + ' · ' + w.fire;
    document.getElementById('d-arch').textContent = ((w.meta && w.meta.arch) || '') + (w.sweet_spot ? ' · 甜区 ' + w.sweet_spot : '');

    const favBtn = document.getElementById('d-fav-btn');
    const isFav = state.favs.indexOf(w.key) !== -1;
    favBtn.textContent = isFav ? '★ 已收藏' : '☆ 收藏';
    favBtn.classList.toggle('fav-on', isFav);

    const hasYield = !!w.yield;
    const effMode = (hasYield && state.sheetMode === 'yield') ? 'yield' : 'classic';
    const modeSwitchHtml = hasYield
      ? '<div class="mode-switch">' +
          '<button type="button" class="mode-btn' + (effMode === 'yield' ? ' active' : '') + '" data-smode="yield">📈 交换收益率 · 弹匣取舍</button>' +
          '<button type="button" class="mode-btn' + (effMode === 'classic' ? ' active' : '') + '" data-smode="classic">📊 面板四维 · 低阶平替</button>' +
        '</div>'
      : '';

    const body = document.getElementById('detail-body');
    body.innerHTML = effMode === 'yield'
      ? renderYieldSheetBody(w, modeSwitchHtml)
      : renderClassicSheetBody(w, modeSwitchHtml);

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
        let text = '';
        if (effMode === 'yield' && w.yield) {
          const y = w.yield;
          const curR = (state.yieldRoleIdx >= 0 && y.ro && y.ro[state.yieldRoleIdx]) ? y.ro[state.yieldRoleIdx] : null;
          const list = curR ? curR[5] : y.it;
          const title = curR ? curR[0] : ('优势距离(' + ((y.pf && y.pf.best_band) || '') + ')');
          text = '【战地6收益率配装】' + w.name + ' · ' + title + ' (eTTK ' + fmt(y.s0) + '→' + fmt(y.s1) + 'ms, 快' + fmt(y.g, 1) + '%)\n' +
            '配件：' + (list || []).map((x) => x[0] + '-' + x[1] + '(' + fmt(x[2]) + ')').join(' / ') + '\n' +
            '升级顺序：' + ((y.path || []).map((p, i) => '#' + (i + 1) + ' ' + p[0] + '→' + p[1]).join('，') || '保持原厂');
        } else {
          const roleMap = { '近': 'cqb', '中近': 'mid', '中': 'mid', '远': 'long' };
          const defaultRole = (state.band !== 'all' && w.builds[roleMap[state.band]]) ? roleMap[state.band] : ((w.meta && w.meta.primary_role) || Object.keys(w.builds)[0]);
          const curRole = (state.openRole && w.builds[state.openRole]) ? state.openRole : defaultRole;
          const bd = w.builds[curRole];
          text = '【战地6配装】' + w.name + ' · ' + bd.rc + ' (' + bd.c + '/' + w.budget + '点)\n' +
            '配件：' + (bd.it || []).map((x) => x.slot_cn + '-' + x.cn + '(' + x.cost + ')').join(' / ') + '\n' +
            '未满级优先级：' + ((bd.pr || []).map((p, i) => '#' + (i + 1) + ' ' + p.slot_cn + '→' + p.cn).join('，') || '保持原厂');
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(() => { e.target.textContent = '✓ 已复制到剪贴板'; });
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
    document.getElementById('meta-tag').textContent = 'v' + PAYLOAD.meta.date + ' · 离线零权限';
  }
  if (location.protocol === 'http:' || location.protocol === 'https:') {
    const link = document.getElementById('web-hall-link');
    if (link) link.classList.remove('hidden');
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

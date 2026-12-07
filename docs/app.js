async function loadJson(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error('Failed to load ' + path);
  return res.json();
}

const state = {};

document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
  });
});

async function init() {
  const [series, stages, templates, tokens, components, rules, charsExp, bgsExp] = await Promise.all([
    loadJson('data/series_master.json'),
    loadJson('data/stage_profiles.json'),
    loadJson('data/page_templates.json'),
    loadJson('data/design_tokens.json'),
    loadJson('data/components.json'),
    loadJson('data/content_rules.json'),
    loadJson('data/characters_expanded.json'),
    loadJson('data/backgrounds_expanded.json'),
  ]);
  Object.assign(state, { series, stages, templates, tokens, components, rules, charsExp, bgsExp });

  renderOverview();
  initBlueprint();
  renderStages();
  renderComponents();
  initPilots();
  renderConsistency();
  renderDownloads();
}

function renderOverview() {
  const inv = state.series.inventory_summary;
  const stats = [
    { label: '분석 기준 코퍼스', val: `${inv.total_pdf_count} PDFs`, sub: `이야기책 ${inv.storybook_pdf_count}권 + 워크북 ${inv.workbook_pdf_count}권` },
    { label: '총 검증 페이지 수', val: inv.total_pages.toLocaleString(), sub: `이야기책 ${inv.storybook_pages.toLocaleString()}p + 워크북 ${inv.workbook_pages}p` },
    { label: '확인된 판형 그룹', val: Object.keys(state.tokens.page_size_groups_pt).length, sub: 'Stage별 실측 PDF MediaBox 기준' },
    { label: '고정 템플릿 / 컴포넌트', val: `${Object.keys(state.templates.templates).length} / ${state.components.components.length}`, sub: '정규화 슬롯 좌표 + 오버플로 차단' },
  ];
  document.getElementById('overview-stats').innerHTML = stats.map(s => `
    <div class="card">
      <div class="stat-label">${s.label}</div>
      <div class="stat-val">${s.val}</div>
      <div class="stat-sub">${s.sub}</div>
    </div>
  `).join('');

  const groups = Object.entries(state.tokens.page_size_groups_pt);
  document.getElementById('size-groups-table').innerHTML = `
    <table>
      <thead>
        <tr><th>판형 그룹 ID</th><th>가로 × 세로 (pt)</th><th>가로:세로 비율</th><th>적용 Stage</th><th>측정 방법</th></tr>
      </thead>
      <tbody>
        ${groups.map(([gid, g]) => `
          <tr>
            <td><code>${gid}</code></td>
            <td><strong>${g.width_pt} × ${g.height_pt} pt</strong></td>
            <td>${g.aspect_ratio}</td>
            <td>${g.applicable_stages.join(', ')} ${g.book_type ? '(' + g.book_type + ')' : ''}</td>
            <td><span class="badge b-ok">${g.measurement_method}</span></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function initBlueprint() {
  const tplSel = document.getElementById('bp-template');
  const sizeSel = document.getElementById('bp-size');
  Object.keys(state.templates.templates).forEach(tid => {
    const o = document.createElement('option');
    o.value = tid;
    o.textContent = `${tid} (${state.templates.templates[tid].page_role})`;
    tplSel.appendChild(o);
  });
  Object.entries(state.tokens.page_size_groups_pt).forEach(([sid, s]) => {
    const o = document.createElement('option');
    o.value = sid;
    o.textContent = `${sid} — ${s.width_pt}×${s.height_pt} pt`;
    sizeSel.appendChild(o);
  });
  tplSel.value = 'STORY_PAGE_EARLY';

  const draw = () => {
    const tpl = state.templates.templates[tplSel.value];
    const sz = state.tokens.page_size_groups_pt[sizeSel.value];
    const W = sz.width_pt;
    const H = sz.height_pt;
    const svg = document.getElementById('bp-svg');
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);

    const colors = {
      cover_illustration: ['#e0f2fe', '#0284c7'],
      story_illustration: ['#dcfce7', '#16a34a'],
      story_caption: ['#fef3c7', '#d97706'],
      book_title: ['#ede9fe', '#7c3aed'],
      stage_badge: ['#fee2e2', '#dc2626'],
      story_page_number: ['#f1f5f9', '#475569'],
    };

    const rects = Object.entries(tpl.slots).map(([key, sl]) => {
      const [x0, y0, x1, y1] = sl.bbox_normalized;
      const rx = x0 * W, ry = y0 * H, rw = (x1 - x0) * W, rh = (y1 - y0) * H;
      const [fill, stroke] = colors[sl.component_type] || ['#f8fafc', '#334155'];
      return `
        <rect x="${rx.toFixed(1)}" y="${ry.toFixed(1)}" width="${rw.toFixed(1)}" height="${rh.toFixed(1)}"
              rx="6" fill="${fill}" stroke="${stroke}" stroke-width="2" />
        <text x="${(rx + 8).toFixed(1)}" y="${(ry + 18).toFixed(1)}" fill="${stroke}"
              font-family="sans-serif" font-size="12" font-weight="700">${sl.slot_id}</text>
        <text x="${(rx + 8).toFixed(1)}" y="${(ry + 33).toFixed(1)}" fill="#334155"
              font-family="monospace" font-size="10">${sl.component_type} · ${rw.toFixed(0)}×${rh.toFixed(0)}pt</text>
      `;
    }).join('');

    svg.innerHTML = `<rect x="0" y="0" width="${W}" height="${H}" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>${rects}`;
    document.getElementById('bp-dim-note').textContent =
      `실측 캔버스: ${W} × ${H} pt (비율 ${sz.aspect_ratio}) · 역할: ${tpl.page_role}`;

    document.getElementById('bp-slot-table').innerHTML = `
      <table>
        <thead>
          <tr><th>Slot ID</th><th>컴포넌트</th><th>정규화 좌표 [x0,y0,x1,y1]</th><th>pt 크기 (W×H)</th><th>제한 (단어/줄/글자)</th><th>오버플로</th></tr>
        </thead>
        <tbody>
          ${Object.values(tpl.slots).map(sl => {
            const [x0, y0, x1, y1] = sl.bbox_normalized;
            const rw = ((x1 - x0) * W).toFixed(1);
            const rh = ((y1 - y0) * H).toFixed(1);
            return `
              <tr>
                <td><code>${sl.slot_id}</code></td>
                <td>${sl.component_type}</td>
                <td><code>[${sl.bbox_normalized.join(', ')}]</code></td>
                <td>${rw} × ${rh} pt</td>
                <td>${sl.max_words ?? '-'}w / ${sl.max_lines ?? '-'}L / ${sl.max_chars ?? '-'}c</td>
                <td><span class="badge b-err">${sl.allow_overflow ? '허용' : '차단'}</span></td>
              </tr>
            `;
          }).join('')}
        </tbody>
      </table>
    `;
  };

  tplSel.addEventListener('change', draw);
  sizeSel.addEventListener('change', draw);
  draw();
}

function renderStages() {
  document.getElementById('stages-table').innerHTML = `
    <table>
      <thead>
        <tr>
          <th>Stage</th><th>이야기책</th><th>워크북</th><th>페이지 수 분포</th><th>PDF 크기 (pt)</th>
          <th>파일럿 평균 단어/p</th><th>파일럿 최대 문장</th><th>근거 상태</th>
        </tr>
      </thead>
      <tbody>
        ${state.stages.stages.map(s => `
          <tr>
            <td><strong>${s.stage_label}</strong></td>
            <td>${s.source_book_count}권</td>
            <td>${s.workbook_count}권</td>
            <td>${Object.entries(s.page_count_distribution).map(([k, v]) => `${k}p: ${v}권`).join(', ')}</td>
            <td>${Object.keys(s.page_size_distribution_pt).join('<br>')}</td>
            <td>${s.language_profile.average_words_per_story_page ?? '—'}</td>
            <td>${s.language_profile.maximum_sentence_length ?? '—'}</td>
            <td><span class="badge ${s.evidence_status.includes('pilot') ? 'b-warn' : 'b-info'}">${s.evidence_status}</span></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;

  const bands = Object.entries(state.rules.stage_generation_bands);
  document.getElementById('rules-table').innerHTML = `
    <table>
      <thead>
        <tr><th>Stage</th><th>기본 페이지 수 (본문)</th><th>판형 (pt)</th><th>스토리 템플릿</th><th>페이지당 단어 밴드</th><th>최대 문장 단어</th><th>목표 언어 특성</th></tr>
      </thead>
      <tbody>
        ${bands.map(([sid, b]) => `
          <tr>
            <td><code>${sid}</code></td>
            <td>${b.default_page_count}p (본문 ${b.story_page_count}p)</td>
            <td>${b.page_size_pt[0]} × ${b.page_size_pt[1]}</td>
            <td><code>${b.story_template_id}</code></td>
            <td>${b.words_per_story_page_range[0]}–${b.words_per_story_page_range[1]} words</td>
            <td>${b.max_sentence_words} words</td>
            <td>${b.target_features.join(', ')}</td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function renderComponents() {
  document.getElementById('components-table').innerHTML = `
    <table>
      <thead><tr><th>ID</th><th>Type</th><th>역할</th><th>적용 템플릿</th><th>오버플로 정책</th></tr></thead>
      <tbody>
        ${state.components.components.map(c => `
          <tr>
            <td><code>${c.component_id}</code></td>
            <td>${c.component_type}</td>
            <td>${c.role}</td>
            <td>${c.applicable_templates.join(', ')}</td>
            <td><span class="badge b-info">${c.overflow_policy}</span></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;

  const typos = Object.entries(state.tokens.typography);
  document.getElementById('typography-table').innerHTML = `
    <table>
      <thead><tr><th>Style ID</th><th>원본 추정 폰트 계열</th><th>렌더러 대체 폰트</th><th>크기 / 행간 (pt)</th><th>정렬</th><th>신뢰도</th></tr></thead>
      <tbody>
        ${typos.map(([id, t]) => `
          <tr>
            <td><code>${id}</code></td>
            <td>${t.font_family_guess}</td>
            <td><code>${t.substitute_font}</code></td>
            <td>${t.size_pt}pt / ${t.line_height_pt}pt</td>
            <td>${t.align}</td>
            <td><span class="badge b-warn">${t.confidence}</span></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function initPilots() {
  const sel = document.getElementById('pilot-select');
  const draw = async () => {
    const bid = sel.value;
    document.getElementById('pilot-pdf-btn').href = `exports/pdf/${bid}.pdf`;
    document.getElementById('pilot-json-btn').href = `exports/new_books/${bid}.json`;
    const book = await loadJson(`exports/new_books/${bid}.json`);
    document.getElementById('pilot-grid').innerHTML = book.pages.map(p => {
      const idx = String(p.pdf_page_index).padStart(3, '0');
      return `
        <div class="preview-card">
          <img src="exports/preview/${bid}/page_${idx}.png" alt="Page ${idx}" loading="lazy" />
          <div class="cap">PDF p.${p.pdf_page_index} · <strong>${p.page_role}</strong> ${p.printed_page_number ? '(Story #' + p.printed_page_number + ')' : ''}</div>
        </div>
      `;
    }).join('');
  };
  sel.addEventListener('change', draw);
  draw();
}

function copyPrompt(text, btn) {
  navigator.clipboard.writeText(text).then(() => {
    const old = btn.textContent;
    btn.textContent = '복사됨 ✓';
    setTimeout(() => { btn.textContent = old; }, 1400);
  });
}

function renderConsistency() {
  const cs = state.charsExp;
  const bs = state.bgsExp;
  document.getElementById('cons-summary').innerHTML = [
    { label: '총 캐릭터 (실사 고정)', val: `${cs.summary.total_characters}명`, sub: `기존 ${cs.summary.existing_characters}명 + 신규 ${cs.summary.new_characters_added}명` },
    { label: '키 비교 라인업', val: `${cs.summary.total_height_lineups}장`, sub: '그룹당 6~10명 (181cm → 26cm)' },
    { label: '총 배경 4뷰 (2×2+14%)', val: `${bs.summary.total_backgrounds}곳`, sub: `기존 ${bs.summary.existing_backgrounds}곳 + 신규 ${bs.summary.new_backgrounds_added}곳` },
    { label: '전수 매핑 도서', val: `${cs.summary.storybooks_covered}권`, sub: 'Stage 1+–8 전체 이야기책 100%' },
  ].map(s => `
    <div class="card">
      <div class="stat-label">${s.label}</div>
      <div class="stat-val">${s.val}</div>
      <div class="stat-sub">${s.sub}</div>
    </div>
  `).join('');

  document.getElementById('cons-chars-table').innerHTML = `
    <table>
      <thead><tr><th>ID / 이름</th><th>키</th><th>그룹</th><th>상태</th><th>등장 권수</th><th>요약</th><th>프롬프트</th></tr></thead>
      <tbody>
        ${cs.characters.map((c, idx) => `
          <tr>
            <td><strong>${c.name}</strong><br><code>${c.id}</code></td>
            <td>${c.height_cm}cm</td>
            <td>${c.group}</td>
            <td><span class="badge ${c.asset_status === 'generated' ? 'b-ok' : 'b-warn'}">${c.asset_status}</span></td>
            <td>${c.book_appearance_count}권</td>
            <td style="font-size:12px;">${c.summary_ko || ''}</td>
            <td><button class="btn" style="cursor:pointer;" onclick="copyPrompt(state.charsExp.characters[${idx}].turnaround_prompt, this)">4뷰 복사</button></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;

  document.getElementById('cons-heights-table').innerHTML = `
    <table>
      <thead><tr><th>라인업 ID</th><th>제목</th><th>인원 수</th><th>상태</th><th>프롬프트</th></tr></thead>
      <tbody>
        ${cs.heightSheets.map((h, idx) => `
          <tr>
            <td><code>${h.id}</code></td>
            <td>${h.title}</td>
            <td>${h.lineup.length}명</td>
            <td><span class="badge ${h.asset_status === 'generated' ? 'b-ok' : 'b-warn'}">${h.asset_status || 'generated'}</span></td>
            <td><button class="btn" style="cursor:pointer;" onclick="copyPrompt(state.charsExp.heightSheets[${idx}].prompt, this)">라인업 복사</button></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;

  document.getElementById('cons-bgs-table').innerHTML = `
    <table>
      <thead><tr><th>ID / 배경명</th><th>티어</th><th>상태</th><th>매핑 권수</th><th>고정 위치 토큰</th><th>프롬프트</th></tr></thead>
      <tbody>
        ${bs.backgrounds.map((b, idx) => `
          <tr>
            <td><strong>${b.name_ko || b.name}</strong><br><code>${b.id}</code></td>
            <td style="font-size:12px;">${b.tier || ''}</td>
            <td><span class="badge ${b.asset_status === 'generated' ? 'b-ok' : 'b-warn'}">${b.asset_status}</span></td>
            <td>${b.book_count}권</td>
            <td style="font-size:11.5px;color:var(--muted);">${b.location_token}</td>
            <td><button class="btn" style="cursor:pointer;" onclick="copyPrompt(state.bgsExp.backgrounds[${idx}].prompt_4view, this)">4뷰 복사</button></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function renderDownloads() {
  const items = [
    { name: 'AI Master Reference', file: 'ai-reference/AI_MASTER_REFERENCE.md', desc: '통합 마스터 명세 (Markdown)' },
    { name: 'Page Templates', file: 'data/page_templates.json', desc: '7종 템플릿 & 슬롯 좌표·제한' },
    { name: 'Design Tokens', file: 'data/design_tokens.json', desc: '판형 크기·타이포그래피·색상' },
    { name: 'Components Library', file: 'data/components.json', desc: '21종 재사용 컴포넌트 정의' },
    { name: 'Stage Profiles', file: 'data/stage_profiles.json', desc: 'Stage 1+–8 분포 & 파일럿 통계' },
    { name: 'Content Rules', file: 'data/content_rules.json', desc: '신규 제작 고정/가변·금지 규칙' },
    { name: 'Page JSON Schema', file: 'data/schemas/page.schema.json', desc: '페이지 구조 JSON Schema' },
    { name: 'New Book Schema', file: 'data/schemas/new_book_content.schema.json', desc: '신규 도서 입력 JSON Schema' },
  ];
  document.getElementById('download-cards').innerHTML = items.map(i => `
    <div class="card">
      <div style="font-weight:600;margin-bottom:4px;">${i.name}</div>
      <div style="font-size:12px;color:var(--muted);margin-bottom:12px;">${i.desc}</div>
      <a class="btn" href="${i.file}" target="_blank">열기 / 다운로드</a>
    </div>
  `).join('');
}

init();

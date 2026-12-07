async function fetchJson(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`Failed to load ${path}`);
  return res.json();
}

const state = {};

document.querySelectorAll('.nav-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('sec-' + btn.dataset.sec).classList.add('active');
  });
});

async function init() {
  const [manifest, anomalies, stages, templates, tokens, components] = await Promise.all([
    fetchJson('../manifest/source_manifest.json'),
    fetchJson('../manifest/source_anomalies.json'),
    fetchJson('../data/stage_profiles.json'),
    fetchJson('../data/page_templates.json'),
    fetchJson('../data/design/design_tokens.json'),
    fetchJson('../data/components/components.json'),
  ]);
  state.manifest = manifest;
  state.anomalies = anomalies;
  state.stages = stages;
  state.templates = templates;
  state.tokens = tokens;
  state.components = components;

  try { state.ocrRaw = await fetchJson('../ocr/raw/ocr_raw.json'); } catch { state.ocrRaw = { processed_books: 0, processed_pages: 0, pages: [] }; }
  try { state.reviewQueue = await fetchJson('../ocr/review_queue/review_queue.json'); } catch { state.reviewQueue = { total_items_needing_review: 0, items: [] }; }
  try { state.validation = await fetchJson('../validation/reports/validation_report.json'); } catch { state.validation = null; }

  renderOverview();
  renderArchive();
  renderStages();
  await initViewer();
  renderReview();
  renderTemplatesAndDesign();
  renderComponents();
  renderPreview();
  renderValidation();
}

function renderOverview() {
  const t = state.manifest.totals;
  const cards = [
    { label: 'Core PDFs Inventoried', val: t.total_pdf_count, sub: `${t.storybook_pdf_count} storybooks · ${t.workbook_pdf_count} workbook` },
    { label: 'Total Scanned Pages', val: t.total_pages.toLocaleString(), sub: `${t.storybook_pages.toLocaleString()} story · ${t.workbook_pages} WB · 0 text layers` },
    { label: 'Pilot Pages OCR’d', val: state.ocrRaw.processed_pages, sub: `${state.ocrRaw.processed_books} pilot books · ${state.reviewQueue.total_items_needing_review} review items` },
    { label: 'Validation Status', val: state.validation ? state.validation.overall_status : 'PENDING', sub: state.validation ? `${state.validation.errors.length} errors` : 'Run validator.py' },
  ];
  document.getElementById('overview-cards').innerHTML = cards.map(c => `
    <div class="card">
      <div class="stat-label">${c.label}</div>
      <div class="stat-val">${c.val}</div>
      <div class="stat-sub">${c.sub}</div>
    </div>
  `).join('');

  const a = state.anomalies;
  document.getElementById('overview-anomalies').innerHTML = `
    <ul style="margin:0;padding-left:18px;line-height:1.8;font-size:13px;">
      <li><strong>Duplicate ORT Codes:</strong> ${a.duplicate_source_book_codes.map(d => `${d.source_book_code} (${d.books.map(b => b.title).join(' / ')})`).join(', ') || 'None'}</li>
      <li><strong>Missing ORT Codes (not fabricated):</strong> ${a.missing_source_book_numbers.map(m => m.source_book_code).join(', ')}</li>
      <li><strong>Separated Workbooks:</strong> ${a.workbooks_separated.map(w => `${w.original_filename} (${w.page_count}p)`).join(', ')}</li>
      <li><strong>Non-ASCII Filenames Normalized:</strong> ${a.non_ascii_filenames.length} files (Stage 5 Korean timestamp suffixes preserved)</li>
      <li><strong>Supplementary Archives Detected:</strong> ${a.supplementary_archives_detected.map(s => `${s.zip_filename} (${s.pdf_count} PDFs + ${s.other_files.length} manuals)`).join(', ') || 'None'}</li>
    </ul>
  `;
}

function renderArchive() {
  const stageSel = document.getElementById('archive-stage');
  state.stages.stages.forEach(s => {
    const opt = document.createElement('option');
    opt.value = s.stage_id;
    opt.textContent = s.stage_label;
    stageSel.appendChild(opt);
  });

  const draw = () => {
    const q = document.getElementById('archive-search').value.toLowerCase();
    const st = stageSel.value;
    const tp = document.getElementById('archive-type').value;
    const rows = state.manifest.files.filter(f =>
      (!st || f.stage_id === st) &&
      (!tp || f.book_type === tp) &&
      (!q || f.book_id.toLowerCase().includes(q) || f.title.toLowerCase().includes(q) || (f.source_book_code || '').toLowerCase().includes(q))
    );
    document.getElementById('archive-table-wrap').innerHTML = `
      <div style="font-size:12px;color:var(--muted);margin-bottom:8px;">Showing ${rows.length} of ${state.manifest.files.length} PDFs</div>
      <table>
        <thead><tr><th>Book ID</th><th>Stage</th><th>Code</th><th>Title</th><th>Type</th><th>Pages</th><th>Size (pt)</th><th>SHA-256 (prefix)</th></tr></thead>
        <tbody>
          ${rows.map(f => `
            <tr>
              <td><code>${f.book_id}</code></td>
              <td>${f.stage_label}</td>
              <td>${f.source_book_code || '-'}</td>
              <td>${f.title}</td>
              <td><span class="badge ${f.book_type === 'workbook' ? 'b-warn' : 'b-info'}">${f.book_type}</span></td>
              <td>${f.page_count}</td>
              <td>${f.page_width_pt} × ${f.page_height_pt}</td>
              <td><code>${f.sha256.slice(0, 12)}…</code></td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    `;
  };
  ['archive-search', 'archive-stage', 'archive-type'].forEach(id => {
    document.getElementById(id).addEventListener('input', draw);
    document.getElementById(id).addEventListener('change', draw);
  });
  draw();
}

function renderStages() {
  document.getElementById('stages-table-wrap').innerHTML = `
    <table>
      <thead>
        <tr>
          <th>Stage</th><th>Storybooks</th><th>Workbooks</th><th>Page Dist.</th><th>PDF Size (pt)</th>
          <th>Avg Words/Page</th><th>Avg Sent Len</th><th>Max Sent Len</th><th>Evidence Status</th>
        </tr>
      </thead>
      <tbody>
        ${state.stages.stages.map(s => `
          <tr>
            <td><strong>${s.stage_label}</strong></td>
            <td>${s.source_book_count}</td>
            <td>${s.workbook_count}</td>
            <td>${Object.entries(s.page_count_distribution).map(([k,v]) => `${k}p:${v}`).join(', ')}</td>
            <td>${Object.keys(s.page_size_distribution_pt).join('<br>')}</td>
            <td>${s.language_profile.average_words_per_story_page ?? 'null'}</td>
            <td>${s.language_profile.average_sentence_length ?? 'null'}</td>
            <td>${s.language_profile.maximum_sentence_length ?? 'null'}</td>
            <td><span class="badge ${s.evidence_status.includes('pilot') ? 'b-warn' : 'b-info'}">${s.evidence_status}</span></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

async function initViewer() {
  const bookIds = [...new Set(state.ocrRaw.pages.map(p => p.book_id))];
  const bookSel = document.getElementById('viewer-book');
  const pageSel = document.getElementById('viewer-page');
  if (!bookIds.length) {
    document.getElementById('viewer-blocks').innerHTML = '<p>No OCR pilot books loaded yet.</p>';
    return;
  }
  bookIds.forEach(bid => {
    const opt = document.createElement('option');
    opt.value = bid;
    opt.textContent = bid;
    bookSel.appendChild(opt);
  });

  const loadBookPages = async () => {
    const bid = bookSel.value;
    const bookDoc = await fetchJson(`../data/books/${bid}.json`);
    state.currentBook = bookDoc;
    const ocrPages = bookDoc.pages.filter(p => p.source_image_relpath);
    pageSel.innerHTML = '';
    ocrPages.forEach(p => {
      const opt = document.createElement('option');
      opt.value = p.page_id;
      opt.textContent = `PDF p.${p.pdf_page_index} | Printed: ${p.printed_page_number ?? 'null'} | ${p.page_role}`;
      pageSel.appendChild(opt);
    });
    renderPage();
  };

  const renderPage = () => {
    const pid = pageSel.value;
    const page = state.currentBook.pages.find(p => p.page_id === pid);
    if (!page) return;
    document.getElementById('viewer-img').src = '../' + page.source_image_relpath;
    const showBoxes = document.getElementById('toggle-boxes').checked;
    const svg = document.getElementById('viewer-svg');
    svg.innerHTML = showBoxes ? page.blocks.map(b => {
      const [x0, y0, x1, y1] = b.bbox_normalized;
      const color = b.content_role === 'illustration' ? '#38bdf8' : (b.review_status === 'needs_review' ? '#fbbf24' : '#34d399');
      return `<rect x="${x0*1000}" y="${y0*1000}" width="${(x1-x0)*1000}" height="${(y1-y0)*1000}" fill="none" stroke="${color}" stroke-width="3" />`;
    }).join('') : '';

    document.getElementById('viewer-meta').innerHTML = `
      <div style="font-size:12.5px;line-height:1.7;">
        <div><strong>page_id:</strong> <code>${page.page_id}</code></div>
        <div><strong>pdf_page_index:</strong> ${page.pdf_page_index} &nbsp;|&nbsp; <strong>printed_page_number:</strong> ${page.printed_page_number ?? 'null'}</div>
        <div><strong>page_role:</strong> <span class="badge b-info">${page.page_role}</span> &nbsp;|&nbsp; <strong>relation:</strong> ${page.text_illustration_relation}</div>
        <div><strong>geometry:</strong> ${page.geometry.width_pt} × ${page.geometry.height_pt} pt (${page.geometry.image_width_px}×${page.geometry.image_height_px} px)</div>
      </div>
    `;

    document.getElementById('viewer-blocks').innerHTML = `
      <h3 style="margin-top:0;">Detected Blocks (${page.blocks.length})</h3>
      <table>
        <thead><tr><th>Block</th><th>Component</th><th>OCR Raw</th><th>Conf</th><th>Status</th></tr></thead>
        <tbody>
          ${page.blocks.map(b => `
            <tr>
              <td><code>${b.block_id}</code></td>
              <td>${b.component_type}</td>
              <td>${b.text ? b.text.ocr_raw : '<em>[Visual Region]</em>'}</td>
              <td>${b.ocr ? b.ocr.confidence.toFixed(2) : '-'}</td>
              <td><span class="badge ${b.review_status === 'needs_review' ? 'b-warn' : 'b-info'}">${b.review_status}</span></td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    `;
  };

  bookSel.addEventListener('change', loadBookPages);
  pageSel.addEventListener('change', renderPage);
  document.getElementById('toggle-boxes').addEventListener('change', renderPage);
  await loadBookPages();
}

function renderReview() {
  const items = state.reviewQueue.items.slice(0, 120);
  document.getElementById('review-table-wrap').innerHTML = `
    <div style="font-size:12px;color:var(--muted);margin-bottom:8px;">Showing top ${items.length} of ${state.reviewQueue.total_items_needing_review} items needing review</div>
    <table>
      <thead><tr><th>Book</th><th>PDF Page</th><th>Block</th><th>Component</th><th>OCR Raw</th><th>Confidence</th></tr></thead>
      <tbody>
        ${items.map(i => `
          <tr>
            <td><code>${i.book_id}</code></td>
            <td>p.${i.pdf_page_index}</td>
            <td><code>${i.block_id}</code></td>
            <td>${i.component_type}</td>
            <td>${i.ocr_raw}</td>
            <td><span class="badge b-warn">${i.confidence.toFixed(3)}</span></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function renderTemplatesAndDesign() {
  const tpls = Object.values(state.templates.templates);
  document.getElementById('templates-wrap').innerHTML = tpls.map(t => `
    <div class="card" style="margin-bottom:12px;">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong>${t.template_id}</strong>
        <span class="badge b-info">${t.page_role}</span>
      </div>
      <table style="margin-top:10px;">
        <thead><tr><th>Slot ID</th><th>Component</th><th>Normalized BBox</th><th>Max Words / Lines</th><th>Overflow</th></tr></thead>
        <tbody>
          ${Object.values(t.slots).map(sl => `
            <tr>
              <td><code>${sl.slot_id}</code></td>
              <td>${sl.component_type}</td>
              <td><code>[${sl.bbox_normalized.join(', ')}]</code></td>
              <td>${sl.max_words ?? '-'}w / ${sl.max_lines ?? '-'}L</td>
              <td><span class="badge b-err">${sl.allow_overflow ? 'allow' : 'strict_block'}</span></td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  `).join('');

  document.getElementById('design-wrap').innerHTML = `<pre>${JSON.stringify(state.tokens, null, 2)}</pre>`;
}

function renderComponents() {
  document.getElementById('components-wrap').innerHTML = `
    <table>
      <thead><tr><th>ID</th><th>Type</th><th>Role</th><th>Templates</th><th>Overflow Policy</th></tr></thead>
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
}

function renderPreview() {
  const sel = document.getElementById('preview-book');
  const draw = async () => {
    const bid = sel.value;
    document.getElementById('preview-pdf-link').href = `../exports/pdf/${bid}.pdf`;
    const book = await fetchJson(`../exports/new_books/${bid}.json`);
    document.getElementById('preview-grid').innerHTML = book.pages.map(p => {
      const idx = String(p.pdf_page_index).padStart(3, '0');
      return `
        <div class="preview-card">
          <img src="../exports/preview/${bid}/page_${idx}.png" alt="Page ${idx}" />
          <div class="cap">PDF p.${p.pdf_page_index} · ${p.page_role} ${p.printed_page_number ? '(Story #' + p.printed_page_number + ')' : ''}</div>
        </div>
      `;
    }).join('');
  };
  sel.addEventListener('change', draw);
  draw();
}

function renderValidation() {
  const wrap = document.getElementById('validation-wrap');
  if (!state.validation) {
    wrap.innerHTML = '<div class="card">No validation report found. Run <code>python validation/validator.py</code>.</div>';
    return;
  }
  wrap.innerHTML = `
    <div class="card" style="margin-bottom:14px;">
      <strong>Overall Status:</strong> <span class="badge ${state.validation.overall_status === 'PASS' ? 'b-ok' : 'b-err'}">${state.validation.overall_status}</span>
      &nbsp;|&nbsp; Generated: ${state.validation.generated_at}
    </div>
    <pre>${JSON.stringify(state.validation, null, 2)}</pre>
  `;
}

init();

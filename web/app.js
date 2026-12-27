/* CaseLens 前端：纯原生 JS，无框架、无 CDN，离线可用 */
let currentResult = null;
let currentCaseId = "";
let lastCustomPayload = null;

const $ = (sel) => document.querySelector(sel);
const LEVEL_TEXT = { high: "高优先级", medium: "中优先级", info: "提示" };

function esc(str) {
  return String(str ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[c]);
}

function toast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  setTimeout(() => el.classList.add("hidden"), 2600);
}

function renderCases(cases) {
  $("#case-list").innerHTML = cases.map((c) => `
    <button class="case-item ${c.id === currentCaseId ? "active" : ""}" data-case="${esc(c.id)}">
      <strong>${esc(c.title)}</strong>
      <span>${c.files} 份材料 · 虚构样例</span>
    </button>`).join("");
  document.querySelectorAll(".case-item").forEach((btn) => {
    btn.addEventListener("click", () => loadCase(btn.dataset.case));
  });
}

function renderOverview(result) {
  $("#case-title").textContent = result.case_title;
  $("#case-summary").textContent = result.summary;
  const s = result.stats;
  const cards = [
    ["材料份数", s.documents, ""],
    ["时间节点", s.events, ""],
    ["人物", s.persons, ""],
    ["机构", s.organizations, ""],
    ["高优先级疑点", s.high_issues, s.high_issues ? "alert" : ""],
    ["自动脱敏", s.redactions, "safe"],
  ];
  $("#stats").innerHTML = cards.map(([label, value, cls]) => `
    <div class="stat-card ${cls}"><div class="label">${label}</div><div class="value">${value}</div></div>`).join("");
  $("#btn-download-json").onclick = () => {
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${result.case_id}_report.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  };
}

function renderIssues(result) {
  const issues = result.issues || [];
  if (!issues.length) {
    $("#panel-issues").innerHTML = '<div class="card empty">未触发规则提示，请人工复核原始材料。</div>';
    return;
  }
  $("#panel-issues").innerHTML = issues.map((it) => `
    <div class="issue ${esc(it.level)}">
      <div class="issue-head"><span class="tag">${LEVEL_TEXT[it.level] || "提示"}</span>${esc(it.title)}</div>
      <p>${esc(it.detail)}</p>
      ${it.evidence && it.evidence.length ? `<ul class="evidence">${it.evidence.map((e) => `<li>${esc(e)}</li>`).join("")}</ul>` : ""}
    </div>`).join("");
}

function renderTimeline(result) {
  const events = result.timeline || [];
  if (!events.length) {
    $("#panel-timeline").innerHTML = '<div class="card empty">未识别到含明确日期的事件。</div>';
    return;
  }
  $("#panel-timeline").innerHTML = `<div class="card"><h3>案件时间轴（共 ${events.length} 个节点）</h3><div class="timeline">` +
    events.map((e) => `
      <div class="tl-item">
        <div><span class="tl-date">${esc(e.date)}</span><span class="tl-src">来源：${esc(e.source)}</span></div>
        <div class="tl-text">${esc(e.text)}</div>
      </div>`).join("") + "</div></div>";
}

function renderGraph(result) {
  const { nodes = [], edges = [] } = result.graph || {};
  if (!nodes.length) {
    $("#panel-graph").innerHTML = '<div class="card empty">未识别到可绘制的关系实体。</div>';
    return;
  }
  const width = 860, height = 520, cx = width / 2, cy = height / 2, radius = 190;
  const color = { person: "#2563eb", org: "#ea580c", location: "#0d9488" };
  const pos = {};
  nodes.forEach((n, i) => {
    const angle = (Math.PI * 2 * i) / nodes.length - Math.PI / 2;
    pos[n.id] = { x: cx + radius * Math.cos(angle), y: cy + radius * Math.sin(angle) };
  });
  const lineSvg = edges.map((e) => {
    const a = pos[e.source], b = pos[e.target];
    if (!a || !b) return "";
    return `<line x1="${a.x.toFixed(1)}" y1="${a.y.toFixed(1)}" x2="${b.x.toFixed(1)}" y2="${b.y.toFixed(1)}"
      stroke="#cbd5e1" stroke-width="${Math.min(5, 1 + e.weight)}" opacity="0.85">
      <title>${esc(e.source)} ↔ ${esc(e.target)}：共现 ${e.weight} 次</title></line>`;
  }).join("");
  const nodeSvg = nodes.map((n) => {
    const p = pos[n.id];
    return `<g>
      <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="9" fill="${color[n.kind] || "#64748b"}" stroke="#fff" stroke-width="2"/>
      <text x="${p.x.toFixed(1)}" y="${(p.y + 24).toFixed(1)}" text-anchor="middle" font-size="12" fill="#334155">${esc(n.label)}</text>
    </g>`;
  }).join("");
  $("#panel-graph").innerHTML = `
    <div class="graph-wrap">
      <div class="graph-legend">
        <span><i class="legend-dot" style="background:#2563eb"></i>人物</span>
        <span><i class="legend-dot" style="background:#ea580c"></i>机构</span>
        <span><i class="legend-dot" style="background:#0d9488"></i>地点</span>
        <span>线条越粗，表示同一句中共同出现次数越多</span>
      </div>
      <svg viewBox="0 0 ${width} ${height}" style="width:100%;height:auto;background:#fafcff;border-radius:10px">
        ${lineSvg}${nodeSvg}
      </svg>
    </div>`;
}

function renderEntities(result) {
  const chips = (items, unit = "次") => items.length
    ? items.map((i) => `<span class="chip">${esc(i.name)} <b>${i.count}${unit}</b></span>`).join("")
    : '<span class="empty">无</span>';
  const amounts = result.amounts || [];
  $("#panel-entities").innerHTML = `<div class="entity-grid">
    <div class="card"><h3>人物</h3>${chips(result.persons)}</div>
    <div class="card"><h3>机构</h3>${chips(result.organizations)}</div>
    <div class="card"><h3>地点</h3>${chips(result.locations)}</div>
    <div class="card"><h3>主题标签</h3>${(result.topics || []).map((t) => `<span class="chip">${esc(t)}</span>`).join("") || '<span class="empty">无</span>'}</div>
    <div class="card" style="grid-column:1/-1"><h3>金额记录（共 ${amounts.length} 处）</h3>
      ${amounts.map((a) => `<span class="chip">${esc(a.text)}</span>`).join("") || '<span class="empty">无</span>'}</div>
    <div class="card" style="grid-column:1/-1"><h3>材料清单</h3>
      ${(result.documents || []).map((d) => `<div class="tl-text">${esc(d.name)} · ${d.chars} 字 · 脱敏 ${d.redactions} 处</div>`).join("")}</div>
  </div>`;
}

function buildMarkdown(r) {
  const level = { high: "高优先级", medium: "中优先级", info: "提示" };
  let out = `# ${r.case_title} · 智能审阅报告\n\n> 本报告由 CaseLens 本地生成，仅供虚构或已授权材料的规则提示，不构成事实认定或法律意见。\n\n## 一、概览\n\n${r.summary}\n\n## 二、疑点与待复核事项\n\n`;
  out += (r.issues || []).map((it, i) =>
    `### ${i + 1}. [${level[it.level] || "提示"}] ${it.title}\n\n${it.detail}\n` +
    (it.evidence || []).map((e) => `- 依据：${e}`).join("\n") + "\n"
  ).join("\n") || "未触发规则提示。\n";
  out += `\n## 三、案件时间轴\n\n`;
  out += (r.timeline || []).map((e) => `- **${e.date}** [${e.source}] ${e.text}`).join("\n") || "无";
  out += `\n\n## 四、要素清单\n\n人物：${(r.persons || []).map((p) => p.name).join("、") || "无"}\n\n`;
  out += `机构：${(r.organizations || []).map((p) => p.name).join("、") || "无"}\n\n`;
  out += `地点：${(r.locations || []).map((p) => p.name).join("、") || "无"}\n\n`;
  out += `金额：${(r.amounts || []).map((a) => a.text).join("、") || "无"}\n`;
  return out;
}

function renderReport(result) {
  $("#panel-report").innerHTML = `<pre class="report-pre" id="report-text">${esc(buildMarkdown(result))}</pre>`;
}

function showResult(result, cases) {
  currentResult = result;
  $("#rag-history").innerHTML = "";
  if (cases) renderCases(cases);
  renderOverview(result);
  renderIssues(result);
  renderTimeline(result);
  renderGraph(result);
  renderEntities(result);
  renderReport(result);
  $("#btn-download-md").onclick = () => {
    const blob = new Blob([buildMarkdown(result)], { type: "text/markdown;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${result.case_id}_report.md`;
    a.click();
    URL.revokeObjectURL(a.href);
  };
}

async function loadCase(caseId) {
  try {
    const res = await fetch(`/api/analyze?case=${encodeURIComponent(caseId)}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "加载失败");
    currentCaseId = caseId;
    showResult(data.result, data.cases);
  } catch (err) {
    toast(err.message);
  }
}

/* ---------- 粘贴文本审阅弹窗 ---------- */
function addFileBlock(name = "", content = "", base64 = "", size = 0) {
  const idx = document.querySelectorAll(".file-block").length + 1;
  const div = document.createElement("div");
  div.className = "file-block";
  if (base64) div.dataset.base64 = base64;
  const body = base64
    ? `<div class="uploaded-note">已选择文件：${esc(name)}（${(size / 1024).toFixed(1)} KB），审阅时自动提取文字</div>`
    : `<label class="field-label" style="margin-top:8px">材料内容</label>
       <textarea class="textarea file-content" placeholder="粘贴虚构或已授权的文本，例如：2026年3月10日，甲方与乙方签订…">${esc(content)}</textarea>`;
  div.innerHTML = `
    <label class="field-label">材料 ${idx} 名称</label>
    <input class="input file-name" type="text" value="${esc(name || `粘贴材料${idx}.txt`)}" />
    ${body}
    <button type="button" class="remove-block">移除这份材料</button>`;
  div.querySelector(".remove-block").onclick = () => div.remove();
  $("#paste-files").appendChild(div);
}

function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",")[1] || "");
    reader.onerror = () => reject(new Error("读取文件失败：" + file.name));
    reader.readAsDataURL(file);
  });
}

function openModal() { $("#modal").classList.remove("hidden"); }
function closeModal() { $("#modal").classList.add("hidden"); }

$("#btn-paste").onclick = () => {
  $("#paste-files").innerHTML = "";
  addFileBlock();
  openModal();
};
$("#btn-add-file").onclick = () => addFileBlock();
$("#file-upload").addEventListener("change", async (e) => {
  const files = [...e.target.files];
  for (const file of files) {
    if (file.size > 20 * 1024 * 1024) {
      toast("单份文件不能超过 20 MB：" + file.name);
      continue;
    }
    try {
      const b64 = await readFileAsBase64(file);
      addFileBlock(file.name, "", b64, file.size);
    } catch (err) {
      toast(err.message);
    }
  }
  e.target.value = "";
  if (files.length) $("#upload-hint").textContent = `已添加 ${files.length} 个文件`;
});
$("#btn-close-modal").onclick = closeModal;
$("#btn-cancel").onclick = closeModal;
$("#modal").addEventListener("click", (e) => { if (e.target.id === "modal") closeModal(); });

$("#btn-submit").onclick = async () => {
  const files = [...document.querySelectorAll(".file-block")].map((b) =>
    b.dataset.base64
      ? { name: b.querySelector(".file-name").value.trim(), base64: b.dataset.base64 }
      : { name: b.querySelector(".file-name").value.trim(),
          content: (b.querySelector(".file-content")?.value || "").trim() }
  ).filter((f) => f.base64 || f.content);
  if (!files.length) return toast("请至少输入一段文本或选择一个文件");
  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: $("#paste-title").value.trim() || "临时文本审阅", files }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "审阅失败");
    currentCaseId = "";
    lastCustomPayload = { title: $("#paste-title").value.trim() || "临时文本审阅", files };
    showResult(data.result, data.cases);
    closeModal();
    toast("审阅完成");
  } catch (err) {
    toast(err.message);
  }
};

function activateTab(name) {
  const target = document.querySelector(`.tab[data-tab="${name}"]`);
  if (!target) return;
  document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
  document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
  target.classList.add("active");
  $(`#panel-${name}`).classList.add("active");
}

/* ---------- RAG 问答 ---------- */
function renderRagAnswer(answer) {
  const box = document.createElement("div");
  box.className = "rag-qa";
  const cites = (answer.citations || []).map((c) =>
    `<span class="rag-cite">${esc(c.source)} · 相关度 ${c.score ?? "-"}</span>`).join("");
  box.innerHTML = `<div class="rag-q">问：${esc(answer.question)}</div>
    <div class="rag-a">${esc(answer.answer)}</div>
    <div class="rag-cites">${cites}</div>`;
  $("#rag-history").prepend(box);
}

$("#btn-ask").onclick = async () => {
  const question = $("#rag-question").value.trim();
  if (!question) return toast("请先输入问题");
  const payload = {
    question,
    mode: $("#rag-mode").value,
    use_ollama: $("#rag-ollama").checked,
  };
  if (currentCaseId) payload.case = currentCaseId;
  else if (lastCustomPayload) Object.assign(payload, lastCustomPayload);
  else return toast("请先选择一个示例案卷或上传材料");
  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "问答失败");
    renderRagAnswer(data.answer);
    $("#rag-question").value = "";
  } catch (err) {
    toast(err.message);
  }
};
$("#rag-question").addEventListener("keydown", (e) => {
  if (e.key === "Enter") $("#btn-ask").click();
});

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => activateTab(tab.dataset.tab));
});

(async function init() {
  try {
    const res = await fetch("/api/cases");
    const data = await res.json();
    renderCases(data.cases || []);
    if (data.cases && data.cases.length) await loadCase(data.cases[0].id);
    if (location.hash) activateTab(location.hash.slice(1));
  } catch (err) {
    toast("无法连接本地服务：" + err.message);
  }
})();

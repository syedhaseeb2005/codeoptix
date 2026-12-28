const codeEditor = document.getElementById("codeEditor");
const lineNumbers = document.getElementById("lineNumbers");
const exampleSelect = document.getElementById("exampleSelect");
const compileBtn = document.getElementById("compileBtn");
const btnSpinner = document.getElementById("btnSpinner");
const btnText = document.getElementById("btnText");
const errorBox = document.getElementById("errorBox");
const errorMessage = document.getElementById("errorMessage");
const themeToggle = document.getElementById("themeToggle");
const themeIcon = document.getElementById("themeIcon");
const themeLabel = document.getElementById("themeLabel");

// Theme management
function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("codeoptix_theme", theme);
  if (theme === "dark") {
    themeIcon.textContent = "☀️";
    themeLabel.textContent = "Light Mode";
  } else {
    themeIcon.textContent = "🌙";
    themeLabel.textContent = "Dark Mode";
  }
}

applyTheme(localStorage.getItem("codeoptix_theme") || "light");
themeToggle.addEventListener("click", () => {
  const current = document.documentElement.getAttribute("data-theme");
  applyTheme(current === "dark" ? "light" : "dark");
});

// Synchronized line numbers
function updateLineNumbers() {
  const lines = codeEditor.value.split("\n").length;
  lineNumbers.textContent = Array.from({ length: lines }, (_, i) => i + 1).join("\n");
}
codeEditor.addEventListener("input", updateLineNumbers);
codeEditor.addEventListener("scroll", () => {
  lineNumbers.scrollTop = codeEditor.scrollTop;
});

// Tabs
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => {
      b.classList.remove("active");
      b.setAttribute("aria-selected", "false");
    });
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    btn.setAttribute("aria-selected", "true");
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
  });
});

// Load examples
let examplesMap = {};
async function loadExamples() {
  try {
    const res = await fetch("/api/examples");
    const data = await res.json();
    if (data.ok && Array.isArray(data.examples)) {
      data.examples.forEach((ex) => {
        examplesMap[ex.id] = ex.code;
        const opt = document.createElement("option");
        opt.value = ex.id;
        opt.textContent = ex.name;
        exampleSelect.appendChild(opt);
      });
      if (data.examples.length > 0) {
        exampleSelect.value = data.examples[0].id;
        codeEditor.value = data.examples[0].code;
        updateLineNumbers();
        compileAndRender();
      }
    }
  } catch (err) {
    console.error("Failed to load examples:", err);
  }
}

exampleSelect.addEventListener("change", () => {
  const id = exampleSelect.value;
  if (id && examplesMap[id]) {
    codeEditor.value = examplesMap[id];
    updateLineNumbers();
    compileAndRender();
  }
});

compileBtn.addEventListener("click", compileAndRender);

function setLoading(isLoading) {
  compileBtn.disabled = isLoading;
  btnSpinner.hidden = !isLoading;
  btnText.textContent = isLoading ? "Optimizing..." : "Optimize";
}

function showError(msg, line) {
  errorBox.hidden = false;
  errorMessage.textContent = line ? `(Line ${line}) ${msg}` : msg;
}

function hideError() {
  errorBox.hidden = true;
  errorMessage.textContent = "";
}

async function compileAndRender() {
  hideError();
  setLoading(true);
  try {
    const res = await fetch("/api/compile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: codeEditor.value }),
    });
    const data = await res.json();
    if (!data.ok) {
      showError(data.error || "Unknown compilation error", data.line);
      return;
    }
    renderAll(data);
  } catch (err) {
    showError(`Network error: ${err.message}`);
  } finally {
    setLoading(false);
  }
}

function renderAll(data) {
  renderComparisonAndStats(data);
  renderSteps(data.steps);
  renderCodeList(document.getElementById("tacList"), data.tac);
  renderAST(data.ast);
  renderTokens(data.tokens);
  renderOutputCheck(data.output_before, data.output_after);
}

function renderCodeList(container, lines, highlightFn = null) {
  container.innerHTML = "";
  if (!lines || lines.length === 0) {
    container.innerHTML = '<div class="code-line"><span class="code-line-num">-</span><span>(empty)</span></div>';
    return;
  }
  lines.forEach((line, idx) => {
    const row = document.createElement("div");
    row.className = "code-line";
    if (highlightFn) {
      const cls = highlightFn(line, idx);
      if (cls) row.classList.add(cls);
    }
    const num = document.createElement("span");
    num.className = "code-line-num";
    num.textContent = idx + 1;
    const text = document.createElement("span");
    text.textContent = line;
    row.appendChild(num);
    row.appendChild(text);
    container.appendChild(row);
  });
}

function renderComparisonAndStats(data) {
  const { before, after, iterations, per_pass } = data.stats;
  const reduction = before > 0 ? Math.round(((before - after) / before) * 100) : 0;

  const statsGrid = document.getElementById("statsGrid");
  statsGrid.innerHTML = `
    <div class="stat-box"><div class="stat-label">Instructions Before</div><div class="stat-value">${before}</div></div>
    <div class="stat-box"><div class="stat-label">Instructions After</div><div class="stat-value">${after}</div></div>
    <div class="stat-box"><div class="stat-label">Reduction</div><div class="stat-value">${reduction}%</div></div>
    <div class="stat-box"><div class="stat-label">Fixed-Point Iterations</div><div class="stat-value">${iterations}</div></div>
  `;

  // Bar chart
  const passChart = document.getElementById("passChart");
  passChart.innerHTML = "";
  const entries = Object.entries(per_pass || {});
  const maxVal = Math.max(1, ...entries.map(([, v]) => v));
  entries.forEach(([name, count]) => {
    const pct = Math.round((count / maxVal) * 100);
    const row = document.createElement("div");
    row.className = "bar-row";
    row.innerHTML = `
      <span>${name}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
      <strong>${count}</strong>
    `;
    passChart.appendChild(row);
  });

  // Side-by-side comparison with removed (red) and changed (yellow) highlights
  const afterSet = new Set(data.optimized);
  const beforeSet = new Set(data.tac);

  renderCodeList(document.getElementById("diffBefore"), data.tac, (line) => {
    if (!afterSet.has(line)) {
      const lhs = line.split(" = ")[0];
      const stillExists = data.optimized.some((optLine) => optLine.startsWith(`${lhs} = `));
      return stillExists ? "line-changed" : "line-removed";
    }
    return "";
  });

  renderCodeList(document.getElementById("diffAfter"), data.optimized, (line) => {
    if (!beforeSet.has(line)) {
      return "line-changed";
    }
    return "";
  });
}

function renderSteps(steps) {
  const container = document.getElementById("stepsContainer");
  container.innerHTML = "";
  if (!steps || steps.length === 0) {
    container.innerHTML = "<p>No optimizations were needed — the TAC is already optimal.</p>";
    return;
  }

  steps.forEach((step) => {
    const card = document.createElement("div");
    card.className = "step-card";
    const changedTexts = new Set(step.changes.map((c) => c.after));

    card.innerHTML = `
      <div class="step-card-header">
        <strong>${step.pass}</strong>
        <span class="step-badge">Iter ${step.iteration} · ${step.changes.length} change(s)</span>
      </div>
    `;
    const listDiv = document.createElement("div");
    listDiv.className = "code-list";
    renderCodeList(listDiv, step.tac, (line) => (changedTexts.has(line) ? "line-changed" : ""));
    card.appendChild(listDiv);
    container.appendChild(card);
  });
}

function renderTokens(tokens) {
  const tbody = document.getElementById("tokensBody");
  tbody.innerHTML = "";
  tokens.forEach((tok, idx) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${idx + 1}</td>
      <td>${tok.type}</td>
      <td>${tok.value === "" ? "(EOF)" : tok.value}</td>
      <td>${tok.line}</td>
    `;
    tbody.appendChild(tr);
  });
}

function renderOutputCheck(before, after) {
  const banner = document.getElementById("outputBanner");
  const same = JSON.stringify(before) === JSON.stringify(after);
  banner.className = `output-banner ${same ? "ok" : "mismatch"}`;
  banner.textContent = same
    ? "✓ Same output - optimization is correct"
    : "✗ Output mismatch detected!";

  document.getElementById("outputBefore").textContent =
    before.length > 0 ? before.join("\n") : "(no output)";
  document.getElementById("outputAfter").textContent =
    after.length > 0 ? after.join("\n") : "(no output)";
}

// Inline SVG AST Tree Renderer
function renderAST(ast) {
  const container = document.getElementById("astContainer");
  container.innerHTML = "";
  if (!ast) return;

  const NODE_W = 108;
  const NODE_H = 42;
  const H_GAP = 20;
  const V_GAP = 68;

  // Compute subtree widths bottom-up
  function measure(node) {
    if (!node.children || node.children.length === 0) {
      node._width = NODE_W;
      return NODE_W;
    }
    let total = 0;
    node.children.forEach((c, idx) => {
      total += measure(c);
      if (idx > 0) total += H_GAP;
    });
    node._width = Math.max(NODE_W, total);
    return node._width;
  }

  let maxX = 0;
  let maxY = 0;
  const positioned = [];
  const edges = [];

  function layout(node, leftX, depth) {
    const cx = leftX + node._width / 2;
    const cy = depth * V_GAP + 32;
    node._x = cx;
    node._y = cy;
    maxX = Math.max(maxX, cx + NODE_W / 2 + 24);
    maxY = Math.max(maxY, cy + NODE_H / 2 + 24);
    positioned.push(node);

    if (node.children && node.children.length > 0) {
      const childrenTotal =
        node.children.reduce((acc, c) => acc + c._width, 0) +
        H_GAP * (node.children.length - 1);
      let curX = cx - childrenTotal / 2;
      node.children.forEach((child) => {
        layout(child, curX, depth + 1);
        edges.push({ x1: cx, y1: cy + NODE_H / 2, x2: child._x, y2: child._y - NODE_H / 2 });
        curX += child._width + H_GAP;
      });
    }
  }

  measure(ast);
  layout(ast, 16, 0);

  const svgNS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(svgNS, "svg");
  svg.setAttribute("width", Math.max(maxX, 300));
  svg.setAttribute("height", Math.max(maxY, 200));

  edges.forEach((e) => {
    const line = document.createElementNS(svgNS, "line");
    line.setAttribute("x1", e.x1);
    line.setAttribute("y1", e.y1);
    line.setAttribute("x2", e.x2);
    line.setAttribute("y2", e.y2);
    line.setAttribute("stroke", "var(--line-stroke)");
    line.setAttribute("stroke-width", "1.8");
    svg.appendChild(line);
  });

  positioned.forEach((n) => {
    const g = document.createElementNS(svgNS, "g");
    const rect = document.createElementNS(svgNS, "rect");
    rect.setAttribute("x", n._x - NODE_W / 2);
    rect.setAttribute("y", n._y - NODE_H / 2);
    rect.setAttribute("width", NODE_W);
    rect.setAttribute("height", NODE_H);
    rect.setAttribute("rx", "8");
    rect.setAttribute("fill", "var(--node-bg)");
    rect.setAttribute("stroke", "var(--node-border)");
    rect.setAttribute("stroke-width", "1.5");
    g.appendChild(rect);

    const typeText = document.createElementNS(svgNS, "text");
    typeText.setAttribute("x", n._x);
    typeText.setAttribute("y", n._y - 4);
    typeText.setAttribute("text-anchor", "middle");
    typeText.setAttribute("font-size", "11");
    typeText.setAttribute("font-weight", "700");
    typeText.setAttribute("fill", "var(--text)");
    typeText.textContent = n.type;
    g.appendChild(typeText);

    if (n.value !== null && n.value !== undefined) {
      const valText = document.createElementNS(svgNS, "text");
      valText.setAttribute("x", n._x);
      valText.setAttribute("y", n._y + 13);
      valText.setAttribute("text-anchor", "middle");
      valText.setAttribute("font-size", "11");
      valText.setAttribute("font-family", "var(--font-mono)");
      valText.setAttribute("fill", "var(--text-muted)");
      valText.textContent = String(n.value);
      g.appendChild(valText);
    }

    svg.appendChild(g);
  });

  container.appendChild(svg);
}

loadExamples();

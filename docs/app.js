/**
 * Web Application UI Controller for Incentive Bonus 2026 (Amata).
 * Supports both Desktop and Mobile-first layouts.
 */

(() => {
  const STORAGE_KEYS = {
    presets: "incentive_bonus_2026_presets_v2",
    employees: "incentive_bonus_2026_employees",
    theme: "incentive_bonus_2026_theme",
  };

  let presets = loadPresets();
  let employees = loadEmployees();
  let currentResult = null;
  let editingIndex = null;
  let selectedEmployeeIndex = null;
  let toastTimer = null;

  const $ = (id) => document.getElementById(id);

  function deepClone(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  function loadPresets() {
    try {
      const raw = localStorage.getItem(STORAGE_KEYS.presets);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === "object" && Object.keys(parsed).length > 0) {
          return parsed;
        }
      }
    } catch (_err) {
      // Fallback to default presets
    }
    return deepClone(DEFAULT_PRESETS);
  }

  function savePresets() {
    localStorage.setItem(STORAGE_KEYS.presets, JSON.stringify(presets));
  }

  function loadEmployees() {
    try {
      const raw = localStorage.getItem(STORAGE_KEYS.employees);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) return parsed;
      }
    } catch (_err) {
      // Ignore corrupt storage
    }
    return [];
  }

  function saveEmployees() {
    localStorage.setItem(STORAGE_KEYS.employees, JSON.stringify(employees));
  }

  function showToast(message) {
    const el = $("toast");
    el.textContent = message;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
  }

  function setStatus(message) {
    $("lbl-status").textContent = message;
  }

  function parseFloatSafe(value, fallback = 0) {
    const cleaned = String(value ?? "").replace(/,/g, "").trim();
    if (!cleaned) return fallback;
    const num = Number(cleaned);
    return Number.isFinite(num) ? num : fallback;
  }

  // ------------------------------------------------------------------ Init UI
  function init() {
    initTheme();
    initTabs();
    buildPositionMenu();
    buildRatesTable();
    buildBars();
    buildKpiReferenceTables();
    buildPresetRatesInputs();
    refreshGradeMenus();
    bindEvents();

    loadExample(1);
    refreshEmployeeTable();
    loadPresetIntoEditor(Object.keys(presets)[0] || "A");
  }

  function initTheme() {
    const saved = localStorage.getItem(STORAGE_KEYS.theme);
    const isDark = saved === "dark";
    document.body.classList.toggle("dark", isDark);
    $("theme-switch").checked = isDark;

    $("theme-switch").addEventListener("change", (e) => {
      const dark = e.target.checked;
      document.body.classList.toggle("dark", dark);
      localStorage.setItem(STORAGE_KEYS.theme, dark ? "dark" : "light");
    });
  }

  function initTabs() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });
  }

  function switchTab(tabKey) {
    document.querySelectorAll(".tab-btn").forEach((b) => {
      const active = b.dataset.tab === tabKey;
      b.classList.toggle("active", active);
      b.setAttribute("aria-selected", String(active));
    });
    document.querySelectorAll(".tab-panel").forEach((p) => {
      p.classList.toggle("active", p.id === `tab-${tabKey}`);
    });
    const stickyBar = $("mobile-sticky-summary");
    if (stickyBar) {
      stickyBar.classList.toggle("hidden-tab", tabKey !== "calc");
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function buildPositionMenu() {
    const sel = $("sel-position");
    sel.innerHTML = "";
    POSITION_LEVELS.forEach((pos) => {
      const opt = document.createElement("option");
      opt.value = pos;
      opt.textContent = pos;
      sel.appendChild(opt);
    });
  }

  function refreshGradeMenus() {
    const gradeKeys = Object.keys(presets);

    const selGrade = $("sel-grade");
    const prevGrade = selGrade.value;
    selGrade.innerHTML = "";
    [...gradeKeys, "กำหนดเอง"].forEach((g) => {
      const opt = document.createElement("option");
      opt.value = g;
      opt.textContent = g;
      selGrade.appendChild(opt);
    });
    if (prevGrade && [...gradeKeys, "กำหนดเอง"].includes(prevGrade)) {
      selGrade.value = prevGrade;
    }

    const selPreset = $("sel-preset-grade");
    const prevPreset = selPreset.value;
    selPreset.innerHTML = "";
    gradeKeys.forEach((g) => {
      const opt = document.createElement("option");
      opt.value = g;
      opt.textContent = g;
      selPreset.appendChild(opt);
    });
    if (prevPreset && gradeKeys.includes(prevPreset)) {
      selPreset.value = prevPreset;
    }
  }

  function buildRatesTable() {
    const tbody = $("rates-tbody");
    tbody.innerHTML = "";
    CATEGORIES.forEach((cat) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td class="font-bold">${CATEGORY_LABELS[cat]}</td>
        <td class="text-center">
          <input type="number" inputmode="decimal" step="0.001" id="rate-${cat}" class="rate-input" value="0.000" aria-label="ค่า Incentive ${cat}" />
        </td>
        <td class="formula-cell" id="formula-${cat}"></td>
        <td class="amount-cell" id="amount-${cat}">0.00</td>
      `;
      tbody.appendChild(tr);
    });
  }

  function buildBars() {
    const container = $("bars-container");
    container.innerHTML = "";
    CATEGORIES.forEach((cat) => {
      const row = document.createElement("div");
      row.className = "bar-row";
      row.innerHTML = `
        <span class="bar-label">${cat}</span>
        <div class="bar-track"><div class="bar-fill" id="bar-${cat}"></div></div>
        <span class="bar-pct" id="bar-pct-${cat}">0.0%</span>
      `;
      container.appendChild(row);
    });
  }

  function buildKpiReferenceTables() {
    const kpiBody = $("kpi-weights-tbody");
    kpiBody.innerHTML = KPI_WEIGHTS_2026.map(
      (row) => `
      <tr>
        <td>${row[0]}</td>
        <td class="text-center">${row[1]}</td>
        <td class="text-center">${row[2]}</td>
        <td class="text-center">${row[3]}</td>
        <td class="text-center cell-highlight">${row[4]}</td>
        <td class="text-center font-bold">${row[5]}</td>
      </tr>`
    ).join("");

    const amataBody = $("amata-comp-tbody");
    amataBody.innerHTML = AMATA_COMPARISON.map((row) => {
      const cells = row
        .map((val, idx) => {
          const isRed = val.includes("case") || val.includes("Month");
          const cls = [idx > 0 ? "text-center font-bold" : "", isRed ? "cell-red" : ""]
            .filter(Boolean)
            .join(" ");
          return `<td class="${cls}">${val}</td>`;
        })
        .join("");
      return `<tr>${cells}</tr>`;
    }).join("");

    const gradeBody = $("grade-ref-tbody");
    gradeBody.innerHTML = GRADE_REFERENCE_ROWS.map(([label, vals], rIdx) => {
      const boldRow = rIdx === 0 || rIdx === 3;
      const tds = vals
        .map((v) => `<td class="text-center ${boldRow ? "font-bold" : ""}">${v}</td>`)
        .join("");
      return `<tr><td class="font-bold">${label}</td>${tds}</tr>`;
    }).join("");
  }

  function buildPresetRatesInputs() {
    const grid = $("preset-rates-grid");
    grid.innerHTML = CATEGORIES.map(
      (cat) => `
      <div class="form-group">
        <label for="preset-rate-${cat}">ค่า Incentive ${cat}:</label>
        <input type="number" inputmode="decimal" step="0.001" id="preset-rate-${cat}" class="input-center" />
      </div>`
    ).join("");
  }

  // ------------------------------------------------------------------ Events
  function bindEvents() {
    $("btn-example-1").addEventListener("click", () => loadExample(1));
    $("btn-example-2").addEventListener("click", () => loadExample(2));
    $("btn-reset-form").addEventListener("click", resetForm);

    $("sel-grade").addEventListener("change", onGradeOrPositionChanged);
    $("sel-position").addEventListener("change", onGradeOrPositionChanged);

    const liveInputs = [
      "inp-name",
      "inp-dept",
      "inp-salary",
      "inp-bonus-mult",
      "inp-inc-mult",
      "inp-allowance",
      ...CATEGORIES.map((c) => `rate-${c}`),
    ];
    liveInputs.forEach((id) => {
      $(id).addEventListener("input", recalculate);
    });

    $("btn-save-emp").addEventListener("click", saveToEmployeeList);
    $("btn-copy-summary").addEventListener("click", copySummary);

    $("btn-edit-emp").addEventListener("click", loadSelectedEmployee);
    $("btn-delete-emp").addEventListener("click", deleteSelectedEmployee);
    $("btn-export-csv").addEventListener("click", exportCsv);
    $("btn-export-xlsx").addEventListener("click", exportExcel);

    $("sel-preset-grade").addEventListener("change", (e) => loadPresetIntoEditor(e.target.value));
    $("btn-add-grade").addEventListener("click", addNewGradeDialog);
    $("btn-save-preset").addEventListener("click", savePresetFromEditor);
    $("btn-reset-presets").addEventListener("click", resetDefaultPresets);
  }

  // ------------------------------------------------------------------ Calculator Logic
  function onGradeOrPositionChanged() {
    const gradeKey = $("sel-grade").value;
    const posKey = $("sel-position").value;

    if (presets[gradeKey]) {
      const p = presets[gradeKey];
      const allowance = (p.allowances && p.allowances[posKey]) ?? 0;
      $("inp-bonus-mult").value = formatCompact(p.bonus_multiplier);
      $("inp-inc-mult").value = formatCompact(p.incentive_multiplier);
      $("inp-allowance").value = formatCompact(allowance);
      CATEGORIES.forEach((cat) => {
        $(`rate-${cat}`).value = Number(p.rates[cat]).toFixed(3);
      });
    }
    recalculate();
  }

  function loadExample(num) {
    const gradeKey = num === 1 ? "A" : "B";
    editingIndex = null;
    $("btn-save-emp").textContent = "บันทึกลงรายชื่อ";

    $("inp-name").value = "น.ส.ใจดี";
    $("inp-dept").value = "";
    $("inp-salary").value = "14000";
    $("sel-position").value = "Workers";
    $("sel-grade").value = presets[gradeKey] ? gradeKey : "กำหนดเอง";

    onGradeOrPositionChanged();
    setStatus(`โหลดตัวอย่าง ${num}: น.ส.ใจดี เกรด ${gradeKey} (ฐานเงินเดือน 14,000)`);
    switchTab("calc");
  }

  function resetForm() {
    editingIndex = null;
    $("btn-save-emp").textContent = "บันทึกลงรายชื่อ";

    $("inp-name").value = "";
    $("inp-dept").value = "";
    $("inp-salary").value = "0";
    $("sel-position").value = "Workers";
    $("sel-grade").value = presets.A ? "A" : "กำหนดเอง";

    onGradeOrPositionChanged();
    setStatus("ล้างข้อมูลฟอร์มแล้ว");
  }

  function recalculate() {
    const salary = parseFloatSafe($("inp-salary").value, 0);
    const bonusMult = parseFloatSafe($("inp-bonus-mult").value, 0);
    const incMult = parseFloatSafe($("inp-inc-mult").value, 0);
    const allowance = parseFloatSafe($("inp-allowance").value, 0);
    const rates = {};
    CATEGORIES.forEach((cat) => {
      rates[cat] = parseFloatSafe($(`rate-${cat}`).value, incMult);
    });

    const result = calculateIncentiveBonus({
      salary,
      bonus_multiplier: bonusMult,
      incentive_multiplier: incMult,
      rates,
      position_allowance: allowance,
      employee_name: $("inp-name").value,
      department: $("inp-dept").value,
      position_level: $("sel-position").value,
      grade: $("sel-grade").value,
    });
    currentResult = result;

    CATEGORIES.forEach((cat) => {
      const b = result.breakdowns[cat];
      $(`formula-${cat}`).textContent = `(${b.rate.toFixed(3)} - ${formatCompact(b.incentive_grade_val)}) × ${formatNum(salary, 0)}`;
      $(`amount-${cat}`).textContent = formatNum(b.amount, 2);

      const ratio = result.incentive_total > 0 ? b.amount / result.incentive_total : 0;
      const clamped = Math.max(0, Math.min(1, ratio));
      $(`bar-${cat}`).style.width = `${(clamped * 100).toFixed(1)}%`;
      $(`bar-pct-${cat}`).textContent = `${(ratio * 100).toFixed(1)}%`;
    });

    $("lbl-incentive-total").textContent = `${formatNum(result.incentive_total, 2)} บาท`;
    $("lbl-base-bonus-title").textContent = `โบนัสประจำปี (${formatCompact(result.bonus_multiplier)}x):`;
    $("lbl-base-bonus").textContent = `${formatNum(result.base_bonus, 2)} บาท`;
    $("lbl-allowance-title").textContent = `เงินเพิ่ม (${result.position_level}):`;
    $("lbl-allowance-val").textContent = `${formatNum(result.position_allowance, 2)} บาท`;
    $("lbl-grand-total").textContent = `${formatNum(result.grand_total, 2)} บาท`;

    // Sync mobile sticky summary bar
    const mobileInc = $("mobile-lbl-inc");
    const mobileGrand = $("mobile-lbl-grand");
    if (mobileInc) mobileInc.textContent = `${formatNum(result.incentive_total, 2)} ฿`;
    if (mobileGrand) mobileGrand.textContent = `${formatNum(result.grand_total, 2)} ฿`;
  }

  function saveToEmployeeList() {
    recalculate();
    if (!currentResult) return;
    if (!currentResult.employee_name) {
      alert("กรุณาระบุชื่อ-นามสกุลพนักงานก่อนบันทึก");
      $("inp-name").focus();
      return;
    }

    const record = {
      employee_name: currentResult.employee_name,
      department: currentResult.department,
      position_level: currentResult.position_level,
      salary: currentResult.salary,
      grade: currentResult.grade,
      bonus_multiplier: currentResult.bonus_multiplier,
      incentive_multiplier: currentResult.incentive_multiplier,
      position_allowance: currentResult.position_allowance,
      rates: { ...currentResult.rates },
      amounts: { ...currentResult.amounts },
      incentive_total: currentResult.incentive_total,
      base_bonus: currentResult.base_bonus,
      bonus_with_allowance: currentResult.bonus_with_allowance,
      grand_total: currentResult.grand_total,
      updated_at: currentResult.updated_at,
    };

    let msg;
    if (editingIndex !== null && editingIndex >= 0 && editingIndex < employees.length) {
      employees[editingIndex] = record;
      msg = `อัปเดตข้อมูลของ ${record.employee_name} เรียบร้อย`;
      editingIndex = null;
      $("btn-save-emp").textContent = "บันทึกลงรายชื่อ";
    } else {
      employees.push(record);
      msg = `บันทึก ${record.employee_name} ลงรายชื่อเรียบร้อย`;
    }

    saveEmployees();
    refreshEmployeeTable();
    setStatus(msg);
    showToast(msg);
  }

  async function copySummary() {
    recalculate();
    if (!currentResult) return;
    const summary = formatSummaryText(currentResult);
    try {
      await navigator.clipboard.writeText(summary);
      setStatus("คัดลอกข้อความสรุปไปยังคลิปบอร์ดแล้ว");
      showToast("คัดลอกข้อความสรุปเรียบร้อยแล้ว");
    } catch (_err) {
      const ta = document.createElement("textarea");
      ta.value = summary;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      setStatus("คัดลอกข้อความสรุปไปยังคลิปบอร์ดแล้ว");
      showToast("คัดลอกข้อความสรุปเรียบร้อยแล้ว");
    }
  }

  // ------------------------------------------------------------------ Employee List
  function refreshEmployeeTable() {
    const tbody = $("emp-tbody");
    const mobileCards = $("emp-cards-mobile");
    $("badge-emp-count").textContent = String(employees.length);

    if (employees.length === 0) {
      tbody.innerHTML = `<tr><td colspan="15" class="empty-row">ยังไม่มีรายชื่อพนักงานที่บันทึกไว้</td></tr>`;
      mobileCards.innerHTML = `<div class="empty-row">ยังไม่มีรายชื่อพนักงานที่บันทึกไว้</div>`;
      $("lbl-list-summary").textContent =
        "จำนวนพนักงาน: 0 คน  |  รวม Incentive Bonus: 0.00 บาท  |  รวมรับทั้งหมด: 0.00 บาท";
      selectedEmployeeIndex = null;
      return;
    }

    let totalInc = 0;
    let totalGrand = 0;

    tbody.innerHTML = "";
    mobileCards.innerHTML = "";

    employees.forEach((rec, idx) => {
      const amounts = rec.amounts || {};
      const inc = Number(rec.incentive_total || 0);
      const baseB = Number(rec.base_bonus || 0);
      const allow = Number(rec.position_allowance || 0);
      const grand = Number(rec.grand_total ?? baseB + allow + inc);
      totalInc += inc;
      totalGrand += grand;

      // Desktop row
      const tr = document.createElement("tr");
      if (idx === selectedEmployeeIndex) tr.classList.add("selected");
      tr.innerHTML = `
        <td class="text-center">${idx + 1}</td>
        <td class="font-bold">${escapeHtml(rec.employee_name || "")}</td>
        <td class="text-center">${escapeHtml(rec.position_level || "Workers")}</td>
        <td class="text-right">${formatNum(rec.salary || 0, 0)}</td>
        <td class="text-center font-bold">${escapeHtml(rec.grade || "")}</td>
        <td class="text-right">${formatNum(amounts.PD || 0, 0)}</td>
        <td class="text-right">${formatNum(amounts.QC || 0, 0)}</td>
        <td class="text-right">${formatNum(amounts.FC || 0, 0)}</td>
        <td class="text-right">${formatNum(amounts.DL || 0, 0)}</td>
        <td class="text-right">${formatNum(amounts.Turnover || 0, 0)}</td>
        <td class="text-right">${formatNum(amounts.Discount || 0, 0)}</td>
        <td class="text-right cell-red">${formatNum(inc, 2)}</td>
        <td class="text-right">${formatNum(baseB, 2)}</td>
        <td class="text-right">${formatNum(allow, 0)}</td>
        <td class="text-right font-bold">${formatNum(grand, 2)}</td>
      `;
      tr.addEventListener("click", () => {
        selectedEmployeeIndex = idx;
        tbody.querySelectorAll("tr").forEach((r, i) => r.classList.toggle("selected", i === idx));
      });
      tr.addEventListener("dblclick", () => {
        loadEmployeeByIndex(idx);
      });
      tbody.appendChild(tr);

      // Mobile card
      const card = document.createElement("div");
      card.className = "emp-card";
      const deptText = rec.department ? ` • ${escapeHtml(rec.department)}` : "";
      card.innerHTML = `
        <div class="emp-card-top">
          <div>
            <div class="emp-card-name">${idx + 1}. ${escapeHtml(rec.employee_name || "")}</div>
            <div class="emp-card-meta">${escapeHtml(rec.position_level || "Workers")}${deptText} • เงินเดือน ${formatNum(rec.salary || 0, 0)} ฿</div>
          </div>
          <span class="emp-grade-pill">เกรด ${escapeHtml(rec.grade || "-")}</span>
        </div>
        <div class="emp-card-stats">
          <div>
            <span class="emp-stat-label">โบนัส+เงินเพิ่ม</span>
            <span class="emp-stat-val">${formatNum(baseB + allow, 0)}</span>
          </div>
          <div>
            <span class="emp-stat-label">Incentive รวม</span>
            <span class="emp-stat-val cell-red">${formatNum(inc, 2)}</span>
          </div>
          <div>
            <span class="emp-stat-label">รวมรับทั้งหมด</span>
            <span class="emp-stat-val" style="color: var(--accent-green);">${formatNum(grand, 2)}</span>
          </div>
        </div>
        <div class="emp-card-cats">
          <span>PD: <b>${formatNum(amounts.PD || 0, 0)}</b></span>
          <span>QC: <b>${formatNum(amounts.QC || 0, 0)}</b></span>
          <span>FC: <b>${formatNum(amounts.FC || 0, 0)}</b></span>
          <span>DL: <b>${formatNum(amounts.DL || 0, 0)}</b></span>
          <span>Turn: <b>${formatNum(amounts.Turnover || 0, 0)}</b></span>
          <span>Disc: <b>${formatNum(amounts.Discount || 0, 0)}</b></span>
        </div>
        <div class="emp-card-actions">
          <button type="button" class="btn btn-blue btn-sm btn-card-edit">แก้ไข</button>
          <button type="button" class="btn btn-red btn-sm btn-card-del">ลบ</button>
        </div>
      `;
      card.querySelector(".btn-card-edit").addEventListener("click", () => loadEmployeeByIndex(idx));
      card.querySelector(".btn-card-del").addEventListener("click", () => deleteEmployeeByIndex(idx));
      mobileCards.appendChild(card);
    });

    $("lbl-list-summary").textContent =
      `จำนวนพนักงาน: ${employees.length} คน  |  รวม Incentive Bonus: ${formatNum(totalInc, 2)} บาท  |  รวมรับทั้งหมด: ${formatNum(totalGrand, 2)} บาท`;
  }

  function loadEmployeeByIndex(idx) {
    if (idx === null || !employees[idx]) return;
    selectedEmployeeIndex = idx;
    const rec = employees[idx];
    editingIndex = idx;
    $("btn-save-emp").textContent = "บันทึกการแก้ไข";

    $("inp-name").value = rec.employee_name || "";
    $("inp-dept").value = rec.department || "";
    $("inp-salary").value = formatCompact(rec.salary || 0);
    $("sel-position").value = POSITION_LEVELS.includes(rec.position_level)
      ? rec.position_level
      : "Workers";
    const gradeOptions = [...Object.keys(presets), "กำหนดเอง"];
    $("sel-grade").value = gradeOptions.includes(rec.grade) ? rec.grade : "กำหนดเอง";
    $("inp-bonus-mult").value = formatCompact(rec.bonus_multiplier || 0);
    $("inp-inc-mult").value = formatCompact(rec.incentive_multiplier ?? rec.base_multiplier ?? 0);
    $("inp-allowance").value = formatCompact(rec.position_allowance || 0);

    const rates = rec.rates || {};
    CATEGORIES.forEach((cat) => {
      $(`rate-${cat}`).value = Number(rates[cat] || 0).toFixed(3);
    });

    switchTab("calc");
    setStatus(`กำลังแก้ไขข้อมูลของ ${rec.employee_name || ""}`);
    recalculate();
  }

  function loadSelectedEmployee() {
    if (selectedEmployeeIndex === null || !employees[selectedEmployeeIndex]) {
      alert("กรุณาเลือกรายชื่อพนักงานที่ต้องการแก้ไข");
      return;
    }
    loadEmployeeByIndex(selectedEmployeeIndex);
  }

  function deleteEmployeeByIndex(idx) {
    if (idx === null || !employees[idx]) return;
    const name = employees[idx].employee_name || "รายการนี้";
    if (!confirm(`ต้องการลบข้อมูลของ "${name}" หรือไม่?`)) return;

    employees.splice(idx, 1);
    if (selectedEmployeeIndex === idx) selectedEmployeeIndex = null;
    if (editingIndex === idx) {
      editingIndex = null;
      $("btn-save-emp").textContent = "บันทึกลงรายชื่อ";
    }
    saveEmployees();
    refreshEmployeeTable();
    showToast("ลบรายการเรียบร้อยแล้ว");
  }

  function deleteSelectedEmployee() {
    if (selectedEmployeeIndex === null || !employees[selectedEmployeeIndex]) {
      alert("กรุณาเลือกรายชื่อพนักงานที่ต้องการลบ");
      return;
    }
    deleteEmployeeByIndex(selectedEmployeeIndex);
  }

  // ------------------------------------------------------------------ Exports
  function getExportHeaders() {
    return [
      "ลำดับ",
      "ชื่อ-นามสกุล",
      "แผนก",
      "ตำแหน่ง",
      "ฐานเงินเดือน",
      "เกรด",
      "GRAD Bonus",
      "GRAD Incentive",
      ...CATEGORIES,
      "Incentive Bonus Total",
      "โบนัสประจำปี",
      "เงินเพิ่มตำแหน่ง",
      "รวมรับทั้งหมด",
      "วันที่บันทึก",
    ];
  }

  function getExportRows() {
    return employees.map((rec, idx) => {
      const amounts = rec.amounts || {};
      return [
        idx + 1,
        rec.employee_name || "",
        rec.department || "",
        rec.position_level || "Workers",
        Number(rec.salary || 0),
        rec.grade || "",
        Number(rec.bonus_multiplier || 0),
        Number(rec.incentive_multiplier ?? rec.base_multiplier ?? 0),
        ...CATEGORIES.map((cat) => Number(amounts[cat] || 0)),
        Number(rec.incentive_total || 0),
        Number(rec.base_bonus || 0),
        Number(rec.position_allowance || 0),
        Number(rec.grand_total || 0),
        rec.updated_at || "",
      ];
    });
  }

  function exportCsv() {
    if (employees.length === 0) {
      alert("ยังไม่มีรายชื่อพนักงานสำหรับส่งออก");
      return;
    }
    const rows = [getExportHeaders(), ...getExportRows()];
    const csvBody = rows
      .map((row) =>
        row
          .map((cell) => {
            const s = String(cell ?? "");
            return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
          })
          .join(",")
      )
      .join("\r\n");

    const blob = new Blob(["\uFEFF" + csvBody], { type: "text/csv;charset=utf-8;" });
    downloadBlob(blob, "Bonus_Incentive_2026.csv");
    showToast("ส่งออกไฟล์ CSV เรียบร้อยแล้ว");
  }

  function exportExcel() {
    if (employees.length === 0) {
      alert("ยังไม่มีรายชื่อพนักงานสำหรับส่งออก");
      return;
    }
    if (typeof XLSX === "undefined") {
      alert("ไม่สามารถโหลดไลบรารีส่งออก Excel ได้ กรุณาลองส่งออกเป็น CSV แทน");
      return;
    }

    const headers = getExportHeaders();
    const dataRows = getExportRows();
    const moneyCols = [4, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17];

    const totalRow = new Array(headers.length).fill("");
    totalRow[1] = "รวมทั้งหมด (Grand Total)";
    moneyCols.forEach((colIdx) => {
      totalRow[colIdx] = dataRows.reduce((sum, r) => sum + Number(r[colIdx] || 0), 0);
    });

    const aoa = [headers, ...dataRows, totalRow];
    const ws = XLSX.utils.aoa_to_sheet(aoa);
    ws["!cols"] = [8, 22, 16, 13, 14, 9, 13, 15, 12, 12, 12, 12, 12, 12, 20, 15, 15, 16, 20].map(
      (wch) => ({ wch })
    );

    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, "Incentive Bonus 2026");
    XLSX.writeFile(wb, "Bonus_Incentive_2026.xlsx");
    showToast("ส่งออกไฟล์ Excel (.xlsx) เรียบร้อยแล้ว");
  }

  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  function escapeHtml(text) {
    return String(text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // ------------------------------------------------------------------ Presets
  function loadPresetIntoEditor(gradeKey) {
    const p = presets[gradeKey];
    if (!p) return;
    $("sel-preset-grade").value = gradeKey;
    $("preset-bonus").value = formatCompact(p.bonus_multiplier);
    $("preset-inc").value = formatCompact(p.incentive_multiplier);
    const allowances = p.allowances || {};
    $("preset-worker").value = formatCompact(allowances.Workers || 0);
    $("preset-lvl2").value = formatCompact(allowances["Level 2 Up"] || 0);
    CATEGORIES.forEach((cat) => {
      $(`preset-rate-${cat}`).value = Number(p.rates[cat] || 0).toFixed(3);
    });
  }

  function savePresetFromEditor() {
    const gradeKey = $("sel-preset-grade").value;
    const bMult = parseFloatSafe($("preset-bonus").value, 0);
    const iMult = parseFloatSafe($("preset-inc").value, 0);
    const wAllow = parseFloatSafe($("preset-worker").value, 0);
    const l2Allow = parseFloatSafe($("preset-lvl2").value, 0);
    const rates = {};
    CATEGORIES.forEach((cat) => {
      rates[cat] = parseFloatSafe($(`preset-rate-${cat}`).value, iMult);
    });

    presets[gradeKey] = {
      name: `เกรด ${gradeKey}`,
      bonus_multiplier: bMult,
      incentive_multiplier: iMult,
      has_incentive: Object.values(rates).some((v) => Math.abs(v - iMult) > 1e-6),
      allowances: { "Level 2 Up": l2Allow, Workers: wAllow, "ไม่มีเงินเพิ่ม": 0.0 },
      rates,
    };

    savePresets();
    refreshGradeMenus();
    onGradeOrPositionChanged();
    showToast(`บันทึกค่ามาตรฐานของเกรด ${gradeKey} เรียบร้อยแล้ว`);
  }

  function addNewGradeDialog() {
    const raw = prompt("ระบุชื่อเกรดใหม่ (เช่น S, A+):");
    if (!raw) return;
    const gradeKey = raw.trim().toUpperCase();
    if (!gradeKey) return;

    if (!presets[gradeKey]) {
      const rates = {};
      CATEGORIES.forEach((c) => (rates[c] = 3.0));
      presets[gradeKey] = {
        name: `เกรด ${gradeKey}`,
        bonus_multiplier: 3.5,
        incentive_multiplier: 3.0,
        has_incentive: true,
        allowances: { "Level 2 Up": 3000.0, Workers: 6000.0, "ไม่มีเงินเพิ่ม": 0.0 },
        rates,
      };
      savePresets();
      refreshGradeMenus();
    }
    loadPresetIntoEditor(gradeKey);
    showToast(`เพิ่มเกรด ${gradeKey} เรียบร้อยแล้ว`);
  }

  function resetDefaultPresets() {
    if (!confirm("ต้องการคืนค่ามาตรฐานของเกรด A-F กลับเป็นค่าตามรูป Excel หรือไม่?")) return;
    presets = deepClone(DEFAULT_PRESETS);
    savePresets();
    refreshGradeMenus();
    loadPresetIntoEditor("A");
    onGradeOrPositionChanged();
    showToast("คืนค่ามาตรฐานเรียบร้อยแล้ว");
  }

  document.addEventListener("DOMContentLoaded", init);
})();

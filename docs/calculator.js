/**
 * Core calculation logic, presets, KPI data, and formatting for Incentive Bonus 2026 (Amata).
 * Ported 1:1 from calculator.py for web deployment.
 */

const CATEGORIES = ["PD", "QC", "FC", "DL", "Turnover", "Discount"];

const CATEGORY_LABELS = {
  PD: "PD (Productivity - 40%)",
  QC: "QC (Quality - 10%)",
  FC: "FC (Factory Cost - 15%)",
  DL: "DL (Delivery - 15%)",
  Turnover: "Turnover (10%)",
  Discount: "Discount (10%)",
};

const POSITION_LEVELS = ["Workers", "Level 2 Up", "ไม่มีเงินเพิ่ม"];

const DEFAULT_PRESETS = {
  A: {
    name: "เกรด A",
    bonus_multiplier: 3.0,
    incentive_multiplier: 2.5,
    has_incentive: true,
    allowances: { "Level 2 Up": 3000.0, Workers: 6000.0, "ไม่มีเงินเพิ่ม": 0.0 },
    rates: {
      PD: 3.2,
      QC: 2.55,
      FC: 2.725,
      DL: 2.725,
      Turnover: 2.65,
      Discount: 2.65,
    },
  },
  B: {
    name: "เกรด B",
    bonus_multiplier: 2.5,
    incentive_multiplier: 2.0,
    has_incentive: true,
    allowances: { "Level 2 Up": 3000.0, Workers: 6000.0, "ไม่มีเงินเพิ่ม": 0.0 },
    rates: {
      PD: 2.56,
      QC: 2.04,
      FC: 2.18,
      DL: 2.18,
      Turnover: 2.12,
      Discount: 2.12,
    },
  },
  C: {
    name: "เกรด C",
    bonus_multiplier: 2.0,
    incentive_multiplier: 1.0,
    has_incentive: true,
    allowances: { "Level 2 Up": 3000.0, Workers: 6000.0, "ไม่มีเงินเพิ่ม": 0.0 },
    rates: {
      PD: 1.92,
      QC: 1.53,
      FC: 1.635,
      DL: 1.635,
      Turnover: 1.59,
      Discount: 1.59,
    },
  },
  D: {
    name: "เกรด D",
    bonus_multiplier: 1.0,
    incentive_multiplier: 0.5,
    has_incentive: false,
    allowances: { "Level 2 Up": 3000.0, Workers: 6000.0, "ไม่มีเงินเพิ่ม": 0.0 },
    rates: { PD: 0.5, QC: 0.5, FC: 0.5, DL: 0.5, Turnover: 0.5, Discount: 0.5 },
  },
  E: {
    name: "เกรด E",
    bonus_multiplier: 0.0,
    incentive_multiplier: 0.0,
    has_incentive: false,
    allowances: { "Level 2 Up": 3000.0, Workers: 6000.0, "ไม่มีเงินเพิ่ม": 0.0 },
    rates: { PD: 0.0, QC: 0.0, FC: 0.0, DL: 0.0, Turnover: 0.0, Discount: 0.0 },
  },
  F: {
    name: "เกรด F",
    bonus_multiplier: 0.0,
    incentive_multiplier: 0.0,
    has_incentive: false,
    allowances: { "Level 2 Up": 0.0, Workers: 0.0, "ไม่มีเงินเพิ่ม": 0.0 },
    rates: { PD: 0.0, QC: 0.0, FC: 0.0, DL: 0.0, Turnover: 0.0, Discount: 0.0 },
  },
};

const KPI_WEIGHTS_2026 = [
  ["Profit and Loss", "60%", "40%", "-", "-", "-"],
  ["Quality (Customer claim)", "20%", "20%", "20%", "10%", "0 Case"],
  ["Productivity", "20%", "40%", "40%", "40%", "527 Baht/man/min"],
  ["Factory running cost ≤ 1,500,000/Month", "-", "-", "20%", "15%", "1,084,181 Baht/Month"],
  ["Delivery on time/Month 100%", "-", "-", "20%", "15%", "100% Month"],
  ["Control employee turnover to ≤ 5%", "-", "-", "-", "10%", "0.39% Month"],
  ["Discount on purchasing spare parts ≥ 3%", "-", "-", "-", "10%", "4.59% Month"],
];

const AMATA_COMPARISON = [
  ["1. Yearly Productivity data", "411 Baht/man/min", "527 Baht/man/min", "+28.22%"],
  ["2. Yearly Quality data", "4 case", "0 case", "-4 case"],
  ["3. Factory Running Cost < 1,500,000 Baht/Month", "12 Month", "12 Month", "-"],
  ["4. Delivery on time/Month 100%", "12 Month", "12 Month", "-"],
  ["5. Control employee turnover to ≤ 5%/Month", "-", "12 Month", "-"],
  ["6. Discount on purchasing spare parts ≥ 3%/Month", "-", "12 Month", "-"],
];

const GRADE_REFERENCE_ROWS = [
  ["GRAD Bonus (เท่า)", ["3", "2.5", "2", "1", "-", "-"]],
  ["Level 2 Up (เงินเพิ่ม)", ["+3,000", "+3,000", "+3,000", "+3,000", "+3,000", "-"]],
  ["Workers (เงินเพิ่ม)", ["+6,000", "+6,000", "+6,000", "+6,000", "+6,000", "-"]],
  ["GRAD Incentive (เท่า)", ["2.5", "2", "1", "0.5", "-", "-"]],
];

function roundTo(value, decimals) {
  const factor = Math.pow(10, decimals);
  return Math.round((value + Number.EPSILON) * factor) / factor;
}

function formatNum(value, decimals = 2) {
  const num = Number.isFinite(Number(value)) ? Number(value) : 0;
  return num.toLocaleString("en-US", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

function formatCompact(value) {
  const num = Number.isFinite(Number(value)) ? Number(value) : 0;
  return String(roundTo(num, 6));
}

function formatTimestamp(date = new Date()) {
  const pad = (n) => String(n).padStart(2, "0");
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ` +
    `${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
  );
}

function calculateIncentiveBonus({
  salary,
  bonus_multiplier,
  incentive_multiplier,
  rates,
  position_allowance = 0.0,
  employee_name = "",
  department = "",
  position_level = "Workers",
  grade = "A",
}) {
  const safeSalary = Number(salary) || 0;
  const safeBonusMult = Number(bonus_multiplier) || 0;
  const safeIncMult = Number(incentive_multiplier) || 0;
  const safeAllowance = roundTo(Number(position_allowance) || 0, 2);

  const breakdowns = {};
  const normalizedRates = {};
  const amounts = {};
  let incentiveTotal = 0;

  for (const cat of CATEGORIES) {
    const rawRate = rates && rates[cat] !== undefined ? Number(rates[cat]) : safeIncMult;
    const rate = Number.isFinite(rawRate) ? rawRate : safeIncMult;
    const diff = roundTo(rate - safeIncMult, 6);
    const amount = roundTo(diff * safeSalary, 2);

    normalizedRates[cat] = rate;
    amounts[cat] = amount;
    breakdowns[cat] = {
      category: cat,
      rate,
      incentive_grade_val: safeIncMult,
      diff,
      amount,
    };
    incentiveTotal += amount;
  }

  incentiveTotal = roundTo(incentiveTotal, 2);
  const baseBonus = roundTo(safeBonusMult * safeSalary, 2);
  const bonusWithAllowance = roundTo(baseBonus + safeAllowance, 2);
  const grandTotal = roundTo(bonusWithAllowance + incentiveTotal, 2);

  return {
    employee_name: String(employee_name || "").trim(),
    department: String(department || "").trim(),
    position_level,
    salary: roundTo(safeSalary, 2),
    grade,
    bonus_multiplier: safeBonusMult,
    incentive_multiplier: safeIncMult,
    position_allowance: safeAllowance,
    rates: normalizedRates,
    amounts,
    breakdowns,
    incentive_total: incentiveTotal,
    base_bonus: baseBonus,
    bonus_with_allowance: bonusWithAllowance,
    grand_total: grandTotal,
    updated_at: formatTimestamp(),
  };
}

function formatSummaryText(result) {
  const lines = [
    `ชื่อพนักงาน: ${result.employee_name || "-"} | ตำแหน่ง: ${result.position_level}`,
  ];
  if (result.department) {
    lines.push(`แผนก: ${result.department}`);
  }
  lines.push(
    `ฐานเงินเดือน: ${formatNum(result.salary, 2)} บาท | เกรดประเมิน: ${result.grade}`,
    `GRAD Bonus: ${formatCompact(result.bonus_multiplier)} เท่า | GRAD Incentive: ${formatCompact(result.incentive_multiplier)} เท่า | เงินเพิ่ม: +${formatNum(result.position_allowance, 0)} บาท`,
    "-".repeat(54)
  );
  for (const cat of CATEGORIES) {
    const b = result.breakdowns[cat];
    lines.push(
      `${cat.padEnd(10, " ")} = (${b.rate.toFixed(3)} - ${formatCompact(b.incentive_grade_val)}) x ${formatNum(result.salary, 0)} = ${formatNum(b.amount, 2)} บาท`
    );
  }
  lines.push(
    "-".repeat(54),
    `Incentive Bonus Total              : ${formatNum(result.incentive_total, 2)} บาท`,
    `โบนัสประจำปี (${formatCompact(result.bonus_multiplier)}x เงินเดือน)      : ${formatNum(result.base_bonus, 2)} บาท`,
    `เงินเพิ่มตามตำแหน่ง (${result.position_level}) : ${formatNum(result.position_allowance, 2)} บาท`,
    `รวมรับทั้งหมด                       : ${formatNum(result.grand_total, 2)} บาท`
  );
  return lines.join("\n");
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    CATEGORIES,
    CATEGORY_LABELS,
    POSITION_LEVELS,
    DEFAULT_PRESETS,
    KPI_WEIGHTS_2026,
    AMATA_COMPARISON,
    GRADE_REFERENCE_ROWS,
    calculateIncentiveBonus,
    formatSummaryText,
    formatNum,
    formatCompact,
  };
}

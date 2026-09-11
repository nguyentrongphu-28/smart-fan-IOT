/* ============================================================
   SMART FAN IoT — app.js
   Kết nối FastAPI backend, hiển thị sensor data + điều khiển quạt
   ============================================================ */

"use strict";

// ── CẤU HÌNH ──────────────────────────────────────────────
// Tự động detect URL backend:
//  - Khi chạy local (python -m http.server 3000): dùng localhost:8000
//  - Khi serve qua FastAPI /app (tunnel): dùng cùng origin (tunnel URL)
const BASE_URL = (window.location.port === "3000" || window.location.port === "5500")
  ? "http://localhost:8000"
  : window.location.origin;

// Interval làm mới dữ liệu (ms)
const REFRESH_MS = 5000;

// ── GLOBAL STATE ──────────────────────────────────────────
let currentMode = "auto";
let chartTemp = null;
let chartHumid = null;
let chartFan = null;
let refreshTimer = null;
// Khi user chủ động chuyển sang manual, ngăn fetchStatus() sync lại về auto
let userManualOverride = false;

// ── DOM REFS ──────────────────────────────────────────────
const connBadge = document.getElementById("conn-badge");
const clockEl = document.getElementById("clock");
const valTemp = document.getElementById("val-temp");
const valHumid = document.getElementById("val-humid");
const valFan = document.getElementById("val-fan");
const valTime = document.getElementById("val-time");
const gaugeVal = document.getElementById("gauge-val");
const infoMode = document.getElementById("info-mode");
const infoTarget = document.getElementById("info-target");
const infoIndoorTemp = document.getElementById("info-indoor-temp");
const infoIndoorHumid = document.getElementById("info-indoor-humid");
const infoOutdoor = document.getElementById("info-outdoor");
const infoOutdoorRh = document.getElementById("info-outdoor-rh");
const historyBody = document.getElementById("history-body");
const manualPanel = document.getElementById("manual-panel");
const sliderEl = document.getElementById("fan-slider");
const sliderDisplay = document.getElementById("slider-display");
const aiToggleCb   = document.getElementById("ai-toggle-cb");
const aiToggleEl   = document.querySelector(".ai-toggle");
const aiToggleText = document.getElementById("ai-toggle-text");
const historyLimit = document.getElementById("history-limit");

// ── CLOCK ─────────────────────────────────────────────────
function updateClock() {
  const now = new Date();
  clockEl.textContent = now.toLocaleTimeString("vi-VN", {
    hour: "2-digit", minute: "2-digit", second: "2-digit"
  });
}
setInterval(updateClock, 1000);
updateClock();

// ── TOAST ─────────────────────────────────────────────────
let toastTimer = null;
function showToast(msg, type = "info") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = `toast show toast--${type}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.className = "toast"; }, 3000);
}

// ── CONNECTION BADGE ──────────────────────────────────────
function setBadge(state) {
  const map = {
    connecting: ["● Đang kết nối…", "badge badge--connecting"],
    online: ["● Online", "badge badge--online"],
    error: ["● Mất kết nối", "badge badge--error"],
  };
  const [text, cls] = map[state] || map.connecting;
  connBadge.textContent = text;
  connBadge.className = cls;
}

// ── FETCH HELPER ──────────────────────────────────────────
async function apiFetch(path, options = {}) {
  const url = `${BASE_URL}${path}`;
  const res = await fetch(url, options);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// ── LATEST SENSOR ─────────────────────────────────────────
async function fetchLatest() {
  try {
    const data = await apiFetch("/sensor/latest");
    setBadge("online");

    if (data.message) return; // No data yet

    valTemp.textContent = typeof data.temperature === "number" ? data.temperature.toFixed(1) : "--";
    valHumid.textContent = typeof data.humidity === "number" ? data.humidity.toFixed(1) : "--";
    valFan.textContent = data.fan_speed != null ? data.fan_speed : "--";
    valTime.textContent = data.timestamp || "--";

    // Cập nhật indoor temp/humid trong status panel (lấy từ DB qua /sensor/latest)
    infoIndoorTemp.textContent = typeof data.temperature === "number"
      ? `${data.temperature.toFixed(1)} °C` : "--";
    infoIndoorHumid.textContent = typeof data.humidity === "number"
      ? `${data.humidity.toFixed(1)} %` : "--";

    // Cập nhật outdoor từ DB (ghi vào cột outdoor_temp/outdoor_humidity mới)
    if (data.outdoor_temp != null) {
      infoOutdoor.textContent = `${Number(data.outdoor_temp).toFixed(1)} °C`;
    }
    if (data.outdoor_humidity != null) {
      infoOutdoorRh.textContent = `${Number(data.outdoor_humidity).toFixed(0)} %`;
    }

    // colour-code temperature card
    const tempCard = document.getElementById("card-temp");
    const tempVal = document.getElementById("val-temp");
    if (data.temperature >= 35) tempVal.style.color = "var(--red)";
    else if (data.temperature >= 30) tempVal.style.color = "var(--amber)";
    else tempVal.style.color = "var(--text)";

    // gauge
    drawGauge(data.fan_speed ?? 0);
    gaugeVal.textContent = data.fan_speed ?? 0;
  } catch (e) {
    setBadge("error");
    console.error("[fetchLatest]", e);
  }
}

// ── STATUS (mode, outdoor, target) ────────────────────────
async function fetchStatus() {
  try {
    const s = await apiFetch("/status");

    currentMode = s.mode || "auto";

    infoMode.textContent = currentMode === "auto" ? "🤖 AUTO (AI)" : "✋ MANUAL";
    infoMode.style.color = currentMode === "auto" ? "var(--teal)" : "var(--amber)";
    infoTarget.textContent = s.comfort_target_c != null ? `${s.comfort_target_c} °C` : "--";
    infoOutdoor.textContent = s.outdoor_temp_c != null ? `${s.outdoor_temp_c.toFixed(1)} °C` : "--";
    infoOutdoorRh.textContent = s.outdoor_rh != null ? `${s.outdoor_rh.toFixed(0)} %` : "--";

    // Chỉ sync UI mode nếu user không đang override thủ công
    if (!userManualOverride) {
      syncModeUI(currentMode);
    }
  } catch (e) {
    console.error("[fetchStatus]", e);
  }
}

// ── HISTORY ───────────────────────────────────────────────
async function fetchHistory() {
  const limit = historyLimit.value;
  try {
    const res = await apiFetch(`/sensor/history?limit=${limit}`);
    const rows = res.data || [];

    renderTable(rows);
    renderCharts(rows);
  } catch (e) {
    console.error("[fetchHistory]", e);
  }
}

// ── TABLE RENDER ──────────────────────────────────────────
function renderTable(rows) {
  if (!rows.length) {
    historyBody.innerHTML = `<tr><td colspan="7" class="empty-row">Chưa có dữ liệu</td></tr>`;
    return;
  }

  const reversed = [...rows].reverse(); // mới nhất lên đầu
  historyBody.innerHTML = reversed.map((r, i) => `
    <tr>
      <td>${i + 1}</td>
      <td>${r.timestamp}</td>
      <td>${typeof r.temperature === "number" ? r.temperature.toFixed(1) : "--"}</td>
      <td>${typeof r.humidity === "number" ? r.humidity.toFixed(1) : "--"}</td>
      <td>${r.fan_speed != null ? r.fan_speed : "--"}</td>
      <td class="outdoor-temp">${r.outdoor_temp != null ? Number(r.outdoor_temp).toFixed(1) : "--"}</td>
      <td class="outdoor-humid">${r.outdoor_humidity != null ? Number(r.outdoor_humidity).toFixed(0) : "--"}</td>
    </tr>
  `).join("");
}

// ── CHART RENDER ──────────────────────────────────────────
const CHART_DEFAULTS = {
  responsive: true,
  animation: { duration: 400 },
  interaction: { mode: "index", intersect: false },
  plugins: {
    legend: { display: false },
    tooltip: {
      backgroundColor: "#1a2236",
      borderColor: "#1f2d45",
      borderWidth: 1,
      titleColor: "#94a3b8",
      bodyColor: "#e2e8f0",
      padding: 10,
    }
  },
  scales: {
    x: {
      ticks: { color: "#475569", maxRotation: 30, font: { size: 11 } },
      grid: { color: "#1f2d45" }
    },
    y: {
      ticks: { color: "#475569", font: { size: 11 } },
      grid: { color: "#1f2d45" }
    }
  }
};

function makeGradient(ctx, colorStart, colorEnd) {
  const grad = ctx.createLinearGradient(0, 0, 0, 220);
  grad.addColorStop(0, colorStart);
  grad.addColorStop(1, colorEnd);
  return grad;
}

function renderCharts(rows) {
  const labels = rows.map(r => {
    // Rút gọn timestamp thành HH:MM:SS
    const parts = (r.timestamp || "").split(" ");
    return parts[1] || parts[0] || "";
  });
  const temps = rows.map(r => r.temperature);
  const humids = rows.map(r => r.humidity);
  const fans = rows.map(r => r.fan_speed ?? null);

  // --- Temperature chart ---
  const ctxT = document.getElementById("chart-temp").getContext("2d");
  if (chartTemp) chartTemp.destroy();
  chartTemp = new Chart(ctxT, {
    type: "line",
    data: {
      labels,
      datasets: [{
        data: temps,
        borderColor: "#f87171",
        backgroundColor: makeGradient(ctxT, "rgba(248,113,113,.35)", "rgba(248,113,113,.02)"),
        borderWidth: 2,
        pointRadius: 2,
        pointHoverRadius: 5,
        tension: 0.4,
        fill: true,
      }]
    },
    options: {
      ...CHART_DEFAULTS,
      scales: {
        ...CHART_DEFAULTS.scales,
        y: { ...CHART_DEFAULTS.scales.y, title: { display: true, text: "°C", color: "#64748b" } }
      }
    }
  });

  // --- Humidity chart ---
  const ctxH = document.getElementById("chart-humid").getContext("2d");
  if (chartHumid) chartHumid.destroy();
  chartHumid = new Chart(ctxH, {
    type: "line",
    data: {
      labels,
      datasets: [{
        data: humids,
        borderColor: "#38bdf8",
        backgroundColor: makeGradient(ctxH, "rgba(56,189,248,.35)", "rgba(56,189,248,.02)"),
        borderWidth: 2,
        pointRadius: 2,
        pointHoverRadius: 5,
        tension: 0.4,
        fill: true,
      }]
    },
    options: {
      ...CHART_DEFAULTS,
      scales: {
        ...CHART_DEFAULTS.scales,
        y: { ...CHART_DEFAULTS.scales.y, title: { display: true, text: "%", color: "#64748b" } }
      }
    }
  });

  // --- Fan speed chart ---
  const ctxF = document.getElementById("chart-fan").getContext("2d");
  if (chartFan) chartFan.destroy();
  chartFan = new Chart(ctxF, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        data: fans,
        backgroundColor: "rgba(45,212,191,.55)",
        borderColor: "#2dd4bf",
        borderWidth: 1,
        borderRadius: 3,
      }]
    },
    options: {
      ...CHART_DEFAULTS,
      scales: {
        ...CHART_DEFAULTS.scales,
        y: {
          ...CHART_DEFAULTS.scales.y,
          min: 0, max: 100,
          title: { display: true, text: "%", color: "#64748b" }
        }
      }
    }
  });
}

// ── HALF-CIRCLE GAUGE ─────────────────────────────────────
function drawGauge(value) {
  const canvas = document.getElementById("fan-gauge");
  const ctx = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;
  const cx = W / 2, cy = H - 10;
  const radius = H - 24;

  ctx.clearRect(0, 0, W, H);

  // Track
  ctx.beginPath();
  ctx.arc(cx, cy, radius, Math.PI, 0, false);
  ctx.lineWidth = 14;
  ctx.strokeStyle = "#1f2d45";
  ctx.lineCap = "round";
  ctx.stroke();

  // Fill (value 0-100)
  const pct = Math.min(Math.max(value, 0), 100) / 100;
  const endAngle = Math.PI + pct * Math.PI;

  const grad = ctx.createLinearGradient(0, 0, W, 0);
  grad.addColorStop(0, "#2dd4bf");
  grad.addColorStop(0.5, "#38bdf8");
  grad.addColorStop(1, "#818cf8");

  ctx.beginPath();
  ctx.arc(cx, cy, radius, Math.PI, endAngle, false);
  ctx.lineWidth = 14;
  ctx.strokeStyle = grad;
  ctx.lineCap = "round";
  ctx.stroke();
}

// ── SLIDER ────────────────────────────────────────────────
function updateSliderDisplay(val) {
  sliderDisplay.textContent = val;
  // update slider fill background
  sliderEl.style.background =
    `linear-gradient(to right, var(--primary) 0%, var(--primary) ${val}%, var(--surface-2) ${val}%)`;
}
// init
updateSliderDisplay(sliderEl.value);

// ── SYNC MODE UI (centralized) ────────────────────────────
function syncModeUI(mode) {
  if (mode === "auto") {
    manualPanel.classList.add("hidden");
    if (aiToggleCb)   aiToggleCb.checked = true;
    if (aiToggleEl)   aiToggleEl.classList.remove("ai-off");
    if (aiToggleText) aiToggleText.textContent = "🤖 AI BẬT";
    infoMode.textContent = "🤖 AUTO (AI)";
    infoMode.style.color = "var(--teal)";
  } else {
    manualPanel.classList.remove("hidden");
    if (aiToggleCb)   aiToggleCb.checked = false;
    if (aiToggleEl)   aiToggleEl.classList.add("ai-off");
    if (aiToggleText) aiToggleText.textContent = "✋ AI TẮT";
    infoMode.textContent = "✋ MANUAL";
    infoMode.style.color = "var(--amber)";
  }
}

// ── MODE CONTROL ──────────────────────────────────────────
function activateManual() {
  userManualOverride = true;   // ngăn fetchStatus() sync lại
  currentMode = "manual";
  syncModeUI("manual");
}

async function setAutoMode() {
  try {
    await apiFetch("/fan/auto", { method: "POST" });
    userManualOverride = false; // cho phép fetchStatus() sync lại
    currentMode = "auto";
    syncModeUI("auto");
    showToast("✅ Đã bật chế độ AUTO (AI kiểm soát)", "success");
    await fetchStatus();
  } catch (e) {
    showToast("❌ Lỗi khi chuyển AUTO: " + e.message, "error");
  }
}

// ── AI TOGGLE HANDLER ─────────────────────────────────────
async function handleAIToggle(isOn) {
  if (isOn) {
    await setAutoMode();
  } else {
    // Chỉ cập nhật UI ngay, không cần gọi API (vẫn ở manual)
    activateManual();
    showToast("✋ Chế độ thủ công — AI đã tắt", "info");
  }
}

async function sendFanSpeed() {
  const speed = parseInt(sliderEl.value, 10);
  const btn = document.getElementById("btn-send-speed");
  btn.disabled = true;
  btn.textContent = "Đang gửi…";
  try {
    const res = await apiFetch("/fan/speed", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ speed }),
    });
    if (res.success) {
      showToast(`✅ Đã gửi tốc độ quạt ${speed}%`, "success");
      drawGauge(speed);
      gaugeVal.textContent = speed;
    } else {
      showToast("❌ " + (res.message || "Lỗi không xác định"), "error");
    }
  } catch (e) {
    showToast("❌ Không thể gửi lệnh: " + e.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Gửi lệnh ▶";
  }
}

// ── MAIN REFRESH LOOP ─────────────────────────────────────
async function refreshAll() {
  await Promise.allSettled([
    fetchLatest(),
    fetchStatus(),
  ]);
}

async function startApp() {
  setBadge("connecting");
  drawGauge(0);

  // Initial data load
  await refreshAll();
  await fetchHistory();

  // Periodic refresh
  refreshTimer = setInterval(async () => {
    await refreshAll();
    await fetchHistory();
  }, REFRESH_MS);
}

// Boot
startApp();


// ============================================================
// VOICE RECOGNITION MODULE
// Điều khiển tốc độ quạt bằng giọng nói tiếng Việt (chế độ MANUAL)
// ============================================================

// ── Voice DOM refs ──────────────────────────────────────────
const voiceBtn    = document.getElementById("voice-btn");
const voiceStatus = document.getElementById("voice-status");
const voiceCard   = document.getElementById("voice-control-card");

let isVoiceListening = false;

// ── Số tiếng Việt → số nguyên ───────────────────────────────
const VI_UNITS = {
  "không": 0, "một": 1, "hai": 2, "ba": 3, "bốn": 4,
  "năm": 5, "sáu": 6, "bảy": 7, "tám": 8, "chín": 9,
  "mười": 10, "mươi": 10,
};
const VI_TENS = {
  "mười": 10, "hai mươi": 20, "ba mươi": 30, "bốn mươi": 40,
  "năm mươi": 50, "sáu mươi": 60, "bảy mươi": 70,
  "tám mươi": 80, "chín mươi": 90,
};

/**
 * Chuyển chuỗi tiếng Việt → số nguyên tốc độ quạt (0–100).
 * Trả về null nếu không nhận dạng được.
 */
function detectVoiceSpeed(cmd) {
  cmd = cmd.toLowerCase().trim();

  // ── Từ khoá tắt/dừng ────────────────────────────────────
  if (/tắt|dừng|stop|không chạy|tắt quạt/.test(cmd)) return 0;

  // ── Từ khoá mức cố định ─────────────────────────────────
  if (/thấp nhất|rất thấp|thật thấp/.test(cmd)) return 0;
  if (/thấp|chậm|nhỏ|yếu/.test(cmd))            return 25;
  if (/vừa|trung bình|bình thường|medium/.test(cmd)) return 50;
  if (/cao|nhanh|mạnh/.test(cmd) && !/cao nhất|tối đa/.test(cmd)) return 75;
  if (/cao nhất|tối đa|tối cao|hết cỡ|hết mức|full|maximum|100/.test(cmd)) return 100;

  // ── Số chục tiếng Việt (ví dụ: "năm mươi", "tám mươi lăm") ──
  for (const [tensWord, tensVal] of Object.entries(VI_TENS)) {
    if (cmd.includes(tensWord)) {
      // Tìm đơn vị đi kèm: "năm mươi lăm" → 55, "ba mươi" → 30
      const after = cmd.slice(cmd.indexOf(tensWord) + tensWord.length).trim();
      const unitMatch = after.match(/^(lăm|mốt|hai|ba|bốn|năm|sáu|bảy|tám|chín)/);
      if (unitMatch) {
        const unitMap = {
          lăm: 5, mốt: 1, hai: 2, ba: 3, bốn: 4,
          năm: 5, sáu: 6, bảy: 7, tám: 8, chín: 9,
        };
        const total = tensVal + (unitMap[unitMatch[1]] || 0);
        if (total >= 0 && total <= 100) return total;
      }
      return tensVal; // chỉ có số chục
    }
  }

  // ── "một trăm" ──────────────────────────────────────────
  if (/một trăm/.test(cmd)) return 100;
  if (/mười|mươi/.test(cmd) && !Object.keys(VI_TENS).some(t => cmd.includes(t))) return 10;

  // ── Số Arabic trực tiếp: "70", "70%", "70 phần trăm" ───
  const numMatch = cmd.match(/\b(\d{1,3})\s*(%|phần trăm)?/);
  if (numMatch) {
    const n = parseInt(numMatch[1], 10);
    if (n >= 0 && n <= 100) return n;
  }

  return null;
}

// ── Cập nhật slider + gửi tốc độ lên backend ────────────────
async function setVoiceFanSpeed(speed) {
  // Cập nhật slider UI ngay
  if (sliderEl) {
    sliderEl.value = speed;
    updateSliderDisplay(speed);
  }

  // Cập nhật gauge ngay lập tức
  drawGauge(speed);
  if (gaugeVal) gaugeVal.textContent = speed;

  // Cập nhật voice status
  setVoiceStatus(`✅ Đặt tốc độ: ${speed}%`, "success");

  // Gửi lệnh tới API
  try {
    const res = await apiFetch("/fan/speed", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ speed }),
    });
    if (res && res.success) {
      showToast(`🎤 Giọng nói: ${speed}%`, "success");
    } else {
      showToast("❌ " + ((res && res.message) || "Lỗi không xác định"), "error");
    }
  } catch (e) {
    showToast("❌ Không thể gửi lệnh giọng nói: " + e.message, "error");
  }
}

// ── Helper: cập nhật voice status text + class ──────────────
function setVoiceStatus(text, state = "") {
  if (!voiceStatus) return;
  voiceStatus.textContent = text;
  voiceStatus.className = "voice-status" + (state ? " " + state : "");
}

// ── Process voice command ────────────────────────────────────
function processVoiceCommand(transcript) {
  const cmd = transcript.toLowerCase().trim();
  console.log("🎤 processVoiceCommand:", cmd);

  // Chuyển sang AUTO nếu nói bất kỳ cách nào
  if (/tự động|auto|bật auto|chế độ tự động|bật tự động|chuyển auto|chế độ ai|bật ai|dùng ai/.test(cmd)) {
    setVoiceStatus("🤖 Đang chuyển sang AUTO…");
    setAutoMode();
    return;
  }

  // Chuyển sang MANUAL nếu nói "thủ công / manual"
  if (/thủ công|manual/.test(cmd)) {
    activateManual();
    setVoiceStatus("✋ Chế độ MANUAL");
    return;
  }

  // Nhận dạng tốc độ
  const speed = detectVoiceSpeed(cmd);
  if (speed !== null) {
    setVoiceFanSpeed(speed);
    return;
  }

  // Không nhận ra lệnh
  setVoiceStatus("❓ Không hiểu: \"" + transcript + "\"", "error");
  showToast("🎤 Không nhận ra lệnh: " + transcript, "error");
}

// ── Speech Recognition setup ────────────────────────────────
const SpeechRecognition =
  window.SpeechRecognition || window.webkitSpeechRecognition;

let recognition = null;

if (SpeechRecognition) {

  recognition = new SpeechRecognition();
  recognition.lang            = "vi-VN";
  recognition.continuous      = false;
  recognition.interimResults  = false;
  recognition.maxAlternatives = 1;

  // ── onstart ──
  recognition.onstart = function () {
    isVoiceListening = true;
    console.log("🎤 Voice listening…");
    setVoiceStatus("🎤 Đang nghe…", "listening");
    if (voiceBtn) voiceBtn.classList.add("listening");
  };

  // ── onresult ──
  recognition.onresult = function (event) {
    const transcript = event.results[0][0].transcript.toLowerCase().trim();
    console.log("🎤 Heard:", transcript);
    setVoiceStatus("🗣️ " + transcript);
    processVoiceCommand(transcript);
  };

  // ── onerror ──
  recognition.onerror = function (event) {
    console.error("🎤 Voice error:", event.error);
    isVoiceListening = false;
    if (voiceBtn) voiceBtn.classList.remove("listening");

    const msgs = {
      "not-allowed":    "❌ Hãy cho phép quyền Microphone",
      "no-speech":      "❌ Không nghe thấy giọng nói",
      "audio-capture":  "❌ Không tìm thấy microphone",
      "network":        "❌ Lỗi mạng (cần kết nối Internet)",
    };
    setVoiceStatus(msgs[event.error] || "❌ Lỗi: " + event.error, "error");
  };

  // ── onend ──
  recognition.onend = function () {
    isVoiceListening = false;
    if (voiceBtn) voiceBtn.classList.remove("listening");
    console.log("🎤 Voice recognition ended.");
    // Reset về trạng thái chờ sau 3 giây
    setTimeout(() => {
      if (voiceStatus && !voiceStatus.classList.contains("success")) return;
      setVoiceStatus("Nhấn mic để bắt đầu nghe…");
    }, 3000);
  };

} else {
  // Trình duyệt không hỗ trợ
  console.warn("Speech Recognition is NOT supported in this browser.");
  if (voiceCard)  voiceCard.classList.add("voice-unsupported");
  if (voiceBtn)   voiceBtn.disabled = true;
  setVoiceStatus("❌ Trình duyệt không hỗ trợ nhận dạng giọng nói", "error");
}

// ── Mic button click ─────────────────────────────────────────
if (voiceBtn) {
  voiceBtn.addEventListener("click", function () {
    if (!recognition) {
      showToast("❌ Trình duyệt không hỗ trợ nhận dạng giọng nói", "error");
      return;
    }
    if (isVoiceListening) {
      // Người dùng nhấn lại → dừng
      recognition.stop();
      return;
    }
    // Chuyển sang MANUAL tự động nếu đang ở AUTO
    if (currentMode !== "manual") {
      activateManual();
      showToast("✋ Đã chuyển sang MANUAL để dùng giọng nói", "info");
    }
    try {
      recognition.start();
    } catch (err) {
      console.error("Voice start error:", err);
      setVoiceStatus("❌ Không thể khởi động mic", "error");
    }
  });
}


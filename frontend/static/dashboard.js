const hitRateEl = document.getElementById("metric-hit-rate");
const responseTimeEl = document.getElementById("metric-response-time");
const preloadedEl = document.getElementById("metric-preloaded");
const accuracyEl = document.getElementById("metric-accuracy");
const predictionListEl = document.getElementById("prediction-list");
const queryInputEl = document.getElementById("query-input");
const costSavingsEl = document.getElementById("cost-savings");
const cacheHitMessageEl = document.getElementById("cache-hit-message");
const heatmapGridEl = document.getElementById("heatmap-grid");
const confidenceFillEl = document.getElementById("confidence-fill");
const cacheStatusEl = document.getElementById("cache-status");
const decayGridEl = document.getElementById("decay-grid");
const ragQueriesEl = document.getElementById("rag-queries");
const memstreamQueriesEl = document.getElementById("memstream-queries");
const currentUserEl = document.getElementById("current-user");

const STATE = {
  user: "demo-user",
  hitRate: 0.78,
  responseTime: 62,
  preloaded: 20,
  accuracy: 0.84,
  predictions: [],
  decay: [],
  costSavings: 0.64,
  ragQueries: 120,
  memstreamQueries: 120,
};

function formatPercent(value) {
  return `${Math.round(value * 100)}%`;
}

function updateMetrics() {
  hitRateEl.textContent = formatPercent(STATE.hitRate);
  responseTimeEl.textContent = `${STATE.responseTime} ms`;
  preloadedEl.textContent = STATE.preloaded;
  accuracyEl.textContent = formatPercent(STATE.accuracy);
  costSavingsEl.textContent = `${Math.round(STATE.costSavings * 100)}%`;
  ragQueriesEl.textContent = STATE.ragQueries;
  memstreamQueriesEl.textContent = STATE.memstreamQueries;
  cacheStatusEl.textContent = `Cache status: ${STATE.preloaded > 0 ? "HOT" : "COLD"}`;
  confidenceFillEl.style.width = formatPercent(STATE.accuracy);
  currentUserEl.textContent = `Currently pre-loading contexts for: ${STATE.user}`;
}

function renderHeatmap() {
  const hours = Array.from({ length: 24 }, (_, hour) => hour);
  heatmapGridEl.innerHTML = "";
  hours.forEach((hour) => {
    const intensity = Math.pow(Math.sin((hour / 24) * Math.PI), 2);
    const cell = document.createElement("div");
    cell.className = "heatmap-cell";
    cell.textContent = `${hour}:00`;
    cell.style.background = `rgba(99, 102, 241, ${0.25 + intensity * 0.6})`;
    heatmapGridEl.appendChild(cell);
  });
}

function renderPredictions() {
  predictionListEl.innerHTML = "";
  STATE.predictions.forEach((prediction) => {
    const item = document.createElement("li");
    item.dataset.memoryId = prediction.id;
    item.innerHTML = `
      <div class="title">${prediction.title}</div>
      <div class="score">Confidence: ${(prediction.confidence * 100).toFixed(1)}%<br />
      Why: ${prediction.explanation}</div>`;
    predictionListEl.appendChild(item);
  });
}

function renderDecay() {
  decayGridEl.innerHTML = "";
  STATE.decay.forEach((memory) => {
    const block = document.createElement("div");
    block.className = "decay-memory";
    block.style.opacity = memory.opacity;
    block.innerHTML = `
      <div class="title">${memory.title}</div>
      <div class="decay">Decay factor: ${memory.decay}</div>`;
    block.title = `Formula: e^(-${memory.hoursSinceAccess.toFixed(1)} / ${memory.halfLife})`;
    decayGridEl.appendChild(block);
  });
}

function simulateDataStream() {
  STATE.predictions = Array.from({ length: 10 }, (_, index) => {
    const confidence = 0.9 - index * 0.05;
    return {
      id: `memory-${index}`,
      title: index < 3 ? `Morning goal ${index + 1}` : `Reflection note ${index + 1}`,
      confidence,
      explanation: index < 3 ? "Temporal match: morning goals" : "Evening reflection pattern",
    };
  });

  STATE.decay = Array.from({ length: 12 }, (_, index) => {
    const hours = index * 4;
    const decay = Math.exp(-hours / 12).toFixed(2);
    return {
      title: `Memory ${index + 1}`,
      decay,
      halfLife: 12,
      hoursSinceAccess: hours,
      opacity: Math.max(0.2, parseFloat(decay)),
    };
  });

  renderPredictions();
  renderDecay();
}

function attachQueryHandler() {
  let timeout;
  queryInputEl.addEventListener("input", (event) => {
    clearTimeout(timeout);
    cacheHitMessageEl.textContent = "Predicting...";
    cacheHitMessageEl.classList.remove("hit");

    timeout = setTimeout(() => {
      const text = event.target.value.toLowerCase();
      const hit = STATE.predictions.find((prediction) => text.includes(prediction.title.toLowerCase().split(" ")[0]));
      if (hit) {
        cacheHitMessageEl.textContent = `CACHE HIT! ${hit.title}`;
        cacheHitMessageEl.classList.add("hit");
        predictionListEl
          .querySelector(`[data-memory-id="${hit.id}"]`)
          ?.classList.add("hit");
      } else {
        cacheHitMessageEl.textContent = "No warm cache match yet";
      }
    }, 400);
  });
}

function buildResponseChart() {
  const ctx = document.getElementById("response-time-canvas");
  if (!ctx) return;
  const chart = new Chart(ctx, {
    type: "line",
    data: {
      labels: ["Q1", "Q2", "Q3", "Q4", "Q5"],
      datasets: [
        {
          label: "Traditional RAG",
          data: [2200, 2100, 2050, 2150, 2200],
          borderColor: "rgba(248, 113, 113, 0.9)",
          tension: 0.35,
          fill: false,
        },
        {
          label: "MemStream",
          data: [95, 88, 90, 84, 82],
          borderColor: "rgba(34, 197, 94, 0.9)",
          tension: 0.35,
          fill: false,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          labels: {
            color: "#e2e8f0",
          },
        },
      },
      scales: {
        y: {
          ticks: {
            color: "#94a3b8",
            callback: (value) => `${value} ms`,
          },
          grid: {
            color: "rgba(148, 163, 184, 0.15)",
          },
        },
        x: {
          ticks: {
            color: "#94a3b8",
          },
          grid: {
            display: false,
          },
        },
      },
    },
  });
  return chart;
}

function init() {
  updateMetrics();
  renderHeatmap();
  simulateDataStream();
  attachQueryHandler();
  buildResponseChart();
}

init();

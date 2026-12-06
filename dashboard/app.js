// PondSense Real-Time Multi-Node Dashboard Client

const API_BASE = window.location.origin.includes(":5000") ? "" : "http://localhost:5000";
let telemetryChart = null;
let activeNodeId = 1;

// Initialize Chart.js Trend Chart
function initChart() {
    const ctx = document.getElementById("telemetryChart").getContext("2d");

    telemetryChart = new Chart(ctx, {
        type: "line",
        data: {
            labels: [],
            datasets: [
                {
                    label: "Dissolved Oxygen (mg/L)",
                    data: [],
                    borderColor: "#38bdf8",
                    backgroundColor: "rgba(56, 189, 248, 0.1)",
                    borderWidth: 2,
                    tension: 0.4,
                    fill: true,
                    yAxisID: "y"
                },
                {
                    label: "Water Temperature (°C)",
                    data: [],
                    borderColor: "#f59e0b",
                    borderWidth: 1.5,
                    borderDash: [4, 4],
                    tension: 0.4,
                    fill: false,
                    yAxisID: "y1"
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: "index",
                intersect: false
            },
            plugins: {
                legend: {
                    labels: { color: "#94a3b8", font: { size: 12 } }
                }
            },
            scales: {
                x: {
                    grid: { color: "#1e293b" },
                    ticks: { color: "#64748b", font: { size: 11 } }
                },
                y: {
                    type: "linear",
                    display: true,
                    position: "left",
                    min: 0,
                    max: 12,
                    grid: { color: "#1e293b" },
                    ticks: { color: "#38bdf8" },
                    title: { display: true, text: "DO (mg/L)", color: "#38bdf8" }
                },
                y1: {
                    type: "linear",
                    display: true,
                    position: "right",
                    min: 15,
                    max: 40,
                    grid: { drawOnChartArea: false },
                    ticks: { color: "#f59e0b" },
                    title: { display: true, text: "Temp (°C)", color: "#f59e0b" }
                }
            }
        }
    });
}

// Refresh registered ponds dropdown
async function fetchNodes() {
    try {
        const res = await fetch(`${API_BASE}/api/nodes`);
        if (!res.ok) return;
        const nodes = await res.json();
        const select = document.getElementById("nodeSelect");
        if (!select || !Array.isArray(nodes) || nodes.length === 0) return;

        const currentSelection = String(activeNodeId);
        select.innerHTML = "";
        nodes.forEach(node => {
            const opt = document.createElement("option");
            opt.value = String(node.node_id);
            const tag = node.connectivity === "STALE" ? " [STALE]" : "";
            opt.textContent = `${node.name.toUpperCase()}${tag}`;
            select.appendChild(opt);
        });

        if ([...select.options].some(o => o.value === currentSelection)) {
            select.value = currentSelection;
        } else {
            activeNodeId = parseInt(select.value, 10) || 1;
        }
    } catch (err) {
        console.warn("Could not load nodes registry:", err);
    }
}

// Fetch Latest Telemetry & Health Diagnostics for active node
async function fetchLatest() {
    try {
        const [telRes, diagRes] = await Promise.all([
            fetch(`${API_BASE}/api/telemetry/latest?node_id=${activeNodeId}`),
            fetch(`${API_BASE}/api/diagnostics/${activeNodeId}`)
        ]);
        if (!telRes.ok) throw new Error("API Offline");
        const data = await telRes.json();
        const diag = diagRes.ok ? await diagRes.json() : null;
        document.getElementById("connectionText").textContent = "865 MHz LIVE LINK";
        document.getElementById("connectionBadge").style.color = "#10b981";
        document.getElementById("connectionBadge").style.borderColor = "rgba(16,185,129,0.3)";
        updateUI(data, diag);
    } catch (err) {
        document.getElementById("connectionText").textContent = "DISCONNECTED";
        document.getElementById("connectionBadge").style.color = "#ef4444";
        document.getElementById("connectionBadge").style.borderColor = "rgba(239,68,68,0.4)";
    }
}

// Fetch Historical Readings for Chart.js
async function fetchHistory() {
    try {
        const res = await fetch(`${API_BASE}/api/telemetry/history?node_id=${activeNodeId}&limit=25`);
        if (!res.ok) return;
        const history = await res.json();

        if (telemetryChart) {
            telemetryChart.data.labels = history.map(r => r.timestamp ? r.timestamp.split(" ")[1] : "TX");
            telemetryChart.data.datasets[0].data = history.map(r => r.dissolved_oxygen);
            telemetryChart.data.datasets[1].data = history.map(r => r.water_temp);
            telemetryChart.update();
        }
    } catch (err) {
        console.warn("Could not load history:", err);
    }
}

// Fetch 24-Hour Shift Summary Statistics
async function fetchSummary() {
    try {
        const res = await fetch(`${API_BASE}/api/telemetry/summary?node_id=${activeNodeId}&hours=24`);
        if (!res.ok) return;
        const s = await res.json();

        document.getElementById("sumSamples").textContent = s.sample_count ?? 0;
        document.getElementById("sumDo").textContent =
            s.min_do !== null ? `${s.min_do.toFixed(2)} / ${s.avg_do.toFixed(2)} mg/L` : "-- / -- mg/L";
        document.getElementById("sumTemp").textContent =
            s.min_temp !== null ? `${s.min_temp.toFixed(1)} – ${s.max_temp.toFixed(1)} °C` : "-- – -- °C";
        document.getElementById("sumPh").textContent =
            s.min_ph !== null ? `${s.min_ph.toFixed(2)} – ${s.max_ph.toFixed(2)}` : "-- – --";

        const hypoxiaEl = document.getElementById("sumHypoxia");
        hypoxiaEl.textContent = s.hypoxia_events ?? 0;
        hypoxiaEl.style.color = (s.hypoxia_events || 0) > 0 ? "#ef4444" : "#10b981";
    } catch (err) {
        console.warn("Could not load 24h summary:", err);
    }
}

function downloadCsvExport() {
    window.location.href = `${API_BASE}/api/telemetry/export?node_id=${activeNodeId}&hours=24`;
}

// Fetch Live Feeding & Aeration Advisory
async function fetchAdvisory() {
    try {
        const res = await fetch(`${API_BASE}/api/advisory?node_id=${activeNodeId}`);
        if (!res.ok) return;
        const adv = await res.json();

        const riskTag = document.getElementById("advisoryRiskTag");
        if (riskTag) {
            riskTag.textContent = adv.overall_risk || "OPTIMAL";
            if (adv.overall_risk === "CRITICAL") {
                riskTag.style.background = "rgba(239, 68, 68, 0.25)";
                riskTag.style.color = "#ef4444";
            } else if (adv.overall_risk === "CAUTION") {
                riskTag.style.background = "rgba(245, 158, 11, 0.2)";
                riskTag.style.color = "#f59e0b";
            } else {
                riskTag.style.background = "rgba(16, 185, 129, 0.15)";
                riskTag.style.color = "#10b981";
            }
        }

        document.getElementById("advAerationTitle").textContent = (adv.aeration_action || "STANDBY").replace(/_/g, " ");
        document.getElementById("advAerationMsg").textContent = adv.aeration_message || "";
        document.getElementById("advFeedingTitle").textContent = adv.feeding_status || "FULL RATION";
        document.getElementById("advFeedingMsg").textContent = adv.feeding_message || "";
        document.getElementById("advWaterTip").textContent = adv.water_tip || "";
    } catch (err) {
        console.warn("Could not load advisory:", err);
    }
}

// Update DOM Elements with Live Sensor Values & Diagnostics
function updateUI(data, diag) {
    // 1. Dissolved Oxygen
    const doVal = data.dissolved_oxygen.toFixed(2);
    document.getElementById("doValue").textContent = doVal;
    const doBar = document.getElementById("doMeterBar");
    const doTag = document.getElementById("doTag");
    const alertBanner = document.getElementById("hypoxiaAlertBanner");

    const doPercent = Math.min(100, Math.max(0, (data.dissolved_oxygen / 8.0) * 100));
    doBar.style.width = `${doPercent}%`;

    if (data.dissolved_oxygen < 3.0) {
        doTag.textContent = "CRITICAL HYPOXIA";
        doTag.style.background = "rgba(239, 68, 68, 0.25)";
        doTag.style.color = "#ef4444";
        alertBanner.style.display = "flex";
        document.getElementById("alertMessage").textContent =
            `CRITICAL HYPOXIA ALERT (Pond #${activeNodeId}): DO level is ${doVal} mg/L! Turn on paddlewheel aerators immediately!`;
    } else if (data.dissolved_oxygen < 4.5) {
        doTag.textContent = "CAUTION";
        doTag.style.background = "rgba(245, 158, 11, 0.2)";
        doTag.style.color = "#f59e0b";
        alertBanner.style.display = "none";
    } else {
        doTag.textContent = "OPTIMAL";
        doTag.style.background = "rgba(16, 185, 129, 0.15)";
        doTag.style.color = "#10b981";
        alertBanner.style.display = "none";
    }

    // 2. pH Level
    document.getElementById("phValue").textContent = data.ph.toFixed(2);
    const phBar = document.getElementById("phMeterBar");
    if (phBar) {
        phBar.style.width = `${Math.min(100, Math.max(0, (data.ph / 14.0) * 100))}%`;
    }
    const phTag = document.getElementById("phTag");
    if (data.ph < 6.5) {
        phTag.textContent = "ACIDIC STRESS";
        phTag.style.color = "#f59e0b";
    } else if (data.ph > 8.5) {
        phTag.textContent = "ALKALINE / TOXIC NH3";
        phTag.style.color = "#ef4444";
    } else {
        phTag.textContent = "OPTIMAL";
        phTag.style.color = "#10b981";
    }

    // 3. Water Temp
    document.getElementById("tempValue").textContent = data.water_temp.toFixed(1);
    const satDo = (14.652 - (0.41022 * data.water_temp) + (0.007991 * Math.pow(data.water_temp, 2))).toFixed(1);
    document.getElementById("maxSatText").textContent = `Max Saturation Capacity: ~${satDo} mg/L`;

    // 4. Turbidity
    document.getElementById("turbValue").textContent = data.turbidity.toFixed(1);
    const turbTag = document.getElementById("turbTag");
    const turbDesc = document.getElementById("turbDesc");
    if (data.turbidity < 25) {
        turbTag.textContent = "CLEAR";
        turbTag.style.color = "#10b981";
        turbDesc.textContent = "Clear water (Optimal for fish health)";
    } else if (data.turbidity <= 50) {
        turbTag.textContent = "MODERATE";
        turbTag.style.color = "#38bdf8";
        turbDesc.textContent = "Moderate plankton density (Acceptable)";
    } else if (data.turbidity <= 100) {
        turbTag.textContent = "TURBID";
        turbTag.style.color = "#f59e0b";
        turbDesc.textContent = "Elevated turbidity (Monitor algae bloom)";
    } else {
        turbTag.textContent = "HAZARD";
        turbTag.style.color = "#ef4444";
        turbDesc.textContent = "Severe siltation / murky water";
    }

    // 5. System & Buoy Health Diagnostics
    const healthEl = document.getElementById("nodeHealthValue");
    if (diag && healthEl) {
        healthEl.textContent = diag.connectivity;
        healthEl.style.color = diag.connectivity === "ONLINE" ? "#10b981" : "#f59e0b";
    }

    const batPct = diag ? diag.battery_pct : Math.max(0, Math.min(100, Math.round(((data.battery_voltage - 3.0) / 1.2) * 100)));
    document.getElementById("batValue").textContent = `${data.battery_voltage.toFixed(2)} V (${batPct}%)`;

    const rfLabel = diag ? ` (${diag.rf_quality})` : "";
    document.getElementById("rssiValue").textContent = `${data.rssi} dBm${rfLabel}`;
    document.getElementById("snrValue").textContent = `${data.snr.toFixed(1)} dB`;
    document.getElementById("lastTxValue").textContent = data.timestamp ? (data.timestamp.split(" ")[1] || data.timestamp) : "Just now";
}

function dismissAlert() {
    document.getElementById("hypoxiaAlertBanner").style.display = "none";
}

// Auto-refresh & Pond Selector Binding
window.addEventListener("DOMContentLoaded", () => {
    initChart();
    const select = document.getElementById("nodeSelect");
    if (select) {
        select.addEventListener("change", (e) => {
            activeNodeId = parseInt(e.target.value, 10) || 1;
            fetchLatest();
            fetchHistory();
            fetchSummary();
            fetchAdvisory();
        });
    }

    fetchNodes();
    fetchLatest();
    fetchHistory();
    fetchSummary();
    fetchAdvisory();
    setInterval(fetchLatest, 3000);
    setInterval(fetchAdvisory, 5000);
    setInterval(fetchHistory, 15000);
    setInterval(fetchSummary, 15000);
    setInterval(fetchNodes, 30000);
});

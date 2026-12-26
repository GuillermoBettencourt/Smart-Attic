const REFRESH_MS = 5000;

const updateTemperature = createMetricCard("#temperature", {
  title: "Temperature", key: "temperature", unit: "°C", domain: [0, 40],
});
const updateHumidity = createMetricCard("#humidity", {
  title: "Humidity", key: "humidity", unit: "%", domain: [0, 100],
});

const updated = document.getElementById("updated");
const security = document.getElementById("security");
const securityLabel = document.getElementById("security-label");
let state = null;

function showSecurity(enabled) {
  security.checked = enabled;
  security.disabled = false;
  securityLabel.textContent = enabled ? "Security on" : "Security off";
}

function render() {
  if (!state) return;
  updateTemperature(state.readings, state.limits.temperature, state.windowMinutes);
  updateHumidity(state.readings, state.limits.humidity, state.windowMinutes);
}

function renderCaptures(names) {
  document.getElementById("no-captures").hidden = names.length > 0;
  d3.select("#captures").selectAll("li").data(names, (d) => d).join((enter) => {
    const item = enter.append("li");
    // 2023-03-27_15-59-31.jpg -> 2023-03-27 15:59:31
    const label = (name) => {
      const [date, time] = name.replace(/\.\w+$/, "").split("_");
      return `${date} ${time.replaceAll("-", ":")}`;
    };
    item.append("img").attr("src", (d) => `/captures/${encodeURIComponent(d)}`)
      .attr("alt", (d) => `Motion capture from ${label(d)}`);
    item.append("span").text(label);
    return item;
  }).order();
}

function renderTable(readings) {
  d3.select("#rows").selectAll("tr").data([...readings].reverse()).join("tr")
    .selectAll("td")
    .data((d) => [d3.timeFormat("%H:%M:%S")(d.time), d.temperature, d.humidity])
    .join("td").text((d) => d);
}

async function refresh() {
  try {
    const response = await fetch("/api/state");
    if (!response.ok) throw new Error(response.status);
    state = await response.json();
    state.readings.forEach((r) => { r.time = new Date(r.time); });
    showSecurity(state.securityEnabled);
    render();
    renderCaptures(state.captures);
    renderTable(state.readings);
    updated.textContent = `Updated ${d3.timeFormat("%H:%M:%S")(new Date())}`;
  } catch {
    updated.textContent = "Can't reach the server. Retrying…";
  }
}

security.addEventListener("change", async () => {
  const wanted = security.checked;
  try {
    const response = await fetch("/api/security", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enabled: wanted }),
    });
    if (!response.ok) throw new Error(response.status);
    showSecurity(wanted);
  } catch {
    showSecurity(!wanted);
    updated.textContent = "Couldn't change security. Try again.";
  }
});

window.addEventListener("resize", render);
refresh();
setInterval(refresh, REFRESH_MS);

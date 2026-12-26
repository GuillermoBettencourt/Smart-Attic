// One card per metric: current value, status, and a line chart with its safe range.
function createMetricCard(selector, { title, key, unit, domain }) {
  const margin = { top: 12, right: 14, bottom: 24, left: 34 };
  const height = 220;
  const formatTime = d3.timeFormat("%H:%M");
  const formatValue = d3.format(".1f");

  const card = d3.select(selector);
  card.append("h2").text(title);
  const reading = card.append("p").attr("class", "reading");
  const value = reading.append("strong").text("–");
  reading.append("span").text(` ${unit}`);
  const status = card.append("p").attr("class", "status");

  const plot = card.append("div").attr("class", "plot");
  const svg = plot.append("svg").attr("height", height).attr("role", "img");
  const band = svg.append("rect").attr("class", "band");
  const yAxis = svg.append("g").attr("class", "axis");
  const xAxis = svg.append("g").attr("class", "axis");
  const path = svg.append("path").attr("class", "line");
  const hair = svg.append("line").attr("class", "hair").attr("visibility", "hidden");
  const dot = svg.append("circle").attr("class", "dot").attr("r", 5).attr("visibility", "hidden");
  const tip = plot.append("div").attr("class", "tip").attr("hidden", true);
  const tipValue = tip.append("strong");
  const tipTime = tip.append("span");

  let points = [], x, y, pointerX = null;

  function placeMarker() {
    if (!points.length) return;
    const hovering = pointerX !== null;
    const point = hovering
      ? points[d3.bisector((d) => d.time).center(points, x.invert(pointerX))]
      : points[points.length - 1];
    const cx = x(point.time);
    dot.attr("cx", cx).attr("cy", y(point[key])).attr("visibility", "visible");
    hair.attr("x1", cx).attr("x2", cx).attr("visibility", hovering ? "visible" : "hidden");
    tip.attr("hidden", hovering ? null : true);
    if (hovering) {
      tipValue.text(`${formatValue(point[key])} ${unit}`);
      tipTime.text(d3.timeFormat("%H:%M:%S")(point.time));
      const half = tip.node().offsetWidth / 2;
      const max = plot.node().clientWidth - half;
      tip.style("left", `${Math.min(Math.max(cx, half), max)}px`);
    }
  }

  svg.on("pointermove", (event) => { pointerX = d3.pointer(event)[0]; placeMarker(); })
     .on("pointerleave", () => { pointerX = null; placeMarker(); });

  return function update(readings, [low, high], windowMinutes) {
    points = readings;
    const latest = points[points.length - 1];
    const outside = latest && (latest[key] < low || latest[key] > high);
    value.text(latest ? formatValue(latest[key]) : "–");
    status
      .classed("bad", outside)
      .text(!latest ? "Waiting for the sensor"
        : outside ? `⚠ Outside the ${low}–${high} ${unit} range`
        : `✓ Within the ${low}–${high} ${unit} range`);

    const width = plot.node().clientWidth;
    const right = width - margin.right, bottom = height - margin.bottom;
    const now = new Date();
    svg.attr("width", width)
       .attr("aria-label", `${title}, last ${windowMinutes} minutes`);
    x = d3.scaleTime([d3.timeMinute.offset(now, -windowMinutes), now], [margin.left, right]);
    const extent = d3.extent(points, (d) => d[key]);
    y = d3.scaleLinear([
      Math.min(domain[0], extent[0] ?? domain[0]),
      Math.max(domain[1], extent[1] ?? domain[1]),
    ], [bottom, margin.top]).nice(5);

    band.attr("x", margin.left).attr("width", right - margin.left)
        .attr("y", y(high)).attr("height", y(low) - y(high));
    yAxis.attr("transform", `translate(${margin.left},0)`)
         .call(d3.axisLeft(y).ticks(5).tickSize(-(right - margin.left)));
    xAxis.attr("transform", `translate(0,${bottom})`)
         .call(d3.axisBottom(x).ticks(5).tickSize(0).tickPadding(8).tickFormat(formatTime));
    path.attr("d", d3.line((d) => x(d.time), (d) => y(d[key]))(points));
    hair.attr("y1", margin.top).attr("y2", bottom);
    placeMarker();
  };
}

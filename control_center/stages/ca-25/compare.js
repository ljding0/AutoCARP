// Use the embedded subset of the public CSV so the comparison works offline.
const charts = document.querySelectorAll(".chart");
const selector = document.querySelector("#metrics");
const explanation = document.querySelector("#explanation");
const captions = {
  first: "Reported input tokens on the first request, including instructions and tools. Each model uses its own tokenizer.",
  total: "Reported input plus output tokens across the attempt. Stripes mark unknown totals when usage was incomplete.",
  time: "Seconds until exit or timeout. Each attempt had a 300-second limit. A timeout can include a small delay before termination.",
  tools: "All observed tool calls, including reads, shell commands, unsuccessful calls and AutoCARP calls.",
  bytes: "Bytes used to describe the available tools on the first request. This excludes instructions and messages."
};
const format = (n, metric) => metric === "time" ? n.toFixed(2) + " s" : n.toLocaleString("en-US");

function render(metric) {
  for (const button of selector.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.dataset.metric === metric));
  }
  const values = [...document.querySelectorAll(".bar")].map(row => Number(row.dataset[metric]));
  const maximum = Math.max(1, ...values);
  explanation.textContent = captions[metric] + " All four panels use the same scale.";
  for (const chart of charts) {
    const arms = {};
    for (const row of chart.querySelectorAll(".bar")) {
      const missing = row.dataset[metric] === "";
      const value = missing ? null : Number(row.dataset[metric]);
      arms[row.dataset.arm] = value;
      row.classList.toggle("missing", missing);
      row.querySelector(".fill").style.width = (missing ? 0 : 100 * value / maximum) + "%";
      row.querySelector("strong").textContent = missing ? "Unknown" : format(value, metric);
    }
    const note = chart.querySelector("small");
    if (["time", "tools"].includes(metric) && chart.dataset.allFinished !== "true") {
      note.textContent = "A timeout limits comparisons. Values include unfinished attempts.";
    } else if (Object.values(arms).some(x => x === null)) {
      note.textContent = "Incomplete data prevent a three-way comparison.";
    } else {
      const change = other => {
        const delta = arms.lightweight - other;
        if (!delta) return "equal";
        return (delta > 0 ? "+" : "−") + format(Math.abs(delta), metric);
      };
      note.textContent = "Lightweight vs native " + change(arms.native) + " · vs full " + change(arms.autocarp);
    }
  }
}
selector.addEventListener("click", event => {
  const button = event.target.closest("button[data-metric]");
  if (button) render(button.dataset.metric);
});
render("first");
selector.hidden = false;

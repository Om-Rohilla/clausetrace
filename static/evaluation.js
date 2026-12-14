"use strict";
const $ = (id) => document.getElementById(id);
const node = (tag, value) => {
  const n = document.createElement(tag);
  n.textContent = value;
  return n;
};
const pct = (n) => (100 * n).toFixed(2) + "%";
const ms = (n) => Math.round(n).toLocaleString("en-US") + " ms";
async function load() {
  const response = await fetch("/evaluation.json");
  const { scores, counts } = await response.json();
  const { dense, graph, paired, ingestion } = scores;
  if (!scores.complete) throw Error();
  for (const [name, m] of [
    ["Dense retrieval", dense],
    ["Dense + graph", graph],
  ]) {
    const r = node("div", ""),
      bar = node("progress", "");
    bar.max = 1;
    bar.value = m.accuracy;
    bar.setAttribute("aria-label", name + " accuracy");
    r.append(node("span", name), bar, node("b", pct(m.accuracy)));
    $("chart").append(r);
  }
  const delta = Math.round((paired.delta_pp * graph.n) / 100);
  $("gain").textContent =
    delta +
    " more correct answers with graph expansion (+" +
    paired.delta_pp.toFixed(3) +
    " percentage points). The 95% interval runs from 0.00 to " +
    paired.ci_pp[1].toFixed(2) +
    " points and includes zero.";
  for (const [key, name] of [
    ["wins", "Wins"],
    ["losses", "Losses"],
    ["ties", "Ties"],
  ]) {
    const item = node("div", "");
    item.append(
      node("strong", paired[key].toLocaleString("en-US")),
      node("span", name),
    );
    $("outcomes").append(item);
  }
  $("scope").textContent =
    "Traversal changed " +
    counts.changed_passages +
    " passage sets. It recovered " +
    counts.recovered_gold_indices +
    " gold span indices and displaced " +
    counts.displaced_gold_indices +
    ". The model cited a slightly smaller share of the evidence.";
  for (const [name, get] of [
    ["Correct predictions", (m) => Math.round(m.accuracy * m.n) + " / " + m.n],
    ["Macro F1", (m) => m.macro_f1.toFixed(4)],
    ["Retrieved evidence recall", (m) => pct(m.recall)],
    ["Cited evidence recall", (m) => pct(m.citation_recall)],
    ["Rejected for party ambiguity", (m) => m.errors["ambiguous party"] || 0],
    ["Mean latency", (m) => ms(m.mean_ms)],
    ["Median latency", (m) => ms(m.percentiles[0])],
    ["95th percentile latency", (m) => ms(m.percentiles[1])],
    [
      "Indexing per claim",
      (m) =>
        ms(
          (ingestion.embedding_ms + (m === graph ? ingestion.graph_ms : 0)) /
            m.n,
        ),
    ],
    ["Local API fees", () => "$0"],
  ]) {
    const tr = node("tr", "");
    tr.append(node("th", name), node("td", get(dense)), node("td", get(graph)));
    $("metrics").append(tr);
  }
  $("loading").hidden = true;
  $("content").hidden = false;
}
load().catch(() => {
  $("loading").textContent =
    "Could not load the results. Refresh this page or open the full report.";
});

async function development() {
  const response = await fetch("/development.json");
  if (!response.ok) return;
  const data = await response.json();
  if (
    data.split !== "dev" ||
    data.agreements !== 8 ||
    data.readers.length !== 2
  )
    return;
  for (const r of data.readers) {
    const row = node("tr", "");
    const name = node(
      "th",
      r.model.replace("qwen", "Qwen ").replace(":", " ").replace("b", "B"),
    );
    name.scope = "row";
    row.append(name);
    for (const m of [r.dense, r.graph]) {
      const cell = node("td", pct(m.accuracy));
      cell.append(node("small", Math.round(m.accuracy * m.n) + " / " + m.n));
      row.append(cell);
    }
    $("devRows").append(row);
  }
  const [first, next] = data.readers;
  const delta = Math.round(
    (next.graph.accuracy - first.graph.accuracy) * next.graph.n,
  );
  const graphDelta = Math.round(
    (next.graph.accuracy - next.dense.accuracy) * next.graph.n,
  );
  $("devScope").textContent =
    "Changing the reader with graph retrieval gave " +
    Math.abs(delta) +
    (delta >= 0 ? " more" : " fewer") +
    " correct answers. " +
    (graphDelta
      ? "With the 9B reader, adding graph links gave " +
        Math.abs(graphDelta) +
        (graphDelta > 0 ? " more" : " fewer") +
        " correct " +
        (Math.abs(graphDelta) === 1 ? "answer." : "answers.")
      : "With the 9B reader, both retrieval methods got the same number right.");
  $("study").hidden = false;
}
development().catch(() => {
  $("study").hidden = true;
});

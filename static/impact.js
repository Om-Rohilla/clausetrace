"use strict";
// Immutable source snapshots stay separate from both the editable copy and the reading view.
const sourceSlice = (text, span) =>
  Array.from(text).slice(span.start, span.end).join("");
const sectionAt = (snap, n) => snap.sections.find((s) => s.number === n);
function sectionText(text, snap, n) {
  const span = sectionAt(snap, n);
  return span ? sourceSlice(text, span) : "";
}
function sectionName(text, snap, n) {
  return reference.label(
    { section: n, text: sectionText(text, snap, n) },
    true,
  );
}
function quantity(n, word) {
  return n + " " + word + (n === 1 ? "" : "s");
}
function impactSummary(r) {
  const changes = [
    ["removed", r.removed],
    ["edited", r.edited],
    ["added", r.added],
  ].filter(([, ns]) => ns.length);
  return (
    (changes
      .map(
        ([label, ns]) =>
          (ns.length === 1 ? "Section " : "Sections ") +
          ns.join(", ") +
          " " +
          label,
      )
      .join(" · ") || "No numbered section text changed") +
    " · " +
    quantity(r.draft.issues.length, "unresolved reference")
  );
}
let impactJob;
$("impact").addEventListener("close", () => {
  if (!$("impact").open) impactJob = null;
});
$("previewImpact").onclick = () => {
  if (!$("field").reportValidity()) return;
  openImpact(rawField);
};
$("compareNote").onclick = () => {
  $("diff").close();
  $("toNote").click();
};
function openImpact(after) {
  const guided = after === undefined;
  const before = docs[doc].text;
  if (guided) after = before.replace(/\n\nSection 6\. Records\n[^\n]+/, "");
  if (!$("impact").open) $("impact").showModal();
  traceImpact({ before, after, guided, parent: doc, version: current.version });
}
function showSaved(report) {
  const d = docs[doc];
  const job = {
    report,
    before: docs[d.parent].text,
    after: d.text,
    readonly: true,
  };
  impactJob = job;
  $("impact").showModal();
  drawImpact(job);
}
async function traceImpact(job) {
  impactJob = job;
  const { before, after } = job;
  $("impactActions").replaceChildren();
  $("impactBody").replaceChildren(
    el("h3", "Checking both versions…"),
    el(
      "p",
      "SelfGraph extracts clause links. HydraDB returns the connections for each copy.",
    ),
  );
  $("impactState").textContent = "Tracing references";
  try {
    const response = await fetch("/api/impact", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ before, after }),
      signal: AbortSignal.timeout(45000),
    });
    const report = await response.json();
    if (impactJob !== job || !$("impact").open) return;
    if (!response.ok)
      throw new Error(report.detail || "Unable to check both versions.");
    const bytes = await crypto.subtle.digest(
      "SHA-256",
      new TextEncoder().encode(after),
    );
    const hash = Array.from(new Uint8Array(bytes), (b) =>
      b.toString(16).padStart(2, "0"),
    ).join("");
    if (impactJob !== job || !$("impact").open) return;
    if (
      report.original.version !== job.version ||
      report.draft.version !== hash
    )
      throw new Error("Version mismatch. Reopen the review.");
    job.report = report;
    drawImpact(job);
  } catch (error) {
    if (impactJob !== job || !$("impact").open) return;
    $("impactBody").replaceChildren(
      el("h3", "No impact report issued"),
      el(
        "p",
        error instanceof TypeError
          ? "Check your connection and retry."
          : error.message,
      ),
    );
    $("impactState").textContent = "Your original is unchanged.";
    $("impactActions").replaceChildren(
      button("Back", () => $("impact").close()),
      button("Retry trace", () => traceImpact(job), "primary"),
    );
  }
}
function compareRows(job) {
  const { original, draft, removed, edited, added } = job.report;
  const rows = new Map();
  for (const n of [...removed, ...edited, ...added])
    rows.set(n, {
      n,
      kind: removed.includes(n)
        ? "Removed"
        : added.includes(n)
          ? "Added"
          : "Edited",
    });
  for (const snap of [original, draft]) {
    for (const hit of snap.affected) {
      const n = hit.number;
      const row = rows.get(n) || { n, kind: "Connected" };
      if (!row.path || row.path.length > hit.path.length) {
        row.path = hit.path.map((i) => snap.links[i]);
        row.snap = snap;
        row.kind = row.path.length === 1 ? "Direct link" : "Indirect link";
      }
      rows.set(n, row);
    }
  }
  for (const issue of draft.issues) {
    const row = rows.get(issue.section) || { n: issue.section };
    (row.issues ??= []).push(issue);
    row.kind = "Missing target";
    rows.set(issue.section, row);
  }
  return [...rows.values()];
}
function draftQuote(job, row) {
  const { draft } = job.report;
  const span = sectionAt(draft, row.n);
  const box = el("blockquote");
  let offset = span.start;
  const chars = Array.from(job.after);
  for (const issue of row.issues) {
    box.append(
      reference.spell(chars.slice(offset, issue.start).join("")),
      el("mark", reference.spell(sourceSlice(job.after, issue))),
    );
    offset = issue.end;
  }
  box.append(reference.spell(chars.slice(offset, span.end).join("")));
  return box;
}
function inspectImpact(job, row) {
  const { before, after, report } = job,
    { original, draft } = report;
  const out = $("impactDetail"),
    n = row.n;
  const a = sectionText(before, original, n),
    b = sectionText(after, draft, n);
  out.replaceChildren(
    el("h3", sectionName(a ? before : after, a ? original : draft, n)),
  );
  if (row.issues) {
    out.append(
      el(
        "p",
        "This wording still points to " +
          [...new Set(row.issues.map((i) => "Section " + i.target))].join(
            ", ",
          ) +
          ". The draft has no matching section.",
        "Contradiction",
      ),
      draftQuote(job, row),
    );
  } else if (a !== b) {
    for (const [name, value] of [
      ["Original", a],
      ["Proposed copy", b],
    ]) {
      const label = el("strong", name);
      out.append(label);
      if (value) out.append(el("blockquote", reference.spell(value)));
      else
        out.append(
          el(
            "p",
            a
              ? "Section removed from this copy."
              : "No matching section in the original.",
          ),
        );
    }
  } else {
    out.append(
      el(
        "p",
        "The wording is unchanged. Check whether its scope still makes sense after this edit.",
      ),
      el("blockquote", reference.spell(a)),
    );
  }
  if (row.path) {
    out.append(
      el(
        "strong",
        row.snap === original
          ? "Original links in HydraDB"
          : "Draft links in HydraDB",
      ),
    );
    for (const e of row.path) {
      const edge = el("div", null, "edge");
      edge.append(
        el("span", "Section " + e.source),
        el("b", e.kind + " →"),
        el("span", "Section " + e.target),
      );
      out.append(edge);
    }
    if (row.path.length > 1)
      out.append(
        el(
          "small",
          "These clauses share a link. Ask counsel whether the edit affects this duty.",
        ),
      );
  }
  const exact = el("details");
  exact.append(el("summary", "Original wording and source ranges"));
  for (const [snap, text, name] of [
    [original, before, "Original"],
    [draft, after, "Draft"],
  ]) {
    const loc = sectionAt(snap, n);
    if (loc)
      exact.append(
        el(
          "small",
          name +
            " · " +
            loc.start +
            "–" +
            loc.end +
            " · " +
            snap.version.slice(0, 10),
        ),
        el("blockquote", sourceSlice(text, loc)),
      );
  }
  out.append(exact);
  out.scrollTop = 0;
}
function drawImpact(job) {
  const { report: r, before, after } = job;
  const rows = compareRows(job),
    issues = r.draft.issues.length;
  const content = $("impactBody");
  const title = issues
    ? quantity(issues, "reference") +
      (issues === 1 ? " points" : " point") +
      " to missing wording"
    : job.fixed
      ? "Both references have been removed"
      : "Review the proposed changes";
  const heading = el("h2", title);
  const desc =
    job.guided && !job.fixed
      ? "Removing Section 6 leaves the deletion rule and the continuing duty pointing to a section that no longer exists."
      : job.fixed
        ? "The deletion rule now has no records exception. Check the revised scope of the continuing duty before accepting this copy."
        : "Select a section to compare its wording and inspect the links.";
  content.replaceChildren(heading, el("p", desc));
  const panes = el("div", null, "impactGrid"),
    list = el("div", null, "impactList"),
    detail = el("div");
  detail.id = "impactDetail";
  detail.setAttribute("aria-live", "polite");
  if (rows.length) {
    panes.append(list, detail);
    content.append(panes);
    let initial;
    const focus =
      rows.find((x) => x.issues) ||
      rows.find((x) => x.kind === "Edited") ||
      rows[0];
    for (const row of rows) {
      const old = sectionAt(r.original, row.n);
      const b = button(
        "",
        () => {
          for (const item of list.querySelectorAll("button"))
            item.setAttribute("aria-pressed", item === b);
          inspectImpact(job, row);
        },
        "impactRow",
      );
      b.dataset.section = row.n;
      const caption = el("span");
      caption.append(
        el(
          "strong",
          sectionName(old ? before : after, old ? r.original : r.draft, row.n),
        ),
        el(
          "small",
          row.kind +
            (row.path?.length > 1 ? " · " + row.path.length + " hops" : ""),
        ),
      );
      b.append(
        icon(row.issues ? "alert" : row.path ? "trace" : "git-diff"),
        caption,
        icon("caret-right"),
      );
      if (row.issues) b.classList.add("broken");
      list.append(b);
      if (row === focus) initial = b;
    }
    initial.click();
  } else
    content.append(
      el("p", "No numbered section changes or missing targets detected."),
    );
  const proof = el("details", null, "impactProof");
  proof.append(
    el("summary", "How HydraDB traced this edit"),
    el(
      "p",
      "SelfGraph extracted links separately for each version. We queried HydraDB for each graph, then followed stored links in both directions. The arrows show the original direction. We checked numbered references against the draft separately.",
    ),
  );
  proof.append(
    el("strong", "SelfGraph · ClauseExtractor"),
    el("pre", "await graph.insert.text(text, source_id=digest(text))"),
    el("strong", "HydraDB · query for each version"),
    el("pre", r.query),
  );
  for (const [name, snap] of [
    ["Original", r.original],
    ["Draft", r.draft],
  ]) {
    proof.append(
      el(
        "strong",
        name +
          " · " +
          snap.version.slice(0, 12) +
          " · " +
          quantity(snap.links.length, "cross-section link"),
      ),
    );
    for (const e of snap.links)
      proof.append(
        el(
          "div",
          "Section " +
            e.source +
            " → " +
            e.kind +
            " → Section " +
            e.target +
            " · " +
            e.method +
            " · " +
            e.start +
            "–" +
            e.end,
        ),
      );
  }
  proof.append(
    el(
      "small",
      "Run " +
        r.run +
        " · Matches sections by number. Renumbering, implicit duties and unnumbered text require manual review.",
    ),
  );
  content.append(proof);
  if (r.original.unnumbered || r.draft.unnumbered)
    content.append(
      el("p", "Unnumbered passages were excluded. Review them separately."),
    );
  for (const warning of new Set(
    r.draft.warnings.filter((w) => !w.startsWith("Unresolved ")),
  ))
    content.append(el("p", reference.spell(warning)));
  $("impactState").textContent =
    "HydraDB · " +
    quantity(r.original.links.length, "link") +
    " before · " +
    r.draft.links.length +
    " after";
  const actions = $("impactActions");
  actions.replaceChildren();
  if (job.readonly)
    actions.append(button("Done", () => $("impact").close(), "primary"));
  else if (job.guided && !job.fixed && issues) {
    actions.append(
      button("Edit manually", () => {
        $("impact").close();
        edit("edit");
        $("field").value = rawField = after;
        showLength();
      }),
      button(
        "Preview reference edits",
        () =>
          traceImpact({
            ...job,
            after: after
              .replace(", subject to Section 6", "")
              .replace("for any copy kept under Section 6 ", ""),
            fixed: true,
          }),
        "primary",
      ),
    );
  } else {
    actions.append(
      job.fixed
        ? button("Back to removal", () => openImpact())
        : button("Back to draft", () => $("impact").close()),
      button("Run check on copy", () => applyDraft(job), "primary"),
    );
  }
  $("impact").scrollTop = 0;
}
function applyDraft(job) {
  if (
    doc !== job.parent ||
    current?.version !== job.version ||
    job !== impactJob
  )
    return;
  $("impact").close();
  if ($("editor").open) $("editor").close();
  doc =
    docs.push({
      name: "Revision " + (docs.length - 1),
      text: job.after,
      parent: job.parent,
      impact: job.report,
    }) - 1;
  run();
}
function impactNote(r, d) {
  const parts = [
    "## Change impact",
    impactSummary(r),
    "Original SHA-256 " + r.original.version,
    "HydraDB comparison " + r.run,
    "Trace includes detected numbered links only. Verify numbering, wording and scope with counsel.",
  ];
  for (const [snap, name, text] of [
    [r.original, "Original", docs[d.parent].text],
    [r.draft, "Draft", d.text],
  ]) {
    parts.push("### " + name + " links");
    for (const e of snap.links)
      parts.push(
        "Section " +
          e.source +
          " → " +
          md(e.kind) +
          " → Section " +
          e.target +
          " · " +
          e.start +
          "–" +
          e.end +
          " · " +
          md(e.method) +
          " · " +
          md(sourceSlice(text, e)),
      );
    for (const issue of snap.issues)
      parts.push(
        "Missing target · Section " +
          issue.section +
          " refers to Section " +
          issue.target +
          " · " +
          issue.start +
          "–" +
          issue.end,
      );
  }
  for (const n of [...r.removed, ...r.edited, ...r.added]) {
    parts.push("### Section " + n);
    for (const [snap, name, text] of [
      [r.original, "Original", docs[d.parent].text],
      [r.draft, "Draft", d.text],
    ]) {
      const loc = sectionAt(snap, n);
      if (loc)
        parts.push(
          name + " · " + loc.start + "–" + loc.end,
          "> " + md(sourceSlice(text, loc)),
        );
    }
  }
  return parts.join("\n\n");
}

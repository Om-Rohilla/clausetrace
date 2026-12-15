"use strict";
const $ = (id) => document.getElementById(id);
const el = (tag, value, cls) => {
  const node = document.createElement(tag);
  if (value != null) node.textContent = value;
  if (cls) node.className = cls;
  return node;
};
const button = (value, fn, cls) => {
  const b = el("button", value, cls);
  b.onclick = fn;
  return b;
};

const labels = {
  Entailment: "Supported",
  Contradiction: "Contradicted",
  NotMentioned: "No decisive language found",
};
let docs = [],
  checks = [],
  doc = 0,
  check = 0,
  current,
  generation = 0,
  mode,
  toast;
const states = new Map();
const key = () => doc + "-" + check;
function notify(msg) {
  $("toast").textContent = msg;
  clearTimeout(toast);
  toast = setTimeout(() => ($("toast").textContent = ""), 3500);
}

const phone = () => matchMedia("(max-width: 850px)").matches;
const questions = [
  "Can we promise to delete every copy?",
  "Can we keep an archival copy?",
  "Can we share information with outside advisers?",
  "Does confidentiality continue after the deal ends?",
  "Do we owe a deletion certificate?",
];
let view = "linked",
  lastQuote,
  activeId;
const anchor = (u) => reference.label(u) + " · " + u.start + "–" + u.end;
function menu() {
  $("paste").disabled = $("custom").disabled = false;
  $("case").replaceChildren(
    ...docs.map((d, i) => new Option(d.name, i, false, i === doc)),
  );
  $("kind").textContent = doc < 2 ? "Sample NDA" : "Session copy";
  $("compact").replaceChildren(
    ...checks.map(([name], i) => new Option(name, i, false, i === check)),
  );
  $("position").textContent = check < 5 ? check + 1 + " of 5" : "Custom";
  progress();
}
function showPane(show) {
  document.body.classList.toggle("reading", show);
  $("showResult").setAttribute("aria-pressed", !show);
  $("showSource").setAttribute("aria-pressed", show);
}
$("showResult").onclick = () => showPane(false);
$("showSource").onclick = () => showPane(true);
for (const [id, delta] of [
  ["before", -1],
  ["after", 1],
])
  $(id).onclick = () => {
    if (!checks.length) return;
    check = (check + delta + checks.length) % checks.length;
    run();
  };
function source(d, r) {
  clearMatches();
  const reader = $("reader"),
    chars = Array.from(d.text),
    original = view === "original";
  const selected = new Set([
    ...r.evidence,
    ...r.supplement,
    ...(r.wider?.evidence || []),
    activeId,
  ]);
  const linked = view === "linked";
  for (const id of ["linked", "full", "original"])
    $(id).setAttribute("aria-pressed", view === id);
  reader.setAttribute(
    "aria-label",
    original
      ? "Original wording"
      : linked
        ? "Linked sections, reading copy"
        : "Full agreement, reading copy",
  );
  reader.replaceChildren();
  let end = 0;
  if (!original) {
    const title = el("div", d.name, "paperTitle");
    title.append(
      el(
        "small",
        linked
          ? "Linked sections · Reading copy"
          : "Full agreement · Reading copy",
      ),
    );
    reader.append(title);
  }
  for (const u of r.units) {
    if (linked && !selected.has(u.id)) continue;
    if (!linked)
      reader.append(
        original
          ? chars.slice(end, u.start).join("")
          : reference.spell(chars.slice(end, u.start).join("")),
      );
    const line = el("span");
    line.id = u.id;
    const match = reference.parts(u);
    if (original) line.textContent = u.text;
    else {
      if (match || linked) line.append(el("b", reference.label(u, true)));
      line.append(
        el(
          "span",
          reference.spell(u.text.slice(match?.[0].length || 0)),
          "bodyText",
        ),
      );
    }
    if (linked) line.className = "passage";
    reader.append(line);
    end = u.end;
  }
  if (!linked)
    reader.append(
      original
        ? chars.slice(end).join("")
        : reference.spell(chars.slice(end).join("")),
    );
  reader.scrollTop = 0;
}
function changeView(next) {
  if (!current) return;
  view = next;
  if (!$("searchbar").hidden) $("clear").click();
  source(docs[doc], current);
  if (activeId) jump(activeId, false);
}
for (const id of ["linked", "full", "original"])
  $(id).onclick = () =>
    changeView(id === "original" && view === id ? "full" : id);
function jump(id, move = true) {
  if (move) {
    lastQuote = document.activeElement;
    if (!$("searchbar").hidden) $("clear").click();
    showPane(true);
  }
  activeId = id;
  if (!$(id)) source(docs[doc], current);
  document
    .querySelectorAll(".selected,.quote.active")
    .forEach((n) => n.classList.remove("selected", "active"));
  const target = $(id),
    reader = $("reader"),
    u = current.by[id];
  target.classList.add("selected");
  for (const n of document.querySelectorAll(".quote"))
    n.classList.toggle("active", n.dataset.source === id);
  $("anchor").textContent =
    anchor(u) + " · SHA-256 " + current.version.slice(0, 10);
  if (move && phone()) $("back").focus({ preventScroll: true });
  if (move)
    $("announcement").textContent =
      "Selected " + anchor(u) + ". " + reference.spell(u.text);
  reader.scrollTop +=
    target.getBoundingClientRect().top -
    reader.getBoundingClientRect().top -
    reader.clientHeight * 0.31;
}
function quote(u, type, limit = false) {
  const b = button("", () => jump(u.id), "quote" + (limit ? " limit" : ""));
  b.dataset.source = u.id;
  b.append(
    el("strong", reference.label(u, true)),
    el("span", type),
    icon("caret-right"),
  );
  b.title = "Open source · " + anchor(u);
  b.setAttribute("aria-controls", "reader");
  return b;
}

function prepare(r, claim) {
  r.by = Object.fromEntries(r.units.map((u) => [u.id, u]));
  const exception = r.paths.find(
    (p) =>
      p.kind === "EXCEPTION_TO" &&
      [p.src, p.dst].some((i) => r.cite.includes(i)),
  );
  const abs =
    /\b(every|all|without exception)\b/i.test(claim) &&
    /\b(erase|delete|destroy|return)\b/i.test(claim);
  const limited = abs && exception;
  const concern =
    abs &&
    ((limited && r.label === "Entailment") ||
      (r.label === "Contradiction" &&
        !limited &&
        r.cite.some((i) =>
          /\b(delete|destroy|erase)\b.*\b(every|all)\b/i.test(r.by[i].text),
        )));
  if (concern)
    r.warnings.push(
      "The classification conflicts with the retrieved language. Ask counsel to resolve it.",
    );
  r.status = r.warnings.length || r.error ? "Needs review" : labels[r.label];
  r.unclear = r.status === "Needs review" || r.label === "NotMentioned";
  r.claim = claim;
  r.limiting = limited?.src;
  r.supplement = limited ? [...new Set(r.related.map((p) => p.src))] : [];
  r.evidence = limited
    ? [limited.dst, limited.src]
    : r.unclear
      ? r.ids
      : r.cite;
  const permission =
    limited &&
    r.by[limited.src].text.match(
      /\bmay (?:retain|keep|maintain|preserve) [^.;\n]{3,115}?(?= as an exception to|\.|;|$)/i,
    );
  r.reason =
    r.warnings[0] ||
    (r.error
      ? "The model returned an unverified result. Check the passages before relying on it."
      : r.label === "NotMentioned"
        ? "The passages inspected do not settle this claim. Silence does not grant permission."
        : limited
          ? permission && /recipient may/i.test(r.by[limited.src].text)
            ? "The recipient " + permission[0] + "."
            : "A promise to delete every copy would overlook the retention exception."
          : r.label === "Entailment"
            ? "The cited wording supports this claim within the conditions stated below."
            : "The cited wording conflicts with the claim as written.");
  if (limited && r.status === "Contradicted")
    r.reason = "The wording allows an exception. " + r.reason;
  r.reason = reference.spell(r.reason);
  r.note = limited
    ? "Can we promise deletion except for the copy allowed by " +
      reference.label(r.by[limited.src]) +
      "? Please confirm the permitted purpose and the duties that continue for that copy."
    : "Does the agreement establish the following claim, and what qualifications should we include?\n\n" +
      reference.spell(claim);
  const rule = limited && r.by[limited.dst],
    exceptionUnit = limited && r.by[limited.src];
  r.northstar = !!(
    limited &&
    r.status === "Contradicted" &&
    r.version ===
      "7cdfe8534367068f171b9ef215e32af7ea08df8b23ca3978b2adae403356daa0" &&
    claim === checks[0][1] &&
    rule.section === "2" &&
    exceptionUnit.section === "6" &&
    [rule, exceptionUnit].every((u) => r.cite.includes(u.id)) &&
    r.related.some(
      (p) =>
        p.kind === "SURVIVES" &&
        p.dst === limited.src &&
        r.by[p.src].section === "7",
    )
  );
  if (r.northstar)
    r.reason =
      "The NDA allows an exception. Finch may keep one encrypted archival copy for statutory recordkeeping. It must stay confidential.";
  r.evidence = [...new Set([...r.evidence, ...r.cite])].sort(
    (a, b) => r.by[a].start - r.by[b].start,
  );
  r.flag = false;
  return r;
}
function inspect(r) {
  const panel = el("details");
  const summary = el("summary", "Compare passages");
  summary.prepend(icon("trace"));
  summary.append(el("span", r.added.length + " added by graph"), icon("down"));
  panel.append(summary);
  panel.append(
    el(
      "p",
      "Both lists start with the same similarity search. SelfGraph extracts links from the agreement. HydraDB follows them before the model reads the second list. Select a passage to see the source.",
    ),
  );
  const groups = el("div", null, "groups");
  panel.append(groups);
  for (const [name, ids] of [
    ["Similarity only", r.seeds],
    ["With HydraDB", r.ids],
  ]) {
    const box = el("div");
    groups.append(box);
    box.append(el("h4", name));
    for (const i of ids) {
      const item = button(
        "",
        () => jump(i),
        r.added.includes(i)
          ? "added"
          : r.displaced.includes(i)
            ? "displaced"
            : "",
      );
      item.append(
        el(
          "strong",
          (r.added.includes(i)
            ? "Added · "
            : r.displaced.includes(i)
              ? "Replaced · "
              : "Retained · ") + anchor(r.by[i]),
        ),
        el("span", reference.spell(r.by[i].text)),
      );
      box.append(item);
    }
  }
  panel.append(
    el(
      "p",
      r.paths.length
        ? "Verified links · source → target"
        : "No verified link between these passages.",
    ),
  );
  for (const p of [...r.paths, ...r.related]) {
    const line = el("div");
    line.className = "relation";
    line.append(
      button(anchor(r.by[p.src]), () => jump(p.src)),
      el("small", p.kind + " → " + p.method + " · " + p.start + "–" + p.end),
      button(anchor(r.by[p.dst]), () => jump(p.dst)),
    );
    panel.append(line);
  }
  panel.append(
    el(
      "small",
      (r.model ? r.model + " · " : "") +
        "Model citations · " +
        (r.cite.map((i) => reference.label(r.by[i])).join(", ") || "none") +
        " · " +
        r.ms +
        " ms · " +
        r.run,
    ),
  );
  panel.append(
    el(
      "p",
      "Reviewer follow-ups outside the model input · " +
        (r.related.map((p) => reference.label(r.by[p.src])).join(", ") ||
          "none") +
        ". This compares two reading lists. Only the graph-assisted list was assessed.",
    ),
  );
  return panel;
}

function graphChange(r) {
  const box = el("div", null, "graphChange");
  const found =
    r.northstar &&
    r.paths.some(
      (p) =>
        p.kind === "EXCEPTION_TO" &&
        p.src === r.limiting &&
        r.added.includes(p.src) &&
        r.seeds.includes(p.dst) &&
        r.by[p.dst].text.includes("Section 6"),
    );
  const text = found
    ? "The first search missed Section 6. ClauseTrace found it by following a reference in Section 2."
    : r.added.length
      ? "Following links added " +
        r.added.map((id) => reference.label(r.by[id])).join(", ") +
        " to the model’s reading list."
      : "Following links added no new passages for this check.";
  box.append(
    el("h3", found ? "How we found the exception" : "How we found the wording"),
    el("p", text),
  );
  return box;
}

function additionalReview(r) {
  const box = el("section", null, "wider");
  box.setAttribute("aria-label", "Wider check");
  if (r.wider) {
    const w = r.wider;
    box.tabIndex = -1;
    box.append(
      el(
        "h3",
        "Wider check · " + w.ids.length + " of " + w.units.length + " passages",
      ),
      el(
        "p",
        "First check — " + r.firstStatus + ". Wider check — " + w.status + ".",
      ),
      el("p", w.reason, "hint"),
    );
    for (const id of w.evidence) {
      box.append(
        quote(
          w.by[id],
          w.unclear
            ? "Candidate"
            : w.cite.includes(id)
              ? "Model citation"
              : "Linked clause",
        ),
      );
    }
    box.append(inspect(w));
    return box;
  }
  const more = button(
    "Check more passages",
    async () => {
      const token = generation;
      const keepFocus = () =>
        document.activeElement === more ||
        document.activeElement === document.body;
      more.disabled = true;
      more.textContent = "Reading more passages…";
      box.querySelector("[role=status]")?.remove();
      const message = el("span");
      message.setAttribute("role", "status");
      box.append(message);
      try {
        const w = await evaluateClaim(docs[doc], r.claim, true);
        if (token !== generation || current !== r) return;
        if (
          r.version !== w.version ||
          r.model !== w.model ||
          w.passage_limit !== 12
        )
          throw new Error(
            "The source or model changed. Refresh before comparing.",
          );
        if (w.ids.length <= r.ids.length)
          throw new Error(
            "No extra passages fit the text limit. Read the original wording.",
          );
        r.wider = w;
        r.firstStatus = r.status;
        if (r.firstStatus !== w.status) {
          r.firstReason = r.reason;
          r.reason =
            "The two checks disagree. Compare the original wording with the wider check before replying.";
          r.status = "Needs review";
          r.unclear = true;
        }
        const focus = keepFocus();
        const scroll = $("findings").scrollTop;
        if (!$("searchbar").hidden) $("clear").click();
        render(r);
        $("findings").scrollTop = scroll;
        const target = $("result").querySelector(".wider");
        if (focus) {
          target.focus({ preventScroll: true });
          target.scrollIntoView({ block: "nearest" });
        }
        $("announcement").textContent =
          "Wider check complete. " +
          w.ids.length +
          " passages read. " +
          r.status +
          ".";
      } catch (err) {
        more.disabled = false;
        more.textContent = "Retry wider check";
        message.textContent =
          err instanceof TypeError ? "Check your connection." : err.message;
        if (keepFocus() && token === generation) more.focus();
      }
    },
    "link",
  );
  box.append(
    more,
    el("small", "Read up to 12 passages and compare both findings."),
  );
  return box;
}
function render(r) {
  current = r;
  const d = docs[doc],
    out = $("result");

  activeId = r.limiting || r.evidence[0];
  source(d, r);
  const label = el("div", r.status, "status " + (r.unclear ? "" : r.label));
  label.prepend(
    icon(r.unclear ? "help" : r.label === "Entailment" ? "check" : "alert"),
  );
  const line = el("div", null, "row verdict");
  const wording = el("p", r.claim, "claim");
  const question = el(
    "h1",
    questions[check] || r.claim,
    "question" + (check > 4 ? " claim" : ""),
  );
  const see = button("View exact claim", () => {
    wording.hidden = !wording.hidden;
    see.textContent = wording.hidden ? "View exact claim" : "Hide exact claim";
    see.setAttribute("aria-expanded", !wording.hidden);
  });
  see.setAttribute("aria-expanded", "false");
  wording.hidden = true;
  const flag = button("", () => {
    $("flag").checked = !r.flag;
    $("flag").dispatchEvent(new Event("change"));
  });
  flag.id = "quickFlag";
  line.append(label);
  if (check < 5) line.append(see);
  line.append(flag);
  $("reviewAll").disabled = false;
  $("announcement").textContent =
    checks[check][0] + ". " + r.status + ". " + r.reason;
  out.replaceChildren(question, el("p", r.reason, "reason"), line);
  if (check < 5) out.append(wording);
  if (r.warnings.length > 1)
    out.append(el("small", reference.spell(r.warnings.slice(1).join(" "))));
  const block = el("section");
  block.id = "evidence";
  const head = el("div", null, "row");
  head.append(
    el("h3", r.unclear ? "Inconclusive passages" : "Sources"),
    el("small", r.ids.length + " of " + r.units.length + " passages read"),
  );
  block.append(head);
  for (const id of r.evidence) {
    block.append(
      quote(
        r.by[id],
        r.unclear ? "Candidate" : r.cite.includes(id) ? "Cited" : "Linked",
        id === r.limiting,
      ),
    );
  }
  for (const id of r.supplement)
    block.append(quote(r.by[id], "Reviewer follow-up"));
  out.append(block, graphChange(r), inspect(r));
  if (doc === 0 && r.northstar && !r.unclear) {
    const launch = button("", () => openImpact(), "tryEdit");
    launch.append(
      icon("git-diff"),
      el("strong", "What changes without Section 6?"),
      icon("arrow-right"),
    );
    block.before(launch);
  }
  if (d.impact && d.impact.draft.version === r.version) {
    const show = button(
      "View change impact",
      () => showSaved(d.impact),
      "link",
    );
    out.append(show);
  }
  if (r.passage_limit === 3 && r.ids.length < r.units.length)
    out.append(additionalReview(r));
  $("search").disabled = $("toNote").disabled = false;
  $("editMenu").disabled = false;
  progress();
  $("note").value = r.note;
  $("flag").checked = r.flag;

  $("export").disabled = false;
  $("edit").disabled = false;
  const older = states.get(d.parent + "-" + check);
  if (older) {
    const compare = button(
      "Compare with original",
      () => comparison(older, r),
      "link",
    );
    out.prepend(compare);
    if (!r.compared) {
      r.compared = true;
      comparison(older, r);
    }
  }
  $("findings").scrollTop = 0;
  if (r.evidence.length) jump(r.limiting || r.evidence[0], false);
}
function comparison(a, b) {
  $("compare").replaceChildren(
    ...[a, b].map((r, i) => {
      const column = el("div");
      column.append(
        el(
          "h3",
          (i ? "Edited copy" : "Original") + " · " + r.version.slice(0, 8),
        ),
        el("div", r.status, "status " + (r.unclear ? "" : r.label)),
        el("p", r.reason),
      );
      for (const id of [...r.evidence, ...r.supplement])
        column.append(el("strong", anchor(r.by[id])), el("p", reference.spell(r.by[id].text)));
      return column;
    }),
  );
  const report = docs[doc].impact;
  $("impactSummary").hidden = !report;
  if (report) $("impactSummary").textContent = impactSummary(report);
  $("diff").showModal();
}
const pending = new Map();
function evaluateClaim(d, claim, expanded = false) {
  const id = JSON.stringify([d.text, claim, expanded]);
  if (!pending.has(id))
    pending.set(
      id,
      requestReview(d, claim, expanded).finally(() => pending.delete(id)),
    );
  return pending.get(id);
}
async function requestReview(d, claim, expanded) {
  const response = await fetch("/api/review", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      claim,
      text: d.text,
      ...(expanded ? { expanded: true } : {}),
    }),
    signal: AbortSignal.timeout(85000),
  });
  const data = await response.json().catch(() => ({
    detail: "The service did not return a finding. Retry shortly.",
  }));

  if (!response.ok)
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Enter an English statement between 8 and 350 characters.",
    );
  const sourceChars = Array.from(d.text);
  if (
    !data.units.every(
      (u) => sourceChars.slice(u.start, u.end).join("") === u.text,
    )
  )
    throw new Error("The source ranges could not be verified.");
  return prepare(data, claim);
}
async function run() {
  const token = ++generation;
  menu();
  showPane(false);
  view = "linked";
  const d = docs[doc],
    claim = checks[check][1];
  if (!$("searchbar").hidden) $("clear").click();
  $("reviewAll").disabled = true;
  $("search").disabled = $("toNote").disabled = true;
  $("findings").scrollTop = 0;
  if (matchMedia("(max-width:850px)").matches) window.scrollTo(0, 0);
  if (states.has(key())) return render(states.get(key()));
  current = null;
  $("announcement").textContent = "Checking " + checks[check][0] + "…";
  $("note").value = "";
  $("flag").checked = false;
  $("reader").setAttribute("aria-label", "Original wording");
  $("reader").textContent = reference.spell(d.text);
  $("reader").scrollTop = 0;
  $("anchor").textContent = "";
  $("export").disabled = $("edit").disabled = $("editMenu").disabled = true;
  $("result").replaceChildren(
    el("h2", check === 0 ? questions[0] : checks[check][0]),
    el("p", claim),
    el("p", "Checking clauses and following references…", "status"),
  );
  try {
    const r = await evaluateClaim(d, claim);
    if (token !== generation) return;
    states.set(key(), r);
    render(r);
  } catch (error) {
    if (token !== generation) return;
    $("announcement").textContent = "No finding issued. Retry this check.";
    $("result").replaceChildren(
      el("h1", "No finding issued"),
      el(
        "p",
        navigator.onLine
          ? error.name === "TimeoutError"
            ? "This review timed out. Retry when the service is available."
            : error.message
          : "You’re offline. Reconnect to check the agreement.",
      ),
      button("Retry", () => run(), "link"),
      fallback(),
    );
  }
}
function fallback() {
  const a = el("a", "View recorded fictional example");
  a.href = "/example.html";
  a.target = "_blank";
  a.rel = "noopener";
  return a;
}
function edit(which) {
  mode = which;
  const claim = mode === "custom",
    copy = mode === "edit",
    field = $("field");
  $("editTitle").textContent = claim
    ? "Check a new claim"
    : copy
      ? "Edit a copy"
      : "Paste an NDA";
  $("fieldLabel").textContent = claim
    ? "Write a statement, such as “The Recipient must notify us within 48 hours.”"
    : "Agreement text";
  $("policy").hidden = false;
  field.value = copy ? docs[doc].text : "";
  rawField = copy ? docs[doc].text : "";
  $("changes").hidden = true;
  field.minLength = claim ? 8 : 20;
  field.classList.toggle("short", claim);
  field.setCustomValidity("");
  $("previewImpact").hidden = !copy;
  $("remove").hidden = !copy || doc !== 0;
  $("activeClaim").textContent = claim
    ? ""
    : "We'll check this statement first. " + checks[check][1];
  showLength();
  $("editor").showModal();
  field.focus();
}
$("remove").onclick = () => {
  const removed = [];
  const draft = rawField.replace(
    /, subject to Section 6|\n\nSection 6\. Records\n[^\n]+|for any copy kept under Section 6 /g,
    (phrase) => {
      removed.push(phrase);
      return "";
    },
  );
  const diff = $("changes");
  diff.hidden = false;
  if (!removed.length) {
    diff.textContent =
      "No matching wording remains. Check the copy before continuing.";
    return;
  }
  rawField = draft;
  $("field").value = draft;
  const details = el("details");
  details.append(el("summary", "Show removed original wording"));
  for (const phrase of removed) details.append(el("blockquote", phrase));
  diff.replaceChildren(
    el(
      "p",
      "Proposed changes to Section 6 and references in Sections 2 and 7. Check the draft before running it. Your original stays available.",
    ),
    details,
  );
  $("remove").hidden = true;
  showLength();
};
// Textarea selections use LF-normalized UTF-16 positions. Keep raw line endings
// in the unchanged prefix and suffix, including when editing a pasted copy.
function rawOffset(position) {
  let i = 0;
  while (position-- > 0 && i < rawField.length) {
    if (rawField[i] === "\r" && rawField[i + 1] === "\n") i++;
    i++;
  }
  return i;
}
let rawField = "";
const limit = () => (mode === "custom" ? 350 : 12000);
$("field").onpaste = (e) => {
  const field = $("field"),
    clip = e.clipboardData?.getData("text/plain");
  if (!clip) return;
  e.preventDefault();
  const start = field.selectionStart,
    end = field.selectionEnd;
  rawField =
    rawField.slice(0, rawOffset(start)) + clip + rawField.slice(rawOffset(end));
  field.value = rawField;
  const pos = start + clip.replace(/\r\n?/g, "\n").length;
  field.setSelectionRange(pos, pos);
  field.setCustomValidity("");
  $("changes").hidden = true;
  showLength();
};
function showLength() {
  const f = $("field");
  $("lengthHint").textContent =
    Array.from(rawField).length.toLocaleString("en-US") +
    " / " +
    limit().toLocaleString("en-US") +
    " characters · minimum " +
    f.minLength;
}
$("field").oninput = () => {
  const before = rawField.replace(/\r\n?/g, "\n"),
    after = $("field").value;
  let left = 0,
    right = 0;
  while (left < before.length && before[left] === after[left]) left++;
  while (
    right < Math.min(before.length, after.length) - left &&
    before.at(-1 - right) === after.at(-1 - right)
  )
    right++;
  rawField =
    rawField.slice(0, rawOffset(left)) +
    after.slice(left, after.length - right) +
    rawField.slice(rawOffset(before.length - right));
  $("changes").hidden = true;
  $("field").setCustomValidity("");
  showLength();
};
$("entry").onsubmit = (e) => {
  e.preventDefault();
  const field = $("field"),
    value = rawField;
  if (
    Array.from(value).length > limit() ||
    /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u202a-\u202e\u2066-\u2069]/.test(value)
  ) {
    field.setCustomValidity(
      "Use at most " +
        limit() +
        " characters of plain text without hidden controls.",
    );
    field.reportValidity();
    return;
  }
  if (
    Array.from(value.trim()).length < field.minLength ||
    (mode === "custom" && value.trim().endsWith("?"))
  ) {
    field.setCustomValidity(
      mode === "custom"
        ? "Write a declarative claim of at least 8 characters."
        : "Enter at least 20 characters.",
    );
    field.reportValidity();
    return;
  }
  if (mode === "custom")
    check = checks.push(["Claim " + (checks.length - 4), value]) - 1;
  else {
    const copy = mode === "edit";
    doc =
      docs.push({
        name: (copy ? "Revision " : "Pasted NDA ") + (docs.length - 1),
        text: value,
        parent: copy ? doc : null,
      }) - 1;
  }
  $("editor").close();
  field.value = "";
  rawField = "";
  run();
};
$("compact").onchange = (e) => {
  check = Number(e.target.value);
  run();
};
$("case").onchange = (e) => {
  doc = +e.target.value;
  run();
};
for (const name of ["paste", "edit", "custom"])
  $(name).onclick = () => edit(name);

$("note").oninput = (e) => (current.note = e.target.value);
$("flag").onchange = (e) => {
  current.flag = e.target.checked;
  progress();
};
$("back").onclick = () => {
  const target = lastQuote?.isConnected ? lastQuote : $("result");
  showPane(false);
  target.focus({ preventScroll: true });
};
function md(value) {
  return value
    .replace(/[\\\x60*_{}\[\]()<>#!|]/g, "\\$&")
    .replace(/[\u202a-\u202e\u2066-\u2069]/g, "[directional control]")
    .replace(/\r\n?|\n/g, "\n> ");
}
function noteText(r) {
  const parts = [
    "# Counsel review · " + docs[doc].name,
    new Date().toISOString(),
    "SHA-256 " + r.version,
    "Claim — " + md(r.claim),
    "**" + r.status + "** · " + (r.flag ? "Flagged" : "Unflagged"),
    md(r.reason),
    "## Question for counsel",
    md(r.note || "Please assess the claim and its limits."),
    r.unclear ? "## Inconclusive passages" : "## Source passages",
  ];
  for (const i of [...r.evidence, ...r.supplement]) {
    const u = r.by[i];
    parts.push(
      anchor(u) +
        " · " +
        i +
        " · " +
        (r.supplement.includes(i)
          ? "follow-up only"
          : r.cite.includes(i)
            ? "model citation"
            : r.unclear
              ? "candidate"
              : "linked evidence"),
      "> " + md(u.text),
    );
  }
  for (const p of [...r.paths, ...r.related].filter(
    (p) =>
      [...r.evidence, ...r.supplement].includes(p.src) &&
      r.evidence.includes(p.dst),
  ))
    parts.push(p.src + " → " + p.kind + " → " + p.dst);
  parts.push(
    (r.model ? "Reader " + r.model + ". " : "") +
      "Offsets are zero-based, end exclusive. " +
      r.ids.length +
      " of " +
      r.units.length +
      " passages inspected. Run " +
      r.run +
      ". For review only.",
  );
  if (r.wider) {
    const w = r.wider;
    parts.push(
      "## Wider check",
      "First check — " + r.firstStatus + ". " + md(r.firstReason || r.reason),
      "Wider check — " + w.status + ". " + md(w.reason),
      w.model +
        " · " +
        w.ids.length +
        " of " +
        w.units.length +
        " passages inspected. Run " +
        w.run +
        ".",
    );
    for (const id of w.evidence) {
      const u = w.by[id];
      parts.push(
        anchor(u) +
          " · " +
          id +
          " · " +
          (w.unclear
            ? "candidate"
            : w.cite.includes(id)
              ? "model citation"
              : "linked evidence"),
        "> " + md(u.text),
      );
    }
  }
  const report = docs[doc].impact;
  if (report && r.version === report.draft.version)
    parts.push(impactNote(report, docs[doc]));
  return parts.join("\n\n");
}
function download(records) {
  const r = records[0];
  const link = el("a");
  link.href = URL.createObjectURL(
    new Blob([records.map(noteText).join("\n\n---\n\n")], {
      type: "text/markdown",
    }),
  );
  link.download =
    "ClauseTrace-" +
    r.version.slice(0, 8) +
    (records.length > 1 ? "-all" : "") +
    ".md";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
  notify("Download requested");
}
$("export").onclick = () => download([current]);
async function start() {
  try {
    const data = await (await fetch("/api/samples")).json();
    // Older hosts may still serve abbreviated fixtures. Expand only our
    // fictional samples, before computing any hashes or source ranges.
    docs = data.samples.map((sample) => ({
      ...sample,
      text: reference.spell(sample.text),
    }));
    checks = data.checks;
    const params = new URLSearchParams(location.search);
    if (["0", "2", "4"].includes(params.get("check")))
      check = Number(params.get("check"));
    history.replaceState(null, "", "/");
    if (params.has("paste")) {
      menu();
      $("result").replaceChildren(el("h1", "Paste an NDA to check a promise."));
      edit("paste");
    } else run();
  } catch {
    $("result").replaceChildren(
      el("p", "Cannot load agreements. Check your connection."),
      button("Retry", start, "link"),
      fallback(),
    );
  }
}
function progress() {
  $("reviewAll").lastChild.textContent = standard().every(Boolean)
    ? "View 5 results"
    : "Run all 5 checks";
  const flags = [...states.values()].filter((r) => r.flag);
  $("flagCount").textContent = flags.length;

  const quick = $("quickFlag");
  if (quick && current) {
    quick.replaceChildren(icon("flag"), current.flag ? "Flagged" : "Flag");
    quick.setAttribute("aria-pressed", current.flag);
  }
}
$("actions").onclick = () => {
  $("editMenu").disabled = $("edit").disabled;
  $("menuDialog").showModal();
};
$("editMenu").onclick = () => {
  $("menuDialog").close();
  edit("edit");
};
$("paste").onclick = () => {
  $("menuDialog").close();
  edit("paste");
};
$("editor").addEventListener("close", () => {
  $("field").value = "";
  rawField = "";
  if (
    !current &&
    !pending.size &&
    mode === "paste" &&
    !$("result").querySelector("button")
  )
    run();
});

$("flagged").onclick = () => {
  const list = $("savedList");
  list.replaceChildren();
  for (const [k, r] of states) {
    if (!r.flag) continue;
    const [d, c] = k.split("-").map(Number);
    const b = button(
      "",
      () => {
        doc = d;
        check = c;
        $("savedDialog").close();
        run();
      },
      "savedItem",
    );
    b.append(
      el("strong", docs[d].name + " / " + checks[c][0]),
      el("span", r.claim),
    );
    list.append(b);
  }
  if (!list.childElementCount)
    list.append(
      el(
        "p",
        "No flags yet. In a counsel note, select “Flag for review” to put a finding here.",
      ),
    );
  $("savedDialog").showModal();
};

$("toNote").onclick = () => {
  if (!current) return;
  const r = current;
  $("noteStatus").textContent = docs[doc].name + " · " + r.status;
  $("copyStatus").textContent = "";
  $("noteSources").replaceChildren(el("h3", "Original wording"));
  for (const read of [r, r.wider].filter(Boolean)) {
    if (r.wider)
      $("noteSources").append(
        el(
          "strong",
          read === r
            ? "First check · " + r.firstStatus
            : "Wider check · " + read.status,
        ),
      );
    for (const id of [...read.evidence, ...read.supplement]) {
      const u = read.by[id];
      $("noteSources").append(
        el(
          "small",
          anchor(u) +
            " · " +
            (read.cite.includes(id)
              ? "Cited"
              : read.supplement.includes(id)
                ? "Reviewer follow-up"
                : "For inspection"),
        ),
        el("blockquote", reference.spell(u.text)),
      );
    }
  }
  $("counsel").showModal();
  $("note").focus();
};

$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText($("note").value);
    $("copyStatus").textContent = "Question copied";
  } catch {
    $("note").select();
    $("copyStatus").textContent =
      "Use the copy shortcut to copy this question.";
  }
};
let scale = 100;
function resize(n) {
  scale = Math.max(80, Math.min(150, n));
  $("reader").style.fontSize = (scale / 100) * 1.1875 + "rem";
  $("reset").textContent = scale + "%";
  $("minus").disabled = scale === 80;
  $("plus").disabled = scale === 150;
}
$("plus").onclick = () => resize(scale + 10);
$("minus").onclick = () => resize(scale - 10);
$("reset").onclick = () => resize(100);
let found = [],
  cursor = 0;
function clearMatches() {
  for (const mark of $("reader").querySelectorAll("mark")) {
    const p = mark.parentElement;
    mark.replaceWith(document.createTextNode(mark.textContent));
    p.normalize();
  }
  cursor = 0;
  found = [];
  $("matches").textContent = "";
  $("prev").disabled = $("next").disabled = true;
}
function focusMatch(n) {
  if (!found.length) return;
  found[cursor].classList.remove("hit");
  cursor = (n + found.length) % found.length;
  const mark = found[cursor];
  mark.classList.add("hit");
  $("matches").textContent = cursor + 1 + " / " + found.length;
  const reader = $("reader");
  reader.scrollTop +=
    mark.getBoundingClientRect().top -
    reader.getBoundingClientRect().top -
    reader.clientHeight * 0.45;
}
function search() {
  clearMatches();
  const term = $("find").value.trim();
  if (!term) return;
  const walker = document.createTreeWalker($("reader"), NodeFilter.SHOW_TEXT);
  const nodes = [];
  while (walker.nextNode()) nodes.push(walker.currentNode);
  const regex = new RegExp(term.replace(/[.*+?^$()|[\]\\]/g, "\\$&"), "gi");
  for (const n of nodes) {
    const matches = [...n.textContent.matchAll(regex)];
    if (!matches.length) continue;
    let pos = 0;
    const fragment = document.createDocumentFragment();
    for (const m of matches) {
      const mark = el("mark", m[0]);
      fragment.append(n.data.slice(pos, m.index), mark);
      found.push(mark);
      pos = m.index + m[0].length;
    }
    fragment.append(n.data.slice(pos));
    n.replaceWith(fragment);
  }
  if (!found.length) {
    $("matches").textContent = "No matches";
    return;
  }
  $("prev").disabled = $("next").disabled = found.length === 1;
  focusMatch(0);
}
$("search").onclick = () => {
  if (!$("searchbar").hidden) return $("clear").click();
  if (view === "linked") changeView("full");
  $("searchbar").hidden = false;
  $("find").focus();
  search();
};
$("clear").onclick = () => {
  clearMatches();
  $("searchbar").hidden = true;
  $("find").value = "";
  $("search").focus({ preventScroll: true });
};
$("find").oninput = search;
$("find").onkeydown = (e) => {
  if (e.key === "Enter") focusMatch(cursor + (e.shiftKey ? -1 : 1));
  if (e.key === "Escape") $("clear").click();
};
$("prev").onclick = () => focusMatch(cursor - 1);
$("next").onclick = () => focusMatch(cursor + 1);

const standard = () =>
  checks.slice(0, 5).map((_, i) => states.get(doc + "-" + i));
let batchToken = 0;
function drawBatch() {
  const records = standard(),
    count = records.filter(Boolean).length;
  $("batchName").textContent = docs[doc].name + " · Statements checked";
  $("batchProgress").value = count;
  $("batchExport").disabled = count !== 5;
  const focused = [...$("batchList").children].indexOf(document.activeElement);
  $("batchList").replaceChildren(
    ...records.map((r, i) => {
      const row = button(
        "",
        () => {
          $("batch").close();
          check = i;
          run();
          $("result").focus({ preventScroll: true });
        },
        "batchRow",
      );
      row.disabled = !r;
      row.append(
        el("strong", checks[i][0] + (r?.flag ? " · Flagged" : "")),
        el(
          "span",
          r?.status || "Waiting",
          "status " + (r && !r.unclear ? r.label : ""),
        ),
      );
      row.append(el("span", checks[i][1], "batchReason"));
      return row;
    }),
  );
  if (focused >= 0)
    $("batchList").children[focused]?.focus({ preventScroll: true });
  progress();
}
async function reviewAll() {
  const token = ++batchToken;
  if (!$("batch").open) {
    $("batch").showModal();
    $("batch").scrollTop = 0;
  }
  $("batchStop").textContent = "Stop";
  drawBatch();
  for (let i = 0; i < 5; i++) {
    const k = doc + "-" + i;
    if (states.has(k)) continue;
    $("batchStatus").textContent =
      standard().filter(Boolean).length +
      " of 5 complete. Checking " +
      checks[i][0] +
      "…";
    try {
      const r = await evaluateClaim(docs[doc], checks[i][1]);
      if (token !== batchToken || !$("batch").open) return;
      states.set(k, r);
      drawBatch();
    } catch (error) {
      if (token !== batchToken || !$("batch").open) return;
      $("batchStatus").textContent =
        "Review paused. " +
        (error.name === "TimeoutError"
          ? "The check timed out."
          : error instanceof TypeError
            ? "Check your connection, then resume."
            : error.message);
      $("batchStop").textContent = "Resume";
      return;
    }
  }
  $("batchStatus").textContent =
    "5 of 5 complete. Check the wording before replying.";
  $("batchStop").textContent = "Close";
}
$("batchStop").onclick = () => {
  if ($("batchStop").textContent === "Resume") reviewAll();
  else $("batch").close();
};
$("batch").onclose = () => {
  batchToken++;
};
$("batchExport").onclick = () => {
  const all = standard();
  if (all.every(Boolean)) download(all);
};
$("reviewAll").onclick = reviewAll;
$("resetSession").onclick = () => {
  $("menuDialog").close();
  $("clearDialog").showModal();
};
$("confirmClear").onclick = () => {
  document.querySelectorAll("textarea,input").forEach((n) => (n.value = ""));
  location.reload();
};
start();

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
const glyphs = {
  plus: "M12 5v14M5 12h14",
  minus: "M5 12h14",
  x: "M6 6l12 12M6 18L18 6",
  down: "m6 9 6 6 6-6",
  up: "m6 15 6-6 6 6",
  download: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  file: "M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h4",
  flag: "M5 21V4c5-4 9 4 15 0v10c-6 4-10-4-15 0",
  edit: "M15 5l4 4M4 20l5-1L21 7l-4-4L5 15z",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-2 5 6 6",
  trace:
    "M7 6h10M7 18h10M5 8v8M7 6a2 2 0 1 1-4 0 2 2 0 0 1 4 0ZM7 18a2 2 0 1 1-4 0 2 2 0 0 1 4 0ZM21 6a2 2 0 1 1-4 0 2 2 0 0 1 4 0ZM21 18a2 2 0 1 1-4 0 2 2 0 0 1 4 0Z",
  note: "M4 3h16v13l-5 5H4zM15 21v-5h5M8 8h8m-8 4h5",
  copy: "M8 8h13v13H8zM15 5V3H3v12h2",
  help: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM9 9a3 3 0 1 1 5 2l-2 2v1m0 3h.01",
  shield: "M12 2 4 5v6c0 6 5 9 8 11 3-2 8-5 8-11V5zM8 12l3 3 5-6",
  trash: "M3 6h18M6 6l1 15h10l1-15M9 6V3h6v3M10 10v7m4-7v7",
  archive: "M3 4h18v5H3zM5 9v11h14V9M10 13h4",
  share:
    "M8 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0ZM21 5a3 3 0 1 1-6 0 3 3 0 0 1 6 0ZM21 19a3 3 0 1 1-6 0 3 3 0 0 1 6 0ZM8 11l7-5M8 13l7 5",
  clock: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l3 2",
  award: "M19 9a7 7 0 1 1-14 0 7 7 0 1 1 14 0ZM8 15l-1 7 5-3 5 3-1-7",
  arrow: "M6 18 18 6M7 6h11v11",
  check: "m4 12 5 5L20 6",
  alert: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v6m0 4h.01",
};
function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(svg.namespaceURI, "path");
  path.setAttribute("d", glyphs[name]);
  svg.append(path);
  return svg;
}
document
  .querySelectorAll("[data-icon]")
  .forEach((n) => n.prepend(icon(n.dataset.icon)));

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
function menu() {
  const onCheck = $("checks").contains(document.activeElement);
  $("paste").disabled = $("custom").disabled = false;
  $("case").replaceChildren(
    ...docs.map((d, i) => new Option(d.name, i, false, i === doc)),
  );
  $("kind").textContent = doc < 2 ? "Sample NDA" : "Session copy";
  $("compact").replaceChildren(
    ...checks.map(([title], i) => new Option(title, i, false, i === check)),
  );
  $("checks").replaceChildren(
    ...checks.map(([title], i) => {
      const b = button(title, () => {
        check = i;
        run();
      });
      b.setAttribute("aria-pressed", i === check);
      b.prepend(
        icon(["trash", "archive", "share", "clock", "award"][i] || "file"),
      );
      b.append(el("span", null, "indicator"));
      return b;
    }),
  );
  progress();
  if (onCheck) $("checks").children[check].focus({ preventScroll: true });
  $("checks").children[check].scrollIntoView({
    block: "nearest",
    inline: "nearest",
  });
}
function source(d, r) {
  const reader = $("reader"),
    chars = Array.from(d.text);
  reader.replaceChildren();
  let end = 0;
  for (const u of r.units) {
    reader.append(chars.slice(end, u.start).join(""));
    const line = el("span");
    line.id = u.id;
    const pos = u.text.indexOf("\n");
    if (pos > 0 && pos < 80) {
      line.append(el("b", u.text.slice(0, pos)), u.text.slice(pos));
    } else line.textContent = u.text;
    reader.append(line);
    end = u.end;
  }
  reader.append(chars.slice(end).join(""));
  reader.scrollTop = 0;
}
const anchor = (u) =>
  (u.section ? "§" + u.section : u.id) + " · " + u.start + "–" + u.end;
let lastQuote;
function jump(id, move = true) {
  if (move) lastQuote = document.activeElement;
  document
    .querySelectorAll(".selected,.quote.active")
    .forEach((n) => n.classList.remove("selected", "active"));
  if (move && !$("searchbar").hidden) $("clear").click();
  const target = $(id),
    reader = $("reader");
  target.classList.add("selected");
  document
    .querySelectorAll('[data-source="' + id + '"]')
    .forEach((n) => n.classList.add("active"));
  const u = current.by[id];
  $("anchor").textContent =
    anchor(u) + " · SHA-256 " + current.version.slice(0, 10);
  if (move && matchMedia("(max-width:850px)").matches) {
    reader.parentElement.scrollIntoView({ block: "start" });
    $("back").focus({ preventScroll: true });
  }
  if (move)
    $("announcement").textContent = "Selected " + anchor(u) + ". " + u.text;
  reader.scrollTop +=
    target.getBoundingClientRect().top -
    reader.getBoundingClientRect().top -
    reader.clientHeight * 0.39;
}
function quote(u, type, limit = false) {
  const b = button("", () => jump(u.id), "quote" + (limit ? " limit" : ""));
  b.dataset.source = u.id;
  const head = el("strong");
  const title = el("span", type);
  const section = el("span", u.section ? "§" + u.section : u.id, "ref");
  head.append(section, title, icon("arrow"));
  b.append(head, el("span", u.text.replace(/^§[^\n]+\n/, ""), "excerpt"));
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
  r.note = limited
    ? "Can we promise deletion except for the copy allowed by " +
      (r.by[limited.src].section
        ? "§" + r.by[limited.src].section
        : limited.src) +
      "? Please confirm the permitted purpose and the duties that continue for that copy."
    : "Does the agreement establish the following claim, and what qualifications should we include?\n\n" +
      claim;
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
              : "") + anchor(r.by[i]),
        ),
        el("span", r.by[i].text),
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
        (r.cite.join(", ") || "none") +
        " · " +
        r.ms +
        " ms · " +
        r.run,
    ),
  );
  return panel;
}
function graphChange(r) {
  const box = el("div", null, "graphChange");
  const ref = (id) => (r.by[id].section ? "§" + r.by[id].section : id);
  const added = r.added.map(ref).join(", ");
  const lost = r.displaced.map(ref).join(", ");
  const relation = r.paths.find(
    (p) =>
      p.kind === "EXCEPTION_TO" &&
      r.added.includes(p.src) &&
      r.seeds.includes(p.dst),
  );
  const message = relation
    ? "HydraDB found the exception in " +
      ref(relation.src) +
      " by following the link from " +
      ref(relation.dst) +
      "."
    : added
      ? "HydraDB added " + added + " through a clause link."
      : "Following links added no new passages for this check.";
  box.append(
    icon("trace"),
    el(
      "span",
      message +
        (lost
          ? " This moved " + lost + " out of the model’s reading list."
          : ""),
    ),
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
  source(d, r);
  const label = el("div", r.status, "status " + (r.unclear ? "" : r.label));
  label.prepend(
    icon(r.unclear ? "help" : r.label === "Entailment" ? "check" : "alert"),
  );
  const line = el("div", null, "row verdict");
  line.append(label, el("span", checks[check][0], "topic"));
  const wording = el("p", r.claim, "claim");
  const question = el(
    "h2",
    check === 0
      ? "Can we promise to delete every copy when the deal ends?"
      : r.claim,
  );
  question.className = check === 0 ? "question" : "question claim";
  $("reviewAll").disabled = false;
  $("announcement").textContent =
    checks[check][0] + ". " + r.status + ". " + r.reason;
  out.replaceChildren(line, question, el("p", r.reason, "reason"));
  if (check === 0) {
    const see = button(
      "View exact claim",
      () => {
        wording.hidden = !wording.hidden;
        see.textContent = wording.hidden
          ? "View exact claim"
          : "Hide exact claim";
      },
      "textBtn",
    );
    wording.hidden = true;
    out.append(see, wording);
  }
  if (r.warnings.length > 1)
    out.append(el("small", r.warnings.slice(1).join(" ")));
  const block = el("section");
  block.id = "evidence";
  const head = el("div", null, "row");
  head.append(
    el("h3", r.unclear ? "Inconclusive passages" : "Evidence trail"),
    el("small", r.ids.length + " of " + r.units.length + " read by model"),
  );
  block.append(
    head,
    el("p", "Select a passage to read it in the agreement.", "hint"),
  );
  for (const id of r.evidence) {
    const limit = id === r.limiting;
    block.append(
      quote(
        r.by[id],
        limit
          ? "Retention exception"
          : r.unclear
            ? "Candidate"
            : r.cite.includes(id)
              ? r.limiting
                ? "Deletion rule"
                : "Model citation"
              : "Linked rule",
        limit,
      ),
    );
  }
  for (const id of r.supplement)
    block.append(quote(r.by[id], "Continuing duty"));
  if (r.supplement.length)
    block.append(
      el("small", "Continuing duties are a separate follow-up for you."),
    );
  out.append(block, graphChange(r), inspect(r));
  if (r.passage_limit === 3 && r.ids.length < r.units.length)
    out.append(additionalReview(r));
  $("search").disabled = $("toNote").disabled = false;
  $("counsel").hidden = false;
  progress();
  $("note").value = r.note;
  $("flag").checked = r.flag;
  $("downloadNote").disabled = false;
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
        column.append(el("strong", anchor(r.by[id])), el("p", r.by[id].text));
      return column;
    }),
  );
  $("diff").showModal();
}
async function evaluateClaim(d, claim, expanded = false) {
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
  return prepare(data, claim);
}
async function run() {
  const token = ++generation;
  menu();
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
  $("reader").textContent = d.text;
  $("reader").scrollTop = 0;
  $("anchor").textContent = "";
  $("export").disabled = $("edit").disabled = $("counsel").hidden = true;
  $("result").replaceChildren(
    el(
      "h2",
      check === 0
        ? "Can we promise to delete every copy when the deal ends?"
        : checks[check][0],
    ),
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
      el("h2", "No finding issued"),
      el(
        "p",
        navigator.onLine
          ? error.name === "TimeoutError"
            ? "This review timed out. Retry when the service is available."
            : error.message
          : "You’re offline. Reconnect to check the agreement.",
      ),
      button("Retry", () => run(), "link"),
    );
  }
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
  field.minLength = claim ? 8 : 20;
  field.maxLength = claim ? 350 : 12000;
  field.classList.toggle("short", claim);
  field.setCustomValidity("");
  $("remove").hidden = !copy || doc !== 0;
  $("activeClaim").textContent = claim
    ? ""
    : "We'll check this statement first. " + checks[check][1];
  showLength();
  $("editor").showModal();
  field.focus();
}
$("remove").onclick = () => {
  $("field").value = $("field")
    .value.replace(", subject to §6", "")
    .replace(/\n\n§6\. Records\n[^\n]+/, "")
    .replace("for any copy kept under §6 ", "");
  $("remove").hidden = true;
  showLength();
};
function showLength() {
  const f = $("field");
  $("lengthHint").textContent =
    f.value.length.toLocaleString("en-US") +
    " / " +
    f.maxLength.toLocaleString("en-US") +
    " characters · minimum " +
    f.minLength;
}
$("field").oninput = () => {
  $("field").setCustomValidity("");
  showLength();
};
$("entry").onsubmit = (e) => {
  e.preventDefault();
  const field = $("field"),
    value = field.value;
  if (
    value.trim().length < field.minLength ||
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
document
  .querySelectorAll(".close")
  .forEach((b) => (b.onclick = () => b.closest("dialog").close()));
$("note").oninput = (e) => (current.note = e.target.value);
$("flag").onchange = (e) => {
  current.flag = e.target.checked;
  progress();
};
$("back").onclick = () => {
  const target = lastQuote?.isConnected ? lastQuote : $("result");
  $("result").scrollIntoView();
  target.focus();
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
$("export").onclick = $("downloadNote").onclick = () => download([current]);
async function start() {
  try {
    const data = await (await fetch("/api/samples")).json();
    docs = data.samples;
    checks = data.checks;
    run();
  } catch {
    $("result").replaceChildren(
      el("p", "Cannot load agreements. Check your connection."),
      button("Retry", start, "link"),
    );
  }
}
function progress() {
  const count = checks.filter((_, i) => states.has(doc + "-" + i)).length;
  $("counter").textContent = count + " / " + checks.length;
  $("progress").max = checks.length;
  $("progress").value = count;
  $("reviewAll").lastChild.textContent = standard().every(Boolean)
    ? "View 5 results"
    : "Run all 5 checks";
  const flags = [...states.values()].filter((r) => r.flag);
  $("flagCount").textContent = flags.length;
  [...$("checks").children].forEach((b, i) => {
    const state = states.get(doc + "-" + i);
    b.querySelector(".indicator")?.remove();
    const marker = el("span", null, "indicator");
    marker.setAttribute("aria-hidden", "true");
    if (state) {
      marker.classList.add(state.unclear ? "reviewMark" : state.label);
      marker.append(
        icon(
          state.flag
            ? "flag"
            : state.unclear
              ? "help"
              : state.label === "Entailment"
                ? "check"
                : "alert",
        ),
      );
      b.title = state.status + (state.flag ? " · Flagged" : "");
      b.setAttribute("aria-description", b.title);
    }
    b.append(marker);
  });
}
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
$("guide").onclick = () => $("guideDialog").showModal();
$("toNote").onclick = () => {
  $("note").focus();
  $("counsel").scrollIntoView({ block: "nearest" });
};
$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText($("note").value);
    notify("Question copied");
  } catch {
    $("note").select();
    notify("Use the copy shortcut to copy this question.");
  }
};
let scale = 100;
function resize(n) {
  scale = Math.max(80, Math.min(150, n));
  $("reader").style.fontSize = scale * 0.17 + "px";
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
$("resetSession").onclick = () => $("clearDialog").showModal();
$("confirmClear").onclick = () => {
  document.querySelectorAll("textarea,input").forEach((n) => (n.value = ""));
  location.reload();
};
start();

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
function menu() {
  $("case").replaceChildren(
    ...docs.map((d, i) => new Option(d.name, i, false, i === doc)),
  );
  $("checks").replaceChildren(
    ...checks.map(([title], i) => {
      const b = button(title, () => {
        check = i;
        run();
      });
      b.setAttribute("aria-pressed", i === check);
      return b;
    }),
  );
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
function jump(id, move = true) {
  document
    .querySelectorAll(".selected,.quote.active")
    .forEach((n) => n.classList.remove("selected", "active"));
  const target = $(id),
    reader = $("reader");
  target.classList.add("selected");
  document
    .querySelectorAll('[data-source="' + id + '"]')
    .forEach((n) => n.classList.add("active"));
  const u = current.by[id];
  $("anchor").textContent =
    anchor(u) + " · SHA-256 " + current.version.slice(0, 10);
  if (move && matchMedia("(max-width:850px)").matches)
    reader.parentElement.scrollIntoView({ block: "start" });
  reader.scrollTop +=
    target.getBoundingClientRect().top -
    reader.getBoundingClientRect().top -
    reader.clientHeight * 0.28;
}
function quote(u, type, limit = false) {
  const b = button("", () => jump(u.id), "quote" + (limit ? " limit" : ""));
  b.dataset.source = u.id;
  b.append(
    el("strong", type + " · " + anchor(u)),
    u.text.replace(/^§[^\n]+\n/, ""),
  );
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
  r.reason =
    r.warnings[0] ||
    (r.error
      ? "The model returned an unverified result. Check the passages before relying on it."
      : r.label === "NotMentioned"
        ? "The passages inspected do not settle this claim. Silence does not grant permission."
        : limited
          ? "The deletion duty has a retention exception. An unconditional promise would leave it out."
          : r.label === "Entailment"
            ? "The cited wording supports this claim within the conditions stated below."
            : "The cited wording conflicts with the claim as written.");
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
  panel.append(
    el("summary", "Compare retrieval · " + r.added.length + " added by graph"),
  );
  for (const [name, ids] of [
    ["Dense only", r.seeds],
    ["With traversal", r.ids],
  ]) {
    panel.append(el("p", name));
    for (const i of ids)
      panel.append(
        button(anchor(r.by[i]) + " · " + r.by[i].text.slice(0, 62) + "…", () =>
          jump(i),
        ),
      );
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
function render(r) {
  current = r;
  const d = docs[doc],
    out = $("result");
  source(d, r);
  out.replaceChildren(
    el(
      "h1",
      check === 0
        ? "Can we promise the customer that every copy will be deleted when this deal ends?"
        : checks[check][0],
    ),
    el("p", r.claim, "claim"),
    el("div", r.status, "status " + (r.unclear ? "" : r.label)),
    el("p", r.reason),
  );
  if (r.warnings.length > 1)
    out.append(el("small", r.warnings.slice(1).join(" ")));
  const block = el("section");
  block.id = "evidence";
  const head = el("div", null, "row");
  head.append(
    el("h3", r.unclear ? "Inconclusive passages" : "Evidence"),
    el("small", r.ids.length + " of " + r.units.length + " passages inspected"),
  );
  block.append(head);
  for (const id of r.evidence) {
    const limit = id === r.limiting;
    block.append(
      quote(
        r.by[id],
        limit
          ? "Linked exception"
          : r.unclear
            ? "Candidate"
            : r.cite.includes(id)
              ? "Model citation"
              : "Linked rule",
        limit,
      ),
    );
  }
  for (const id of r.supplement)
    block.append(quote(r.by[id], "Continuing duty · follow-up"));
  if (r.supplement.length)
    block.append(
      el(
        "small",
        "Follow-up links are shown for counsel. The model did not see these passages.",
      ),
    );
  out.append(
    block,
    inspect(r),
    el("small", "For counsel review only. No legal sign-off."),
  );
  $("counsel").hidden = false;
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
    comparison(older, r);
  }
  document.querySelector(".review").scrollTop = 0;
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
        el("div", r.status, "status"),
        el("p", r.reason),
      );
      for (const id of r.evidence)
        column.append(el("strong", anchor(r.by[id])), el("p", r.by[id].text));
      return column;
    }),
  );
  $("diff").showModal();
}
async function run() {
  const token = ++generation;
  menu();
  const d = docs[doc],
    claim = checks[check][1];
  $("sourceName").textContent =
    d.name + " · " + (doc < 2 ? "Sample NDA" : "Session copy");
  if (states.has(key())) return render(states.get(key()));
  current = null;
  $("reader").textContent = d.text;
  $("anchor").textContent = "";
  $("export").disabled = $("edit").disabled = $("counsel").hidden = true;
  $("result").replaceChildren(
    el("h1", checks[check][0]),
    el("p", claim),
    el("p", "Checking clauses and following references…", "status"),
  );
  try {
    const response = await fetch("/api/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ claim, text: d.text }),
      signal: AbortSignal.timeout(85000),
    });
    const data = await response.json();
    if (token !== generation) return;
    if (!response.ok)
      throw new Error(
        typeof data.detail === "string"
          ? data.detail
          : "Enter an English statement between 8 and 350 characters.",
      );
    const r = prepare(data, claim);
    states.set(key(), r);
    render(r);
  } catch (error) {
    if (token !== generation) return;
    $("result").replaceChildren(
      el("h2", "No finding issued"),
      el(
        "p",
        navigator.onLine
          ? error.message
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
      ? "Edit a demo copy"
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
  $("editor").showModal();
  field.focus();
}
$("remove").onclick = () => {
  $("field").value = $("field")
    .value.replace(", subject to §6", "")
    .replace(/\n\n§6\. Records\n[^\n]+/, "")
    .replace("for any copy kept under §6 ", "");
  $("remove").hidden = true;
};
$("field").oninput = () => $("field").setCustomValidity("");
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
$("flag").onchange = (e) => (current.flag = e.target.checked);
$("back").onclick = () => $("result").scrollIntoView();
function md(value) {
  return value
    .replace(/[\\\x60*_{}\[\]()<>#!|]/g, "\\$&")
    .replaceAll("\n", "\n> ");
}
$("export").onclick = () => {
  const r = current;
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
    "Offsets are zero-based, end exclusive. " +
      r.ids.length +
      " of " +
      r.units.length +
      " passages inspected. Run " +
      r.run +
      ". For review only.",
  );
  const link = el("a");
  link.href = URL.createObjectURL(
    new Blob([parts.join("\n\n")], { type: "text/markdown" }),
  );
  link.download = "ClauseTrace-" + r.version.slice(0, 8) + ".md";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
  notify("Handoff downloaded");
};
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
start();

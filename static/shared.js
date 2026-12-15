"use strict";
function icon(name) {
  const aliases = {
    down: "caret-down",
    up: "caret-up",
    download: "download-simple",
    file: "file-text",
    edit: "pencil-simple",
    search: "magnifying-glass",
    trace: "tree-structure",
    note: "note-pencil",
    help: "question",
    shield: "shield-check",
    share: "share-network",
    award: "certificate",
    arrow: "arrow-up-right",
    alert: "warning-circle",
  };
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"),
    use = document.createElementNS(svg.namespaceURI, "use");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("viewBox", "0 0 256 256");
  use.setAttribute("href", "/icons.svg#" + (aliases[name] || name));
  svg.append(use);
  return svg;
}
document
  .querySelectorAll("[data-icon]")
  .forEach((n) => n.prepend(icon(n.dataset.icon)));
document
  .querySelectorAll(".close")
  .forEach((b) => (b.onclick = () => b.closest("dialog").close()));
const helpDialog = document.getElementById("guideDialog");
if (helpDialog) {
  document.getElementById("guide").onclick = () => helpDialog.showModal();
  document.getElementById("privacyLink")?.addEventListener("click", () => {
    const privacy = document.getElementById("privacy");
    privacy.open = true;
    helpDialog.showModal();
    privacy.querySelector("summary").focus();
  });
}
// These functions label the reading copy only. All locations refer to the raw units.
const reference = (() => {
  const number = String.raw`\d+(?:\.\d+)*(?:\([a-z0-9]+\))*`;
  const heading = new RegExp(
    String.raw`^(?:\u00a7\s*|section\s+|article\s+)?(${number})(?:[.:)]|\s)\s*([^\r\n]{1,77})\r?\n`,
    "i",
  );
  const group = new RegExp(
    String.raw`\u00a7{1,2}[ \t]*(${number}(?:(?:[ \t]*(?:[,–—-]|and\b|or\b|to\b|through\b)[ \t]*(?:and[ \t]+)?)(?:\u00a7{1,2}[ \t]*)?${number})*)`,
    "gi",
  );
  const spell = (text) =>
    text
      .replace(
        group,
        (all, list) =>
          (all.startsWith("\u00a7\u00a7") ||
          !new RegExp("^" + number + "$", "i").test(list)
            ? "Sections "
            : "Section ") + list.replace(/\u00a7+[ \t]*/g, ""),
      )
      .replace(/\u00a7+/g, "Section ");
  const parts = (u) => u.text.match(heading);
  const label = (u, title = false) => {
    const m = parts(u),
      s = m?.[1] || u.section;
    return s
      ? "Section " + s + (title && m ? " · " + spell(m[2]) : "")
      : "Passage " + (Number(u.id.slice(1)) + 1);
  };
  return { spell, label, parts };
})();

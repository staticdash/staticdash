document.addEventListener("DOMContentLoaded", () => {
  // Table sorting for tables with class "sortable"
  document.querySelectorAll("table.sortable").forEach(function (table) {
    const headers = table.querySelectorAll("thead th");
    let originalRows = null;

    headers.forEach(function (th, colIdx) {
      th.addEventListener("click", function () {
        if (!originalRows) {
          const tbody = table.querySelector("tbody");
          originalRows = Array.from(tbody.querySelectorAll("tr"));
        }

        // Cycle: none -> asc -> desc -> none
        let state = th.dataset.sorted;
        let nextState = state === "asc" ? "desc" : state === "desc" ? "none" : "asc";

        headers.forEach(h => {
          h.classList.remove("sorted-asc", "sorted-desc");
          h.dataset.sorted = "none";
        });

        th.dataset.sorted = nextState;
        if (nextState === "asc") th.classList.add("sorted-asc");
        if (nextState === "desc") th.classList.add("sorted-desc");

        const tbody = table.querySelector("tbody");
        if (nextState === "none") {
          originalRows.forEach(row => tbody.appendChild(row));
          return;
        }

        const rows = Array.from(tbody.querySelectorAll("tr"));
        rows.sort(function (a, b) {
          const aText = a.children[colIdx].textContent.trim();
          const bText = b.children[colIdx].textContent.trim();
          // Numeric sort if both are numbers
          const aNum = parseFloat(aText);
          const bNum = parseFloat(bText);
          if (!isNaN(aNum) && !isNaN(bNum)) {
            return nextState === "asc" ? aNum - bNum : bNum - aNum;
          }
          // String sort (works for ISO dates)
          return nextState === "asc"
            ? aText.localeCompare(bText)
            : bText.localeCompare(aText);
        });
        rows.forEach(row => tbody.appendChild(row));
      });
    });
  });

  // Syntax block copy/view raw
  document.querySelectorAll(".copy-btn").forEach(btn => {
    btn.addEventListener("click", e => {
      e.preventDefault();
      const codeId = btn.dataset.target;
      const code = document.getElementById(codeId);
      if (code) {
        navigator.clipboard.writeText(code.textContent);
        btn.textContent = "Copied!";
        setTimeout(() => { btn.textContent = "Copy"; }, 1200);
      }
    });
  });
  document.querySelectorAll(".view-raw-btn").forEach(btn => {
    btn.addEventListener("click", e => {
      e.preventDefault();
      const codeId = btn.dataset.target;
      const code = document.getElementById(codeId);
      if (code) {
        const win = window.open("", "_blank");
        if (!win) return;
        win.document.write("<pre>" + code.textContent.replace(/[<>&]/g, c => ({
          '<': '&lt;', '>': '&gt;', '&': '&amp;'
        }[c])) + "</pre>");
        win.document.close();
      }
    });
  });

  // The browser handles expanding and collapsing. Persist only user changes.
  const sidebar = document.getElementById("sidebar-scroll");
  if (!sidebar) return;
  const home = sidebar.querySelector(".sidebar-title");
  const key = "staticdash:sidebar:" + (home ? home.href : document.baseURI);
  let saved = {};
  try {
    saved = JSON.parse(window.localStorage.getItem(key) || "{}") || {};
  } catch {
    // Local file URLs and privacy settings can disable storage.
  }
  const expanded = new Map(Object.entries(saved.expanded || {}));
  const persist = () => {
    try {
      window.localStorage.setItem(key, JSON.stringify({
        expanded: Object.fromEntries(expanded),
        scroll: sidebar.scrollTop,
      }));
    } catch {
      // Navigation works without persisted state.
    }
  };
  const groups = Array.from(sidebar.querySelectorAll("details.sidebar-group"));
  const observed = new Map();
  const remember = (group) => {
    const open = group.open;
    group.classList.toggle("open", open);
    if (open === observed.get(group)) return false;
    observed.set(group, open);
    expanded.set(group.dataset.pageSlug, open);
    return true;
  };
  groups.forEach(group => {
    const slug = group.dataset.pageSlug;
    if (typeof expanded.get(slug) === "boolean") {
      group.open = expanded.get(slug);
    }
    observed.set(group, group.open);
    group.classList.toggle("open", group.open);
    group.addEventListener("toggle", () => {
      if (remember(group)) persist();
    });
  });
  if (Number.isFinite(saved.scroll)) sidebar.scrollTop = saved.scroll;
  window.addEventListener("pagehide", () => {
    // A rapid reload can precede the asynchronously dispatched toggle event.
    groups.forEach(remember);
    persist();
  });
});

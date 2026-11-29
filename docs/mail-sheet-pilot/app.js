/* Mira Val Mail-to-Sheet static preview; fictional records only. */
(function (root) {
  "use strict";

  var CSV_COLUMNS = [
    "case_id", "received_utc", "sender_ref", "category", "priority",
    "has_attachment", "body_chars", "subject", "excerpt", "review_flags"
  ];

  function lower(value) {
    return String(value == null ? "" : value).toLocaleLowerCase("en");
  }

  function filterRows(rows, filters) {
    if (!Array.isArray(rows)) {
      throw new TypeError("rows must be an array");
    }
    var options = filters || {};
    var cat = lower(options.category || "all");
    var priority = lower(options.priority || "all");
    var query = lower(options.query || "").trim();
    return rows.filter(function (item) {
      if (cat !== "all" && lower(item.category) !== cat) {
        return false;
      }
      if (priority !== "all" && lower(item.priority) !== priority) {
        return false;
      }
      var matchSource = [item.case_id, item.category, item.review_flags].map(lower).join(" ");
      return query === "" || matchSource.indexOf(query) >= 0;
    });
  }

  function csvCell(value) {
    var s = String(value == null ? "" : value).replace(/\r\n?/g, "\n");
    if (/^\s*[=+\-@]/.test(s)) {
      s = "'" + s;
    }
    if (/[",\n]/.test(s)) {
      return '"' + s.replace(/"/g, '""') + '"';
    }
    return s;
  }

  function toCsv(rows) {
    if (!Array.isArray(rows)) {
      throw new TypeError("rows must be an array");
    }
    var lines = [CSV_COLUMNS.map(csvCell).join(",")];
    rows.forEach(function (row) {
      lines.push(CSV_COLUMNS.map(function (name) { return csvCell(row[name]); }).join(","));
    });
    return lines.join("\r\n") + "\r\n";
  }

  function summarize(rows) {
    var stats = { total: rows.length, high: 0, attachments: 0, review: 0 };
    rows.forEach(function (row) {
      if (row.priority === "high") { stats.high += 1; }
      if (row.has_attachment === "yes") { stats.attachments += 1; }
      if (row.review_flags) { stats.review += 1; }
    });
    return stats;
  }

  function textCell(tag, value, className) {
    var node = document.createElement(tag);
    node.textContent = String(value == null ? "" : value);
    if (className) {
      node.className = className;
    }
    return node;
  }

  function renderDataRows(rows, body) {
    body.replaceChildren();
    rows.forEach(function (item) {
      var tr = document.createElement("tr");
      tr.appendChild(textCell("td", item.case_id, "case-id"));
      tr.appendChild(textCell("td", item.received_utc || "Review date"));
      var categoryCell = document.createElement("td");
      categoryCell.appendChild(textCell("span", item.category, "tag"));
      tr.appendChild(categoryCell);
      var priorityCell = document.createElement("td");
      priorityCell.appendChild(textCell("span", item.priority,
        item.priority === "high" ? "tag tag-high" : "tag tag-normal"));
      tr.appendChild(priorityCell);
      tr.appendChild(textCell("td", item.has_attachment));
      tr.appendChild(textCell("td", item.review_flags || "—", "flags"));
      body.appendChild(tr);
    });
  }

  function initBrowser() {
    var sample = root.MIRA_MAIL_SHEET_SAMPLE;
    var body = document.getElementById("table-body");
    var count = document.getElementById("result-count");
    var empty = document.getElementById("empty-message");
    var category = document.getElementById("category");
    var priority = document.getElementById("priority");
    var search = document.getElementById("search");
    var download = document.getElementById("download");

    if (!sample || !Array.isArray(sample.rows) || !body || !count ||
        !category || !priority || !search || !download || !empty) {
      if (count) { count.textContent = "Sample unavailable"; }
      return;
    }

    function current() {
      return filterRows(sample.rows, {
        category: category.value,
        priority: priority.value,
        query: search.value
      });
    }

    function render() {
      var visible = current();
      renderDataRows(visible, body);
      count.textContent = visible.length + " fictional " +
        (visible.length === 1 ? "row" : "rows");
      empty.hidden = visible.length > 0;
    }

    [category, priority, search].forEach(function (field) {
      field.addEventListener("input", render);
      field.addEventListener("change", render);
    });

    download.addEventListener("click", function () {
      var currentRows = current();
      var bytes = "\ufeff" + toCsv(currentRows);
      var blob = new Blob([bytes], { type: "text/csv;charset=utf-8" });
      var url = URL.createObjectURL(blob);
      var link = document.createElement("a");
      link.href = url;
      link.download = "mira-mail-sheet-synthetic-preview.csv";
      link.style.display = "none";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    });

    render();
  }

  if (root.document) {
    if (root.document.readyState === "loading") {
      root.document.addEventListener("DOMContentLoaded", initBrowser, { once: true });
    } else {
      initBrowser();
    }
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { CSV_COLUMNS: CSV_COLUMNS, filterRows: filterRows,
                       csvCell: csvCell, toCsv: toCsv, summarize: summarize };
  }
})(typeof window !== "undefined" ? window : globalThis);

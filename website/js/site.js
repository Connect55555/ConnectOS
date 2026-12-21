/* ConnectOS website behaviour: theme switch, mobile menu, scroll reveal,
   and rendering of the status data in js/status.js. */
(function () {
  "use strict";
  var root = document.documentElement;

  /* ---- theme ---- */
  var mq = window.matchMedia("(prefers-color-scheme: dark)");
  function effective() { return root.dataset.theme || (mq.matches ? "dark" : "light"); }
  function paintMeta() {
    var dark = effective() === "dark";
    document.querySelectorAll('meta[name="theme-color"]').forEach(function (m) {
      m.setAttribute("content", dark ? "#0E1219" : "#F3F5F9");
      m.removeAttribute("media");
    });
  }
  var tbtn = document.getElementById("theme-toggle");
  if (tbtn) tbtn.addEventListener("click", function () {
    var next = effective() === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    try { localStorage.setItem("connectos-theme", next); } catch (e) {}
    paintMeta();
  });
  mq.addEventListener && mq.addEventListener("change", paintMeta);
  paintMeta();

  /* ---- mobile menu ---- */
  var toggle = document.querySelector(".nav-toggle");
  var links = document.getElementById("nav-links");
  if (toggle && links) {
    toggle.addEventListener("click", function () {
      var open = links.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    });
    links.addEventListener("click", function (e) {
      if (e.target.tagName === "A") { links.classList.remove("open"); toggle.setAttribute("aria-expanded", "false"); }
    });
  }

  /* ---- status ---- */
  var S = window.CONNECTOS_STATUS;
  var LABEL = { done: "Done", progress: "In progress", written: "Written", planned: "Planned" };
  /* the bar counts finished milestones only, so it never overstates progress */
  var WEIGHT = { done: 1, progress: 0, written: 0, planned: 0 };
  var CHECK = '<svg viewBox="0 0 16 16"><path d="M3.5 8.5l3 3 6-7"/></svg>';
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  if (S) {
    var tl = document.getElementById("timeline");
    if (tl) {
      tl.innerHTML = S.stages.map(function (s) {
        var st = LABEL[s.state] ? s.state : "planned";
        return '<li><span class="st ' + st + '" aria-hidden="true">' + (st === "done" ? CHECK : "") + "</span>" +
          "<div><b>" + esc(s.name) + '<span class="tag t-' + st + '">' + LABEL[st] + "</span></b><p>" + esc(s.detail) + "</p></div></li>";
      }).join("");
    }
    var total = S.stages.reduce(function (a, s) { return a + (WEIGHT[s.state] || 0); }, 0);
    var pct = Math.round((total / S.stages.length) * 100);
    var done = S.stages.filter(function (s) { return s.state === "done"; }).length;
    var lbl = document.getElementById("meter-label");
    if (lbl) lbl.textContent = done + " of " + S.stages.length + " milestones done";
    var fill = document.getElementById("meter-fill");
    if (fill) {
      fill.parentElement.setAttribute("role", "img");
      fill.parentElement.setAttribute("aria-label", done + " of " + S.stages.length + " milestones done (" + pct + "%)");
      var io0 = "IntersectionObserver" in window ? new IntersectionObserver(function (es) {
        if (es[0].isIntersecting) { fill.style.width = pct + "%"; io0.disconnect(); }
      }) : null;
      io0 ? io0.observe(fill) : (fill.style.width = pct + "%");
    }
    var ph = document.getElementById("status-phase");
    if (ph) ph.textContent = S.phase + ". Version " + S.version + " “" + S.codename + "”.";
    var up = document.getElementById("status-updated");
    if (up) { up.textContent = S.updated; up.setAttribute("datetime", S.updated); }

    var dl = document.getElementById("downloads");
    if (dl) {
      dl.innerHTML = S.downloads.map(function (d) {
        if (d.available && d.url) {
          return '<article class="dl glass"><span class="tag t-done">Available</span><h3>' + esc(d.edition) + '</h3>' +
            '<span class="file">' + esc(d.file) + (d.size ? " · " + esc(d.size) : "") + "</span>" +
            (d.sha256 ? '<span class="file">SHA-256 ' + esc(d.sha256) + "</span>" : "") +
            '<a class="btn btn-primary" href="' + esc(d.url) + '">Download ' + esc(d.file) + "</a></article>";
        }
        return '<article class="dl glass"><span class="tag t-planned">Not released</span><h3>' + esc(d.edition) + "</h3>" +
          '<span class="file">' + esc(d.file) + "</span>" +
          '<span class="btn" aria-disabled="true">Not available yet</span></article>';
      }).join("");
    }
  }

  /* ---- reveal on scroll ---- */
  var els = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    els.forEach(function (el, i) { el.style.transitionDelay = (i % 3) * 70 + "ms"; io.observe(el); });
  } else {
    els.forEach(function (el) { el.classList.add("in"); });
  }
})();

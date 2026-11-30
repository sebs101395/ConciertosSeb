// Concert dashboard: renders data/events.json. DOM-only rendering (no HTML strings).
(function () {
  "use strict";

  var SOURCES = {
    tuboleta: "TuBoleta", ticketmaster: "Ticketmaster", latiquetera: "La Tiquetera",
    teatrometropolitano: "Teatro Metropolitano", plazamayor: "Plaza Mayor",
    elcorazon: "El Corazón", idartes: "Idartes"
  };
  var CITY_HUE = { "Bogotá": 265, "Medellín": 335 };
  var MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre"];
  var NEW_WINDOW_MS = 3 * 24 * 3600 * 1000;
  var PARAMS = [["city", "f-city"], ["source", "f-source"], ["venue", "f-venue"], ["month", "f-month"], ["q", "f-search"]];
  var SVG_NS = "http://www.w3.org/2000/svg";

  var errors = 0;
  var concerts = [];   // visible concerts after hide rules, sorted
  var imageById = {};  // event id -> image url
  var updatedMs = NaN;
  var collator = new Intl.Collator("es");

  function $(id) { return document.getElementById(id); }

  function setErrors() { document.body.setAttribute("data-errors", String(errors)); }
  function showStatus(msg) { var s = $("status"); s.textContent = msg; s.hidden = false; }
  function fail(msg) {
    errors++; setErrors();
    showStatus(msg || "Ocurrió un error al mostrar los conciertos.");
  }
  window.addEventListener("error", function () { fail("Ocurrió un error inesperado en la página."); });
  window.addEventListener("unhandledrejection", function () { fail("Ocurrió un error inesperado en la página."); });

  function norm(s) {
    return String(s == null ? "" : s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  }
  function safeUrl(u) { return typeof u === "string" && /^https?:\/\//i.test(u) ? u : null; }
  function sourceName(s) { return Object.prototype.hasOwnProperty.call(SOURCES, s) ? SOURCES[s] : s; }
  function money(n) { return "$" + String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
  function bogotaToday() {
    return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Bogota" }).format(new Date());
  }
  function utcDate(iso) { var p = iso.split("-"); return new Date(Date.UTC(+p[0], +p[1] - 1, +p[2])); }

  function dateLabel(c) {
    if (!c.date) return "Sin fecha confirmada";
    var parts = new Intl.DateTimeFormat("es-CO", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" })
      .formatToParts(utcDate(c.date));
    var o = {};
    parts.forEach(function (p) { o[p.type] = p.value.replace(/\./g, ""); });
    var s = o.weekday + " " + o.day + " " + o.month;
    if (c.date.slice(0, 4) !== bogotaToday().slice(0, 4)) s += " " + c.date.slice(0, 4);
    if (c.time) s += " · " + c.time;
    return s;
  }
  function monthLabel(ym) {
    if (ym === "sin-fecha") return "Sin fecha";
    var p = ym.split("-");
    return MONTHS[+p[1] - 1] + " " + p[0];
  }
  function minPrice(c) {
    var m = null;
    (c.links || []).forEach(function (l) {
      if (typeof l.price_min === "number" && (m === null || l.price_min < m)) m = l.price_min;
    });
    return m;
  }
  function monthKey(c) { return c.date ? c.date.slice(0, 7) : "sin-fecha"; }
  function isNew(c) {
    var f = Date.parse(c.first_seen);
    return !isNaN(f) && !isNaN(updatedMs) && updatedMs - f <= NEW_WINDOW_MS;
  }
  function hue(city) {
    if (Object.prototype.hasOwnProperty.call(CITY_HUE, city)) return CITY_HUE[city];
    var h = 0, s = String(city || "");
    for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 360;
    return h;
  }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function placeholder(city) {
    var d = el("div", "concert-placeholder");
    d.style.setProperty("--h", String(hue(city)));
    var svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    var path = document.createElementNS(SVG_NS, "path");
    path.setAttribute("d", "M12 3v10.55A4 4 0 1 0 14 17V7h4V3h-6z");
    svg.appendChild(path);
    d.appendChild(svg);
    return d;
  }

  function imageFor(c) {
    var links = c.links || [];
    for (var i = 0; i < links.length; i++) {
      var u = imageById[links[i].event_id];
      if (u) return u;
    }
    return null;
  }

  function card(c) {
    var a = el("article", "concert");
    a.setAttribute("data-id", c.id);
    a.setAttribute("data-date", c.date || "");
    a.setAttribute("data-city", c.city || "");
    a.style.setProperty("--h", String(hue(c.city)));

    var media = el("div", "concert-media");
    var src = safeUrl(imageFor(c));
    if (src) {
      var img = el("img", "concert-img");
      img.loading = "lazy";
      img.referrerPolicy = "no-referrer";
      img.alt = "";
      img.addEventListener("load", function () { img.classList.add("loaded"); });
      img.addEventListener("error", function () {
        if (img.parentNode) img.parentNode.replaceChild(placeholder(c.city), img);
      });
      img.src = src;
      media.appendChild(img);
    } else {
      media.appendChild(placeholder(c.city));
    }
    media.appendChild(el("div", "concert-fade"));
    media.appendChild(el("span", "concert-date", dateLabel(c)));
    var badges = el("div", "badges");
    if (isNew(c)) badges.appendChild(el("span", "badge-new", "Nuevo"));
    if (c.status === "sold_out") badges.appendChild(el("span", "badge-soldout", "Agotado"));
    if (badges.childNodes.length) media.appendChild(badges);
    var over = el("div", "concert-over");
    over.appendChild(el("span", "city-pill", c.city || ""));
    over.appendChild(el("h2", "concert-title", c.title || ""));
    if (c.venue) over.appendChild(el("p", "concert-venue", c.venue));
    media.appendChild(over);
    a.appendChild(media);

    var body = el("div", "concert-body");
    var price = minPrice(c);
    if (price !== null) body.appendChild(el("p", "concert-price", price === 0 ? "Gratis" : "desde " + money(price)));
    var links = el("div", "links");
    (c.links || []).forEach(function (l) {
      var href = safeUrl(l.url);
      if (!href) return;
      var lk = el("a", "concert-link src-" + String(l.source || "").replace(/[^a-z0-9_-]/gi, ""), sourceName(l.source));
      lk.href = href;
      lk.target = "_blank";
      lk.rel = "noopener";
      links.appendChild(lk);
    });
    body.appendChild(links);
    a.appendChild(body);
    return a;
  }

  function fillSelect(id, pairs, allLabel) {
    var s = $(id);
    while (s.firstChild) s.removeChild(s.firstChild);
    var o = el("option", null, allLabel); o.value = ""; s.appendChild(o);
    pairs.forEach(function (p) { var x = el("option", null, p[1]); x.value = p[0]; s.appendChild(x); });
  }
  function uniqSorted(arr) {
    var seen = {}, out = [];
    arr.forEach(function (v) { if (v && !seen[v]) { seen[v] = 1; out.push(v); } });
    return out.sort(collator.compare);
  }
  function pairs(arr) { return arr.map(function (v) { return [v, v]; }); }

  function buildFilters() {
    fillSelect("f-city", pairs(uniqSorted(concerts.map(function (c) { return c.city; }))), "Todas");
    var srcs = [];
    concerts.forEach(function (c) { (c.links || []).forEach(function (l) { srcs.push(l.source); }); });
    var srcPairs = uniqSorted(srcs).map(function (s) { return [s, sourceName(s)]; })
      .sort(function (a, b) { return collator.compare(a[1], b[1]); });
    fillSelect("f-source", srcPairs, "Todas");
    fillSelect("f-venue", pairs(uniqSorted(concerts.map(function (c) { return c.venue; }))), "Todos");
    var months = uniqSorted(concerts.filter(function (c) { return c.date; }).map(monthKey));
    var mp = months.map(function (m) { return [m, monthLabel(m)]; });
    if (concerts.some(function (c) { return !c.date; })) mp.push(["sin-fecha", "Sin fecha"]);
    fillSelect("f-month", mp, "Todos");
  }

  function readParams() {
    var q = new URLSearchParams(location.search);
    PARAMS.forEach(function (p) {
      var v = q.get(p[0]);
      if (v) $(p[1]).value = v; // an unknown option value leaves the select on "Todas"
    });
  }
  function syncUrl() {
    var q = new URLSearchParams();
    PARAMS.forEach(function (p) { var v = $(p[1]).value; if (v) q.set(p[0], v); });
    var s = q.toString();
    history.replaceState(null, "", location.pathname + (s ? "?" + s : ""));
  }

  function fillCards(box, list, headings) {
    while (box.firstChild) box.removeChild(box.firstChild);
    var frag = document.createDocumentFragment();
    var last = "";
    list.forEach(function (c) {
      if (headings && c.date && monthKey(c) !== last) {
        last = monthKey(c);
        frag.appendChild(el("h3", "month-head", monthLabel(last)));
      }
      frag.appendChild(card(c));
    });
    box.appendChild(frag);
  }

  function render() {
    var city = $("f-city").value, source = $("f-source").value, venue = $("f-venue").value,
      month = $("f-month").value, q = norm($("f-search").value.trim());
    var list = concerts.filter(function (c) {
      if (city && c.city !== city) return false;
      if (venue && c.venue !== venue) return false;
      if (month && monthKey(c) !== month) return false;
      if (source && !(c.links || []).some(function (l) { return l.source === source; })) return false;
      if (q && norm(c.title).indexOf(q) < 0 && norm(c.venue).indexOf(q) < 0) return false;
      return true;
    });
    var dated = list.filter(function (c) { return c.date; }),
      undated = list.filter(function (c) { return !c.date; });
    fillCards($("concerts"), dated, true);
    fillCards($("undated-list"), undated);
    $("undated").hidden = undated.length === 0;
    var link = $("undated-link");
    link.hidden = undated.length === 0;
    link.textContent = undated.length + " sin fecha confirmada";
    $("count").textContent = dated.length === 1 ? "1 concierto" : dated.length + " conciertos";
    $("empty").hidden = list.length !== 0;
    syncUrl();
  }

  function cmp(a, b) {
    if (a.date !== b.date) {
      if (!a.date) return 1;
      if (!b.date) return -1;
      return a.date < b.date ? -1 : 1;
    }
    var ta = a.time || "", tb = b.time || "";
    if (ta !== tb) return ta < tb ? -1 : 1;
    return collator.compare(a.title || "", b.title || "");
  }

  function init(data) {
    if (!data || !Array.isArray(data.concerts)) throw new Error("bad data");
    updatedMs = Date.parse(data.updated);
    if (!isNaN(updatedMs)) {
      $("updated").textContent = "Actualizado: " + new Intl.DateTimeFormat("es-CO", {
        timeZone: "America/Bogota", dateStyle: "long", timeStyle: "short"
      }).format(new Date(updatedMs));
    }
    (data.events || []).forEach(function (e) {
      if (e && e.image && !imageById[e.id]) imageById[e.id] = e.image;
    });
    var today = bogotaToday();
    concerts = data.concerts.filter(function (c) {
      if (c.status === "removed" || c.status === "past") return false;
      if (c.date && c.date < today) return false;
      return true;
    }).sort(cmp);
    buildFilters();
    readParams();
    PARAMS.forEach(function (p) {
      var node = $(p[1]);
      node.addEventListener(p[1] === "f-search" ? "input" : "change", render);
    });
    render();
    document.body.setAttribute("data-state", "ready");
  }

  fetch("data/events.json", { cache: "no-cache" })
    .then(function (r) { if (!r.ok) throw new Error("http " + r.status); return r.json(); })
    .then(init)
    .catch(function () {
      document.body.setAttribute("data-state", "error");
      fail("No se pudieron cargar los conciertos. Intenta de nuevo más tarde.");
    });
})();

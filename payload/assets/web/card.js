// Titelkarten. Dieselbe Seite für "Starting Soon", "BRB", "Ending" und "Verbindung weg" (window.DC_CARD.kind).
// Gestaltung: Überschrift aus der Maske, Zeit in Martian Mono, unten eine Wellenform wie in der DJ-Software. Der Abspielkopf wandert
// mit dem Countdown bis zum "Drop". Texte lassen sich in config.js unter "cards" überschreiben.
(function () {
  var cfg = window.DC_CONFIG || {}, D = window.DC, kind = window.DC_CARD.kind, el = D.el;
  var DEF = {
    starting: { eyebrow: "STARTING SOON", head: "GLEICH\nGEHT'S LOS", sub: "Mach es dir bequem, wir starten in Kürze", label: "STARTET IN", done: "ES GEHT LOS", cue: "CUE", end: "DROP", count: true, minutesKey: "startMinutes", atKey: "startAt" },
    brb: { eyebrow: "PAUSE", head: "BIN GLEICH\nZURÜCK", sub: "Kurze Pause, bleib dran", label: "ZURÜCK IN", done: "GLEICH GEHT'S WEITER", cue: "PAUSE", end: "WEITER", count: true, minutesKey: "brbMinutes", atKey: "brbAt" },
    ending: { eyebrow: "STREAM BEENDET", head: "DANKE FÜRS\nZUSCHAUEN", sub: "Bis zum nächsten Mal", cue: "SET", end: "ENDE", end_state: true },
    lost: { eyebrow: "SIGNAL VERLOREN", head: "VERBINDUNG\nUNTERBROCHEN", sub: "Gleich geht's weiter, bitte kurz warten", cue: "", end: "", lost: true }
  };
  var t = Object.assign({}, DEF[kind], (cfg.cards || {})[kind]);
  if (t.lost) document.body.classList.add("lost");
  var card = document.getElementById("card");

  // --- Aufbau -----------------------------------------------------------------
  var head = el("div", "", card); head.id = "head";
  var row = el("div", "row", head);
  var eyebrow = el("span", "tag", row, t.eyebrow);
  var rule = el("i", "rule", row), ruleFill = el("i", "", rule);
  var handle = el("span", "tag muted", row, cfg.handle || "@dc_onair");
  var headline = el("h1", "disp", head); headline.id = "headline";
  var lines = String(t.head).split("\n").map(function (s) { var m = el("span", "mask l", headline); return { mask: m, chars: D.chars(m, s.toUpperCase()) }; });
  var subMask = el("p", "mask", head); subMask.id = "sub"; var sub = el("span", "", subMask, t.sub);
  var label, digits, done, cols = [], clock;
  if (t.count) {
    clock = el("div", "", card); clock.id = "clock";
    label = el("span", "tag", clock, t.label);
    digits = el("div", "", clock); digits.id = "digits";
    done = el("div", "disp", clock, t.done); done.id = "done";
    ["0", "0", ":", "0", "0"].forEach(function (c) {
      var n;
      if (c === ":") { n = el("div", "colon", digits); } else { n = el("div", "d", digits); el("span", "", n, c); }
      cols.push(n);
    });
  }
  var wave = el("div", "", card); wave.id = "wave";
  var cv = el("canvas", "", wave); cv.width = 1680; cv.height = 176;
  var ends = el("div", "ends", wave); el("span", "tag", ends, t.cue || ""); el("span", "tag", ends, t.end || "");
  var ctx = cv.getContext("2d");

  function fitHeadline() { // lange Wörter: Schrift verkleinern, bis die breiteste Zeile passt
    headline.style.fontSize = "150px";
    var widest = 0; lines.forEach(function (l) { widest = Math.max(widest, l.mask.scrollWidth); });
    if (widest > 1380) headline.style.fontSize = Math.floor(150 * 1380 / widest) + "px";
  }
  fitHeadline();

  // --- Wellenform ---------------------------------------------------------------
  var N = 240, PITCH = 7, BW = 3.4, MID = 70, MAXH = 132;
  function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; var x = Math.imul(seed ^ seed >>> 15, 1 | seed); x = x + Math.imul(x ^ x >>> 7, 61 | x) ^ x; return ((x ^ x >>> 14) >>> 0) / 4294967296; }; }
  var amp = [], rand = rng(kind.length * 977 + 11);
  for (var i = 0; i < N; i++) {
    var p = i / N, base;
    if (p < .30) base = .24 + .22 * (p / .30);
    else if (p < .62) base = .46 + .36 * ((p - .30) / .32);
    else if (p < .74) base = .13;
    else base = .94;
    amp.push(base * (.58 + .42 * rand()) * (i % 8 === 0 ? 1 : .88));
  }
  var grad = ctx.createLinearGradient(0, 0, cv.width, 0); grad.addColorStop(0, "#c8f31d"); grad.addColorStop(1, "#ff6200");
  var introAt = performance.now(), progress = 0, finished = false, blink = 0;
  function frame(now) {
    ctx.clearRect(0, 0, cv.width, cv.height);
    var ph = (t.end_state ? 1 : progress) * N, beat = Math.pow(Math.max(0, Math.cos((now / 1000) * 2 * Math.PI * 2.07)), 6);
    for (var i = 0; i < N; i++) {
      var ip = Math.min(Math.max((now - introAt - i * 3.2) / 900, 0), 1); ip = ip >= 1 ? 1 : 1 - Math.pow(2, -10 * ip);
      var a = t.lost ? .05 + .02 * Math.sin(i * .5 + now / 900) : amp[i];
      var near = ph - i, boost = 1;
      if (!t.lost && ((near >= 0 && near < 30) || finished)) boost = 1 + .16 * beat * (finished ? 1 : 1 - near / 30);
      var h = Math.max(a * MAXH * boost * ip, 2);
      ctx.fillStyle = t.lost ? "rgba(236,230,214,.2)" : (i <= ph || finished) ? grad : "rgba(236,230,214,.24)";
      ctx.fillRect(i * PITCH, MID - h / 2, BW, h);
    }
    for (var k = 0; k <= N / 6; k++) { // Teilstriche wie bei einer Zeitleiste
      ctx.fillStyle = "rgba(236,230,214," + (k % 5 === 0 ? .42 : .2) + ")";
      ctx.fillRect(k * 6 * PITCH, 150, 1.5, k % 5 === 0 ? 14 : 8);
    }
    var x = Math.min(ph, N) * PITCH - 1;
    if (t.lost) { blink = Math.floor(now / 600) % 2; x = cv.width / 2; }
    if (!(t.lost && !blink)) {
      ctx.fillStyle = t.lost ? "#ff6200" : "#ece6d6"; ctx.fillRect(x, 0, 2, 142);
      ctx.fillStyle = t.lost ? "#ff6200" : "#c8f31d"; ctx.fillRect(x - 4, -1, 10, 10);
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);

  // --- Eingang ------------------------------------------------------------------
  function intro() {
    introAt = performance.now();
    ruleFill.animate([{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { duration: 1100, easing: D.OUT, fill: "both" });
    eyebrow.parentNode.style.opacity = 1;
    eyebrow.animate([{ opacity: 0, transform: "translateY(8px)" }, { opacity: 1, transform: "none" }], { duration: 800, easing: D.OUT, fill: "both" });
    handle.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 900, delay: 300, easing: "ease-out", fill: "both" });
    lines.forEach(function (l, n) { D.rise(l.chars, { delay: 200 + n * 170, stagger: 40, duration: 1100 }); });
    D.riseNode(sub, { delay: 750 + lines.length * 120, duration: 900 });
    if (clock) {
      label.animate([{ opacity: 0, transform: "translateY(10px)" }, { opacity: 1, transform: "none" }], { duration: 800, delay: 900, easing: D.OUT, fill: "both" });
      digits.animate([{ transform: "translateY(60%)", opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 1000, delay: 950, easing: D.OUT, fill: "both" });
    }
  }

  // --- Countdown ----------------------------------------------------------------
  var end = 0, total = 1, timer = null, shown = "";
  function roll(col, ch) {
    var old = col.firstElementChild; if (old.textContent === ch) return;
    var neu = el("span", "", col, ch);
    old.animate([{ transform: "translateY(0)" }, { transform: "translateY(-100%)" }], { duration: 320, easing: D.OUT, fill: "forwards" });
    neu.animate([{ transform: "translateY(100%)" }, { transform: "translateY(0)" }], { duration: 320, easing: D.OUT, fill: "forwards" })
      .finished.then(function () { old.remove(); neu.style.transform = "none"; });
  }
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function startCount() {
    var now = Date.now(), minutes = Number(cfg[t.minutesKey]) || 5, at = cfg[t.atKey] || "";
    if (/^\d{1,2}:\d{2}$/.test(at)) {
      var p = at.split(":"), d = new Date(); d.setHours(+p[0], +p[1], 0, 0);
      if (d.getTime() <= now) d.setDate(d.getDate() + 1);
      end = d.getTime();
    } else end = now + minutes * 60000;
    total = Math.max(end - now, 1); finished = false; progress = 0;
    document.body.classList.remove("finished"); clearInterval(timer);
    tick(); timer = setInterval(tick, 100);
  }
  function tick() {
    var left = Math.max(end - Date.now(), 0), sec = Math.ceil(left / 1000);
    var text = pad(Math.floor(sec / 60)) + pad(sec % 60);
    if (text !== shown) { var idx = [0, 1, 3, 4]; for (var i = 0; i < 4; i++) roll(cols[idx[i]], text[i]); shown = text; }
    progress = 1 - left / total;
    if (left <= 0) {
      finished = true; clearInterval(timer); document.body.classList.add("finished");
      done.animate([{ transform: "translateY(60%)", opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 900, easing: D.OUT });
    }
  }

  function start() { intro(); if (t.count) startCount(); }
  // OBS meldet, wenn die Quelle sichtbar wird: dann alles von vorn
  window.addEventListener("obsSourceActivated", start);
  start();
})();

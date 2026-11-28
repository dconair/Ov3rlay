// Gemeinsame Bausteine für Bewegung: Zeilen und Buchstaben steigen aus einer Maske, Haarlinien ziehen sich auf,
// Zeiten sind lang beim Hereinkommen und kurz beim Hinausgehen. Kein Überschwingen.
(function (w) {
  var OUT = "cubic-bezier(.16,1,.3,1)", IN = "cubic-bezier(.7,0,.84,0)";
  var sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  function el(tag, cls, parent, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; if (parent) parent.append(n); return n; }
  // zerlegt einen Text in Buchstaben (je ein inline-block), damit sie einzeln aufsteigen können
  function chars(node, text) {
    node.textContent = ""; var list = [];
    String(text).split("").forEach(function (c) { var s = el("span", "ch", node, c === " " ? " " : c); list.push(s); });
    return list;
  }
  // Buchstaben steigen aus der Maske (yPercent 115 -> 0), gestaffelt
  function rise(list, o) {
    o = o || {};
    return Promise.all(list.map(function (c, i) {
      return c.animate([{ transform: "translateY(115%)" }, { transform: "none" }],
        { duration: o.duration || 900, delay: (o.delay || 0) + i * (o.stagger == null ? 36 : o.stagger), easing: OUT, fill: "both" }).finished;
    }));
  }
  function riseNode(node, o) {
    o = o || {};
    return node.animate([{ transform: "translateY(115%)" }, { transform: "none" }], { duration: o.duration || 800, delay: o.delay || 0, easing: OUT, fill: "both" }).finished;
  }
  function lift(nodes, o) { // hinaus: nach oben aus der Maske, kurz
    o = o || {};
    return Promise.all([].concat(nodes).map(function (n, i) {
      return n.animate([{ transform: "none" }, { transform: "translateY(-115%)" }], { duration: o.duration || 380, delay: (o.delay || 0) + i * 40, easing: IN, fill: "both" }).finished;
    }));
  }
  // schrumpft eine Schrift, bis die Breite passt
  function fit(node, maxW, startPx) {
    node.style.fontSize = startPx + "px";
    var wide = node.scrollWidth;
    if (wide > maxW) node.style.fontSize = Math.floor(startPx * maxW / wide) + "px";
  }
  w.DC = { OUT: OUT, IN: IN, sleep: sleep, el: el, chars: chars, rise: rise, riseNode: riseNode, lift: lift, fit: fit };
})(window);

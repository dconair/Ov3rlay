// Alerts: Warteschlange. Die Haarlinie zieht sich aus der Mitte auf, Beschriftung und Name steigen aus der Maske
// (Buchstabe für Buchstabe), danach die Zeile. Die Linie läuft als Zeitanzeige ab, am Ende gehen alle Zeilen kurz nach oben hinaus.
(function () {
  var cfg = window.DC_CONFIG || {};
  var stage = document.getElementById("stage");
  var queue = [], busy = false;
  var LABEL = { follow: "NEUER FOLLOWER", sub: "NEUES ABO", tip: "TIP", raid: "RAID", cheer: "BITS" };
  var D = window.DC, sleep = D.sleep, el = D.el;

  function detail(e) {
    var parts = [];
    if (e.type === "tip" && e.amount) parts.push(e.amount);
    if (e.type === "raid" && e.amount) parts.push(e.amount + " Zuschauer im Anmarsch");
    if (e.type === "sub" && e.amount) parts.push(e.amount + " Monate");
    if (e.type === "cheer" && e.amount) parts.push(e.amount + " Bits");
    if (e.type === "follow") parts.push("Willkommen im Set.");
    if (e.message) parts.push(e.message);
    return parts.join(" · ");
  }

  async function play(e) {
    var seconds = (cfg.alertSeconds || 6) * 1000;
    var box = el("div", "alert " + (e.type || "follow"), stage);
    var scrim = el("div", "scrim", box);
    var tagMask = el("div", "mask", box), tag = el("span", "tag", tagMask, LABEL[e.type] || "ALERT");
    var nameMask = el("div", "name disp mask", box);
    var msgMask = el("div", "msg mask", box), msg = el("span", "", msgMask, detail(e));
    var hair = el("div", "hair", box), fill = el("i", "", hair);

    var text = String(e.name || "").toUpperCase().slice(0, 22);
    var list = D.chars(nameMask, text);
    D.fit(nameMask, 1480, 132);
    list.forEach(function (c) { c.style.transform = "translateY(115%)"; });
    tag.style.transform = msg.style.transform = "translateY(115%)";

    scrim.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 700, easing: D.OUT, fill: "forwards" });
    fill.animate([{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { duration: 900, easing: D.OUT, fill: "forwards" });
    await sleep(140);
    D.riseNode(tag, { duration: 700 });
    await sleep(110);
    D.rise(list, { stagger: 38, duration: 950 });
    await sleep(430);
    D.riseNode(msg, { duration: 800 });

    // Haarlinie läuft als Zeitanzeige ab (Rest der Zeit bis zum Hinausgehen)
    var hold = Math.max(seconds - 1300, 600);
    fill.getAnimations().forEach(function (a) { a.finish(); });
    fill.animate([{ transform: "scaleX(1)", transformOrigin: "0 50%" }, { transform: "scaleX(0)", transformOrigin: "0 50%" }], { duration: hold + 700, easing: "linear", fill: "forwards" });
    await sleep(hold);

    // hinaus: kurz und gespiegelt
    D.lift([tag, msg], { duration: 360 });
    D.lift(list, { duration: 380, delay: 60 });
    await sleep(240);
    await scrim.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 420, easing: "ease-in", fill: "forwards" }).finished;
    box.remove();
  }

  async function run() {
    if (busy) return; busy = true;
    while (queue.length) { try { await play(queue.shift()); } catch (err) { console.error(err); } await sleep(350); }
    busy = false;
  }

  // Öffentliche Schnittstelle: window.dcAlert({type:"follow|sub|tip|raid|cheer", name:"...", amount:"...", message:"..."})
  window.dcAlert = function (e) { queue.push(e || {}); run(); };
  window.addEventListener("message", function (ev) { if (ev.data && ev.data.dcAlert) window.dcAlert(ev.data.dcAlert); });

  // Vorschau: außerhalb von OBS (Doppelklick auf die Datei) oder mit demo:true in config.js
  var inObs = typeof window.obsstudio !== "undefined";
  if (!inObs || cfg.demo) {
    var demo = [{ type: "follow", name: "mara_k" }, { type: "sub", name: "nico", amount: 3, message: "Mehr Bass!" },
      { type: "tip", name: "tom_93", amount: "5,00 €", message: "Spiel den Track nochmal" }, { type: "raid", name: "DJ_Lea", amount: 42 }];
    var n = 0; setTimeout(function loop() { window.dcAlert(demo[n++ % demo.length]); setTimeout(loop, 8500); }, 700);
  }
})();

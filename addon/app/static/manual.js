/* "Guarda come si fa": the manual inside Family Hub. Shared by the panel and the guests' web app
 * (copied there as panel-manual.js by scripts/sync_guest_panel.py).
 *
 * The texts of every section are here with the app (manual-data.js, made from
 * tools/tutorials/manual.json), so they are read without internet too. The videos are on the
 * project's GitHub Pages and nothing is asked of it until somebody opens a section's window:
 * then its picture, and the film only when "play" is pressed. No cookies, no other service.
 *
 * GitHub is never told where Family Hub is opened from. The page sends no referrer, and the
 * subtitles are not asked of GitHub: a file of theirs would need "crossorigin", and then the
 * browser sends this page's address as Origin. They are the texts here, at the times that
 * manual.json gives (the films are made to follow them); each language has its own film.
 *
 * The page says who is looking: a child or an invited person sees only what they can use.
 */
(function (root) {
  "use strict";

  var DATA = root.FH_MANUAL;
  var WORDS = {
    it: { watch: "Guarda come si fa", all: "Manuale e video", steps: "Passo per passo", close: "Chiudi",
      back: "Tutti i video", offline: "Serve internet per il video", failed: "Il video non si apre ora. Qui sotto trovi gli stessi passi.",
      retry: "Riprova", intro: "Brevi video senza voce, con i sottotitoli. Sotto ogni video ci sono gli stessi passi, scritti." },
    de: { watch: "So geht's", all: "Handbuch und Videos", steps: "Schritt für Schritt", close: "Schließen",
      back: "Alle Videos", offline: "Für das Video brauchst du Internet", failed: "Das Video lässt sich gerade nicht öffnen. Unten stehen dieselben Schritte.",
      retry: "Erneut versuchen", intro: "Kurze Videos ohne Ton, mit Untertiteln. Unter jedem Video stehen dieselben Schritte als Text." },
    en: { watch: "See how it works", all: "Manual and videos", steps: "Step by step", close: "Close",
      back: "All videos", offline: "The video needs internet", failed: "The video does not open right now. The same steps are below.",
      retry: "Try again", intro: "Short videos with no voice, with subtitles. Below each video are the same steps, written." }
  };
  var NAMES = { it: "Italiano", de: "Deutsch", en: "English" };

  var page = { box: "dialog", lang: function () { return "en"; }, who: function () { return {}; } };
  var places = [];
  var overlay = null;
  var before = null;   // what had the focus, to give it back
  var shown = null;    // the section on screen, "" for the list
  var fromList = false;

  // English for a language that has no texts and no subtitles.
  function lang() {
    var code = String(page.lang() || "").slice(0, 2).toLowerCase();
    return Object.prototype.hasOwnProperty.call(WORDS, code) ? code : "en";
  }
  function word(key) { return WORDS[lang()][key]; }

  function make(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }
  function press(text, className, action) {
    var node = make("button", className, text);
    node.type = "button";
    node.addEventListener("click", action);
    return node;
  }

  function find(id) {
    return DATA.sections.filter(function (s) { return s.id === id; })[0] || null;
  }

  // who: { adult }, { caps } for an invited person, { hidden: [ids] } for anybody else.
  function allowed(section) {
    var who = page.who() || {};
    if (!section) return false;
    if (who.adult) return true;
    if (who.caps) return section.guest === "any" || !!(section.guest && who.caps[section.guest]);
    return !!section.child && (who.hidden || []).indexOf(section.id) === -1;
  }
  function sections() { return DATA.sections.filter(allowed); }
  function stepsOf(section) {
    var adult = !!(page.who() || {}).adult;
    return section.steps.filter(function (step) { return adult || !step.adult; });
  }

  // ----- the button beside a title ------------------------------------------------------------

  // title: the heading; which: the section's id, or a function that says it (null: no button).
  function place(title, which) {
    // A title that was drawn again: its old button is gone with it.
    places = places.filter(function (item) { return item.button.isConnected; });
    var row = make("div", "help-row");
    title.parentNode.insertBefore(row, title);
    row.appendChild(title);
    var found = { which: which, button: null };
    found.button = press("", "btn help-btn", function () { open(current(found)); });
    row.appendChild(found.button);
    places.push(found);
    paint(found);
    return found.button;
  }
  function current(item) { return typeof item.which === "function" ? item.which() : item.which; }
  function paint(item) {
    var section = find(current(item));
    var may = allowed(section);
    item.button.hidden = !may;
    item.button.setAttribute("data-help", may ? section.id : "");
    item.button.textContent = "▶ " + word("watch");
    item.button.title = may ? section.title[lang()] : "";
  }
  // The language, the person or the window's content changed.
  function refresh() {
    places.forEach(paint);
    if (overlay && !overlay.hidden) draw();
  }

  // ----- the window ---------------------------------------------------------------------------

  function build() {
    overlay = make("div", "overlay");
    overlay.id = "help-overlay";
    overlay.hidden = true;
    var box = make("section", page.box + " help-box");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-labelledby", "help-title");
    var title = make("h2");
    title.id = "help-title";
    title.tabIndex = -1;  // the window opens at its top, whatever the screen's height
    var body = make("div", "dialog-body");
    body.id = "help-body";
    var foot = make("div", "dialog-foot actions");
    foot.id = "help-foot";
    [title, body, foot].forEach(function (part) { box.appendChild(part); });
    overlay.appendChild(box);
    overlay.addEventListener("click", function (event) { if (event.target === overlay) close(); });
    // Before the page's own Escape, which would close the window underneath.
    root.addEventListener("keydown", function (event) {
      if (event.key !== "Escape" || overlay.hidden) return;
      event.stopImmediatePropagation();
      event.preventDefault();
      close();
    }, true);
    root.addEventListener("online", redrawVideo);
    root.addEventListener("offline", redrawVideo);
    document.body.appendChild(overlay);
  }

  function byId(id) { return document.getElementById(id); }

  function stop() {
    var film = overlay && overlay.querySelector("video");
    if (!film) return;
    film.pause();
    film.removeAttribute("src");  // what is still on its way is not downloaded
    film.load();
  }

  function video(section) {
    var holder = make("div", "help-video " + section.shape);
    holder.id = "help-video";
    if (root.navigator.onLine === false) {
      holder.appendChild(message(word("offline")));
      return holder;
    }
    var film = make("video");
    film.controls = true;
    film.setAttribute("playsinline", "");
    film.preload = "none";
    film.setAttribute("referrerpolicy", "no-referrer");  // as the whole page (index.html)
    film.setAttribute("aria-label", section.title[lang()]);
    film.poster = DATA.base + lang() + "/" + section.id + ".jpg";
    film.src = DATA.base + lang() + "/" + section.id + ".mp4";
    subtitles(film, section);
    film.addEventListener("error", function () {
      if (!film.parentNode || !film.getAttribute("src")) return;
      holder.textContent = "";
      var offline = root.navigator.onLine === false;
      holder.appendChild(message(word(offline ? "offline" : "failed")));
      if (!offline) holder.appendChild(press(word("retry"), "btn", redrawVideo));
    });
    holder.appendChild(film);
    return holder;
  }
  // On from the start; the film's own button turns them off.
  function subtitles(film, section) {
    if (!film.addTextTrack || !root.VTTCue) return;
    var track = film.addTextTrack("subtitles", NAMES[lang()], lang()), now = 0;
    section.steps.forEach(function (step) {
      now += step.lead;
      track.addCue(new root.VTTCue(now, now + step.seconds, step[lang()]));
      now += step.seconds;
    });
    track.mode = "showing";
    // A newer film than this Family Hub: better no subtitles than wrong ones (the steps are below).
    film.addEventListener("loadedmetadata", function () {
      if (Math.abs(film.duration - now - DATA.end) > 0.5) track.mode = "disabled";
    });
  }
  function message(text) {
    var line = make("p", "help-offline", text);
    line.setAttribute("role", "status");
    return line;
  }
  function redrawVideo() {
    var old = byId("help-video");
    if (!old || !shown || overlay.hidden) return;
    var film = old.querySelector("video");
    // A film already on screen stays: what it loaded can still be watched.
    if (film && film.readyState > 0) return;
    old.parentNode.replaceChild(video(find(shown)), old);
  }

  function draw() {
    stop();
    var body = byId("help-body"), foot = byId("help-foot"), section = shown ? find(shown) : null;
    body.textContent = "";
    foot.textContent = "";
    body.scrollTop = 0;
    overlay.firstChild.scrollTop = 0;
    byId("help-title").textContent = section ? section.title[lang()] : word("all");
    if (section) {
      body.appendChild(video(section));
      body.appendChild(make("h3", "", word("steps")));
      var steps = make("ol", "help-steps");
      stepsOf(section).forEach(function (step) { steps.appendChild(make("li", "", step[lang()])); });
      body.appendChild(steps);
      if (fromList) foot.appendChild(press(word("back"), "btn", list));
    } else {
      body.appendChild(make("p", "hint", word("intro")));
      var all = make("div", "help-list");
      sections().forEach(function (item) {
        var button = press("▶ " + item.title[lang()], "btn", function () { fromList = true; shown = item.id; draw(); byId("help-title").focus(); });
        button.setAttribute("data-section", item.id);
        all.appendChild(button);
      });
      body.appendChild(all);
    }
    var end = press(word("close"), "btn btn-primary", close);
    end.id = "help-close";
    foot.appendChild(end);
  }

  function show(id) {
    if (!overlay) build();
    if (overlay.hidden) before = document.activeElement;
    shown = id;
    overlay.hidden = false;
    draw();
    byId("help-title").focus();
  }
  function open(id) {
    if (!allowed(find(id))) return;
    fromList = false;
    show(id);
  }
  function list() { show(""); }
  function close() {
    if (!overlay || overlay.hidden) return;
    stop();
    overlay.hidden = true;
    shown = null;
    if (before && before.focus) before.focus();
  }

  root.FHManual = {
    init: function (options) { Object.keys(options).forEach(function (key) { page[key] = options[key]; }); },
    place: place,
    refresh: refresh,
    open: open,
    list: list,
    close: close,
    title: function () { return word("all"); },
    sections: function () { return sections().map(function (s) { return s.id; }); }
  };
})(window);

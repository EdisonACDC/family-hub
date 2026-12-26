/* Family Hub guest web app, "Completa" (0.10.0b2; works without internet since 0.12.0b4): the panel of Home Assistant, unchanged
 * (panel-app.js, panel.css: copies of the add-on's files), talking to this bridge instead of the
 * add-on's WebSocket. The bridge answers the panel's requests with the guests' API only
 * (/api/family_hub/guest/api/...), with the phone's own token. Home Assistant checks every
 * request and filters everything (Regola Zero) on the server: what is not allowed never
 * reaches this page, and whatever the panel asks beyond that is refused here and there.
 * The phone never has a Home Assistant token. */
(function () {
  "use strict";

  var BASE = "/api/family_hub/guest/";
  var API = BASE + "api/";
  var DB_NAME = "family-hub-guest";
  var DB_STORE = "kv";
  var POLL = 60000;
  var CACHE_MS = 15000;
  var MAX_DAYS = 62;
  var WASTE_CAL = "family_hub_guest_waste";

  var db = null;
  var token = null;
  var me = null;
  var socket = null;
  var known = {};      // the guest's appointments seen last, by id (to change them)
  var cache = {};      // GET answers for a few seconds: the panel asks the same thing often
  var pollTimer = null;
  var offline = false;  // the last try to reach Family Hub failed: the copy on the phone is shown
  var outboxList = [];  // appointments added without internet, not sent yet (offline.js)

  // "Semplice" (or no calendar): only "Spese di casa" opens here, by itself, and closing it goes
  // back to the simple web app.
  var alone = false;

  html().classList.add("fh-invited");

  function html() { return document.documentElement; }
  function f(key) { return window.FH_I18N ? window.FH_I18N.f(key) : key; }
  function pad(n) { return n < 10 ? "0" + n : "" + n; }
  function ymd(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function day(text) {
    var p = String(text).slice(0, 10).split("-");
    return new Date(parseInt(p[0], 10), parseInt(p[1], 10) - 1, parseInt(p[2], 10));
  }
  function addDays(d, n) { var x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x; }

  // ----- what the phone keeps (the same store as the simple web app) -----------------------

  function openDb() {
    return new Promise(function (resolve) {
      try {
        var request = window.indexedDB.open(DB_NAME, 1);
        request.onupgradeneeded = function () { request.result.createObjectStore(DB_STORE); };
        request.onsuccess = function () { db = request.result; resolve(); };
        request.onerror = function () { resolve(); };
        request.onblocked = function () { resolve(); };
      } catch (e) { resolve(); }
    });
  }

  function dbGet(key) {
    return new Promise(function (resolve) {
      if (!db) { resolve(null); return; }
      try {
        var request = db.transaction(DB_STORE, "readonly").objectStore(DB_STORE).get(key);
        request.onsuccess = function () { resolve(request.result === undefined ? null : request.result); };
        request.onerror = function () { resolve(null); };
      } catch (e) { resolve(null); }
    });
  }

  function dbPut(key, value) {
    if (!db) return;
    try { db.transaction(DB_STORE, "readwrite").objectStore(DB_STORE).put(value, key); } catch (e) { /* this visit only */ }
  }

  // ----- without internet --------------------------------------------------------------------

  var strip = null;
  var lastAt = 0;

  function ensureStrip() {
    if (strip || !document.body) return strip;
    strip = document.createElement("div");
    strip.id = "fh-offline-strip";
    strip.setAttribute("role", "status");
    strip.hidden = true;
    var top = document.getElementById("topbar");
    document.body.insertBefore(strip, top || document.body.firstChild);
    return strip;
  }

  function showStrip() {
    var box = ensureStrip();
    if (!box) return;
    window.FHOffline.copy().then(function (saved) {
      var at = saved && saved.at ? saved.at : lastAt;
      var text = f("invitedOffline");
      if (at) {
        var when = new Intl.DateTimeFormat((me && me.language) || undefined, { day: "numeric", month: "short",
          hour: "2-digit", minute: "2-digit", hour12: !!(me && me.time_format === "12h") }).format(new Date(at));
        text += " · " + f("invitedLastUpdate").replace("{when}", when);
      }
      box.textContent = text;
      box.hidden = !offline;
    });
  }

  function setOffline(value) {
    if (offline === value) { if (value) showStrip(); return; }
    offline = value;
    if (value) showStrip(); else if (strip) strip.hidden = true;
    // Back online: the panel asks again (and the queue is sent).
    if (!value && socket && socket.readyState === 1) socket.emit({ type: "state_changed" });
  }

  function toast(text) {
    var box = document.getElementById("fh-toast");
    if (!box) {
      box = document.createElement("div");
      box.id = "fh-toast";
      box.setAttribute("role", "status");
      document.body.appendChild(box);
    }
    box.textContent = text;
    box.hidden = false;
    window.clearTimeout(toast.timer);
    toast.timer = window.setTimeout(function () { box.hidden = true; }, 3500);
  }

  function refreshOutbox() {
    return window.FHOffline.outbox().then(function (list) { outboxList = list; return list; });
  }

  function sentToast(n) {
    toast(n === 1 ? f("invitedSentOne") : f("invitedSentMany").replace("{n}", String(n)));
  }

  // Sends what is waiting. force: also what waits for its next try (the connection came back).
  function flushOutbox(force) {
    return window.FHOffline.flush({ force: !!force }).then(function (result) {
      if (result.busy) return;
      return refreshOutbox().then(function () {
        if (result.auth) { leave(); return; }  // the simple web app asks Family Hub and decides
        if (result.refused) loadMe().then(tellPanel).catch(function () { /* at the next look */ });
        if (result.expenses) {
          toast(f("invitedSentExpenses"));
          if (socket && socket.readyState === 1) socket.emit({ type: "state_changed" });
        }
        if (result.sent) {
          sentToast(result.sent);
          forget();
          if (socket && socket.readyState === 1) socket.emit({ type: "state_changed" });
        }
      });
    }).catch(function () { /* the next try will do */ });
  }

  window.addEventListener("online", function () { poll(true); });
  if (window.BroadcastChannel) {
    new window.BroadcastChannel("fh-guest").onmessage = function (event) {
      var data = event.data || {};
      if (data.type !== "outbox") return;
      refreshOutbox().then(function () {
        if (data.from === "sw" && data.sent) sentToast(data.sent);
        if (data.from === "sw" && data.expenses) toast(f("invitedSentExpenses"));
        forget();
        if (socket && socket.readyState === 1) socket.emit({ type: "state_changed" });
      });
    };
  }

  // Back to the simple web app: it says what is wrong (no access, waiting, offline...).
  function leave() {
    window.clearInterval(pollTimer);
    window.location.replace(BASE);
  }

  // ----- the guests' API ---------------------------------------------------------------------

  function netError() {
    var err = new Error("offline");
    err.network = true;
    err.code = "offline";
    return err;
  }

  function api(method, path, body) {
    if (window.navigator.onLine === false) return Promise.reject(netError());
    var headers = { "Accept": "application/json", "Authorization": "Bearer " + token };
    if (body !== undefined) headers["Content-Type"] = "application/json";
    // A call that hangs (a bad connection) ends as a network error after a while.
    var controller = window.AbortController ? new window.AbortController() : null;
    var timer = controller ? window.setTimeout(function () { controller.abort(); }, 25000) : null;
    return fetch(API + path, {
      method: method, headers: headers, cache: "no-store", credentials: "omit",
      referrerPolicy: "no-referrer",
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller ? controller.signal : undefined
    }).then(function (response) {
      if (timer) window.clearTimeout(timer);
      return response.json().catch(function () { return {}; }).then(function (data) {
        if (response.status === 401) leave();
        if (!response.ok) {
          var err = new Error(data.error || "http_" + response.status);
          err.code = response.status === 403 ? "forbidden" : data.error || "unknown";
          err.status = response.status;
          throw err;
        }
        return data;
      });
    }, function () {
      if (timer) window.clearTimeout(timer);
      throw netError();
    });
  }

  // A GET whose last answer stays on the phone: without internet the panel gets that copy.
  function readThrough(path, loose) {
    return api("GET", path).then(function (data) {
      window.FHOffline.keep(path, data);
      return data;
    }, function (err) {
      if (!err.network) throw err;
      return window.FHOffline.kept(path, loose).then(function (saved) {
        if (saved) return saved.data;
        throw err;
      });
    });
  }

  function cachedGet(path) {
    var hit = cache[path];
    if (hit && Date.now() - hit.at < CACHE_MS) return hit.promise;
    var promise = api("GET", path);
    cache[path] = { at: Date.now(), promise: promise };
    promise.catch(function () { delete cache[path]; });
    return promise;
  }

  function forget() { cache = {}; }

  function refuse(code) {
    var err = new Error(code || "forbidden");
    err.code = code || "forbidden";
    return Promise.reject(err);
  }

  // ----- who this phone is, as the panel's "identity" and "theme" -------------------------

  function feature(name) { return !!(me && me.features && me.features[name]); }

  function caps() {
    var calendar = feature("calendar");
    return {
      calendar: calendar,
      add: calendar && (me.permission === "add" || me.permission === "edit_own"),
      edit: calendar && me.permission === "edit_own",
      lists: feature("lists") && (me.lists || []).length > 0,
      lists_edit: (me.lists || []).some(function (l) { return l.edit; }),
      waste: feature("waste"),
      weather: feature("weather"),
      shifts: !!me.has_shifts,
      expenses: mayExpenses(me) ? me.expenses : ""
    };
  }

  function identity() {
    return { type: "identity", role: "invited", caps: caps(), user_name: me.name || "",
      person_id: me.own_person || "" };
  }

  function theme() {
    return { type: "theme", theme: me.theme || "auto", language: me.language,
      time_format: me.time_format, first_weekday: me.first_weekday,
      week_from_today: me.week_from_today !== false };
  }

  function mayExpenses(data) { return !!data && (data.expenses === "view" || data.expenses === "edit"); }

  // Only "Completa" with the calendar lives here, and "Spese di casa" for a phone that has it;
  // anything else is the simple web app.
  function belongsHere(data) {
    if (!data || data.status !== "active") return false;
    if (data.mode === "full" && data.features && data.features.calendar) return !alone || mayExpenses(data);
    return alone && mayExpenses(data);
  }

  // What the address asks for: #spese, #expense=<id>, #letter=<id>, #load=<id>.
  function wanted() {
    var m = /^#(spese|expense|letter|load)(?:=([0-9a-f]{32}))?$/.exec(window.location.hash || "");
    return m ? { kind: m[1], id: m[2] || "" } : null;
  }
  function openWanted(want) {
    try { window.history.replaceState(null, "", window.location.pathname + (alone ? "#spese" : "")); } catch (e) { /* the address stays */ }
    if (!want || !caps().expenses) return;
    if (want.id) window.FHExpenses.openAt(want.id, want.kind); else window.FHExpenses.open();
  }

  // A phone that lost the permission (or may only read) keeps nothing of it.
  function tidyExpenses(data) {
    if (data.expenses === "edit") return;
    window.FHOffline.dropExpenses(!mayExpenses(data)).then(refreshOutbox);
  }

  function loadMe() {
    return api("GET", "me").then(function (data) {
      if (data.token) { token = data.token; dbPut("token", token); }
      tidyExpenses(data);
      dbPut("me", data);
      if (!belongsHere(data)) { leave(); throw new Error("elsewhere"); }
      var before = me ? JSON.stringify(caps()) + me.theme + me.language : "";
      me = data;
      return before !== JSON.stringify(caps()) + me.theme + me.language;
    });
  }

  // ----- the panel's requests ----------------------------------------------------------------

  function persons() {
    return (me.persons || []).map(function (p) {
      var own = p.id === me.own_person;
      return { id: p.id, name: p.name, color: p.color, role: own ? "guest" : "", has_shifts: own && !!me.has_shifts };
    });
  }

  function calendars() {
    var found = [];
    if (feature("calendar")) {
      (me.categories || []).forEach(function (c) {
        found.push({ entity_id: "family_hub_guest_" + c.id, name: c.name, category_id: c.id,
          external: false, persons: persons(), shared_users: [] });
      });
    }
    if (feature("calendar")) {
      // External calendars allowed to this phone (school, Google, ICS): read only.
      (me.externals || []).forEach(function (x) {
        found.push({ entity_id: "family_hub_guest_" + x.id, name: x.name, category_id: "", external: true,
          type: x.type || "altro", color: x.color || "#64748B", persons: (x.persons || []).slice() });
      });
    }
    if (feature("waste")) {
      found.push({ entity_id: WASTE_CAL, name: f("invitedWaste"), category_id: "", external: true,
        type: "rifiuti", color: "#64748B", persons: [] });
    }
    return found;
  }

  function categoryName(id) {
    var c = (me.categories || []).filter(function (x) { return x.id === id; })[0];
    return c ? c.name : "";
  }

  function externalEvent(item) {
    return { summary: item.title, start: item.start, end: item.end, location: item.location || "",
      record_id: "", person_ids: (item.persons || []).slice(), external: true };
  }

  // One appointment of the guests' API as the panel draws it.
  function panelEvent(item) {
    known[item.id] = item;
    return {
      summary: item.status === "pending" ? item.title + " (" + f("invitedPending") + ")" : item.title,
      start: item.start,
      end: item.end,
      location: item.location || "",
      record_id: item.id,
      version: item.version || "",
      person_ids: (item.persons || []).slice(),
      shift_id: item.shift_id || "",
      description: item.note || "",
      category_id: item.category,
      calendar: categoryName(item.category),
      added_by: item.added_by || "",
      mine: !!item.mine,
      private: false,
      chosen: !!item.chosen
    };
  }

  // The dates of a series of chosen dates, as the panel reads them (the ones this phone may see).
  function chosenDates(uid) {
    var item = known[uid];
    return (item && item.dates ? item.dates : []).map(function (d) {
      return { record_id: d.id, start: d.start, end: d.end };
    });
  }

  function wasteEvents(days) {
    var list = [];
    days.forEach(function (d) {
      (d.items || []).forEach(function (w) {
        list.push({ summary: w.label, start: d.date, end: ymd(addDays(day(d.date), 1)), location: "",
          record_id: "", person_ids: [], external: true, waste: w.type || "altro",
          waste_label: w.label, waste_icon: w.icon || w.type || "", waste_color: w.color });
      });
    });
    return list;
  }

  // An appointment still on the phone, as the panel draws it (dashed, with a cloud).
  function queuedPanelEvent(item) {
    known[item.id] = item;
    return {
      summary: item.title,
      start: item.start,
      end: item.end,
      location: item.location || "",
      record_id: item.id,
      version: "",
      person_ids: (item.persons || []).slice(),
      shift_id: "",
      description: item.note || "",
      category_id: item.category,
      calendar: categoryName(item.category),
      added_by: "",
      mine: true,
      private: false,
      chosen: false,
      queued: true,
      queued_failed: !!item.failed,
      queued_note: item.failed ? reasonText(item.reason) : ""
    };
  }

  function reasonText(code) {
    var key = "err_" + (code === "invalid" ? "unknown" : code);
    var text = f(key);
    return text === key ? f("err_unknown") : text;
  }

  // The live appointments of the days, or (no connection) the copy kept on the phone.
  function liveEvents(from, days, query) {
    return cachedGet("events?" + query).then(function (data) {
      setOffline(false);
      var list = data.events || [];
      lastAt = Date.now();
      // The copy of these days is replaced by this answer; the rest of the range is renewed now
      // and then. What Family Hub no longer shows this phone leaves the phone.
      window.FHOffline.patchCopy(from, days, list).then(function () {
        return window.FHOffline.syncCopy(function (path) { return api("GET", path); });
      }).catch(function () { /* the copy stays as it was */ });
      return list;
    }, function (err) {
      if (!err.network) throw err;
      setOffline(true);
      return window.FHOffline.copy().then(function (saved) {
        return window.FHOffline.eventsIn(saved, from, days);
      });
    });
  }

  function events(start, end) {
    var from = day(start);
    var days = Math.round((day(end) - from) / 86400000);
    days = Math.max(1, Math.min(MAX_DAYS, days));
    var query = "from=" + ymd(from) + "&days=" + days;
    var result = {};
    var jobs = [];
    if (feature("calendar")) {
      jobs.push(liveEvents(from, days, query).then(function (list) {
        list.forEach(function (item) {
          var key = "family_hub_guest_" + item.category;
          (result[key] = result[key] || []).push(item.external ? externalEvent(item) : panelEvent(item));
        });
        // What was added without internet and is not sent yet.
        window.FHOffline.items(outboxList).filter(function (item) {
          return window.FHOffline.overlaps(item, from, days);
        }).forEach(function (item) {
          var key = "family_hub_guest_" + item.category;
          (result[key] = result[key] || []).push(queuedPanelEvent(item));
        });
      }));
    }
    if (feature("waste")) {
      jobs.push(readThrough("waste?" + query, true).then(function (data) {
        result[WASTE_CAL] = wasteEvents(data.days || []);
      }).catch(function () { result[WASTE_CAL] = []; }));
    }
    return Promise.all(jobs).then(function () { return result; });
  }

  // The panel's form, as the guests' API takes it: one person, one day.
  function guestEvent(data, current) {
    var people = data.persons || (current ? current.persons : []);
    if (people.length !== 1) return null;
    var start = String(data.start || (current && current.start) || "");
    var end = String(data.end || (current && current.end) || "");
    var allDay = start.length === 10;
    var body = {
      title: data.summary || (current && current.title) || "",
      person: people[0],
      category: data.category || (current && current.category) || "",
      date: start.slice(0, 10),
      all_day: allDay,
      location: current ? current.location || "" : "",
      note: current ? current.note || "" : ""
    };
    // The version the panel read: if the appointment is another by now, the change is refused.
    if (current && (data.version || current.version)) body.version = data.version || current.version;
    if (!allDay) {
      body.start = start.slice(11, 16);
      body.end = end.slice(11, 16);
    }
    if (data.dates) {
      // Chosen dates: each one with its own times. The web app takes the dates instead of one day.
      delete body.date;
      delete body.start;
      delete body.end;
      delete body.all_day;
      body.dates = data.dates.map(function (d) {
        var text = String(d.start);
        if (text.length === 10) return { date: text, all_day: true };
        return { date: text.slice(0, 10), start: text.slice(11, 16), end: String(d.end).slice(11, 16), all_day: false };
      });
    }
    // "Solo questo", "Questo e i successivi" or "Tutti" for a series of chosen dates.
    if (current && data.recurrence_range !== undefined) body.scope = data.recurrence_range || "";
    return body;
  }

  // Added without internet (or when the connection fails): kept on the phone, sent later.
  function queueEvent(body, clientId) {
    return window.FHOffline.enqueue(body, clientId).then(refreshOutbox).then(function () {
      forget();
      window.FHOffline.requestSync();
      return null;
    });
  }

  function service(name, data) {
    data = data || {};
    var current = data.uid ? known[data.uid] : null;
    var queued = current && current.queued ? current.queued : "";
    if (name === "add_event") {
      var body = guestEvent(data, null);
      if (!body) return refuse("one_person");
      // Sent at once with its own client_id (random, made here): if the answer gets lost and it
      // is sent again, Family Hub makes no second appointment.
      var clientId = window.FHOffline.newId();
      if (offline && window.navigator.onLine === false) return queueEvent(body, clientId);
      return api("POST", "events", Object.assign({}, body, { client_id: clientId })).then(function () {
        forget();
        return null;
      }, function (err) {
        if (!err.network) throw err;
        setOffline(true);
        return queueEvent(body, clientId);
      });
    }
    if (name === "update_event") {
      if (!current) return refuse("not_found");
      var change = guestEvent(data, current);
      if (!change) return refuse("one_person");
      if (queued) {
        // Still on the phone: it changes on the phone only.
        delete change.scope;
        delete change.version;
        return window.FHOffline.update(queued, change).then(refreshOutbox).then(function () {
          forget();
          window.FHOffline.requestSync();
          return null;
        });
      }
      return api("PUT", "events/" + encodeURIComponent(data.uid), change).then(function () { forget(); return null; });
    }
    if (name === "delete_event") {
      if (queued) {
        return window.FHOffline.remove(queued).then(refreshOutbox).then(function () { forget(); return null; });
      }
      var read = current;
      var version = data.version || (read && read.version) || "";
      var query = [];
      if (version) query.push("version=" + encodeURIComponent(version));
      if (data.recurrence_range) query.push("scope=" + encodeURIComponent(data.recurrence_range));
      return api("DELETE", "events/" + encodeURIComponent(data.uid) + (query.length ? "?" + query.join("&") : ""))
        .then(function () { forget(); return null; });
    }
    return refuse();
  }

  function todoLists() {
    return Promise.resolve((caps().lists ? me.lists : []).map(function (l) {
      return { entity_id: l.id, name: l.name };
    }));
  }

  function todoItems(data) {
    return data.items ? data.items.map(function (i) {
      return { uid: i.id, summary: i.summary, status: i.done ? "completed" : "needs_action" };
    }) : [];
  }

  function shifts() {
    return readThrough("shifts?from=" + ymd(new Date()) + "&days=1", true).then(function (data) {
      var own = me.own_person;
      var name = ((me.persons || []).filter(function (p) { return p.id === own; })[0] || {}).name || me.name;
      var calendar = { id: "own", name: me.shifts_calendar || f("cardShift") };
      var models = {};
      models[own] = (data.types || []).map(function (s) {
        return { id: s.id, name: s.name, start: s.start, end: s.end, code: s.code || "", category: calendar.id };
      });
      return { shifts: models, categories: [calendar], persons: [{ id: own, name: name }],
        time_format: me.time_format };
    });
  }

  // ----- shifts from a photo: only this phone's own person, never the AI or the secret address ---

  function dataToBlob(text) {
    var raw = window.atob(String(text || ""));
    var bytes = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
    var type = bytes[0] === 0x89 ? "image/png" : bytes[0] === 0x52 ? "image/webp"
      : bytes[4] === 0x66 && bytes[5] === 0x74 ? "image/heic" : "image/jpeg";
    return new Blob([bytes], { type: type });
  }

  function photoState() {
    return api("GET", "shifts/photo/state").then(function (d) {
      var persons = {};
      persons[me.own_person] = Object.assign({}, d.settings || {}, { ready: d.ready || "" });
      return { entity: "", entities: [], persons: persons, history: d.history || [],
        questions: d.questions || [], types: d.types || [], own: me.own_person };
    });
  }

  function photoOp(payload) {
    switch (payload.op) {
      case "shift_photo_state": return photoState();
      case "shift_photo_save":
        if ("entity" in payload) return refuse();
        return api("PUT", "shifts/photo/settings", { name: payload.name || "", aliases: payload.aliases || [],
          auto: payload.auto !== false }).then(function () { return {}; });
      case "shift_photo_import":
        return window.FHOffline.sendPhoto(dataToBlob(payload.image)).then(function (r) {
          if (r.error) { var err = new Error(r.error); err.code = r.error; throw err; }
          return { status: r.queued ? "queued" : "received" };
        });
      case "shift_photo_undo":
        return api("POST", "shifts/photo/undo", { id: payload.item }).then(function () { forget(); return {}; });
      case "shift_photo_confirm":
        return api("POST", "shifts/photo/confirm", { id: payload.item }).then(function () { forget(); return {}; });
      case "shift_photo_answer":
        return api("POST", "shifts/photo/answer", { id: payload.item, choice: payload.choice })
          .then(function () { forget(); return {}; });
      default: return refuse();   // the secret address is for adults only
    }
  }

  // ----- "Spese di casa": only with the permission; Home Assistant checks it at every request ---

  function expenseError(code) { return Promise.reject(Object.assign(new Error(code), { code: code })); }

  // What waits on the phone, by kind and (for an entry) by what it does.
  function waiting(kind, op) {
    return outboxList.filter(function (e) { return e.kind === kind && (!op || e.op === op); });
  }
  function waitingFor(id) {
    return outboxList.filter(function (e) { return e.client_id === id && window.FHOffline.isExpense(e); })[0] || null;
  }

  function withWaiting(found) {
    if (!found.settings || !found.settings.enabled) return found;
    var entries = waiting("expense", "item_save").map(function (e) {
      return Object.assign({ id: "q-" + e.client_id, state: "active", missing: [], files: [], last: null, ends_days: null,
        cancel_days: null }, e.payload, { queued: e.client_id, failed: e.state === "failed", reason: e.reason });
    });
    return Object.assign({}, found, { items: entries.concat(found.items || []),
      loads: waiting("doc").reverse().map(localLoad).concat(found.loads || []) });
  }
  function localLoad(e) {
    return { id: e.client_id, at: new Date(e.at).toISOString(), source: "app", who: "", kind: "", name: "", item: "", local: true,
      status: e.state === "failed" ? "failed" : "queued", reason: e.reason || "", pages: e.files.length, can_undo: false };
  }

  // Once online, the other pages too: without internet everything can be read, not only what was
  // opened. At most every two minutes.
  var fullAt = 0;
  function keepAll(state) {
    if (!state.settings || !state.settings.enabled || Date.now() - fullAt < 120000) return;
    fullAt = Date.now();
    api("GET", "expenses/history").then(function (data) {
      window.FHOffline.keep("expenses/history", data);
      return api("GET", "expenses/summary");
    }).then(function (sums) {
      window.FHOffline.keep("expenses/summary", sums);
      return (sums.years || []).slice(0, 4).reduce(function (before, year) {
        return before.then(function () {
          return api("GET", "expenses/summary?year=" + year).then(function (one) {
            window.FHOffline.keep("expenses/summary?year=" + year, one);
          });
        });
      }, Promise.resolve());
    }).catch(function () { fullAt = 0; });
  }

  function expenseHistory(data) {
    var query = data.item ? "?item=" + encodeURIComponent(data.item) : data.year ? "?year=" + data.year : "";
    return api("GET", "expenses/history" + query).catch(function (err) {
      if (!err.network) throw err;
      setOffline(true);
      return window.FHOffline.kept("expenses/history").then(function (saved) {
        if (!saved) throw err;
        var rows = saved.data.rows.filter(function (r) {
          return (!data.item || r.item === data.item) && (!data.year || r.date.slice(0, 4) === String(data.year));
        });
        return { rows: rows, count: rows.length };
      });
    }).then(function (found) {
      var mine = waiting("expense", "payment_save").filter(function (e) { return !data.item || e.payload.item === data.item; });
      return { rows: mine.map(function (e) {
        return { id: "q-" + e.client_id, item: e.payload.item, date: e.payload.date, amount: e.payload.amount, note: e.payload.note || "",
          auto: false, queued: e.client_id, failed: e.state === "failed" };
      }).concat(found.rows), count: found.count + mine.length };
    });
  }

  function kept() { return refreshOutbox().then(function () { window.FHOffline.requestSync(); }); }

  // New expenses and payments wait on the phone; whatever changes something that is there already
  // needs Home Assistant.
  function expenseWrite(op, data) {
    var fresh = (op === "item_save" || op === "payment_save") && !data.id && !data.load && !data.upload && !(data.attach || []).length;
    var clientId = window.FHOffline.newId();
    var body = fresh ? Object.assign({}, data, { client_id: clientId }) : data;
    return api("POST", "expenses/" + op, body).then(function (result) {
      setOffline(false);
      return result;
    }, function (err) {
      if (!err.network) throw err;
      setOffline(true);
      if (!fresh) throw err;
      return window.FHOffline.enqueueExpense(op, data, clientId).then(kept).then(function () { return { queued: true }; });
    });
  }

  function expenses(op, data) {
    if (!caps().expenses) return refuse();
    data = Object.assign({}, data);
    var here = waitingFor(data.queued || data.id);
    switch (op) {
      case "state":
        return refreshOutbox().then(function () { return readThrough("expenses/state"); }).then(function (found) {
          if (!offline) keepAll(found);
          return withWaiting(found);
        });
      case "summary": return readThrough("expenses/summary" + (data.year ? "?year=" + data.year : ""));
      case "history": return expenseHistory(data);
      case "queue_drop": return window.FHOffline.remove(data.id).then(kept).then(function () { return {}; });
      case "item_save":
        if (here) {
          delete data.queued;
          return window.FHOffline.update(here.client_id, data).then(kept).then(function () { flushOutbox(true); return { queued: true }; });
        }
        return expenseWrite(op, data);
      case "load_get": return here ? Promise.resolve(localLoad(here)) : api("POST", "expenses/load_get", data);
      case "load_drop":
        return here ? window.FHOffline.remove(here.client_id).then(kept).then(function () { return {}; }) : expenseWrite(op, data);
      case "load_retry":
        return here ? window.FHOffline.retry(here.client_id).then(function () { return flushOutbox(true); }).then(function () { return { id: here.client_id }; })
          : expenseWrite(op, data);
      default: return expenseWrite(op, data);
    }
  }

  // The files of the panel's "Spese di casa": as a form, never as text in a message.
  window.FH_DOCS = {
    upload: function (blob, name) {
      return window.FHOffline.postFiles(token, "expenses/upload", [{ blob: blob, name: name }]).then(function (answer) {
        if (answer.status === 200) return answer.data.id;
        if (answer.status === 0) return expenseError("offline");
        return expenseError(answer.status === 403 ? "forbidden" : answer.data.error || "unknown");
      });
    },
    send: function (files) {
      return window.FHOffline.sendDocument(files, false).then(function (result) {
        if (result.error) return expenseError(result.error);
        return refreshOutbox().then(function () { return { id: result.id, status: result.queued ? "queued" : "reading" }; });
      });
    }
  };
  window.FH_CLOSED = function () { if (alone) leave(); };

  // Opened by "Condividi": what became of what was shared.
  function sharedResult() {
    if (!/[?&]shared=1/.test(window.location.search)) return false;
    var hash = window.location.hash;
    try { window.history.replaceState(null, "", window.location.pathname + hash); } catch (e) { /* the address stays */ }
    window.FHOffline.takeShareResult().then(function (saved) {
      var result = (saved && saved.result) || {};
      if (result.doc && caps().expenses && !result.error) {
        if (result.queued) window.FHExpenses.open(); else window.FHExpenses.followLoad(result.id);
      } else if (result.error) { toast(reasonText(result.error)); if (alone) window.FHExpenses.open(); }
      else if (result.sent || result.queued) toast(f(result.sent ? "photoReceived" : "photoQueued"));
    });
    return true;
  }

  function answer(payload) {
    var op = payload.op;
    if (op === "expenses") return expenses(String(payload["do"]), payload.data || {});
    if (/^shift_photo_/.test(op)) return caps().shifts ? photoOp(payload) : refuse();
    switch (op) {
      case "status": return Promise.resolve({});
      case "calendars": return Promise.resolve(calendars());
      case "events": return events(payload.start, payload.end);
      case "weather":
        if (!feature("weather")) return Promise.resolve(null);
        return readThrough("weather", true).then(function (w) {
          return { condition: w.condition, temperature: w.temperature, unit: w.unit || "°C",
            forecast: w.forecast || [] };
        });
      case "service": return service(payload.service, payload.data);
      case "chosen_dates": return Promise.resolve(chosenDates(payload.uid));
      case "todo_lists": return todoLists();
      case "todo_items":
        return readThrough("lists/" + encodeURIComponent(payload.entity_id)).then(todoItems);
      case "todo_add":
        return api("POST", "lists/" + encodeURIComponent(payload.entity_id), { add: payload.summary }).then(todoItems);
      case "todo_update":
        return api("POST", "lists/" + encodeURIComponent(payload.entity_id),
          { item: payload.item, done: !!payload.done }).then(todoItems);
      case "shifts": return shifts();
      case "shifts_save":
        return api("PUT", "shifts/types", { types: (payload.shifts || []).map(function (s) {
          return { id: s.id || "", name: s.name, start: s.start, end: s.end, code: s.code || "" };
        }) }).then(function () { forget(); return {}; });
      case "shifts_apply":
        return api("POST", "shifts/apply", { days: payload.days, shift_id: payload.shift_id || "" })
          .then(function (r) { forget(); return { inserted: r.written || 0, removed: 0 }; });
      default:
        // Condivisione, the guide, external calendars, settings, Home Assistant: never here.
        return refuse();
    }
  }

  // ----- the socket the panel opens (window.FH_SOCKET) ---------------------------------------

  function BridgeSocket() {
    socket = this;
    this.readyState = 0;
    this.onopen = null;
    this.onclose = null;
    this.onmessage = null;
    var self = this;
    openDb().then(function () {
      return Promise.all([dbGet("token"), dbGet("me")]);
    }).then(function (stored) {
      token = stored[0];
      if (!token) { leave(); return; }
      var want = wanted();
      alone = !!want && !belongsHere(stored[1]);
      html().classList.toggle("fh-alone", alone);
      if (!belongsHere(stored[1])) { leave(); return; }
      me = stored[1];
      function ready() {
        self.readyState = 1;
        self.emit(identity());
        self.emit(theme());
        if (self.onopen) self.onopen();
        addPushItem();
        pollTimer = window.setInterval(poll, POLL);
        flushOutbox(true);
        if (!sharedResult()) openWanted(want || (alone ? { kind: "spese" } : null));
      }
      return refreshOutbox().then(loadMe).then(ready, function (err) {
        if (err && err.network) {
          // No internet: the panel opens on the copy kept on the phone (what the family last
          // let it see), and adding still works.
          setOffline(true);
          ready();
          return;
        }
        if (err && err.message !== "elsewhere") leave();
      });
    });
  }

  BridgeSocket.OPEN = 1;
  BridgeSocket.prototype.emit = function (message) {
    if (this.onmessage) this.onmessage({ data: JSON.stringify(message) });
  };
  BridgeSocket.prototype.send = function (text) {
    var self = this;
    var payload = JSON.parse(text);
    answer(payload).then(function (result) {
      self.emit({ type: "result", id: payload.id, ok: true, result: result });
    }, function (err) {
      self.emit({ type: "result", id: payload.id, ok: false,
        error: err && err.network ? "offline" : (err && err.code) || "unknown" });
    });
  };
  BridgeSocket.prototype.close = function () { /* the page lives as long as the bridge */ };

  function tellPanel() { socket.emit(identity()); socket.emit(theme()); addPushItem(); }

  // A tapped notification, or an address changed in the open page.
  window.addEventListener("hashchange", function () { if (me && wanted()) openWanted(wanted()); });
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.addEventListener("message", function (event) {
      var data = event.data || {};
      if (data.type === "expense" && me) openWanted({ kind: String(data.kind), id: String(data.id) });
    });
  }

  // What changed in Home Assistant (or in this guest's permissions) is shown at the next look.
  function poll(force) {
    if ((document.hidden && force !== true) || !socket) return;
    loadMe().then(function (changed) {
      setOffline(false);
      forget();
      if (changed) tellPanel();
      socket.emit({ type: "state_changed" });
      return flushOutbox(force === true);
    }).catch(function (err) {
      // No internet for now: the next look tries again.
      if (err && err.network) setOffline(true);
      // Turned off or taken away: the simple web app says so and empties what the phone kept.
      else if (err && (err.status === 403 || err.status === 404)) leave();
    });
  }

  document.addEventListener("visibilitychange", function () { if (!document.hidden) poll(true); });

  // ----- notifications on this phone (asked only after a tap, from the menu) -----------------

  function keyBytes(base64) {
    var padding = "=".repeat((4 - (base64.length % 4)) % 4);
    var raw = window.atob((base64 + padding).replace(/-/g, "+").replace(/_/g, "/"));
    var out = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
    return out;
  }

  function pushSupported() {
    return "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
  }

  function addPushItem() {
    var old = document.getElementById("menu-push");
    if (old) old.remove();
    if (!me || !me.vapid || me.push || !pushSupported() || window.Notification.permission === "denied") return;
    var menu = document.getElementById("menu");
    if (!menu) return;
    var item = document.createElement("button");
    item.type = "button";
    item.className = "btn";
    item.id = "menu-push";
    item.textContent = f("invitedPush");
    item.addEventListener("click", function () {
      window.Notification.requestPermission().then(function (granted) {
        if (granted !== "granted") throw new Error("denied");
        return navigator.serviceWorker.ready;
      }).then(function (registration) {
        return registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(me.vapid) });
      }).then(function (subscription) {
        return api("POST", "push", { subscription: subscription.toJSON() });
      }).then(function (result) {
        me.push = !!result.push;
        dbPut("me", me);
        addPushItem();
      }).catch(function () { addPushItem(); });
    });
    menu.insertBefore(item, menu.querySelector(".menu-switch"));
  }

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register(BASE + "sw.js", { scope: BASE }).catch(function () { /* online only */ });
  }

  window.FH_SOCKET = BridgeSocket;
})();

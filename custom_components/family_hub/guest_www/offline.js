/* Family Hub guest web app, "works without internet" (0.12.0b4).
 *
 * Shared by the simple app (app.js), "Completa" (bridge.js) and the service worker (sw.js):
 *  - the copy of the appointments kept on the phone (30 days back, 90 ahead) and of the last
 *    answers of the other pages (lists, rubbish, weather, shifts);
 *  - the outbox: appointments added without internet, sent by themselves when it comes back.
 *
 * Privacy (Regola Zero): only what Family Hub gave THIS phone is kept. Every answer received
 * online REPLACES the copy (an appointment made private, a person taken away, leaves the phone
 * with the next answer). When the access ends the page empties the whole store, outbox included.
 * Nothing here is sent anywhere except to Family Hub, with the phone's own token. */
(function (root) {
  "use strict";

  var BASE = "/api/family_hub/guest/";
  var API = BASE + "api/";
  var DB_NAME = "family-hub-guest";
  var STORE = "kv";
  var PAST_DAYS = 30;
  var FUTURE_DAYS = 90;
  var CHUNK_DAYS = 60;            // the server answers at most 62 days at a time
  var COPY_EVERY_MS = 2 * 60000;  // how old the copy may get while the phone is online
  var BACKOFF_FIRST_MS = 5000;
  var BACKOFF_MAX_MS = 5 * 60000;
  var SEND_TIMEOUT_MS = 20000;
  var PHOTO_TIMEOUT_MS = 60000;
  var MAX_PHOTO_BYTES = 10 * 1024 * 1024;
  var MAX_DOC_BYTES = 40 * 1024 * 1024;   // all the pages of one document
  var MAX_READS = 40;
  var ID = /^[0-9a-f]{32}$/;
  var SYNC_TAG = "fh-outbox";

  // ----- the store (the same IndexedDB as the pages) ----------------------------------------

  var opening = null;

  function open() {
    if (opening) return opening;
    opening = new Promise(function (resolve) {
      try {
        var request = root.indexedDB.open(DB_NAME, 1);
        request.onupgradeneeded = function () { request.result.createObjectStore(STORE); };
        request.onsuccess = function () {
          var db = request.result;
          // Another page clearing or upgrading: open again the next time.
          db.onclose = function () { opening = null; };
          resolve(db);
        };
        request.onerror = function () { resolve(null); };
        request.onblocked = function () { resolve(null); };
      } catch (e) { resolve(null); }
    });
    return opening;
  }

  function get(key) {
    return open().then(function (db) {
      return new Promise(function (resolve) {
        if (!db) { resolve(null); return; }
        try {
          var request = db.transaction(STORE, "readonly").objectStore(STORE).get(key);
          request.onsuccess = function () { resolve(request.result === undefined ? null : request.result); };
          request.onerror = function () { resolve(null); };
        } catch (e) { resolve(null); }
      });
    });
  }

  // Reads, decides and writes in ONE transaction, so two pages (or the worker) never overwrite
  // each other. change(old) returns { write: newValue | null (delete) | undefined (leave), out }.
  function mutate(key, change) {
    return open().then(function (db) {
      return new Promise(function (resolve) {
        if (!db) { resolve(null); return; }
        try {
          var tx = db.transaction(STORE, "readwrite");
          var store = tx.objectStore(STORE);
          var out = null;
          var request = store.get(key);
          request.onsuccess = function () {
            var step = change(request.result === undefined ? null : request.result) || {};
            out = step.out === undefined ? null : step.out;
            if (step.write === null) store.delete(key);
            else if (step.write !== undefined) store.put(step.write, key);
          };
          tx.oncomplete = function () { resolve(out); };
          tx.onerror = tx.onabort = function () { resolve(null); };
        } catch (e) { resolve(null); }
      });
    });
  }

  function put(key, value) {
    return mutate(key, function () { return { write: value }; });
  }

  // ----- days -----------------------------------------------------------------------------

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function dayKey(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function fromKey(key) {
    var p = String(key).slice(0, 10).split("-");
    return new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]));
  }
  function addDays(d, n) { var c = new Date(d.getTime()); c.setDate(c.getDate() + n); return c; }
  function midnight(d) { return new Date(d.getFullYear(), d.getMonth(), d.getDate()); }

  // When an appointment starts and ends (an all-day end is the day after).
  function span(item) {
    var start;
    var end;
    if (item.all_day || String(item.start).length === 10) {
      start = fromKey(item.start);
      end = fromKey(item.end || item.start);
      if (end <= start) end = addDays(start, 1);
    } else {
      start = new Date(item.start);
      end = new Date(item.end);
      if (!(end > start)) end = new Date(start.getTime() + 1);
    }
    return { start: start, end: end };
  }

  function overlaps(item, from, days) {
    var s = span(item);
    var first = midnight(from);
    var last = addDays(first, days);
    return !isNaN(s.start) && s.start < last && s.end > first;
  }

  // ----- the copy of the appointments ---------------------------------------------------------

  function copy() { return get("copy"); }

  function covers(saved, from, days) {
    if (!saved || !saved.from || !saved.to) return false;
    var first = midnight(from);
    return first >= fromKey(saved.from) && addDays(first, days) <= fromKey(saved.to);
  }

  // The appointments of the copy that fall in the days asked for.
  function eventsIn(saved, from, days) {
    return ((saved && saved.events) || []).filter(function (item) { return overlaps(item, from, days); });
  }

  // Asks Family Hub for the whole range (a few calls) and REPLACES the copy with the answer.
  // fetchJson(path) is the page's own GET, with its token. A failed call keeps the old copy.
  function syncCopy(fetchJson, force) {
    return copy().then(function (saved) {
      var today = midnight(new Date());
      var fresh = saved && saved.day === dayKey(today) && Date.now() - saved.at < COPY_EVERY_MS;
      if (fresh && !force) return saved;
      var first = addDays(today, -PAST_DAYS);
      var calls = [];
      for (var offset = 0; offset < PAST_DAYS + FUTURE_DAYS; offset += CHUNK_DAYS) {
        var days = Math.min(CHUNK_DAYS, PAST_DAYS + FUTURE_DAYS - offset);
        calls.push("events?from=" + dayKey(addDays(first, offset)) + "&days=" + days);
      }
      return Promise.all(calls.map(function (path) { return fetchJson(path); })).then(function (answers) {
        var seen = {};
        var events = [];
        answers.forEach(function (answer) {
          ((answer && answer.events) || []).forEach(function (item) {
            var key = JSON.stringify(item);
            if (!seen[key]) { seen[key] = true; events.push(item); }
          });
        });
        var next = { at: Date.now(), day: dayKey(today), from: dayKey(first),
          to: dayKey(addDays(first, PAST_DAYS + FUTURE_DAYS)), events: events };
        return put("copy", next).then(function () { return next; });
      });
    });
  }

  // A view answered online: its days in the copy are REPLACED by what Family Hub just said, so
  // what it no longer shows this phone is gone from the copy at once, not at the next full sync.
  function patchCopy(from, days, events) {
    return mutate("copy", function (saved) {
      if (!saved || !covers(saved, from, days)) return {};
      var seen = {};
      var kept = (saved.events || []).filter(function (item) { return !overlaps(item, from, days); });
      events.forEach(function (item) {
        var key = JSON.stringify(item);
        if (!seen[key]) { seen[key] = true; kept.push(item); }
      });
      saved.events = kept;
      saved.at = Date.now();
      return { write: saved, out: saved };
    });
  }

  // The other answers (lists, rubbish, weather, shifts): the last one received online.
  function keep(path, data) {
    return mutate("reads", function (reads) {
      var all = reads || {};
      all[path] = { at: Date.now(), data: data };
      var names = Object.keys(all);
      if (names.length > MAX_READS) {
        names.sort(function (a, b) { return all[b].at - all[a].at; });
        names.slice(MAX_READS).forEach(function (name) { delete all[name]; });
      }
      return { write: all };
    });
  }

  // loose: with no exact answer, the newest of the same page (rubbish: another day's query).
  function kept(path, loose) {
    return get("reads").then(function (all) {
      if (!all) return null;
      if (all[path]) return all[path];
      if (!loose) return null;
      var head = path.split("?")[0];
      var best = null;
      Object.keys(all).forEach(function (name) {
        if (name.split("?")[0] === head && (!best || all[name].at > best.at)) best = all[name];
      });
      return best;
    });
  }

  // Everything this module keeps: the copy, the last answers and the outbox.
  function clearAll() {
    return Promise.all(["copy", "reads", "outbox", "outbox_lock", "share_result"].map(function (key) {
      return mutate(key, function () { return { write: null }; });
    }));
  }

  // The expenses are no longer for this phone (or only to be read): their copy and what waits to be
  // sent leave it at once, the documents too.
  function dropExpenses(readsToo) {
    var jobs = [change(function (all) {
      for (var i = all.length - 1; i >= 0; i--) if (isExpense(all[i])) all.splice(i, 1);
    })];
    if (readsToo) {
      jobs.push(mutate("reads", function (reads) {
        if (!reads) return {};
        Object.keys(reads).forEach(function (path) { if (path.indexOf("expenses/") === 0) delete reads[path]; });
        return { write: reads };
      }));
    }
    return Promise.all(jobs);
  }
  function isExpense(entry) { return entry.kind === "expense" || entry.kind === "doc"; }

  // ----- the outbox -------------------------------------------------------------------------

  function newId() {
    var bytes = new Uint8Array(16);
    root.crypto.getRandomValues(bytes);
    var text = "";
    for (var i = 0; i < bytes.length; i++) text += (bytes[i] < 16 ? "0" : "") + bytes[i].toString(16);
    return text;
  }

  function outbox() { return get("outbox").then(function (list) { return Array.isArray(list) ? list : []; }); }

  function change(fn) {
    return mutate("outbox", function (list) {
      var all = Array.isArray(list) ? list : [];
      var out = fn(all);
      return { write: all, out: out };
    });
  }

  // payload: what the form sends to POST /events (without client_id).
  function enqueue(payload, clientId) {
    var entry = { client_id: clientId && ID.test(clientId) ? clientId : newId(), payload: payload, at: Date.now(), state: "queued", tries: 0,
      next_at: 0, reason: "" };
    return change(function (all) { all.push(entry); return entry; });
  }

  function update(clientId, payload) {
    return change(function (all) {
      all.forEach(function (entry) {
        if (entry.client_id !== clientId) return;
        entry.payload = payload;
        entry.state = "queued";
        entry.tries = 0;
        entry.next_at = 0;
        entry.reason = "";
      });
    });
  }

  function remove(clientId) {
    return change(function (all) {
      var index = all.map(function (e) { return e.client_id; }).indexOf(clientId);
      if (index !== -1) all.splice(index, 1);
    });
  }

  // "Riprova": back in the queue, to be sent now.
  function retry(clientId) {
    return change(function (all) {
      all.forEach(function (entry) {
        if (entry.client_id !== clientId) return;
        entry.state = "queued";
        entry.tries = 0;
        entry.next_at = 0;
        entry.reason = "";
      });
    });
  }

  function mark(clientId, patch) {
    return change(function (all) {
      all.forEach(function (entry) {
        if (entry.client_id === clientId) Object.keys(patch).forEach(function (k) { entry[k] = patch[k]; });
      });
    });
  }

  // The queued appointments as the pages draw them (one per chosen date).
  function items(entries) {
    var list = [];
    entries.forEach(function (entry) {
      if (entry.kind) return;   // a photo, an expense or a document is not an appointment
      var p = entry.payload || {};
      var dates = Array.isArray(p.dates) && p.dates.length ? p.dates : [p];
      dates.forEach(function (d, index) {
        var allDay = !!d.all_day;
        var day = d.date;
        if (!day) return;
        list.push({
          id: "q-" + entry.client_id + (index ? "-" + index : ""),
          queued: entry.client_id,
          failed: entry.state === "failed",
          reason: entry.reason || "",
          title: p.title || "",
          persons: p.person ? [p.person] : [],
          category: p.category || "",
          location: p.location || "",
          note: p.note || "",
          all_day: allDay,
          start: allDay ? day : day + "T" + (d.start || "00:00") + ":00",
          end: allDay ? dayKey(addDays(fromKey(day), 1)) : day + "T" + (d.end || d.start || "00:00") + ":00",
          mine: true,
          status: "queued",
          added_by: ""
        });
      });
    });
    return list;
  }

  // ----- sending ------------------------------------------------------------------------------

  function withLock(job) {
    var locks = root.navigator && root.navigator.locks;
    if (locks && locks.request) {
      return locks.request("fh-guest-outbox", { ifAvailable: true }, function (lock) {
        return lock ? job() : { busy: true };
      });
    }
    // Without Web Locks: a short lease in the store (the server also ignores a repeated client_id).
    return mutate("outbox_lock", function (taken) {
      var now = Date.now();
      if (taken && now - taken < 60000) return { out: false };
      return { write: now, out: true };
    }).then(function (got) {
      if (!got) return { busy: true };
      function release() { return mutate("outbox_lock", function () { return { write: null }; }); }
      return job().then(function (result) { return release().then(function () { return result; }); },
        function (err) { return release().then(function () { throw err; }); });
    });
  }

  // One POST with the phone's token. Never throws: status 0 when Family Hub was not reached.
  function send(token, path, body, type, ms) {
    var controller = root.AbortController ? new root.AbortController() : null;
    var timer = controller ? root.setTimeout(function () { controller.abort(); }, ms) : null;
    var headers = { "Accept": "application/json", "Authorization": "Bearer " + token };
    if (type) headers["Content-Type"] = type;
    return root.fetch(API + path, {
      method: "POST", headers: headers, body: body, cache: "no-store", credentials: "omit",
      referrerPolicy: "no-referrer", signal: controller ? controller.signal : undefined
    }).then(function (response) {
      return response.json().catch(function () { return {}; }).then(function (data) {
        if (timer) root.clearTimeout(timer);
        return { status: response.status, data: data || {} };
      });
    }, function () {
      if (timer) root.clearTimeout(timer);
      return { status: 0, data: {} };
    });
  }

  // The pages of a contract or a bill, all in one form. files: [{ blob, name }].
  function postFiles(token, path, files) {
    var form = new root.FormData();
    files.forEach(function (file) { form.append("file", file.blob, file.name || "document"); });
    return send(token, path, form, "", PHOTO_TIMEOUT_MS * 2);
  }
  function docPath(entry) {
    return "expenses/send?id=" + entry.client_id + (entry.shared ? "&from=share" : "");
  }

  // A photo of the work table goes as the picture itself (never in a URL), with the phone's token.
  function postPhoto(token, entry) {
    var controller = root.AbortController ? new root.AbortController() : null;
    var timer = controller ? root.setTimeout(function () { controller.abort(); }, PHOTO_TIMEOUT_MS) : null;
    return root.fetch(API + "shifts/photo/send", {
      method: "POST",
      headers: { "Accept": "application/json", "Content-Type": entry.mime || "image/jpeg",
        "Authorization": "Bearer " + token },
      body: entry.blob,
      cache: "no-store",
      credentials: "omit",
      referrerPolicy: "no-referrer",
      signal: controller ? controller.signal : undefined
    }).then(function (response) {
      if (timer) root.clearTimeout(timer);
      return response.json().catch(function () { return {}; }).then(function (data) {
        return { status: response.status, data: data || {} };
      });
    }, function () {
      if (timer) root.clearTimeout(timer);
      return { status: 0, data: {} };
    });
  }

  function post(token, entry) {
    if (entry.kind === "photo") return postPhoto(token, entry);
    if (entry.kind === "doc") return postFiles(token, docPath(entry), entry.files);
    if (entry.kind === "expense") {
      return send(token, "expenses/" + entry.op, JSON.stringify(Object.assign({}, entry.payload, { client_id: entry.client_id })),
        "application/json", SEND_TIMEOUT_MS);
    }
    var controller = root.AbortController ? new root.AbortController() : null;
    var timer = controller ? root.setTimeout(function () { controller.abort(); }, SEND_TIMEOUT_MS) : null;
    var body = {};
    Object.keys(entry.payload || {}).forEach(function (k) { body[k] = entry.payload[k]; });
    body.client_id = entry.client_id;
    return root.fetch(API + "events", {
      method: "POST",
      headers: { "Accept": "application/json", "Content-Type": "application/json",
        "Authorization": "Bearer " + token },
      body: JSON.stringify(body),
      cache: "no-store",
      credentials: "omit",
      referrerPolicy: "no-referrer",
      signal: controller ? controller.signal : undefined
    }).then(function (response) {
      if (timer) root.clearTimeout(timer);
      return response.json().catch(function () { return {}; }).then(function (data) {
        return { status: response.status, data: data || {} };
      });
    }, function () {
      if (timer) root.clearTimeout(timer);
      return { status: 0, data: {} };
    });
  }

  function backoff(entry) {
    var tries = (entry.tries || 0) + 1;
    return { tries: tries, next_at: Date.now() + Math.min(BACKOFF_MAX_MS, BACKOFF_FIRST_MS * Math.pow(2, tries - 1)) };
  }

  function announce(message) {
    try {
      if (root.BroadcastChannel) {
        var channel = new root.BroadcastChannel("fh-guest");
        message.from = typeof document === "undefined" ? "sw" : "page";
        channel.postMessage(message);
        channel.close();
      }
    } catch (e) { /* the page that sent it tells its own user */ }
  }

  // Sends what is waiting, in order, one at a time. force: also what waits for its next try.
  // Resolves { sent, failed, remaining, auth, retry, busy }: auth means "the access may be over"
  // (the page asks Family Hub and decides); retry means "try again later".
  function flush(options) {
    var force = !!(options && options.force);
    return withLock(function () {
      return Promise.all([get("token"), outbox()]).then(function (got) {
        var token = got[0];
        var result = { sent: 0, photos: 0, expenses: 0, failed: 0, remaining: 0, auth: false, retry: false, busy: false };
        var due = got[1].filter(function (e) {
          return e.state === "queued" && (force || (e.next_at || 0) <= Date.now());
        });
        if (!token || !due.length) {
          result.remaining = got[1].filter(function (e) { return e.state === "queued"; }).length;
          result.failed = got[1].filter(function (e) { return e.state === "failed"; }).length;
          return result;
        }
        var index = 0;
        function next() {
          if (index >= due.length || result.auth || result.retry) return Promise.resolve();
          var entry = due[index++];
          return post(token, entry).then(function (answer) {
            var status = answer.status;
            if (status === 200 || status === 201 || (entry.kind && status === 202)) {
              if (entry.kind === "photo") result.photos += 1;
              else if (isExpense(entry)) result.expenses += 1;
              else result.sent += 1;
              return remove(entry.client_id);
            }
            if (status === 401 || status === 404) { result.auth = true; return null; }
            if (status === 403 && /disabled|rejected|unknown/.test(String(answer.data.error || ""))) {
              result.auth = true;
              return null;
            }
            // No permission any more: what was for the expenses does not stay on this phone.
            if (status === 403 && isExpense(entry)) return dropExpenses(false).then(function () { result.refused = true; });
            if (status === 0 || status === 429 || status >= 500) {
              result.retry = true;
              return mark(entry.client_id, backoff(entry));
            }
            // 422 (not valid), 403 (not allowed any more) and the like: it stays on the phone, to
            // be corrected, tried again or deleted. Never lost in silence.
            return mark(entry.client_id, { state: "failed",
              reason: status === 403 ? "forbidden" : String(answer.data.error || "invalid") });
          }).then(next);
        }
        return next().then(outbox).then(function (rest) {
          result.remaining = rest.filter(function (e) { return e.state === "queued"; }).length;
          result.failed = rest.filter(function (e) { return e.state === "failed"; }).length;
          if (result.sent || result.photos || result.expenses || result.refused) {
            announce({ type: "outbox", sent: result.sent, photos: result.photos, expenses: result.expenses });
          }
          return result;
        });
      });
    }).then(function (result) {
      return result && result.sent !== undefined ? result
        : { sent: 0, photos: 0, expenses: 0, failed: 0, remaining: 0, auth: false, retry: false, busy: true };
    });
  }

  // ----- photos of the shift table -----------------------------------------------------------
  // A photo shared to the app or taken with "Foto turni": sent at once, or kept in the outbox when
  // there is no internet and sent when it is back. Only this phone's own person is ever reached.

  function enqueuePhoto(blob, mime) {
    var entry = { client_id: newId(), kind: "photo", blob: blob, mime: mime || blob.type || "image/jpeg",
      at: Date.now(), state: "queued", tries: 0, next_at: 0, reason: "" };
    return change(function (all) { all.push(entry); return entry; });
  }

  // Resolves { sent: true } (received, being read), { queued: true } (no internet) or
  // { error: "no_name" | "no_ai" | "too_large" | "not_image" | "forbidden" | ... }.
  function sendPhoto(blob, mime) {
    if (!blob || blob.size > MAX_PHOTO_BYTES) return Promise.resolve({ error: "too_large" });
    var type = mime || blob.type || "image/jpeg";
    if (!/^image\//.test(type)) return Promise.resolve({ error: "not_image" });
    return get("token").then(function (token) {
      if (!token) return { error: "forbidden" };
      return postPhoto(token, { blob: blob, mime: type }).then(function (answer) {
        if (answer.status === 202 || answer.status === 200) return { sent: true };
        if (answer.status === 0 || answer.status === 429 || answer.status >= 500) {
          return enqueuePhoto(blob, type).then(function () {
            requestSync();
            return { queued: true };
          });
        }
        return { error: String(answer.data.error || (answer.status === 403 ? "forbidden" : "invalid")), status: answer.status };
      });
    });
  }

  function photos() {
    return outbox().then(function (list) { return list.filter(function (e) { return e.kind === "photo"; }); });
  }

  // ----- the expenses -------------------------------------------------------------------------
  // A new expense or a payment added without internet; a contract or a bill (photos, PDF), sent at
  // once or kept here until the internet is back, and then gone from the phone.

  function enqueueExpense(op, payload, clientId) {
    var entry = { client_id: clientId && ID.test(clientId) ? clientId : newId(), kind: "expense", op: op, payload: payload,
      at: Date.now(), state: "queued", tries: 0, next_at: 0, reason: "" };
    return change(function (all) { all.push(entry); return entry; });
  }

  // Resolves { sent: true, id }, { queued: true, id } or { error, status }.
  function sendDocument(files, shared) {
    var total = files.reduce(function (sum, file) { return sum + file.blob.size; }, 0);
    if (!files.length) return Promise.resolve({ error: "file_type" });
    if (files.length > 10) return Promise.resolve({ error: "too_many" });
    if (total > MAX_DOC_BYTES || files.some(function (file) { return file.blob.size > MAX_PHOTO_BYTES; })) {
      return Promise.resolve({ error: "too_large" });
    }
    var entry = { client_id: newId(), kind: "doc", files: files, shared: !!shared, at: Date.now(), state: "queued",
      tries: 0, next_at: 0, reason: "" };
    return get("token").then(function (token) {
      if (!token) return { error: "forbidden", status: 403 };
      return postFiles(token, docPath(entry), files).then(function (answer) {
        var status = answer.status;
        if (status === 200 || status === 202) return { sent: true, id: entry.client_id };
        if (status === 0 || status === 429 || status >= 500) {
          return change(function (all) { all.push(entry); return entry; }).then(function () {
            requestSync();
            return { queued: true, id: entry.client_id };
          });
        }
        return { error: status === 403 ? "forbidden" : String(answer.data.error || "invalid"), status: status };
      });
    });
  }

  // What happened to the photo of "Condividi", for the page that opens next to say it.
  function setShareResult(result) { return put("share_result", result); }
  function takeShareResult() {
    return mutate("share_result", function (saved) { return { write: null, out: saved }; });
  }

  // Background Sync, where the browser has it (not on iPhone): the worker sends when the
  // connection is back even with the page closed.
  function requestSync() {
    try {
      var worker = root.navigator && root.navigator.serviceWorker;
      if (!worker || !worker.ready) return;
      worker.ready.then(function (registration) {
        if (registration && registration.sync) return registration.sync.register(SYNC_TAG);
        return null;
      }).catch(function () { /* the other ways still work */ });
    } catch (e) { /* the other ways still work */ }
  }

  root.FHOffline = {
    ID: ID, SYNC_TAG: SYNC_TAG, PAST_DAYS: PAST_DAYS, FUTURE_DAYS: FUTURE_DAYS,
    get: get, put: put, copy: copy, covers: covers, eventsIn: eventsIn, syncCopy: syncCopy,
    keep: keep, kept: kept, patchCopy: patchCopy, newId: newId, clearAll: clearAll, overlaps: overlaps,
    outbox: outbox, enqueue: enqueue, update: update, remove: remove, retry: retry, mark: mark,
    items: items, flush: flush, requestSync: requestSync,
    enqueuePhoto: enqueuePhoto, sendPhoto: sendPhoto, photos: photos,
    enqueueExpense: enqueueExpense, sendDocument: sendDocument, dropExpenses: dropExpenses, isExpense: isExpense,
    postFiles: postFiles, send: send, announce: announce,
    setShareResult: setShareResult, takeShareResult: takeShareResult, MAX_PHOTO_BYTES: MAX_PHOTO_BYTES
  };
})(typeof self !== "undefined" ? self : this);

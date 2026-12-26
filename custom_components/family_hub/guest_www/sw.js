/* Family Hub guest web app: opens without internet (the files kept here, the appointments
 * kept by the page), sends what was added offline when the connection is back, and shows
 * notifications. Only the app's own files are kept; the API is never cached here. */
"use strict";

var CACHE = "family-hub-guest-v9";
var BASE = "/api/family_hub/guest/";
// The simple app and "Completa" (the panel and its bridge), with their icons.
var SHELL = [
  BASE,
  BASE + "app.js",
  BASE + "app.css",
  BASE + "offline.js",
  BASE + "manifest.json",
  BASE + "icon-192.png",
  BASE + "icon-512.png",
  BASE + "icon-maskable-512.png",
  BASE + "apple-touch-icon.png",
  BASE + "full.html",
  BASE + "full.css",
  BASE + "bridge.js",
  BASE + "panel-app.js",
  BASE + "panel-i18n.js",
  BASE + "panel-mdi.js",
  BASE + "panel-photo.js",
  BASE + "panel-expenses.js",
  BASE + "panel-manual.js",
  BASE + "panel-manual-data.js",
  BASE + "panel.css"
];

importScripts(BASE + "offline.js");

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) { return cache.addAll(SHELL); }).then(function () {
      return self.skipWaiting();
    })
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (names) {
      return Promise.all(names.filter(function (name) {
        return name.indexOf("family-hub-guest-") === 0 && name !== CACHE;
      }).map(function (name) { return caches.delete(name); }));
    }).then(function () { return self.clients.claim(); })
  );
});

// "Condividi" -> Family Hub: the browser POSTs a form with the pictures and PDFs to the app's own
// address. A PDF, several pages, or anything from a phone without shifts is a contract or a bill;
// one that may also be the shift table is recognised by Home Assistant, which asks when it is not
// sure. They go with the phone's token, or into the outbox when there is no internet; the page that
// opens next says what happened. Nothing of them is ever kept in the cache.
function inOrder(files) {
  return files.reduce(function (before, file) {
    return before.then(function (last) {
      return self.FHOffline.sendPhoto(file, file.type).then(function (now) { return last && last.error ? last : now; });
    });
  }, Promise.resolve(null));
}
function shared(request) {
  return request.formData().then(function (form) {
    var pictures = [], pdfs = [];
    form.forEach(function (value) {
      if (typeof value !== "object" || !value || typeof value.size !== "number") return;
      if (/^image\//.test(value.type || "")) pictures.push(value);
      else if (value.type === "application/pdf" || /\.pdf$/i.test(value.name || "")) pdfs.push(value);
    });
    var files = pdfs.concat(pictures);
    if (!files.length) return { error: "not_image" };
    return self.FHOffline.get("me").then(function (me) {
      if (me && me.expenses === "edit") {
        return self.FHOffline.sendDocument(files.map(function (file) { return { blob: file, name: file.name || "" }; }), true)
          .then(function (result) { result.doc = true; return result; });
      }
      return pictures.length ? inOrder(pictures) : { error: "not_image" };
    });
  }).catch(function () { return { error: "invalid" }; }).then(function (result) {
    return self.FHOffline.setShareResult({ result: result, at: Date.now() });
  }).then(function () {
    return Response.redirect(BASE + "?shared=1", 303);
  });
}

self.addEventListener("fetch", function (event) {
  var request = event.request;
  var target = new URL(request.url);
  if (request.method === "POST" && target.origin === self.location.origin &&
      target.pathname === BASE + "share") {
    event.respondWith(shared(request));
    return;
  }
  if (request.method !== "GET") return;
  var url = target;
  if (url.origin !== self.location.origin || url.pathname.indexOf(BASE) !== 0) return;
  if (url.pathname.indexOf(BASE + "api/") === 0) return;
  // Pages are kept by their address without the query: the simple app (and its invite in
  // ?i=) under BASE, "Completa" under full.html.
  var key = request.mode === "navigate" && url.pathname !== BASE + "full.html" ? BASE : url.pathname;
  // The network first, so an update arrives at once; the saved copy when offline.
  event.respondWith(
    fetch(request).then(function (response) {
      if (response.ok) {
        var copy = response.clone();
        caches.open(CACHE).then(function (cache) { cache.put(key, copy); });
        return response;
      }
      return caches.match(key).then(function (saved) { return saved || response; });
    }).catch(function () {
      return caches.match(key).then(function (saved) {
        return saved || new Response("", { status: 503 });
      });
    })
  );
});

self.addEventListener("push", function (event) {
  var data = {};
  try { data = event.data ? event.data.json() : {}; } catch (e) { data = {}; }
  event.waitUntil(
    self.registration.showNotification(String(data.title || "Family Hub"), {
      body: String(data.body || ""),
      tag: data.tag ? String(data.tag) : undefined,
      renotify: !!data.tag,
      icon: BASE + "icon-192.png",
      badge: BASE + "icon-192.png",
      // Web notifications cannot ring like an alarm: they vibrate, and stay on screen until
      // touched where the system allows it.
      vibrate: [300, 150, 300, 150, 600],
      requireInteraction: data.tag !== "test",
      actions: (Array.isArray(data.actions) ? data.actions : []).slice(0, 2).map(function (one) {
        return { action: String(one.action), title: String(one.title) };
      }),
      // What a tap opens: one appointment (new appointments), or an expense.
      data: { open: data.open ? String(data.open) : "", day: data.day ? String(data.day) : "",
        expense: data.expense ? String(data.expense) : "" }
    })
  );
});

// The page of "Spese di casa": in the window that is open, or in a new one.
function openExpense(kind, id) {
  return self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(function (list) {
    for (var i = 0; i < list.length; i++) {
      if (list[i].url.indexOf(BASE) !== -1 && "focus" in list[i]) {
        list[i].postMessage({ type: "expense", kind: kind, id: id });
        return list[i].focus();
      }
    }
    return self.clients.openWindow(BASE + "full.html#" + kind + "=" + id);
  });
}

// "Annulla", "Ricordamelo dopo" and "È un contratto o i turni?", answered from the notification
// itself. When it does not work (no internet), the page opens and it can be done there.
function answerExpense(action, kind, id) {
  var ask = action === "undo" ? ["load_undo", { id: id }]
    : action === "later" ? ["later", { id: id, kind: kind }]
      : ["load_which", { id: id, what: action }];
  return self.FHOffline.get("token").then(function (token) {
    if (!token) return { status: 0 };
    return self.FHOffline.send(token, "expenses/" + ask[0], JSON.stringify(ask[1]), "application/json", 20000);
  }).then(function (answer) {
    if (answer.status === 200) { self.FHOffline.announce({ type: "outbox", expenses: 1 }); return null; }
    return openExpense(action === "later" ? "expense" : "load", id);
  });
}

self.addEventListener("notificationclick", function (event) {
  event.notification.close();
  var info = event.notification.data || {};
  var about = /^(expense|letter|load)\.([0-9a-f]{32})$/.exec(info.expense || "");
  if (about) {
    var act = /^(letter|undo|document|shifts|later)\.(?:([a-z]+)\.)?([0-9a-f]{32})$/.exec(event.action || "");
    if (!act) event.waitUntil(openExpense(about[1], about[2]));
    else if (act[1] === "letter") event.waitUntil(openExpense("letter", act[3]));
    else event.waitUntil(answerExpense(act[1], act[2], act[3]));
    return;
  }
  var open = /^[0-9a-f]{32}$/.test(info.open || "") && /^\d{4}-\d{2}-\d{2}$/.test(info.day || "")
    ? { type: "open", id: info.open, day: info.day } : null;
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(function (list) {
      for (var i = 0; i < list.length; i++) {
        if (list[i].url.indexOf(BASE) !== -1 && "focus" in list[i]) {
          if (open) list[i].postMessage(open);
          return list[i].focus();
        }
      }
      return self.clients.openWindow(open ? BASE + "#e=" + open.id + "." + open.day : BASE);
    })
  );
});

// Background Sync (not on iPhone): the queue is sent as soon as the connection is back, even
// with the page closed. If the connection fails again the browser tries again later.
self.addEventListener("sync", function (event) {
  if (event.tag !== self.FHOffline.SYNC_TAG) return;
  event.waitUntil(self.FHOffline.flush({ force: true }).then(function (result) {
    if (result.retry) throw new Error("again later");
  }));
});

/* Family Hub guest web app: opens without internet (the files kept here, the appointments
 * kept by the page), sends what was added offline when the connection is back, and shows
 * notifications. Only the app's own files are kept; the API is never cached here. */
"use strict";

var CACHE = "family-hub-guest-v7";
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

// "Condividi" -> Family Hub (a photo of the shift table, from WhatsApp for example): the browser
// POSTs a form with the picture to the app's own address. The picture goes to Family Hub with
// the phone's token, or into the outbox when there is no internet; the page that opens next
// says what happened. The picture is never kept in the cache.
function shared(request) {
  return request.formData().then(function (form) {
    var file = null;
    form.forEach(function (value) {
      if (!file && typeof value === "object" && value && typeof value.size === "number" &&
          /^image\//.test(value.type || "")) file = value;
    });
    if (!file) return { error: "not_image" };
    return self.FHOffline.sendPhoto(file, file.type);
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
      // What a tap opens: one appointment (new appointments).
      data: { open: data.open ? String(data.open) : "", day: data.day ? String(data.day) : "" }
    })
  );
});

self.addEventListener("notificationclick", function (event) {
  event.notification.close();
  var info = event.notification.data || {};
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

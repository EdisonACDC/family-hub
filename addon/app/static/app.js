/* Family Hub tablet UI. Talks only to the add-on server (/ws), which relays to Home Assistant. */
(function () {
  "use strict";

  var I = window.FH_I18N;
  var t = I.t;
  var PALETTE = ["#2563EB", "#059669", "#DC2626", "#D97706", "#7C3AED", "#DB2777"];

  var state = {
    ws: null,
    pending: {},
    nextId: 1,
    reconnectDelay: 1000,
    connected: false,
    calendars: [],
    hidden: {},
    events: {},
    weekFromToday: true,
    weekStart: viewStart(new Date()),
    view: loadView(),
    monthLoaded: {},
    monthLoading: {},
    monthObserver: null,
    listWaste: false,
    monthStart: firstOfMonth(new Date()),
    monthPerson: loadPerson(),
    popups: [],
    wizardStep: 0,
    mode: layoutMode(),
    upcoming: {},
    statusTimer: null,
    draft: null,
    dayOffset: 0,
    shiftData: null,
    shiftPerson: null,
    shiftMonth: new Date(new Date().getFullYear(), new Date().getMonth(), 1),
    shiftMarks: {},
    shiftSelected: {},
    shiftChoice: "",
    todoLists: [],
    role: null,
    refreshTimer: null,
    // The family's clock ("24h" or "12h"), sent by the server; every time on screen follows it.
    timeFormat: "24h",
    notifyData: null,
    notifyServices: { phone: [], alexa: [] },
    notifyUsers: [],
    weather: null,
    me: null,
    editing: null,
    cardItem: null
  };

  // ---- small helpers -------------------------------------------------------

  function pad(n) { return n < 10 ? "0" + n : "" + n; }

  function ymd(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }

  // Days from the first day of the week (the family's setting; Monday until it is known).
  // (state is not built yet when the first week is computed, hence the guard.)
  function weekdayOffset(d) {
    var sunday = !!state && state.firstWeekday === "sunday";
    return sunday ? d.getDay() : (d.getDay() + 6) % 7;
  }

  // The short day names (Monday first in the translations) in the order of the family's week.
  function orderedDays(names) {
    var offset = state.firstWeekday === "sunday" ? 6 : 0;
    return names.slice(offset).concat(names.slice(0, offset));
  }

  function mondayOf(d) {
    var x = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    x.setDate(x.getDate() - weekdayOffset(x));
    return x;
  }

  // The first day of the grid: today on the tablet's "week starts today" setting (the default),
  // otherwise the family's first day. (state is not built yet when the first week is computed.)
  function viewStart(d) {
    if (!state || state.weekFromToday !== false) {
      return new Date(d.getFullYear(), d.getMonth(), d.getDate());
    }
    return mondayOf(d);
  }

  function addDays(d, n) {
    var x = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    x.setDate(x.getDate() + n);
    return x;
  }

  function isAllDay(start) { return start.length === 10; }

  function dayKey(start) { return isAllDay(start) ? start : ymd(new Date(start)); }

  // The last day an all-day event covers: its end is the day after its last day (exclusive).
  function lastDayOf(ev) {
    var first = dayKey(ev.start);
    if (!isAllDay(ev.start) || !ev.end || !isAllDay(ev.end)) return first;
    var last = ymd(addDays(parseLocalDay(ev.end), -1));
    return last > first ? last : first;
  }

  // Every day an event covers (at most 62): one day for appointments, several for holidays.
  function daysOf(ev) {
    var last = lastDayOf(ev);
    var day = parseLocalDay(dayKey(ev.start));
    var days = [];
    while (ymd(day) <= last && days.length < 62) {
      days.push(ymd(day));
      day = addDays(day, 1);
    }
    return days;
  }

  // School holidays, nursery holidays and public holidays: shown on every day, never a reminder.
  var VACATION_TYPES = ["vacanze_scuola", "vacanze_asilo", "festivita"];
  function isHoliday(item) { return VACATION_TYPES.indexOf(item.type) !== -1; }

  // The colour of an appointment: the colour of its first person; without persons the calendar's.
  // Rubbish pickups keep their own colour.
  function eventColor(item) {
    if (item.ev.waste) return item.ev.waste_color || item.color;
    var people = personList();
    var ids = item.ev.person_ids || [];
    for (var n = 0; n < ids.length; n++) {
      var i = people.map(function (p) { return p.id; }).indexOf(ids[n]);
      if (i !== -1) return personColor(people[i], i);
    }
    return item.color;
  }

  function timeOf(start) {
    if (isAllDay(start)) return t("allDay");
    var d = new Date(start);
    return showTime(pad(d.getHours()) + ":" + pad(d.getMinutes()), state.timeFormat);
  }

  // Dates are always day/month/year on screen; they are stored as yyyy-mm-dd. The separator
  // follows the page language, as the date field's placeholder does: 01.12.2026 in German,
  // 01/12/2026 in Italian and English.
  function dateSeparator() { return I.lang === "de" ? "." : "/"; }

  function showDate(isoDay) {
    var parts = isoDay.split("-");
    var sep = dateSeparator();
    return parts[2] + sep + parts[1] + sep + parts[0];
  }

  function parseDate(text) {
    var m = /^\s*(\d{1,2})[./-](\d{1,2})[./-](\d{4})\s*$/.exec(text || "");
    if (!m) return null;
    var day = parseInt(m[1], 10);
    var month = parseInt(m[2], 10);
    var year = parseInt(m[3], 10);
    var check = new Date(year, month - 1, day);
    if (check.getFullYear() !== year || check.getMonth() !== month - 1 || check.getDate() !== day) {
      return null;
    }
    return year + "-" + pad(month) + "-" + pad(day);
  }

  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (key) { node.setAttribute(key, attrs[key]); });
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function $(id) { return document.getElementById(id); }


  // ---- connection to the add-on server ---------------------------------------

  function connect() {
    var url = new URL("ws", window.location.href);
    url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
    var Socket = window.FH_SOCKET || WebSocket;
    var ws = new Socket(url.href);
    state.ws = ws;
    ws.onopen = function () {
      state.reconnectDelay = 1000;
      setConnected(true);
      refreshCalendars();
    };
    ws.onclose = function () {
      setConnected(false);
      Object.keys(state.pending).forEach(function (id) {
        state.pending[id]({ ok: false, error: "offline" });
        delete state.pending[id];
      });
      window.setTimeout(connect, state.reconnectDelay);
      state.reconnectDelay = Math.min(state.reconnectDelay * 2, 30000);
    };
    ws.onmessage = function (message) { onMessage(JSON.parse(message.data)); };
  }

  function onMessage(msg) {
    if (msg.type === "result") {
      var done = state.pending[msg.id];
      delete state.pending[msg.id];
      if (done) done(msg);
    } else if (msg.type === "identity" && msg.role === "invited") {
      state.role = msg.role;
      state.me = msg;
      applyInvited(msg.caps || {});
    } else if (msg.type === "identity") {
      state.role = msg.role;
      state.me = msg;
      // Guests only read: no add button for them. Until Home Assistant answers (pending), the
      // tablet offers nothing either, and it is told again once the connection is there.
      var limited = msg.role === "guest" || msg.role === "pending";
      $("add-btn").hidden = limited;
      $("menu-wizard").hidden = msg.role !== "adult";
      $("menu-shifts").hidden = limited;
      $("menu-notify").hidden = limited;
      $("menu-ics").hidden = msg.role !== "adult";
      $("menu-share").hidden = msg.role !== "adult";
      $("menu-settings").hidden = msg.role !== "adult";
      showExpensesMenu();
      refreshGuestSummary();
      $("menu-btn").hidden = limited;
      paintHelp();
      if (msg.role === "adult") { openGuideIfNeeded(); resumeAiGuide(); }
      // A guest is told why nothing can be changed; while waiting for Home Assistant, that.
      var guestNote = $("guest-note");
      guestNote.hidden = !limited;
      guestNote.textContent = msg.role === "pending"
        ? I.f("connecting")
        : msg.role === "guest"
          ? I.f("guestNote").replace("{name}", msg.user_name || "Home Assistant")
          : "";
    } else if (msg.type === "theme") {
      applyTheme(msg.theme);
      if (msg.language && msg.language !== I.lang) setLanguage(msg.language);
      if (msg.time_format) state.timeFormat = msg.time_format;
      if (msg.first_weekday && msg.first_weekday !== state.firstWeekday) {
        state.firstWeekday = msg.first_weekday;
        state.weekStart = viewStart(new Date());
      }
      var fromToday = msg.week_from_today !== false;
      if (fromToday !== state.weekFromToday) {
        state.weekFromToday = fromToday;
        state.weekStart = viewStart(new Date());
      }
      if (state.events) renderWeek();
    } else if (msg.type === "connection") {
      setConnected(msg.connected);
      if (msg.connected) refreshCalendars();
    } else if (msg.type === "state_changed") {
      scheduleRefresh();
      loadWeather();
      if (!$("todo-overlay").hidden) loadTodos();
      window.FHExpenses.refresh();
    } else if (msg.type === "guest_changed") {
      refreshGuestSummary();
    } else if (msg.type === "event") {
      if (msg.event_type === "family_hub_reminder") showReminder(msg.data);
      if (msg.event_type === "family_hub_reminder_closed") closeReminder(msg.data.uid);
    }
  }

  // The guests' web app in "Completa": the menu has only what this guest may use. Never
  // Condivisione, the guide, external calendars or the settings ("Avvisi").
  function applyInvited(caps) {
    ["menu-wizard", "wizard-start", "menu-settings", "menu-notify", "menu-ics", "menu-share", "menu-support"]
      .forEach(function (id) { if ($(id)) $(id).hidden = true; });
    $("add-btn").hidden = !caps.add;
    $("menu-shifts").hidden = !caps.shifts;
    $("menu-lists").hidden = !caps.lists;
    $("todo-btn").hidden = !caps.lists;
    var tab = document.querySelector("#tabbar [data-tab='lists']");
    if (tab) tab.hidden = !caps.lists;
    $("menu-pickups").hidden = !caps.waste;
    $("menu-calendars").hidden = !caps.calendar;
    $("menu-btn").hidden = false;
    $("guest-note").hidden = true;
    showExpensesMenu();
    if (!caps.expenses) window.FHExpenses.drop();
    paintHelp();
  }

  // "Spese di casa": only while the module is on, for the adults and the phones with the permission.
  function showExpensesMenu() {
    var there = invitedPanel() ? !!((state.me && state.me.caps) || {}).expenses
      : state.role === "adult" && (state.calendars || []).some(isExpenses);
    $("menu-expenses").hidden = !there;
  }
  function isExpenses(cal) { return cal.type === "spese"; }

  function setupExpenses() {
    window.FHExpenses.setup({
      el: el, button: button, fieldRow: fieldRow, textInput: textInput, selectInput: selectInput,
      switchRow: switchRow, segmented: segmented, checkRow: checkRow, confirm: askConfirm,
      request: request, errorText: errorText, showDate: showDate, photoText: I.f,
      docs: window.FH_DOCS || null,
      lang: function () { return I.lang; },
      h12: function () { return state.timeFormat === "12h"; },
      persons: personList,
      invited: invitedPanel,
      level: function () { return ((state.me && state.me.caps) || {}).expenses || "none"; },
      aiGuide: function () { openAiGuide(); },
      changed: refreshEvents,
      moduleChanged: refreshAll,
      closed: function () { if (window.FH_CLOSED) window.FH_CLOSED(); }
    });
  }

  function request(payload) {
    return new Promise(function (resolve, reject) {
      if (!state.ws || state.ws.readyState !== WebSocket.OPEN) {
        var offline = new Error("offline");
        offline.code = "offline";
        reject(offline);
        return;
      }
      var id = state.nextId++;
      state.pending[id] = function (msg) {
        if (msg.ok) {
          resolve(msg.result);
        } else {
          var failure = new Error(msg.detail || msg.error || "error");
          failure.code = msg.error || "unknown";
          reject(failure);
        }
      };
      state.ws.send(JSON.stringify(Object.assign({ id: id }, payload)));
    });
  }

  function openGuideIfNeeded() {
    request({ op: "config_get" }).then(function (config) {
      if (!config.configured) openWizard(0);
    }).catch(function () { /* no Family Hub entry yet: the status line says so */ });
  }

  function setConnected(on) {
    state.connected = on;
    $("conn-dot").className = "dot " + (on ? "ok" : "bad");
    $("conn-text").textContent = on ? t("connected") : t("offline");
  }

  // ---- data ----------------------------------------------------------------

  // Says what is missing or out of date, and offers the one button that fixes it. Only one message
  // shows at a time: the status decides whether the calendar list is read at all (see refreshCalendars).
  function showSetupNote(status) {
    var note = $("version-note"), link = $("setup-link");
    var text = "", href = "", label = "";
    if (status && status.problem === "not_installed") {
      text = t("statusNotInstalled");
      href = "/config/integrations/dashboard/add?domain=family_hub";
      label = t("addIntegrationBtn");
    } else if (status && status.problem === "not_configured") {
      text = t("statusNotConfigured");
      href = "/config/integrations/integration/family_hub";
      label = t("finishSetupBtn");
    } else if (status && status.problem === "version") {
      text = t("statusVersion").replace("{integration}", status.integration).replace("{addon}", status.addon);
    }
    note.textContent = text;
    note.hidden = !text;
    link.href = href || "#";
    link.textContent = label;
    link.hidden = !href;
  }

  function isSetupMissing(status) {
    return !!status && (status.problem === "not_installed" || status.problem === "not_configured");
  }

  // The page was made for one version of the add-on. When the add-on is another, the page is out of
  // date (the browser kept it): it reloads once, so a wall tablet updates by itself. The mark in the
  // session stops a second reload for the same version, so a failing storage cannot loop.
  function reloadIfOutdated(serverVersion) {
    var meta = document.querySelector('meta[name="fh-version"]');
    var page = meta ? meta.getAttribute("content") : "";
    if (!serverVersion || !page || page === "__VERSION__" || serverVersion === page) return false;
    var key = "fh-reloaded-" + serverVersion;
    try {
      if (window.sessionStorage.getItem(key)) return false;
      window.sessionStorage.setItem(key, "1");
    } catch (err) {
      return false;
    }
    window.location.reload();
    return true;
  }

  function refreshCalendars() {
    loadWeather();
    // A status that cannot be read is not a reason to stop: the calendars then say what they can.
    request({ op: "status" }).then(function (status) {
      if (reloadIfOutdated(status && status.addon)) return;
      showSetupNote(status);
      if (isSetupMissing(status)) {
        // Nothing else to say: the setup note above is the message and its button.
        $("empty-note").hidden = true;
        $("wizard-start").hidden = true;
        $("guide-start").hidden = true;
        document.body.setAttribute("data-ready", "1");  // decided: the page is ready to show its note
        return;
      }
      loadCalendars();
    }).catch(function () {
      showSetupNote(null);
      loadCalendars();
    });
  }

  function loadCalendars() {
    request({ op: "calendars" }).then(function (calendars) {
      state.calendars = calendars;
      calendars.forEach(function (cal, index) {
        cal.color = isExpenses(cal) ? "#0F766E" : cal.external ? "#64748B" : PALETTE[index % PALETTE.length];
      });
      renderFilters();
      fillCategorySelect();
      showExpensesMenu();
      if (calendars.every(isExpenses)) {
        $("empty-note").textContent = t("noCalendars");
        $("empty-note").hidden = false;
        // The guide button is there for the adults; opening it by itself is decided by openGuideIfNeeded.
        // It stays after the guide is closed unsaved, so the family can always start it again.
        $("guide-start").hidden = state.role !== "adult";
      } else {
        $("empty-note").hidden = true;
        $("guide-start").hidden = true;
      }
      refreshEvents();
      handleOpenRequest();
    }).catch(function () {
      // Not "no calendars": the calendars could not be read (Home Assistant or the add-on is busy).
      $("empty-note").textContent = t("hubUnreachable");
      $("empty-note").hidden = false;
      $("guide-start").hidden = true;
    });
  }

  function refreshEvents() {
    var now = new Date();
    var start, end;
    if (state.view === "month") {
      // Months are read as they come near the screen (see watchMonths).
      if ($("month-scroll")) state.monthStart = monthOf(monthAtTop());
      loadPickups();
      state.monthLoaded = {};
      state.monthLoading = {};
      renderWeek();
      return;
    }
    if (state.view === "list") {
      loadPickups();
      var from = new Date(now.getFullYear(), now.getMonth(), now.getDate());
      var to = new Date(from.getFullYear() + 1, from.getMonth(), from.getDate());
      request({ op: "events", start: ymd(from) + " 00:00:00", end: ymd(to) + " 00:00:00" })
        .then(function (events) { state.events = events; renderWeek(); })
        .catch(function () { renderWeek(); });
      return;
    }
    if (state.mode === "phone") {
      start = ymd(addDays(now, state.dayOffset)) + " 00:00:00";
      end = ymd(addDays(now, state.dayOffset + AGENDA_DAYS)) + " 00:00:00";
    } else {
      start = ymd(state.weekStart) + " 00:00:00";
      end = ymd(addDays(state.weekStart, 7)) + " 00:00:00";
    }
    loadPickups();
    request({ op: "events", start: start, end: end }).then(function (events) {
      state.events = events;
      if (state.mode === "pc") refreshUpcoming();
      else renderWeek();
    }).catch(function () { renderWeek(); });
  }

  // Rubbish pickups of the next seven days, as the TrashCard shows them.
  function loadPickups() {
    var today = new Date();
    var start = ymd(today) + " 00:00:00";
    var end = ymd(addDays(today, 7)) + " 00:00:00";
    request({ op: "events", start: start, end: end }).then(function (events) {
      var found = [];
      Object.keys(events).forEach(function (entity) {
        (events[entity] || []).forEach(function (ev) { if (ev.waste) found.push(ev); });
      });
      found.sort(function (a, b) { return String(a.start).localeCompare(String(b.start)); });
      renderPickups(found);
    }).catch(function () { renderPickups([]); });
  }

  function renderPickups(list) {
    var box = $("pickups");
    var full = $("pickups-list");
    if (!box) return;
    box.textContent = "";
    if (full) full.textContent = "";
    box.hidden = list.length === 0;
    if (full && !list.length) full.appendChild(el("p", { class: "hint" }, I.f("pickupsNone")));
    if (!list.length) return;
    box.appendChild(el("span", { class: "pickups-title" }, I.f("pickupsTitle")));
    var today = new Date(ymd(new Date()) + "T00:00:00");
    var seen = {};
    list.forEach(function (ev) {
      var day = String(ev.start).slice(0, 10);
      var key = day + "|" + (ev.waste_label || ev.summary);
      if (seen[key]) return;
      seen[key] = true;
      var date = new Date(day + "T00:00:00");
      var days = Math.round((date - today) / 86400000);
      var when = days <= 0 ? I.f("pickupToday") : days === 1 ? I.f("pickupTomorrow")
        : I.f("pickupInDays").replace("{n}", String(days));
      // The day, short, beside the icon; "oggi" and "domani" are already in "when" (not repeated).
      var short = days > 1 ? date.toLocaleDateString(I.lang, { weekday: "short" }) : "";
      var label = ev.waste_label || ev.summary;
      var chip = el("span", { class: "pickup-chip" + (days <= 0 ? " soon" : ""), title: label + " · " + when });
      chip.style.setProperty("--ev", ev.waste_color || "#9C27B0");
      chip.appendChild(wasteIcon(ev.waste_icon || ev.waste));
      chip.appendChild(el("span", { class: "pickup-label" }, label));
      chip.appendChild(el("span", { class: "pickup-when" }, when));
      if (short) chip.appendChild(el("span", { class: "pickup-day", "aria-hidden": "true" }, short));
      box.appendChild(chip);
      if (full) full.appendChild(chip.cloneNode(true));
    });
  }

  function refreshUpcoming() {
    var now = new Date();
    request({ op: "events", start: ymd(now) + " 00:00:00", end: ymd(addDays(now, 14)) + " 00:00:00" })
      .then(function (events) { state.upcoming = events; renderWeek(); })
      .catch(function () { renderWeek(); });
  }

  // Theme chosen in the setup guide: "light" or "dark"; "auto" follows the system.
  // The labels written in the HTML: each text is found by its key in any language and drawn in the
  // chosen one, so a second switch works too.
  function applyStatic() {
    document.documentElement.lang = I.lang;
    var walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    var node;
    while ((node = walker.nextNode())) {
      var parent = node.parentElement;
      if (!parent || parent.closest("script, style")) continue;
      var raw = node.nodeValue;
      var text = raw.trim();
      if (!text) continue;
      var key = parent.getAttribute("data-i18n") || I.keyOf(text);
      if (!key) continue;
      parent.setAttribute("data-i18n", key);
      node.nodeValue = raw.replace(text, t(key));
    }
    ["aria-label", "title", "placeholder"].forEach(function (attr) {
      document.querySelectorAll("[" + attr + "]").forEach(function (el) {
        var value = el.getAttribute(attr);
        var store = "data-i18n-" + attr;
        var key = el.getAttribute(store) || I.keyOf(value);
        if (!key) return;
        el.setAttribute(store, key);
        el.setAttribute(attr, t(key));
      });
    });
  }

  // Switches the whole page to another language at once: the labels, the week, the months, the
  // weather words and any open guide are drawn again. Nothing is saved by this.
  function setLanguage(code) {
    if (!I.setLang(code)) return;
    applyStatic();
    updateClock();  // the date under the time is drawn in the new language at once
    applyTexts();  // the view buttons and the guide's own labels, drawn from the language's words
    paintHelp();
    refreshCalendars();
    if ($("wizard-overlay") && !$("wizard-overlay").hidden) renderWizard();
  }

  function applyTheme(theme) {
    var root = document.documentElement;
    if (theme === "light" || theme === "dark") root.setAttribute("data-theme", theme);
    else root.removeAttribute("data-theme");
  }

  // Server error codes -> text in the user's language.
  function errorText(err) {
    var key = "err_" + (err && err.code ? err.code : "unknown");
    var text = I.f(key);
    return text === key ? I.f("err_unknown") : text;
  }

  function scheduleRefresh() {
    window.clearTimeout(state.refreshTimer);
    state.refreshTimer = window.setTimeout(refreshCalendars, 250);
  }

  function refreshAll() { refreshCalendars(); }

  // ---- week view -------------------------------------------------------------

  // "Calendari": a panel with a switch for every calendar (Family Hub's first). It opens from
  // the second row on the tablet and from the menu on the phone.
  // A calendar's name when Home Assistant gives none: from its entity id, readable
  // ("calendar.weekend_festivi" -> "Weekend festivi"). The entity id itself is never shown.
  // The name of a calendar, list or entity to show: its name; when there is none (or it is
  // only the entity id), the id made readable. Never "calendar.weekend_festivi_bw".
  function shownName(name, entityId) {
    var text = String(name || "").trim();
    if (!text || text === entityId || /^[a-z_]+\.[a-z0-9_]+$/.test(text)) return readableName(entityId);
    return text;
  }

  // The names Family Hub gives when it creates a category, the pickups calendar and the shift
  // models, in each language. A name still equal to one of them (never renamed by the family) is
  // shown in the page's language; a name the family chose is shown as it is. Display only: the
  // stored name, and every input, keep what is saved.
  var DEFAULT_LABELS = [
    { id: "famiglia", it: "Famiglia", de: "Familie", en: "Family" },
    { id: "scuola", it: "Scuola", de: "Schule", en: "School" },
    { id: "dottore", it: "Dottore", de: "Arzt", en: "Doctor" },
    { id: "compleanni", it: "Compleanni", de: "Geburtstage", en: "Birthdays" },
    { id: "manualwaste", it: "Ritiri a mano", de: "Abholungen (von Hand)", en: "Pickups (made by hand)" },
    { it: "Mattina", de: "Früh", en: "Morning" },
    { it: "Pomeriggio", de: "Spät", en: "Afternoon" },
    { it: "Notte", de: "Nacht", en: "Night" }
  ];

  // The name to show for a default name, in the page's language. With an id, only that category's
  // row counts; without one, any row whose name matches is used.
  function labelOf(name, id) {
    var text = String(name || "");
    for (var i = 0; i < DEFAULT_LABELS.length; i++) {
      var row = DEFAULT_LABELS[i];
      if (id !== undefined && row.id !== undefined && row.id !== id) continue;
      if (row.it === text || row.de === text || row.en === text) return row[I.lang] || row.en;
    }
    return name;
  }

  function readableName(entityId) {
    var raw = String(entityId || "").split(".").slice(1).join(".").replace(/_/g, " ").trim();
    return raw ? raw.charAt(0).toUpperCase() + raw.slice(1) : "";
  }

  function renderFilters() {
    var box = $("filters");
    box.textContent = "";
    var title = el("h3", { class: "panel-title" }, I.f("calendarsTitle"));
    box.appendChild(title);
    window.FHManual.place(title, "calendars");
    var list = el("div", { class: "switch-list" });
    var ordered = state.calendars.filter(function (c) { return !c.external; })
      .concat(state.calendars.filter(function (c) { return c.external; }));
    ordered.forEach(function (cal) {
      var row = switchRow(labelOf(shownName(cal.name, cal.entity_id), cal.category_id), !state.hidden[cal.entity_id], function (on) {
        state.hidden[cal.entity_id] = !on;
        paintCalendarsButton();
        renderWeek();
      });
      row.classList.add("cal-switch");
      row.setAttribute("data-entity", cal.entity_id);
      row.style.setProperty("--chip", cal.color);
      var mark = cal.external ? typeIcon(cal.type) : el("span", { class: "swatch", "aria-hidden": "true" });
      mark.classList.add("cal-mark");
      row.insertBefore(mark, row.firstChild);
      list.appendChild(row);
    });
    box.appendChild(list);
    box.appendChild(button(I.f("cardClose"), "btn", function () { toggleCalendars(false); }));
    paintCalendarsButton();
    renderPersonsBar();
    document.body.setAttribute("data-ready", "1");
  }

  // "Calendari": an icon (the count of the hidden calendars is in its name).
  function paintCalendarsButton() {
    var hidden = state.calendars.filter(function (c) { return state.hidden[c.entity_id]; }).length;
    var label = I.f("calendarsTitle") + (hidden ? " (" + (state.calendars.length - hidden) + "/" + state.calendars.length + ")" : "");
    var btn = $("calendars-btn");
    btn.textContent = "";
    btn.appendChild(iconSvg("calendar"));
    btn.setAttribute("aria-label", label);
    btn.setAttribute("title", label);
  }

  function toggleCalendars(open) {
    var panel = $("filters");
    panel.hidden = !open;
    $("calendars-btn").setAttribute("aria-expanded", open ? "true" : "false");
    if (open && state.mode !== "phone") {
      // On a larger screen the window hangs under the sub-bar; on a phone it is a sheet at the bottom.
      panel.style.top = Math.round($("subbar").getBoundingClientRect().bottom + 6) + "px";
    } else {
      panel.style.top = "";
    }
  }

  function layoutMode() {
    var width = window.innerWidth;
    if (width < 600) return "phone";
    if (width >= 1400) return "pc";
    return "tablet";
  }

  function visibleCalendars() {
    return state.calendars.filter(function (cal) { return !state.hidden[cal.entity_id]; });
  }

  // Events of the visible calendars, grouped by local day and sorted by start.
  // Events by day. The same event in more than one calendar (same title, start and end) is
  // listed once, with the colours of all its calendars and the persons of all of them.
  function eventsByDay(source) {
    var byDay = {};
    var seen = {};
    visibleCalendars().forEach(function (cal) {
      (source[cal.entity_id] || []).forEach(function (ev) {
        var key = String(ev.summary).trim() + "|" + String(ev.start).slice(0, 16) + "|" + String(ev.end).slice(0, 16);
        var color = ev.waste_color || cal.color;
        var twin = seen[key];
        if (twin) {
          if (twin.colors.indexOf(color) === -1) twin.colors.push(color);
          var ids = (twin.ev.person_ids || []).slice();
          (ev.person_ids || []).forEach(function (id) { if (ids.indexOf(id) === -1) ids.push(id); });
          // No persons on one copy means the family's: it stays the family's.
          if (!(twin.ev.person_ids || []).length || !(ev.person_ids || []).length) ids = [];
          twin.ev = Object.assign({}, twin.ev, { person_ids: ids });
          return;
        }
        var item = { ev: ev, color: cal.color, colors: [color], type: cal.external ? (cal.type || "altro") : "" };
        seen[key] = item;
        // An all-day event over several days (holidays) is listed on each of its days.
        daysOf(ev).forEach(function (day) { (byDay[day] = byDay[day] || []).push(item); });
      });
    });
    Object.keys(byDay).forEach(function (key) {
      byDay[key].sort(compareItems);
    });
    return byDay;
  }

  // Order within a day: all-day first, then by start time, then by title. Times are compared
  // as moments, not as text, because the events come in more than one text format.
  function compareItems(a, b) {
    var allA = isAllDay(a.ev.start) ? 0 : 1;
    var allB = isAllDay(b.ev.start) ? 0 : 1;
    if (allA !== allB) return allA - allB;
    var ta = allA === 0 ? 0 : new Date(a.ev.start).getTime();
    var tb = allB === 0 ? 0 : new Date(b.ev.start).getTime();
    if (ta !== tb) return ta - tb;
    return String(a.ev.summary).localeCompare(String(b.ev.summary), I.lang);
  }

  // The day number; today's number sits in a red circle.
  function dayNumber(text, isToday) {
    var num = el("span", { class: "day-num" });
    num.appendChild(el("span", { class: isToday ? "today-num" : "" }, text));
    return num;
  }

  // An all-day event: one row with an icon (rubbish or calendar) and the name. On the tablet and
  // PC the name is cut with dots and shown whole on hover; on the phone it wraps.
  function allDayRow(item) {
    var phone = state.mode === "phone";
    var row = el("div", { class: "event allday" + (phone ? " allday-wrap" : "") });
    if (item.ev.queued) row.classList.add("queued");
    row.style.setProperty("--ev", eventColor(item));
    if (item.ev.waste) row.appendChild(wasteIcon(item.ev.waste_icon || item.ev.waste));
    else if (item.ev.external) row.appendChild(iconSvg("calendar"));
    row.appendChild(el("span", { class: "allday-name", title: item.ev.summary }, shownTitle(item.ev)));
    if ((item.ev.person_ids || []).length) row.appendChild(personDots(item.ev.person_ids));
    if ((item.colors || []).length > 1) row.appendChild(calendarDots(item));
    if (item.ev.waste) {
      row.classList.add("waste-pill");
      row.setAttribute("aria-label", shownTitle(item.ev));
    }
    row.setAttribute("role", "button");
    row.setAttribute("tabindex", "0");
    row.addEventListener("click", function () { openCard(item); });
    return row;
  }

  // A rubbish pickup is shown as its type ("Organico"), as in the TrashCard; others by title.
  function shownTitle(ev) {
    var name = ev.waste_label || ev.summary;
    // Added on a phone without internet, not sent yet (the guests' web app): a cloud and the state.
    if (ev.queued) {
      return "\u2601\uFE0F " + name + " (" + (ev.queued_failed
        ? I.f("invitedNotSent") + (ev.queued_note ? ": " + ev.queued_note : "") : I.f("invitedQueued")) + ")";
    }
    return name;
  }

  function calendarDots(item) {
    // With persons, the person dots say whose it is; the calendar dots only show without persons.
    if ((item.ev.person_ids || []).length) return document.createDocumentFragment();
    var dots = el("span", { class: "cal-dots", "aria-hidden": "true" });
    (item.colors || []).slice(1).forEach(function (color) {
      var dot = el("span", { class: "cal-dot" });
      dot.style.background = color;
      dots.appendChild(dot);
    });
    return dots;
  }

  function eventRow(item) {
    if (isAllDay(item.ev.start)) return allDayRow(item);
    var row = el("div", { class: "event" });
    row.style.setProperty("--ev", eventColor(item));
    if (item.ev.external) row.classList.add("external");
    if (item.ev.queued) row.classList.add("queued");
    row.appendChild(el("span", { class: "ev-time" }, timeOf(item.ev.start)));
    var title = el("span", { class: "ev-title" });
    if (item.ev.waste) {
      title.appendChild(wasteIcon(item.ev.waste_icon || item.ev.waste));
      row.classList.add("waste-pill");
      row.setAttribute("aria-label", shownTitle(item.ev));
    }
    title.appendChild(document.createTextNode(shownTitle(item.ev)));
    row.appendChild(title);
    if ((item.ev.person_ids || []).length) row.appendChild(personDots(item.ev.person_ids));
    if ((item.colors || []).length > 1) row.appendChild(calendarDots(item));
    row.setAttribute("role", "button");
    row.setAttribute("tabindex", "0");
    row.addEventListener("click", function () { openCard(item); });
    return row;
  }

  // A rubbish pill whose type name does not fit ("Org…") shows only a big icon in its colour;
  // the whole name is in its label and on the card that a tap opens.
  // The text of a name (not its icon): the first text node inside it.
  function nameText(name) {
    return Array.prototype.filter.call(name.childNodes, function (node) {
      return node.nodeType === 3 && node.nodeValue.trim() !== "";
    })[0] || null;
  }

  // Words are never broken in the middle (see app.css). A word too long for its place is cut with
  // "…", and the whole name stays in the tooltip; only when not even that fits does the pill show
  // its icon alone.
  function fitWastePills(root) {
    Array.prototype.forEach.call(root.querySelectorAll(".event.waste-pill"), function (row) {
      row.classList.remove("icon-only");
      var name = row.querySelector(".allday-name, .ev-title");
      var node = name ? nameText(name) : null;
      if (!node) return;
      var full = name.getAttribute("data-full") || node.nodeValue.trim();
      name.setAttribute("data-full", full);
      node.nodeValue = full;
      var text = full;
      while (name.scrollWidth > name.clientWidth + 1 && text.length > 1) {
        text = text.slice(0, -1);
        node.nodeValue = text.replace(/\s+$/, "") + "…";
      }
      if (name.scrollWidth > name.clientWidth + 1) {
        row.classList.add("icon-only");
        row.setAttribute("title", row.getAttribute("aria-label") || full);
      }
    });
  }

  function fmtDay(d, opts) { return d.toLocaleDateString(I.lang, opts); }

  // "8–14 nov 2026", "Novembre 2026", "Prossimi 12 mesi", or "Oggi" / "lun 9 nov" on the phone.
  function updatePeriodTitle() {
    var title = $("period-title");
    if (!title) return;
    var text;
    var narrow = window.innerWidth < 600;
    if (state.view === "month") {
      text = fmtDay(monthOf(monthAtTop()), narrow ? { month: "short", year: "numeric" } : { month: "long", year: "numeric" });
    } else if (state.view === "list") {
      text = I.f("listTitle");
    } else if (state.mode === "phone") {
      var day = addDays(new Date(), state.dayOffset);
      text = state.dayOffset === 0 ? t("today") : fmtDay(day, { weekday: "short", day: "numeric", month: "short" });
    } else {
      var a = state.weekStart;
      var b = addDays(a, 6);
      text = a.getMonth() === b.getMonth()
        ? a.getDate() + "–" + fmtDay(b, { day: "numeric", month: "short", year: narrow ? undefined : "numeric" })
        : fmtDay(a, { day: "numeric", month: "short" }) + " – " + fmtDay(b, { day: "numeric", month: "short", year: "numeric" });
    }
    title.textContent = text;
    title.classList.toggle("as-written", state.view === "list");
  }

  function renderWeek() {
    window.requestAnimationFrame(updatePeriodTitle);
    var week = $("week");
    week.textContent = "";
    var anyEvent;
    if (state.view === "month" || state.view === "list") {
      if (state.view === "list") $("upcoming").hidden = true;
      if (state.view === "month") renderMonth(week);
      else renderList(week);
      $("empty-note").hidden = true;
      return;
    }
    window.requestAnimationFrame(function () { fitWastePills(week); });
    if (state.mode === "phone") {
      week.className = "week agenda";
      anyEvent = renderAgenda(week);
    } else {
      week.className = "week";
      anyEvent = renderGrid(week);
    }
    renderUpcoming();
    var note = $("empty-note");
    if (state.calendars.length > 0) {
      note.textContent = anyEvent ? "" : t("noEvents");
      note.hidden = anyEvent;
    }
  }

  function renderGrid(week) {
    var today = ymd(new Date());
    var byDay = eventsByDay(state.events);
    var anyEvent = false;
    for (var i = 0; i < 7; i++) {
      var day = addDays(state.weekStart, i);
      var key = ymd(day);
      var column = el("section", { class: "day" + (key === today ? " today" : ""), "aria-label": key });
      var head = el("header", { class: "day-head" });
      // From today, the names follow the dates; otherwise the family's week order.
      var dayName = state.weekFromToday
        ? day.toLocaleDateString(I.lang, { weekday: "short" })
        : orderedDays(t("days"))[i];
      head.appendChild(el("span", { class: "day-name" }, dayName));
      head.appendChild(dayNumber(String(day.getDate()), key === today));
      var wx = dayWeather(key);
      if (wx) head.appendChild(wx);
      column.appendChild(head);
      forPerson(byDay[key] || []).forEach(function (item) {
        anyEvent = true;
        column.appendChild(eventRow(item));
      });
      column.addEventListener("click", (function (k) {
        return function (e) {
          if (e.target.closest(".event") || !canAdd()) return;
          openFormOnDay(k);
        };
      })(key));
      week.appendChild(column);
    }
    return anyEvent;
  }

  // Phone: today and tomorrow, one list.
  function renderAgenda(week) {
    var byDay = eventsByDay(state.events);
    var anyEvent = false;
    for (var i = 0; i < AGENDA_DAYS; i++) {
      var day = addDays(new Date(), state.dayOffset + i);
      var key = ymd(day);
      var section = el("section", { class: "day", "aria-label": key });
      var head = el("header", { class: "day-head" });
      var label = state.dayOffset + i === 0 ? t("today")
        : state.dayOffset + i === 1 ? I.f("tomorrowLabel")
        : day.toLocaleDateString(I.lang, { weekday: "long" });
      head.appendChild(el("span", { class: "day-name" }, label));
      head.appendChild(dayNumber(day.toLocaleDateString(I.lang, { day: "numeric", month: "short" }), key === ymd(new Date())));
      var items = forPerson(byDay[key] || []);
      var pickups = items.filter(function (it) { return it.ev.waste; });
      if (pickups.length) {
        var icons = el("span", { class: "day-pickups" });
        pickups.forEach(function (it) {
          var icon = wasteIcon(it.ev.waste_icon || it.ev.waste);
          icon.style.color = it.ev.waste_color || it.color;
          icon.setAttribute("title", shownTitle(it.ev));
          icons.appendChild(icon);
        });
        head.appendChild(icons);
      }
      var agendaWx = dayWeather(key);
      if (agendaWx) head.appendChild(agendaWx);
      section.appendChild(head);
      items.filter(function (it) { return !it.ev.waste; }).forEach(function (item) {
        anyEvent = true;
        section.appendChild(eventRow(item));
      });
      section.addEventListener("click", (function (k) {
        return function (e) {
          if (e.target.closest(".event") || !canAdd()) return;
          openFormOnDay(k);
        };
      })(key));
      week.appendChild(section);
    }
    return anyEvent;
  }

  var AGENDA_DAYS = 14;

  // PC (from 1400 px): the next fourteen days beside the calendar.
  function renderUpcoming() {
    var box = $("upcoming");
    box.textContent = "";
    box.hidden = state.mode !== "pc";
    if (state.mode !== "pc") return;
    box.appendChild(el("h2", {}, I.f("upcomingTitle")));
    var byDay = eventsByDay(state.upcoming);
    for (var i = 0; i < 14; i++) {
      var day = addDays(new Date(), i);
      var key = ymd(day);
      if (!byDay[key]) continue;
      var section = el("section", { class: "upcoming-day", "aria-label": key });
      section.appendChild(el("h3", {}, day.toLocaleDateString(I.lang, { weekday: "long", day: "numeric", month: "long" })));
      forPerson(byDay[key]).forEach(function (item) { section.appendChild(eventRow(item)); });
      box.appendChild(section);
    }
    if (box.children.length === 1) box.appendChild(el("p", { class: "hint" }, t("noEvents")));
  }

  function updateClock() {
    var now = new Date();
    $("clock-time").textContent = pad(now.getHours()) + ":" + pad(now.getMinutes());
    // Short on the tablet ("dom 8 nov"): the top bar is one row.
    $("clock-date").textContent = now.toLocaleDateString(I.lang, window.innerWidth >= 1280
      ? { weekday: "long", day: "numeric", month: "long" } : { weekday: "short", day: "numeric", month: "short" });
  }

  // ---- reminder popup --------------------------------------------------------

  function showReminder(data) {
    if (!data || !data.uid) return;
    if (state.popups.some(function (p) { return p.uid === data.uid; })) return;
    state.popups.push(data);
    renderReminder();
  }

  function closeReminder(uid) {
    state.popups = state.popups.filter(function (p) { return p.uid !== uid; });
    renderReminder();
  }

  function renderReminder() {
    var overlay = $("reminder-overlay");
    var current = state.popups[0];
    overlay.hidden = !current;
    if (!current) return;
    $("reminder-title").textContent = current.title || t("reminder");
    $("reminder-message").textContent = current.message || "";
    // An expense is answered on its own page: here it can only be closed.
    var expense = /^expense-/.test(current.uid);
    overlay.querySelectorAll("[data-act='snooze'], [data-act='done']").forEach(function (b) { b.hidden = expense; });
    if (expense) { overlay.querySelector("[data-act='close']").focus(); return; }
    overlay.querySelector("[data-act='done']").focus();
  }

  function reminderAction(act, minutes) {
    var current = state.popups[0];
    if (!current) return;
    if (act === "done") {
      request({ op: "service", service: "stop_reminder", data: { uid: current.uid } }).catch(function () {});
    } else if (act === "snooze") {
      request({ op: "service", service: "snooze_reminder", data: { uid: current.uid, minutes: minutes } }).catch(function () {});
    }
    // "close" only hides this popup on this tablet.
    closeReminder(current.uid);
  }

  // ---- new event form --------------------------------------------------------

  function fillCategorySelect() {
    var select = document.querySelector("#event-form select[name='category']");
    select.textContent = "";
    state.calendars.forEach(function (cal) {
      if (cal.external || !cal.category_id) return;  // read only: no events can be added there
      select.appendChild(el("option", { value: cal.category_id }, labelOf(cal.name, cal.category_id)));
    });
  }

  // ---- the date field: a small glass calendar, with the day's appointments below the form ----

  var dayCache = {};

  // Appointments of the month shown, by day (yyyy-mm-dd): each with its time, name and colour.
  function loadDayCache(month) {
    var first = ymd(month);
    var next = ymd(new Date(month.getFullYear(), month.getMonth() + 1, 1));
    return request({ op: "events", start: first + " 00:00:00", end: next + " 00:00:00" }).then(function (events) {
      dayCache = {};
      Object.keys(events).forEach(function (entity) {
        var cal = state.calendars.filter(function (c) { return c.entity_id === entity; })[0];
        events[entity].forEach(function (ev) {
          var key = dayKey(ev.start);
          (dayCache[key] = dayCache[key] || []).push({
            uid: ev.record_id, summary: ev.summary, start: ev.start, end: ev.end,
            allDay: isAllDay(ev.start), color: cal ? cal.color : "#64748B"
          });
        });
      });
    });
  }

  function openDatePicker(input) {
    var form = input.form;
    var current = parseDate(input.value) || ymd(new Date());
    var month = new Date(parseInt(current.slice(0, 4), 10), parseInt(current.slice(5, 7), 10) - 1, 1);
    var box = el("div", { class: "overlay timepick-overlay", role: "dialog", "aria-label": I.f("pickDate") });
    var panel = el("div", { class: "dialog timepick datepick" });
    document.body.appendChild(box);
    box.appendChild(panel);
    box.addEventListener("click", function (e) { if (e.target === box) box.remove(); });

    function paint() {
      panel.textContent = "";
      var head = el("div", { class: "month-nav" });
      head.appendChild(button("←", "btn", function () { month = new Date(month.getFullYear(), month.getMonth() - 1, 1); loadDayCache(month).then(paint); }));
      head.appendChild(el("span", { class: "month-title" }, month.toLocaleDateString(I.lang, { month: "long", year: "numeric" })));
      head.appendChild(button("→", "btn", function () { month = new Date(month.getFullYear(), month.getMonth() + 1, 1); loadDayCache(month).then(paint); }));
      panel.appendChild(head);
      var grid = el("div", { class: "month-grid", role: "grid" });
      orderedDays(t("days")).forEach(function (name) { grid.appendChild(el("div", { class: "wd" }, name)); });
      var offset = weekdayOffset(month);
      for (var i = 0; i < offset; i++) grid.appendChild(el("div", { class: "blank" }));
      var days = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
      var today = ymd(new Date());
      for (var d = 1; d <= days; d++) {
        var key = ymd(new Date(month.getFullYear(), month.getMonth(), d));
        var cell = el("button", { type: "button", class: "day-cell" + (key === today ? " today" : ""), "aria-pressed": key === dayKey(current) ? "true" : "false" });
        cell.appendChild(el("span", { class: "dnum" }, String(d)));
        if (!dayAllowed(key)) {
          cell.disabled = true;
          cell.classList.add("day-off");
        }
        var dots = el("span", { class: "day-dots", "aria-hidden": "true" });
        (dayCache[key] || []).slice(0, 4).forEach(function (item) {
          var dot = el("span", { class: "day-dot" });
          dot.style.setProperty("--dot", item.color);
          dots.appendChild(dot);
        });
        cell.appendChild(dots);
        cell.addEventListener("click", function (day) {
          return function () {
            input.value = showDate(day);
            box.remove();
            updateDayInfo(form);
          };
        }(key));
        grid.appendChild(cell);
      }
      panel.appendChild(grid);
      panel.appendChild(el("div", { class: "dialog-foot actions" }, null));
      panel.lastChild.appendChild(button(I.f("cardClose"), "btn", function () { box.remove(); }));
    }
    loadDayCache(month).then(paint);
  }

  // Under the form: what is on that day, and a warning if the chosen time overlaps something.
  function updateDayInfo(form) {
    var box = $("date-info");
    var day = parseDate(form.elements.date.value);
    if (!day) { box.textContent = ""; return; }
    var items = dayCache[day] || [];
    var lines = [];
    if (!items.length) {
      lines.push(I.f("noDayEvents"));
    } else {
      lines.push(I.f("thatDay") + ": " + items.map(function (it) {
        return (it.allDay ? I.f("allDayLabel") : timeOf(it.start)) + " " + it.summary;
      }).join(" · "));
    }
    if (!form.elements.all_day.checked) {
      var start = parseTime(form.elements.start_time.value);
      var end = parseTime(form.elements.end_time.value) || (start ? addOneHour(start) : null);
      if (start && end) {
        // The event being edited is not an overlap of itself.
        var editingUid = state.editing ? state.editing.ev.record_id : null;
        var overlap = items.filter(function (it) {
          if (it.allDay || (editingUid && it.uid === editingUid)) return false;
          var a = new Date(it.start).getTime();
          var b = new Date(it.end || it.start).getTime();
          var s = new Date(day + "T" + start + ":00").getTime();
          var e = new Date(day + "T" + end + ":00").getTime();
          return s < b && e > a;
        });
        if (overlap.length) {
          lines.push(I.f("overlapWith") + ": " + overlap.map(function (it) {
            return timeOf(it.start) + " " + it.summary;
          }).join(" · "));
        }
      }
    }
    box.textContent = "";
    lines.forEach(function (line, i) {
      box.appendChild(el("p", { class: i === 0 ? "" : "day-warning" }, line));
    });
  }

  // ---- the new-event and edit form ----------------------------------------------------
  // The same window creates an event (state.editing is null) or changes one (state.editing is
  // the event). Changing keeps the calendar: a Family Hub update cannot move an event.

  // The family's persons, from Family Hub's own calendars. (Calendars from Home Assistant list
  // only person ids, which are not persons to choose.)
  function personList() {
    var seen = {};
    var list = [];
    state.calendars.forEach(function (cal) {
      if (cal.external) return;
      (cal.persons || []).forEach(function (p) {
        if (!p || typeof p !== "object" || !p.id || seen[p.id]) return;
        seen[p.id] = true;
        list.push(p);
      });
    });
    return list;
  }

  function personName(id) {
    var found = personList().filter(function (p) { return p.id === id; })[0];
    return found ? found.name : id;
  }

  // ---- repeating events ------------------------------------------------------------------
  // The repeat rule (an RRULE) is built from the controls: every day; every week on the chosen days;
  // every 2 weeks; every month on the same day, or on "the 2nd Tuesday"; every year. The end is never,
  // a date, or a number of times. Changing an event that repeats asks which occurrences it reaches.

  var REPEAT_KINDS = ["never", "daily", "weekly", "biweekly", "monthly_day", "monthly_nth", "yearly", "chosen"];
  var REPEAT_KEYS = {
    never: "repeatNever", daily: "repeatDaily", weekly: "repeatWeekly",
    biweekly: "repeatBiweekly", monthly_day: "repeatMonthDay", monthly_nth: "repeatMonthNth",
    yearly: "repeatYearly", chosen: "repeatChosen"
  };
  var REPEAT_CODES = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"];
  var REPEAT_ENDS = ["never", "until", "count"];
  var REPEAT_END_KEYS = { never: "repeatEndNever", until: "repeatEndUntil", count: "repeatEndCount" };
  var ORDINALS_EN = ["1st", "2nd", "3rd", "4th", "5th"];
  var repeatTouched = false;

  // 0 = Monday ... 6 = Sunday, for a day written YYYY-MM-DD.
  function repeatWeekday(isoDay) { return (parseLocalDay(isoDay).getDay() + 6) % 7; }

  // Which occurrence of its weekday the day is in its month: 1 to 5.
  function repeatNth(isoDay) { return Math.ceil(parseLocalDay(isoDay).getDate() / 7); }

  function repeatOrdinal(n) {
    if (I.lang === "de") return n + ".";
    if (I.lang === "it") return n + "°";
    return ORDINALS_EN[n - 1] || String(n);
  }

  // The repeat rule in one line for the card: "Ogni giovedì · 4 volte", "Ogni 2 settimane · fino al 31/12".
  function repeatSummary(rule) {
    var p = parseRule(rule);
    var names = t("daysLong");
    var codes = p.days.filter(function (c) { return REPEAT_CODES.indexOf(c) !== -1; });
    var dayNames = codes.map(function (c) { return names[REPEAT_CODES.indexOf(c)]; }).join(", ");
    var text;
    if (p.kind === "daily") {
      text = I.f("repeatSumDaily");
    } else if (p.kind === "weekly") {
      text = I.f("repeatSumWeekly").replace("{days}", dayNames);
    } else if (p.kind === "biweekly") {
      text = I.f("repeatSumBiweekly") + (dayNames ? " · " + dayNames : "");
    } else if (p.kind === "monthly_nth") {
      var nth = /^(\d)([A-Z]{2})$/.exec(p.days[0] || "");
      text = nth
        ? I.f("repeatSumMonthNth").replace("{ord}", repeatOrdinal(parseInt(nth[1], 10)))
          .replace("{day}", names[REPEAT_CODES.indexOf(nth[2])])
        : I.f("repeatSumMonthDay");
    } else if (p.kind === "yearly") {
      text = I.f("repeatSumYearly");
    } else {
      text = I.f("repeatSumMonthDay");
    }
    if (p.count) text += " · " + I.f("repeatSumCount").replace("{n}", p.count);
    else if (p.until) text += " · " + I.f("repeatSumUntil").replace("{d}", showDate(p.until));
    return text;
  }

  function repeatKindLabel(value, startDay) {
    var label = I.f(REPEAT_KEYS[value]);
    if (value === "monthly_nth") {
      label = label.replace("{ord}", repeatOrdinal(repeatNth(startDay)))
        .replace("{day}", t("days")[repeatWeekday(startDay)]);
    }
    return label;
  }

  // The panel opened by a guest (its page has the class fh-invited, see full.css).
  function invitedPanel() {
    return document.documentElement.classList.contains("fh-invited");
  }

  function currentStartDay() {
    return parseDate($("event-form").elements.date.value) || ymd(new Date());
  }

  function fillRepeatControls() {
    var kind = $("repeat-kind");
    kind.textContent = "";
    REPEAT_KINDS.forEach(function (value) {
      // Chosen dates are made with a new event, or changed in one that already has them.
      if (value === "chosen" && state.editing && !state.editing.ev.chosen) return;
      // A guest's web app repeats by chosen dates only (no weekly or monthly rules, no end).
      if (invitedPanel() && value !== "never" && value !== "chosen") return;
      kind.appendChild(el("option", { value: value }, repeatKindLabel(value, currentStartDay())));
    });
    var end = $("repeat-end");
    end.textContent = "";
    REPEAT_ENDS.forEach(function (value) {
      end.appendChild(el("option", { value: value }, I.f(REPEAT_END_KEYS[value])));
    });
    var days = $("repeat-days");
    days.textContent = "";
    REPEAT_CODES.forEach(function (code, index) {
      var label = el("label", { class: "repeat-day" });
      var box = el("input", { type: "checkbox", value: code });
      label.appendChild(box);
      label.appendChild(document.createTextNode(" " + t("days")[index]));
      days.appendChild(label);
    });
  }

  function refreshRepeatLabels() {
    Array.prototype.forEach.call($("repeat-kind").options, function (option) {
      option.textContent = repeatKindLabel(option.value, currentStartDay());
    });
    ensureRepeatDay();
  }

  // A weekly repeat with no day chosen takes the day of the event (it follows the date and the kind).
  function ensureRepeatDay() {
    var kind = $("repeat-kind").value;
    if (kind !== "weekly" && kind !== "biweekly") return;
    var boxes = $("repeat-days").querySelectorAll("input");
    if (Array.prototype.some.call(boxes, function (box) { return box.checked; })) return;
    var box = $("repeat-days").querySelector("input[value='" + REPEAT_CODES[repeatWeekday(currentStartDay())] + "']");
    if (box) box.checked = true;
  }

  function refreshRepeatVisibility() {
    var kind = $("repeat-kind").value;
    var end = $("repeat-end").value;
    var dates = kind === "chosen";
    var guest = invitedPanel();
    $("repeat-days").hidden = kind !== "weekly" && kind !== "biweekly";
    $("repeat-end").closest("label").hidden = dates || guest;
    $("repeat-until-row").hidden = guest || dates || end !== "until";
    $("repeat-count-row").hidden = guest || dates || end !== "count";
    refreshChosenBox();
  }

  // The rule of an event, read into the controls: its kind, days, end.
  function parseRule(rule) {
    var parts = {};
    String(rule || "").split(";").forEach(function (item) {
      var pos = item.indexOf("=");
      if (pos > 0) parts[item.slice(0, pos).trim().toUpperCase()] = item.slice(pos + 1).trim().toUpperCase();
    });
    var freq = parts.FREQ || "";
    var interval = parseInt(parts.INTERVAL || "1", 10);
    var days = parts.BYDAY ? parts.BYDAY.split(",") : [];
    var kind = "never";
    if (freq === "DAILY") kind = "daily";
    else if (freq === "WEEKLY") kind = interval === 2 ? "biweekly" : "weekly";
    else if (freq === "MONTHLY") kind = days.length ? "monthly_nth" : "monthly_day";
    else if (freq === "YEARLY") kind = "yearly";
    var until = parts.UNTIL ? parts.UNTIL.slice(0, 4) + "-" + parts.UNTIL.slice(4, 6) + "-" + parts.UNTIL.slice(6, 8) : "";
    return { kind: kind, days: days, until: until, count: parts.COUNT || "" };
  }

  // The controls show the rule of the event being edited, or the defaults of a new one.
  function setRepeatControls(ev) {
    fillRepeatControls();
    var parts = ev && ev.rrule ? parseRule(ev.rrule) : { kind: "never", days: [], until: "", count: "" };
    $("repeat-kind").value = parts.kind;
    Array.prototype.forEach.call($("repeat-days").querySelectorAll("input"), function (box) {
      box.checked = parts.days.indexOf(box.value) !== -1;
    });
    $("repeat-end").value = parts.until ? "until" : (parts.count ? "count" : "never");
    $("repeat-until").value = parts.until ? showDate(parts.until) : "";
    $("repeat-count").value = parts.count || "4";
    repeatTouched = false;
    refreshRepeatVisibility();
    $("event-repeat").hidden = !!(ev && ev.chosen);
    $("event-scope").hidden = !(ev && (ev.rrule || ev.chosen));
    $("event-scope").querySelector("input[value='']").checked = true;
    refreshChosenBox();
  }

  // The rule the controls describe, as RRULE text; "" for no repeat; null when the end date is not
  // a date.
  function buildRepeatRule() {
    var kind = $("repeat-kind").value;
    // "never", and chosen dates (which send their dates, not a rule), have no rule.
    if (kind === "never" || kind === "chosen") return "";
    var startDay = currentStartDay();
    var rule;
    if (kind === "daily") {
      rule = "FREQ=DAILY";
    } else if (kind === "weekly" || kind === "biweekly") {
      var days = Array.prototype.filter.call($("repeat-days").querySelectorAll("input"), function (box) {
        return box.checked;
      }).map(function (box) { return box.value; });
      if (!days.length) days = [REPEAT_CODES[repeatWeekday(startDay)]];
      rule = "FREQ=WEEKLY" + (kind === "biweekly" ? ";INTERVAL=2" : "") + ";BYDAY=" + days.join(",");
    } else if (kind === "monthly_day") {
      rule = "FREQ=MONTHLY";
    } else if (kind === "monthly_nth") {
      rule = "FREQ=MONTHLY;BYDAY=" + repeatNth(startDay) + REPEAT_CODES[repeatWeekday(startDay)];
    } else {
      rule = "FREQ=YEARLY";
    }
    var end = $("repeat-end").value;
    if (end === "until") {
      var until = parseDate($("repeat-until").value);
      if (!until) return null;
      rule += ";UNTIL=" + until.replace(/-/g, "");
    }
    if (end === "count") {
      rule += ";COUNT=" + Math.max(2, parseInt($("repeat-count").value, 10) || 2);
    }
    return rule;
  }

  // Which occurrences a change reaches: "" (this one), "THISANDFUTURE", "ALL".
  function changeScope() {
    var box = $("event-scope").querySelector("input[name='scope']:checked");
    return box ? box.value : "";
  }

  // ---- Chosen dates: one event on dates picked by hand -----------------------------------
  // A guest (the invited, in the full web app) may pick only the days the server accepts: from
  // yesterday on, and up to two years ahead (guests.py: PAST_DAYS, FUTURE_DAYS). Adults: any day.
  var GUEST_PAST_DAYS = 1;
  var GUEST_FUTURE_DAYS = 731;
  function dayAllowed(key) {
    if (!invitedPanel()) return true;
    var today = parseLocalDay(ymd(new Date()));
    var day = parseLocalDay(key);
    return day >= addDays(today, -GUEST_PAST_DAYS) && day <= addDays(today, GUEST_FUTURE_DAYS);
  }

  // The dates are one series. A tap on a day in the month adds it (with the main times) or takes it
  // off. Each row has its own start, end and "all day". Editing "Tutti" reads every date of the
  // series, and sends the rows back: the times of each date are its own.
  var CHOSEN_MAX = 50;
  var chosenRows = [];
  // The form's message "the end must be after the start" is taken away as soon as no row is wrong.
  var chosenFormError = false;
  var chosenMonth = null;

  function chosenEditAll() {
    return !!(state.editing && state.editing.ev && state.editing.ev.chosen) && changeScope() === "ALL";
  }

  // The main start and end of the form, as "HH:MM"; the defaults for a new date.
  function chosenMainTimes() {
    var form = $("event-form");
    var start = parseTime(form.elements.start_time.value) || "09:00";
    var end = parseTime(form.elements.end_time.value) || addOneHour(start);
    return { start: start, end: end };
  }

  function chosenSort() {
    chosenRows.sort(function (a, b) {
      var x = a.day + " " + a.start;
      var y = b.day + " " + b.start;
      return x < y ? -1 : (x > y ? 1 : 0);
    });
  }

  function chosenIndexOf(day) {
    for (var i = 0; i < chosenRows.length; i++) if (chosenRows[i].day === day) return i;
    return -1;
  }

  function chosenStartIfEmpty() {
    if (chosenRows.length) return;
    var times = chosenMainTimes();
    chosenRows.push({ day: currentStartDay(), start: times.start, end: times.end, allDay: $("event-form").elements.all_day.checked });
  }

  function chosenToggle(day) {
    var at = chosenIndexOf(day);
    if (at !== -1) {
      chosenRows.splice(at, 1);
    } else {
      if (chosenRows.length >= CHOSEN_MAX) {
        showFormError(I.f("chosenTooMany"));
        return;
      }
      var times = chosenMainTimes();
      chosenRows.push({ day: day, start: times.start, end: times.end, allDay: $("event-form").elements.all_day.checked });
      chosenSort();
    }
    renderChosen();
  }

  function chosenSameTime() {
    var times = chosenMainTimes();
    chosenRows.forEach(function (row) {
      row.start = times.start;
      row.end = times.end;
    });
    renderChosen();
  }

  // The dates as the service takes them, or null (with the message shown) when a row is not right.
  function chosenPayload() {
    if (!chosenRows.length) {
      showFormError(I.f("chosenNone"));
      return null;
    }
    for (var i = 0; i < chosenRows.length; i++) {
      var row = chosenRows[i];
      if (!dayAllowed(row.day)) {
        showFormError(I.f("errDateRange"));
        return null;
      }
      if (!row.allDay && row.end <= row.start) {
        chosenFormError = true;
        showFormError(I.f("chosenEndBefore").replace("{date}", showDate(row.day)));
        return null;
      }
    }
    return chosenRows.map(function (row) {
      if (row.allDay) return { start: row.day, end: ymd(addDays(parseLocalDay(row.day), 1)) };
      return { start: row.day + " " + row.start + ":00", end: row.day + " " + row.end + ":00" };
    });
  }

  // Shown for a new event with "Date scelte", and for "Tutti" on one that has chosen dates.
  function refreshChosenBox() {
    var box = $("chosen-box");
    if (!box) return;
    var shown = chosenEditAll() || (!(state.editing && state.editing.ev && state.editing.ev.chosen) && $("repeat-kind").value === "chosen");
    box.hidden = !shown;
    // With "Tutti" the date and the times are per row, so the single ones are not shown.
    var perDate = chosenEditAll();
    var form = $("event-form");
    form.elements.date.closest("label").hidden = perDate;
    form.elements.start_time.closest(".row").hidden = perDate;
    form.elements.all_day.closest("label").hidden = perDate;
    $("date-info").hidden = perDate;
    if (shown) renderChosen();
  }

  // The card of a series of chosen dates: "Date scelte: 17/11, 19/11 (2 date)". The first five
  // dates are named, the others counted ("+N"). Every date is read from the service.
  function chosenCardLine(item) {
    var line = el("p", { class: "hint card-repeat card-chosen" });
    request({ op: "chosen_dates", uid: item.ev.record_id }).then(function (list) {
      if (state.cardItem !== item) return;
      var keys = list.map(function (d) { return dayKey(d.start); }).sort();
      var names = keys.map(function (key) {
        return parseLocalDay(key).toLocaleDateString(I.lang, { day: "numeric", month: "numeric" });
      });
      var text = I.f("chosenCard") + ": " + names.slice(0, 5).join(", ");
      if (names.length > 5) text += " " + I.f("chosenMore").replace("{n}", String(names.length - 5));
      line.textContent = text + " (" + I.f("chosenCount").replace("{n}", String(names.length)) + ")";
    }).catch(function () { line.hidden = true; });
    return line;
  }

  // The dates of an event that has them, read from the service (every date, not only the window).
  function resetChosen(ev) {
    chosenRows = [];
    chosenMonth = null;
    if (!ev || !ev.chosen) return;
    request({ op: "chosen_dates", uid: ev.record_id }).then(function (list) {
      if (!state.editing || state.editing.ev.record_id !== ev.record_id) return;
      chosenRows = list.map(function (item) {
        var allDay = isAllDay(item.start);
        return {
          day: dayKey(item.start),
          start: allDay ? "" : timeOfHHMM(item.start),
          end: allDay ? "" : timeOfHHMM(item.end),
          allDay: allDay
        };
      });
      chosenSort();
      chosenMonth = chosenRows.length ? parseLocalDay(chosenRows[0].day) : null;
      refreshChosenBox();
    }).catch(function (err) {
      showFormError(t("saveError") + errorText(err));
    });
  }

  function renderChosen() {
    var box = $("chosen-box");
    var anyBad = chosenRows.some(function (row) { return !row.allDay && row.end <= row.start; });
    if (chosenFormError && !anyBad) {
      $("event-error").hidden = true;
      chosenFormError = false;
    }
    box.textContent = "";
    box.appendChild(el("legend", {}, I.f("repeatChosen")));
    var month = chosenMonth || parseLocalDay(currentStartDay());
    chosenMonth = new Date(month.getFullYear(), month.getMonth(), 1);
    var head = el("div", { class: "month-nav" });
    head.appendChild(button("←", "btn", function () { chosenMonth = new Date(chosenMonth.getFullYear(), chosenMonth.getMonth() - 1, 1); renderChosen(); }));
    head.appendChild(el("span", { class: "month-title" }, chosenMonth.toLocaleDateString(I.lang, { month: "long", year: "numeric" })));
    head.appendChild(button("→", "btn", function () { chosenMonth = new Date(chosenMonth.getFullYear(), chosenMonth.getMonth() + 1, 1); renderChosen(); }));
    box.appendChild(head);
    var grid = el("div", { class: "month-grid chosen-grid", role: "grid" });
    orderedDays(t("days")).forEach(function (name) { grid.appendChild(el("div", { class: "wd" }, name)); });
    var offset = weekdayOffset(chosenMonth);
    for (var i = 0; i < offset; i++) grid.appendChild(el("div", { class: "blank" }));
    var days = new Date(chosenMonth.getFullYear(), chosenMonth.getMonth() + 1, 0).getDate();
    var today = ymd(new Date());
    for (var d = 1; d <= days; d++) {
      var key = ymd(new Date(chosenMonth.getFullYear(), chosenMonth.getMonth(), d));
      var picked = chosenIndexOf(key) !== -1;
      var cell = el("button", { type: "button", class: "day-cell" + (key === today ? " today" : "") + (picked ? " picked" : ""), "aria-pressed": picked ? "true" : "false" });
      cell.appendChild(el("span", { class: "dnum" }, String(d)));
      if (!dayAllowed(key)) {
        cell.disabled = true;
        cell.classList.add("day-off");
      }
      cell.addEventListener("click", function (day) { return function () { chosenToggle(day); }; }(key));
      grid.appendChild(cell);
    }
    box.appendChild(grid);
    box.appendChild(el("p", { class: "hint" }, I.f("chosenHint")));
    if (!chosenRows.length) {
      box.appendChild(el("p", { class: "hint" }, I.f("chosenNone")));
    } else {
      box.appendChild(button(I.f("chosenSameTime"), "btn", chosenSameTime));
    }
    chosenRows.forEach(function (row, index) { box.appendChild(chosenRowElement(row, index)); });
  }

  // A label with its text first and the control after it (the control is inside the label).
  function labelled(className, text, control) {
    var label = el("label", { class: className }, null);
    label.appendChild(el("span", {}, text));
    label.appendChild(control);
    return label;
  }

  function chosenRowElement(row, index) {
    // One line per date: the day, Inizio, Fine, the switch "Tutto il giorno" and ×. On a phone the
    // times and the switch take a second line (CSS). With "Tutto il giorno" the times are not shown.
    var bad = !row.allDay && row.end <= row.start;
    var line = el("div", { class: "chosen-row" + (row.allDay ? " all-day" : "") + (bad ? " row-bad" : "") });
    // The day is short ("22/12"): the form's date already has the year, and one line must fit.
    line.appendChild(el("span", { class: "chosen-day" }, parseLocalDay(row.day).toLocaleDateString(I.lang, { day: "numeric", month: "numeric" })));
    if (!row.allDay) {
      var start = el("input", { type: "text", inputmode: "numeric", class: "chosen-start", "aria-label": I.f("chosenStart"), placeholder: "09:00", autocomplete: "off" });
      var end = el("input", { type: "text", inputmode: "numeric", class: "chosen-end", "aria-label": I.f("chosenEnd"), placeholder: "10:00", autocomplete: "off" });
      start.value = showTime(row.start, state.timeFormat);
      end.value = showTime(row.end, state.timeFormat);
      start.addEventListener("change", function () {
        row.start = parseTime(start.value) || row.start;
        renderChosen();
      });
      end.addEventListener("change", function () {
        row.end = parseTime(end.value) || row.end;
        renderChosen();
      });
      line.appendChild(labelled("chosen-field", I.f("chosenStart"), start));
      line.appendChild(labelled("chosen-field", I.f("chosenEnd"), end));
    }
    // The same switch as the rest of the form ("switch" rows), with the text on its left.
    var allDay = el("input", { type: "checkbox", role: "switch" });
    allDay.checked = row.allDay;
    allDay.setAttribute("aria-checked", row.allDay ? "true" : "false");
    allDay.addEventListener("change", function () { row.allDay = allDay.checked; renderChosen(); });
    line.appendChild(labelled("switch chosen-allday", I.f("chosenAllDay"), allDay));
    var remove = button("×", "btn chosen-remove", function () { chosenRows.splice(index, 1); renderChosen(); });
    remove.setAttribute("aria-label", I.f("chosenRemove"));
    line.appendChild(remove);
    if (bad) line.appendChild(el("p", { class: "error chosen-bad", role: "alert" }, I.f("chosenEndBefore").replace("{date}", showDate(row.day))));
    return line;
  }

  // The choice for a delete: an ordinary event asks "yes or no"; a repeating one asks which
  // occurrences. Resolves to the range ("" for this one), or null when cancelled.
  function chooseDeleteScope(ev) {
    // A repeating event and a series of chosen dates both ask which occurrences (dates) go.
    if (!ev.rrule && !ev.chosen) {
      return askConfirm(I.f("cardDeleteAsk").replace("{name}", ev.summary), I.f("cardDelete"))
        .then(function (yes) { return yes ? "" : null; });
    }
    return new Promise(function (resolve) {
      state.scopeResolve = resolve;
      $("scope-title").textContent = I.f("scopeDeleteTitle").replace("{name}", ev.summary);
      $("scope-overlay").hidden = false;
      $("scope-this").focus();
    });
  }

  function resolveScope(value) {
    $("scope-overlay").hidden = true;
    var done = state.scopeResolve;
    state.scopeResolve = null;
    if (done) done(value);
  }

  function openForm(item) {
    toggleMenu(false);
    var form = $("event-form");
    form.reset();
    state.editing = item || null;
    $("event-error").hidden = true;
    $("no-person-warning").hidden = true;
    state.noPersonOk = false;
    // "Privato" only where it matters: the family shares its calendar with guests.
    var sharing = !!(state.share && ((state.share.devices || []).length || (state.share.invites || []).length));
    $("event-private-row").hidden = !sharing;
    $("event-private-hint").hidden = !sharing;
    $("event-private-label").textContent = I.f("privateLabel");
    $("event-private-hint").textContent = I.f("privateHint");
    $("event-private").checked = !!(item && item.ev && item.ev.private);
    var editing = !!item;
    $("event-title").textContent = I.f(editing ? "editEvent" : "newEvent");
    form.elements.category.disabled = editing;
    var ev = editing ? item.ev : null;
    form.elements.summary.value = editing ? ev.summary : "";
    form.elements.all_day.checked = editing ? isAllDay(ev.start) : false;
    var startDay = editing ? dayKey(ev.start) : ymd(new Date());
    form.elements.date.value = showDate(startDay);
    form.elements.start_time.value = editing && !isAllDay(ev.start)
      ? showTime(timeOfHHMM(ev.start), state.timeFormat) : showTime("09:00", state.timeFormat);
    form.elements.end_time.value = editing && !isAllDay(ev.start)
      ? showTime(timeOfHHMM(ev.end), state.timeFormat) : showTime("10:00", state.timeFormat);
    // An appointment with no reminders of its own (the family's, or from the guests' web app
    // that does not send them) leaves the field empty.
    form.elements.reminders.value = editing && ev.reminder_offsets && ev.reminder_offsets !== "default" ? ev.reminder_offsets : "";
    resetChosen(editing && ev.chosen ? ev : null);
    setRepeatControls(editing ? ev : null);
    if (editing) {
      var cat = state.calendars.filter(function (c) { return c.category_id === ev.category_id; })[0];
      if (cat) form.elements.category.value = cat.category_id;
    }
    renderEventPersons(editing ? (ev.person_ids || []) : []);
    state.eventNotify = null;
    renderEventNotify();
    ensureNotifyData().then(function () {
      state.eventNotify = editing && ev.notify ? parseNotify(ev.notify)
        : notifyFromPersons(editing ? (ev.person_ids || []) : chosenEventPersons());
      renderEventNotify();
    });
    $("event-overlay").hidden = false;
    form.elements.summary.focus();
    var day = parseDate(form.elements.date.value);
    if (day) loadDayCache(parseLocalDay(day)).then(function () { updateDayInfo(form); });
  }

  function timeOfHHMM(iso) {
    var d = new Date(iso);
    return pad(d.getHours()) + ":" + pad(d.getMinutes());
  }

  function renderEventPersons(chosen) {
    var box = $("event-persons");
    box.textContent = "";
    personList().forEach(function (p) {
      box.appendChild(switchRow(p.name, chosen.indexOf(p.id) !== -1, function () {
        // Until "Avvisa su" is changed by hand, it follows the persons chosen.
        if (state.eventNotify && !state.eventNotify.touched) {
          state.eventNotify = notifyFromPersons(chosenEventPersons());
          renderEventNotify();
        }
      }, "event-person"));
    });
  }

  // ---- "Avvisa su": how this event's reminders go out --------------------------------
  // Filled in from the chosen persons' own settings. Sent with the event only when changed
  // here; otherwise the persons' settings apply, as before. Quiet hours always apply.

  function parseNotify(text) {
    var parts = String(text || "").split("|");
    return {
      touched: true,
      channels: parts[0] ? parts[0].split(",") : [],
      alexa_target: parts[1] || "",
      alexa_volume: parts[2] === undefined || parts[2] === "" ? null : Number(parts[2]),
      phone_sound: parts[3] || "important"
    };
  }

  function notifyFromPersons(ids) {
    var persons = (state.notifyData && state.notifyData.persons) || [];
    var chosen = persons.filter(function (p) { return ids.indexOf(p.id) !== -1; });
    var channels = [];
    chosen.forEach(function (p) {
      (p.channels || []).forEach(function (c) { if (channels.indexOf(c) === -1) channels.push(c); });
    });
    if (!chosen.length) channels = ["tablet"];
    var echo = chosen.filter(function (p) { return p.alexa_notify; })[0];
    return {
      touched: false,
      channels: channels,
      alexa_target: echo ? echo.alexa_notify : "",
      alexa_volume: echo && echo.alexa_volume != null ? echo.alexa_volume : null,
      phone_sound: (chosen.filter(function (p) { return p.phone_sound; })[0] || {}).phone_sound || "important"
    };
  }

  function renderEventNotify() {
    var box = $("event-notify");
    if (!box) return;
    box.textContent = "";
    var n = state.eventNotify;
    box.hidden = !n;
    if (!n) return;
    var f = I.f;
    box.appendChild(el("h3", { class: "notify-title" }, f("notifyOn")));
    box.appendChild(el("p", { class: "hint" }, f("notifyOnHint")));
    function touch() { n.touched = true; }
    var list = el("div", { class: "switch-list" });
    [["phone", f("chPhone")], ["alexa", f("chAlexa")], ["tablet", f("chTablet")]].forEach(function (c) {
      list.appendChild(switchRow(c[1], n.channels.indexOf(c[0]) !== -1, function (on) {
        touch();
        n.channels = n.channels.filter(function (x) { return x !== c[0]; });
        if (on) n.channels.push(c[0]);
        renderEventNotify();
      }, "notify-" + c[0]));
    });
    box.appendChild(list);
    if (n.channels.indexOf("phone") !== -1) {
      var sound = soundSelect(n.phone_sound, function (v) { touch(); n.phone_sound = v; });
      sound.setAttribute("name", "phone_sound");
      box.appendChild(fieldRow(f("phoneSound"), sound));
    }
    if (n.channels.indexOf("alexa") !== -1 && state.notifyServices) {
      var echo = echoSelect(n.alexa_target, function (v) { touch(); n.alexa_target = v; });
      echo.setAttribute("name", "alexa_target");
      box.appendChild(fieldRow(f("alexa"), echo));
      box.appendChild(fieldRow(f("alexaVolume"), volumeControl(n.alexa_volume, function (v) {
        touch();
        n.alexa_volume = v;
      })));
    }
  }

  // "Telefono · Alexa Cucina 80% · Finestra sul tablet"
  function notifySummary(text) {
    var n = parseNotify(text);
    var f = I.f;
    var parts = [];
    if (n.channels.indexOf("phone") !== -1) {
      parts.push(f("chPhone") + (n.phone_sound && n.phone_sound !== "important" ? " (" + soundName(n.phone_sound) + ")" : ""));
    }
    if (n.channels.indexOf("alexa") !== -1) {
      var name = f("chAlexa");
      if (n.alexa_target === "all") name += " " + f("allEchos");
      else if (n.alexa_target) name += " " + echoName(n.alexa_target);
      if (n.alexa_volume != null) name += " " + n.alexa_volume + "%";
      parts.push(name);
    }
    if (n.channels.indexOf("tablet") !== -1) parts.push(f("chTablet"));
    return parts.length ? parts.join(" · ") : f("notifyNone");
  }

  // Normale / Importante (the default) / Critico.
  function soundSelect(value, onChange) {
    var options = [["normal", soundName("normal")], ["important", soundName("important")], ["critical", soundName("critical")]];
    return selectInput(options, value || "important", onChange);
  }

  function soundName(level) {
    return I.f({ normal: "soundNormal", important: "soundImportant", critical: "soundCritical" }[level] || "soundImportant");
  }

  function echoName(entityId) {
    var list = (state.notifyServices && state.notifyServices.alexa) || [];
    var found = list.filter(function (s) { return s.entity_id === entityId; })[0];
    if (found) return found.name;
    var bare = String(entityId).split(".").pop().replace(/_/g, " ");
    return bare.charAt(0).toUpperCase() + bare.slice(1);
  }

  // Persons' settings and the Echo list, once, for the form (guests never open it).
  function ensureNotifyData() {
    if (state.notifyData && state.notifyServices) return Promise.resolve();
    return request({ op: "notify_get" }).then(function (data) {
      state.notifyData = data;
      loadNotifyOptions(data);
    }).catch(function () { /* no settings to read: the form still works */ });
  }

  function chosenEventPersons() {
    return Array.prototype.map.call(document.querySelectorAll("#event-persons input[type='checkbox']"), function (input, i) {
      return input.checked ? personList()[i].id : null;
    }).filter(function (id) { return id; });
  }

  function closeForm() { $("event-overlay").hidden = true; state.editing = null; }

  function addOneHour(hhmm) {
    var parts = hhmm.split(":");
    var total = (parseInt(parts[0], 10) * 60 + parseInt(parts[1], 10) + 60) % (24 * 60);
    return pad(Math.floor(total / 60)) + ":" + pad(total % 60);
  }

  // Guests (the grandparents' phones) see only appointments with their persons: an appointment
  // with no person is the whole family's, and they would not see it.
  function guestsActive() {
    return !!(state.share && (state.share.devices || []).some(function (d) { return d.status === "active"; }));
  }

  function showNoPersonWarning() {
    $("no-person-text").textContent = I.f("noPersonWarning");
    $("no-person-choose").textContent = I.f("noPersonChoose");
    $("no-person-save").textContent = I.f("noPersonSave");
    $("no-person-warning").hidden = false;
    $("no-person-warning").scrollIntoView({ block: "nearest" });
  }

  function submitForm(event) {
    event.preventDefault();
    var form = event.target;
    if (form.querySelector("[aria-invalid='true']")) {
      showFormError(I.f("shiftBadTime"));
      return;
    }
    var summary = form.elements.summary.value.trim();
    var category = form.elements.category.value;
    if (!summary || !category) {
      showFormError(t("required"));
      return;
    }
    var day = parseDate(form.elements.date.value);
    if (!day) {
      showFormError(I.f("badDate"));
      return;
    }
    if (!dayAllowed(day)) {
      showFormError(I.f("errDateRange"));
      return;
    }
    var allDay = form.elements.all_day.checked;
    var data = { summary: summary, category: category, persons: chosenEventPersons() };
    // With "Tutti" on chosen dates the dates come from the rows (below), not from the date and times.
    var perDate = chosenEditAll();
    if (perDate) {
      // The rows are sent as the dates.
    } else if (allDay) {
      data.start = day;
      data.end = ymd(addDays(parseLocalDay(day), 1));
    } else {
      var start = parseTime(form.elements.start_time.value);
      if (!start) {
        showFormError(I.f("shiftBadTime"));
        return;
      }
      var end = form.elements.end_time.value.trim() ? parseTime(form.elements.end_time.value) : addOneHour(start);
      if (!end) {
        showFormError(I.f("shiftBadTime"));
        return;
      }
      data.start = day + " " + start + ":00";
      data.end = day + " " + end + ":00";
    }
    var reminders = parseOffsets(form.elements.reminders.value);
    if (reminders === false) {
      showFormError(I.f("badReminders"));
      return;
    }
    if (reminders !== null) data.reminder_offsets = reminders;
    var n = state.eventNotify;
    if (n && n.touched) {
      var alexa = n.channels.indexOf("alexa") !== -1;
      data.channels = n.channels.slice();
      data.alexa_target = alexa && n.alexa_target ? n.alexa_target : null;
      data.alexa_volume = alexa ? n.alexa_volume : null;
      data.phone_sound = n.channels.indexOf("phone") !== -1 ? n.phone_sound || "important" : null;
    }
    var rule = buildRepeatRule();
    if (rule === null) {
      showFormError(I.f("repeatBadUntil"));
      return;
    }
    if ($("event-private").checked) data.private = true;
    else if (state.editing && state.editing.ev.private) data.private = false;
    if (!state.editing && !data.persons.length && guestsActive() && !state.noPersonOk) {
      showNoPersonWarning();
      return;
    }
    if (state.editing) {
      if (state.editing.ev.version) data.version = state.editing.ev.version;
      if (repeatTouched) data.rrule = rule;
      var scope = changeScope();
      if ((state.editing.ev.rrule || state.editing.ev.chosen) && scope) data.recurrence_range = scope;
      if (perDate) {
        var listedEdit = chosenPayload();
        if (!listedEdit) return;
        data.dates = listedEdit;
        delete data.start;
        delete data.end;
      }
    } else if (rule) {
      data.rrule = rule;
    } else if ($("repeat-kind").value === "chosen") {
      var listed = chosenPayload();
      if (!listed) return;
      data.dates = listed;
    }
    var editing = state.editing;
    var call;
    if (editing) {
      data.uid = editing.ev.record_id;
      delete data.category;
      call = { op: "service", service: "update_event", data: data };
    } else {
      call = { op: "service", service: "add_event", data: data };
    }
    request(call).then(function () {
      closeForm();
      refreshEvents();
    }).catch(function (err) {
      showFormError(t("saveError") + errorText(err));
      // Changed by someone else meanwhile: what is on screen is read again (nothing was written).
      if (err && err.code === "event_changed") refreshEvents();
    });
  }

  // "30, 10" -> [30, 10]; empty -> null (the family's own reminders); bad text -> false.
  function parseOffsets(text) {
    var clean = String(text || "").trim();
    if (!clean) return null;
    var parts = clean.split(/[,;\s]+/).filter(function (p) { return p !== ""; });
    var out = [];
    for (var i = 0; i < parts.length; i++) {
      if (!/^\d{1,4}$/.test(parts[i])) return false;
      out.push(parseInt(parts[i], 10));
    }
    return out;
  }

  function parseLocalDay(day) {
    var p = day.split("-");
    return new Date(parseInt(p[0], 10), parseInt(p[1], 10) - 1, parseInt(p[2], 10));
  }

  // ---- the event card: tap an event to see it; change or delete it from here --------------

  function canChangeEvent(item) {
    if (!state.me || item.ev.external || item.ev.shift_id) return false;
    if (state.me.role === "adult") return true;
    if (state.me.role === "child") return (item.ev.person_ids || []).indexOf(state.me.person_id) !== -1;
    // An invited guest: only its own appointments, and only with "may change its own".
    if (state.me.role === "invited") {
      // What is still on the phone (not sent yet) can be changed or removed there.
      return !!(state.me.caps && (state.me.caps.edit || item.ev.queued) && item.ev.mine);
    }
    return false;
  }

  function cardWhen(ev) {
    var day = dayKey(ev.start);
    var text = showDate(day);
    if (isAllDay(ev.start)) {
      var last = lastDayOf(ev);
      if (last === day) return text + " · " + I.f("allDayLabel");
      // Several days: "26/10 – 30/10/2026 · 5 giorni".
      return day.split("-").slice(1).reverse().join(dateSeparator()) + " – " + showDate(last) + " · "
        + I.f("daysCount").replace("{n}", String(daysOf(ev).length));
    }
    var end = ev.end ? timeOf(ev.end) : "";
    return text + " · " + timeOf(ev.start) + (end ? " – " + end : "");
  }

  function openCard(item) {
    toggleMenu(false);
    state.cardItem = item;
    var ev = item.ev;
    var box = $("card-body");
    box.textContent = "";
    box.appendChild(el("h2", { class: "card-title" }, shownTitle(ev)));
    if (ev.waste_label && ev.waste_label !== ev.summary) {
      box.appendChild(el("p", { class: "hint card-raw" }, ev.summary));
    }
    box.appendChild(el("p", { class: "hint" }, (ev.calendar || "") + " · " + cardWhen(ev)));
    if (ev.location) box.appendChild(el("p", {}, ev.location));
    if (ev.description) box.appendChild(el("p", { class: "card-text" }, ev.description));
    if (ev.added_by) box.appendChild(el("p", { class: "hint added-by" }, I.f("addedBy").replace("{name}", ev.added_by)));
    if (ev.private) box.appendChild(el("p", { class: "hint card-private" }, "🔒 " + I.f("privateLabel")));
    var names = (ev.person_ids || []).map(personName);
    if (names.length) box.appendChild(el("p", {}, I.f("evPersons") + ": " + names.join(", ")));
    if (ev.notify) box.appendChild(el("p", { class: "card-notify" }, I.f("notifyOn") + ": " + notifySummary(ev.notify)));
    // Family events have reminders of their own; calendars from outside do not.
    if (ev.reminder_offsets !== undefined) {
      var reminders = ev.reminder_offsets === "default" ? I.f("cardRemindersDefault")
        : ev.reminder_offsets === "" ? I.f("cardRemindersNone")
        : ev.reminder_offsets.split(",").map(function (m) { return I.f("cardReminderMin").replace("{n}", m); }).join(", ");
      box.appendChild(el("p", { class: "hint" }, reminders));
    }
    if (ev.reminders) box.appendChild(el("p", { class: "hint card-reminders" }, "🔔 " + ev.reminders));
    if (ev.external && !ev.expense) box.appendChild(el("p", { class: "hint" }, I.f("cardExternal")));
    if (ev.rrule) box.appendChild(el("p", { class: "hint card-repeat" }, repeatSummary(ev.rrule)));
    else if (ev.chosen) box.appendChild(chosenCardLine(item));
    else if (ev.shift_id) box.appendChild(el("p", { class: "hint" }, I.f("cardShift")));
    var foot = $("card-foot");
    foot.textContent = "";
    if (ev.expense) {
      foot.appendChild(button(I.f("cardExpense"), "btn btn-primary", function () {
        $("card-overlay").hidden = true;
        window.FHExpenses.openAt(ev.expense);
      }));
    }
    if (canChangeEvent(item)) {
      foot.appendChild(button(I.f("cardEdit"), "btn btn-primary", function () {
        $("card-overlay").hidden = true;
        openForm(state.cardItem);
      }));
      foot.appendChild(button(I.f("cardDelete"), "btn", function () {
        chooseDeleteScope(ev).then(function (scope) {
          if (scope === null) return;
          var payload = { uid: ev.record_id };
          if (ev.version) payload.version = ev.version;
          if (scope) payload.recurrence_range = scope;
          request({ op: "service", service: "delete_event", data: payload }).then(function () {
            $("card-overlay").hidden = true;
            refreshEvents();
          }).catch(function (err) {
            showStatusNote(I.f("saveError") + errorText(err));
            if (err && err.code === "event_changed") {
              $("card-overlay").hidden = true;
              refreshEvents();
            }
          });
        });
      }));
    }
    foot.appendChild(button(I.f("cardClose"), "btn", function () { $("card-overlay").hidden = true; }));
    $("card-overlay").hidden = false;
  }

  function showFormError(text) {
    var box = $("event-error");
    box.textContent = text;
    box.hidden = false;
  }

  // ---- setup guide -----------------------------------------------------------
  // The configuration lives in Home Assistant. The guide edits a copy (state.draft) and saves
  // it in one command at the end. Only adults get here; the server checks it again.

  var COLORS = ["#2563EB", "#059669", "#DC2626", "#D97706", "#7C3AED", "#DB2777"];

  function fieldRow(labelText, control) {
    var label = el("label", {}, labelText + " ");
    label.appendChild(control);
    if (control.errorEl) label.appendChild(control.errorEl);
    return label;
  }

  function textInput(value, onChange, attrs) {
    var input = el("input", Object.assign({ type: "text", autocomplete: "off" }, attrs || {}));
    input.value = value == null ? "" : String(value);
    input.addEventListener("input", function () { onChange(input.value); });
    return input;
  }

  function selectInput(options, value, onChange, attrs) {
    var select = el("select", attrs || {});
    options.forEach(function (opt) {
      select.appendChild(el("option", { value: opt[0] }, opt[1]));
    });
    select.value = value;
    select.addEventListener("change", function () { onChange(select.value); });
    return select;
  }

  function colorInput(value, onChange) {
    var input = el("input", { type: "color" });
    input.value = value || "#2563EB";
    input.addEventListener("input", function () { onChange(input.value); });
    return input;
  }

  function button(text, cls, onClick) {
    var b = el("button", { type: "button", class: cls }, text);
    b.addEventListener("click", onClick);
    return b;
  }

  function roleOptions() {
    var f = I.f;
    return [["adult", f("roleAdult")], ["child", f("roleChild")], ["guest", f("roleGuest")]];
  }

  // The family's language is saved as soon as it is chosen (not at the last step), so the panel,
  // the family's notifications and the guests' web app always speak the same one. Only the
  // language is written: the rest is what Home Assistant has, not the guide's unsaved draft.
  // Before the first save there is no family yet: the language is a preview until "Salva".
  // "auto" is "Come Home Assistant": the page keeps the language it has, which the add-on's
  // settings message sets for this user, so the page never asks for the code "auto" itself.
  function saveLanguageNow(language) {
    if (!state.draftConfigured) return;
    request({ op: "config_get" }).then(function (config) {
      if (!config.configured) return null;
      var saved = {
        family: Object.assign({}, config.family, { language: language }),
        screen: config.screen,
        persons: config.persons,
        categories: config.categories,
        reminders: config.reminders,
        sources: sourcesForSave(config.sources || {})
      };
      return request({ op: "config_save", config: saved }).then(function () {
        state.savedLanguage = language === "auto" ? I.lang : language;  // leaving the guide keeps it
      });
    }).catch(function () { /* not saved now: it is saved with the guide's "Salva" */ });
  }

  function buildFamilyFields(box) {
    var f = I.f, fam = state.draft.family;
    box.appendChild(fieldRow(f("familyName"), textInput(fam.family_name, function (v) { fam.family_name = v; }, { maxlength: 60, required: true })));
    box.appendChild(fieldRow(f("language"), selectInput([["auto", f("languageAuto")], ["it", "Italiano"], ["de", "Deutsch"], ["en", "English"]], fam.language, function (v) {
      fam.language = v;
      // "Come Home Assistant" is drawn by the settings message from the server, for this user.
      if (v !== "auto") setLanguage(v);
      saveLanguageNow(v);
    })));
    box.appendChild(fieldRow(f("weekday"), selectInput([["monday", f("monday")], ["sunday", f("sunday")]], fam.first_weekday, function (v) { fam.first_weekday = v; })));
    box.appendChild(fieldRow(f("timeFormat"), selectInput([["24h", f("h24")], ["12h", f("h12")]], fam.time_format, function (v) { fam.time_format = v; })));
    box.appendChild(fieldRow(f("country"), textInput(fam.country, function (v) { fam.country = v; })));
    box.appendChild(fieldRow(f("region"), textInput(fam.region, function (v) { fam.region = v; })));
    buildExpenseFields(box);
  }

  // The address for the letters, and "Spese di casa" on or off. They are kept with the expenses,
  // not with the family: saved right after it. An integration without the module: nothing shown.
  function buildExpenseFields(box) {
    var mine = el("div", { id: "wizard-expenses" }), draft = state.draft, word = window.FHExpenses.word;
    box.appendChild(mine);
    function paint() {
      if (state.draft !== draft || !draft.expenses) return;
      var address = el("textarea", { rows: "3", maxlength: "300", id: "wizard-address" });
      address.value = draft.expenses.address;
      address.addEventListener("input", function () { draft.expenses.address = address.value; draft.expenses.changed = true; });
      mine.appendChild(fieldRow(word("sAddress"), address));
      mine.appendChild(el("p", { class: "hint" }, word("sAddressHint")));
      var row = switchRow(word("title"), draft.expenses.enabled, function (on) { draft.expenses.enabled = on; draft.expenses.changed = true; });
      row.querySelector("input").id = "wizard-expenses-on";
      mine.appendChild(row);
      mine.appendChild(el("p", { class: "hint" }, word("sOnHint")));
    }
    if (draft.expenses) { paint(); return; }
    request({ op: "expenses", "do": "state", data: {} }).then(function (found) {
      draft.expenses = { address: found.settings.address || "", enabled: !!found.settings.enabled, changed: false };
      paint();
    }).catch(function () { /* before the first save, or an older integration */ });
  }

  // Saving the family starts the integration again: tried until it is there.
  function saveExpenseFields(draft) {
    var wanted = draft.expenses, tries = 0;
    if (!wanted || !wanted.changed) return Promise.resolve();
    function same(found) { return found.settings.enabled === wanted.enabled && found.settings.address === wanted.address.trim(); }
    function write() {
      tries += 1;
      return pause(tries === 1 ? 300 : 1000).then(function () {
        return request({ op: "expenses", "do": "settings", data: { address: wanted.address, enabled: wanted.enabled } });
      }).then(function () { return pause(700); }).then(function () {
        return request({ op: "expenses", "do": "state", data: {} });
      }).then(function (found) { if (!same(found)) throw new Error("expenses"); })
        .catch(function (err) { if (tries >= 8) throw err; return write(); });
    }
    return write().then(refreshCalendars);
  }

  function buildPersonFields(box) {
    var f = I.f;
    var list = state.draft.persons;
    list.forEach(function (person, index) {
      var card = el("fieldset", { class: "card" });
      card.appendChild(el("legend", {}, person.name || "#" + (index + 1)));
      card.appendChild(fieldRow(f("personName"), textInput(person.name, function (v) { person.name = v; }, { maxlength: 60 })));
      card.appendChild(fieldRow(f("color"), colorInput(person.color, function (v) { person.color = v; })));
      card.appendChild(fieldRow(f("role"), selectInput(roleOptions(), person.role, function (v) { person.role = v; })));
      card.appendChild(fieldRow(f("haUser"), userSelect(person.ha_user_id, function (v) { person.ha_user_id = v; })));
      card.appendChild(fieldRow(f("phone"), phoneSelect(person.phone_notify, function (v) { person.phone_notify = v; })));
      card.appendChild(fieldRow(f("alexa"), echoSelect(person.alexa_notify, function (v) { person.alexa_notify = v; })));
      card.appendChild(button(f("remove"), "btn", function () {
        list.splice(index, 1);
        renderWizard();
      }));
      box.appendChild(card);
    });
    box.appendChild(el("p", { class: "hint" }, f("personsHint")));
    box.appendChild(button(f("add"), "btn", function () {
      list.push({ name: "", color: COLORS[list.length % COLORS.length], role: "adult", ha_user_id: "", phone_notify: "", alexa_notify: "" });
      renderWizard();
    }));
  }

  function buildCategoryFields(box) {
    var f = I.f;
    var list = state.draft.categories;
    list.forEach(function (cat, index) {
      var card = el("fieldset", { class: "card" });
      card.appendChild(fieldRow(f("calendarName"), textInput(cat.name, function (v) { cat.name = v; }, { maxlength: 60 })));
      card.appendChild(fieldRow(f("color"), colorInput(cat.color, function (v) { cat.color = v; })));
      card.appendChild(button(f("remove"), "btn", function () {
        list.splice(index, 1);
        renderWizard();
      }));
      box.appendChild(card);
    });
    box.appendChild(el("p", { class: "hint" }, f("categoriesHint")));
    box.appendChild(button(f("add"), "btn", function () {
      list.push({ name: "", color: COLORS[list.length % COLORS.length] });
      renderWizard();
    }));
  }

  function buildReminderFields(box) {
    var f = I.f, rem = state.draft.reminders;
    box.appendChild(fieldRow(f("offsets"), textInput((rem.offsets || []).join(", "), function (v) {
      rem.offsets = v.split(/[,\s]+/).filter(Boolean).map(Number);
    })));
    var channels = el("fieldset", { class: "card" });
    channels.appendChild(el("legend", {}, f("channels")));
    channels.appendChild(el("p", { class: "hint" }, f("channelsHint")));
    [["phone", f("chPhone")], ["speaker", f("chSpeaker")], ["tablet", f("chTablet")], ["popup", f("chPopup")]]
      .forEach(function (ch) {
        channels.appendChild(switchRow(ch[1], (rem.channels || []).indexOf(ch[0]) !== -1, function (on) {
          var rest = (rem.channels || []).filter(function (c) { return c !== ch[0]; });
          rem.channels = on ? rest.concat([ch[0]]) : rest;
        }));
      });
    box.appendChild(channels);
    box.appendChild(fieldRow(f("quietStart"), timeInput(rem.quiet_start, f("quietStart"), function (v) { rem.quiet_start = v; })));
    box.appendChild(fieldRow(f("quietEnd"), timeInput(rem.quiet_end, f("quietEnd"), function (v) { rem.quiet_end = v; })));
    box.appendChild(fieldRow(f("snooze"), segmented(snoozeChoices(rem.snooze_minutes),
      String(rem.snooze_minutes), function (v) { rem.snooze_minutes = Number(v); })));
    box.appendChild(fieldRow(f("morning"), timeInput(rem.morning_summary, f("morning"), function (v) { rem.morning_summary = v || null; })));
    box.appendChild(fieldRow(f("evening"), timeInput(rem.evening_summary, f("evening"), function (v) { rem.evening_summary = v || null; })));
    box.appendChild(fieldRow(f("allDay"), timeInput(rem.all_day_reminder, f("allDay"), function (v) { rem.all_day_reminder = v || null; })));
  }

  function buildScreenFields(box) {
    var f = I.f, screen = state.draft.screen;
    box.appendChild(fieldRow(f("theme"), selectInput([["auto", f("themeAuto")], ["light", f("themeLight")], ["dark", f("themeDark")]], screen.theme, function (v) {
      screen.theme = v;
      applyTheme(v);  // a preview: it goes back if the guide is left without saving
    })));
    box.appendChild(el("p", { class: "hint" }, f("themeHelp")));
    box.appendChild(switchRow(f("weekFromToday"), screen.week_from_today !== false, function (on) { screen.week_from_today = on; }));
    box.appendChild(el("p", { class: "hint" }, f("weekFromTodayHint")));
  }

  // Step 7, "Turni e foto turni": who works shifts, with which shifts, and whether they are read
  // from a photo. Kept with the draft and saved after it: a person just added has no id before.
  function buildTurnFields(box) {
    var f = I.f, draft = state.draft;
    if (!draft.turns) {
      box.appendChild(el("p", { class: "hint" }, f("loading")));
      Promise.all([
        request({ op: "shifts" }).catch(function () { return {}; }),
        request({ op: "shift_photo_state" }).catch(function () { return {}; })
      ]).then(function (both) {
        draft.turns = { who: "", saved: both[0].shifts || {}, names: both[1].persons || {}, rows: [] };
        if (state.draft === draft && state.wizardStep === 6) renderWizard();
      });
      return;
    }
    var turns = draft.turns;
    var people = draft.persons.filter(function (p) { return p.name; });
    turns.rows = turns.rows.filter(function (r) { return people.indexOf(r.person) !== -1; });
    var row = turns.rows.filter(function (r) { return r.open; })[0];
    var options = [["", f("turnsNobody")]].concat(people.map(function (p, i) { return [String(i), p.name]; }));
    box.appendChild(fieldRow(f("turnsWho"), selectInput(options, row ? String(people.indexOf(row.person)) : "", function (v) {
      turns.rows.forEach(function (r) { r.open = false; });
      if (v !== "") turnRow(turns, people[Number(v)]).open = true;
      renderWizard();
    }, { id: "turns-who" })));
    if (!row) return;
    var cats = draft.categories.filter(function (c) { return c.name; }).map(function (c) { return [c.id || "new:" + c.name, c.name]; });
    box.appendChild(el("h3", {}, f("turnsTypes")));
    var list = el("div", { id: "turns-models" });
    box.appendChild(list);
    drawShiftRows(list, row.models, cats, renderWizard);
    if (!row.models.length) {
      list.appendChild(button(f("turnsExamples"), "btn", function () {
        [["turnsMorning", "06:00", "14:00"], ["turnsAfternoon", "14:00", "22:00"], ["turnsNight", "22:00", "06:00"]].forEach(function (s) {
          row.models.push({ id: "", name: f(s[0]), start: s[1], end: s[2], category: cats.length ? cats[0][0] : "" });
        });
        renderWizard();
      }));
    }
    box.appendChild(el("h3", {}, f("turnsHow")));
    var how = segmented([["photo", f("turnsPhoto")], ["hand", f("turnsHand")]], row.way, function (v) {
      row.way = v;
      renderWizard();
      if (v === "photo") offerAi();
    });
    how.id = "turns-how";
    box.appendChild(how);
    if (row.way === "photo") {
      box.appendChild(fieldRow(f("photoName"), textInput(row.name, function (v) { row.name = v; }, { id: "turns-name", maxlength: 60 })));
      box.appendChild(el("p", { class: "hint" }, f("turnsPhotoHint")));
      box.appendChild(button(f("aiOpen"), "btn", openAiGuide));
    } else if (row.way === "hand") {
      box.appendChild(el("p", { class: "hint" }, f("turnsHandHint")));
    }
  }

  function turnRow(turns, person) {
    var found = turns.rows.filter(function (r) { return r.person === person; })[0];
    if (!found) {
      var name = ((turns.names[person.id] || {}).name) || "";
      found = { person: person, models: (turns.saved[person.id] || []).map(function (m) { return Object.assign({}, m); }),
        way: name ? "photo" : "", name: name };
      turns.rows.push(found);
    }
    return found;
  }

  // "Sì, leggi i turni da una foto" with no AI to read them: the steps to get one, at once.
  function offerAi() {
    request({ op: "shift_photo_state" }).then(function (data) {
      var used = data.entity ? aiIds(data).indexOf(data.entity) !== -1 : !!data.default;
      if (!used) openAiGuide();
    }).catch(function () { openAiGuide(); });
  }

  function pause(ms) { return new Promise(function (done) { window.setTimeout(done, ms); }); }

  // After the family is saved: the new people and calendars now have their ids.
  function saveTurns(draft, known) {
    var rows = ((draft.turns || {}).rows || []).filter(function (r) { return r.models.length || r.way === "photo"; });
    if (!rows.length) return Promise.resolve();
    return request({ op: "config_get" }).then(function (config) {
      return rows.reduce(function (before, row) {
        return before.then(function () { return saveTurnRow(row, config, known); });
      }, Promise.resolve());
    });
  }

  function saveTurnRow(row, config, known) {
    var id = row.person.id || (config.persons.filter(function (p) {
      return p.name === row.person.name.trim() && known.indexOf(p.id) === -1;
    })[0] || {}).id;
    if (!id) return Promise.reject(new Error("person"));
    var models = row.models.filter(function (m) { return m.name; }).map(function (m) {
      var fresh = config.categories.filter(function (c) { return "new:" + c.name === m.category; })[0];
      return fresh ? Object.assign({}, m, { category: fresh.id }) : m;
    });
    var payload = { op: "shifts_save", person: id, shifts: models };
    var saved = !models.length && !row.models.length ? Promise.resolve() : request(payload).then(function (reply) {
      if (reply.confirm === undefined) return null;
      return askFutureUpdate(reply.confirm).then(function (answer) {
        return answer === "cancel" ? null : request(Object.assign({ apply_future: answer === "yes" }, payload));
      });
    });
    var name = row.name.trim();
    if (row.way !== "photo" || !name) return saved;
    // Saving the family starts the integration again: the name is written until it is there.
    var tries = 0;
    function write() {
      tries += 1;
      return pause(tries === 1 ? 300 : 1000).then(function () {
        return request({ op: "shift_photo_save", person: id, name: name });
      }).then(function () { return pause(700); }).then(function () {
        return request({ op: "shift_photo_state", person: id });
      }).then(function (data) {
        if (((data.persons || {})[id] || {}).name !== name) throw new Error("photo");
      }).catch(function (err) { if (tries >= 8) throw err; return write(); });
    }
    return saved.then(write);
  }

  function openWizard(step) {
    state.wizardStep = step;
    if (state.draft) {
      showWizard();
      return;
    }
    Promise.all([request({ op: "config_get" }), request({ op: "notify_get" })]).then(function (both) {
      var config = both[0];
      loadNotifyOptions(both[1]);
      state.draft = {
        family: Object.assign({}, config.family),
        screen: Object.assign({}, config.screen),
        persons: config.persons.map(function (p) { return Object.assign({}, p); }),
        categories: config.categories.map(function (c) { return Object.assign({}, c); }),
        reminders: Object.assign({}, config.reminders),
        sources: {
          todo: (config.sources.todo || []).slice(),
          calendars: (config.sources.calendars || []).slice(),
          weather: (config.sources.weather || []).slice(),
          calendar_styles: Object.assign({}, config.sources.calendar_styles || {})
        }
      };
      // What is saved: leaving without saving goes back to it (the theme is previewed live).
      state.savedTheme = config.screen.theme || "auto";
      state.savedLanguage = (config.family.language && config.family.language !== "auto") ? config.family.language : I.lang;
      state.draftConfigured = !!config.configured;
      state.draftDirty = false;
      showWizard();
    }).catch(function (err) {
      showStatusNote(I.f("loadError") + " " + errorText(err));
    });
  }

  // Messages about an action (saved, applied, failed to load). They have their own line, so
  // the week's "no events" note does not overwrite them.
  function showStatusNote(text) {
    var note = $("status-note");
    note.textContent = text;
    note.hidden = false;
    window.clearTimeout(state.statusTimer);
    state.statusTimer = window.setTimeout(function () { note.hidden = true; }, 6000);
  }

  function showWizard() {
    $("wizard-overlay").hidden = false;
    renderWizard();
  }

  function closeWizard() {
    $("wizard-overlay").hidden = true;
    $("wizard-leave").hidden = true;
    state.draft = null;
  }

  // Leaving the guide (the X, Esc, or a tap outside the window) never saves. Changes not yet
  // saved are asked about first; "Esci" throws them away and puts the saved theme back.
  // A change is something the family did in the guide (a typed, chosen or clicked control inside it).
  // Drawing the steps does not count, and nor do the guide's own buttons outside the body.
  function hasUnsavedChanges() {
    return !!state.draft && !!state.draftDirty;
  }

  function markDraftChanged() {
    state.draftDirty = true;
  }

  function requestClose() {
    if (!hasUnsavedChanges()) {
      closeWizard();
      return;
    }
    $("wizard-leave").hidden = false;
    $("wizard-leave-stay").focus();
  }

  function discardAndClose() {
    applyTheme(state.savedTheme);
    setLanguage(state.savedLanguage);
    closeWizard();
  }

  function renderWizard() {
    var index = state.wizardStep;
    var steps = I.steps;
    var last = index === I.stepCount - 1;
    $("wizard-progress").textContent = t("stepOf").replace("{n}", String(index + 1));
    $("wizard-title").textContent = steps[index][0];
    $("wizard-text").textContent = steps[index][1];
    $("wizard-example").textContent = index === 4 ? I.f("sourcesHint") : steps[index][2];
    var body = $("wizard-body");
    body.textContent = "";
    if (index === 0) buildFamilyFields(body);
    if (index === 1) buildPersonFields(body);
    if (index === 2) buildCategoryFields(body);
    if (index === 3) buildReminderFields(body);
    if (index === 4) buildSourceFields(body);
    if (index === 5) buildScreenFields(body);
    if (index === 6) buildTurnFields(body);
    $("wizard-error").hidden = true;
    $("wizard-back").hidden = index === 0;
    $("wizard-back").textContent = I.f("back");
    $("wizard-next").textContent = last ? I.f("save") : t("next");
    $("wizard-skip").textContent = t("skip");
    window.FHManual.refresh();
    $("wizard-next").focus();
    // A new step starts from the top: the guide's body keeps its scroll between steps otherwise.
    // The buttons stay where they are (at the foot, always reachable).
    $("wizard-overlay").querySelector(".dialog-body").scrollTop = 0;
  }

  function draftForSave() {
    return {
      family: state.draft.family,
      screen: state.draft.screen,
      persons: state.draft.persons,
      categories: state.draft.categories.filter(function (c) { return c.name; }),
      reminders: state.draft.reminders,
      sources: sourcesForSave(state.draft.sources)
    };
  }

  function sourcesForSave(sources) {
    var chosen = sources.calendars || [];
    var styles = {};
    Object.keys(sources.calendar_styles || {}).forEach(function (id) {
      if (chosen.indexOf(id) !== -1) styles[id] = sources.calendar_styles[id];
    });
    return Object.assign({}, sources, { calendar_styles: styles });
  }

  function saveWizard() {
    var draft = state.draft;
    var theme = draft.screen.theme;
    var known = draft.persons.map(function (p) { return p.id; }).filter(Boolean);
    request({ op: "config_save", config: draftForSave() }).then(function () {
      applyTheme(theme);
      closeWizard();
      showStatusNote(I.f("saved"));
      saveTurns(draft, known).catch(function (err) {
        showStatusNote(I.f("turnsNotSaved") + errorText(err));
      }).then(function () { return saveExpenseFields(draft); }).catch(function (err) {
        showStatusNote(I.f("saveError") + errorText(err));
      });
      // The add-on subscribes to the new calendars a moment after the save.
      window.setTimeout(refreshCalendars, 2500);
    }).catch(function (err) {
      var box = $("wizard-error");
      box.textContent = I.f("saveError") + errorText(err);
      if (err && err.message && err.message !== err.code) {
        box.appendChild(el("span", { class: "error-detail" }, err.message));
      }
      box.hidden = false;
    });
  }

  function renderWizardStep(index) {
    state.wizardStep = index;
    renderWizard();
  }

  function nextWizardStep() {
    if ($("wizard-body").querySelector("[aria-invalid='true']")) {
      $("wizard-error").textContent = I.f("shiftBadTime");
      $("wizard-error").hidden = false;
      return;
    }
    if (state.wizardStep >= I.stepCount - 1) {
      saveWizard();
    } else {
      renderWizardStep(state.wizardStep + 1);
    }
  }

  function skipWizard() {
    // "Salta": this step is left as it is. Skipping the last step closes the guide unsaved.
    if (state.wizardStep >= I.stepCount - 1) {
      requestClose();
    } else {
      renderWizardStep(state.wizardStep + 1);
    }
  }

  // ---- sharing: invites for the grandparents (adults only) ---------------------------
  // The integration keeps invites, devices and appointments waiting for approval; this page
  // only shows them and sends the adult's choices. The invite link is shown once, when made.

  function shareCategories() {
    return (state.calendars || []).filter(function (c) { return !c.external && c.category_id; })
      .map(function (c) { return { id: c.category_id, name: c.name }; });
  }

  function categoryName(id) {
    var found = shareCategories().filter(function (c) { return c.id === id; })[0];
    return found ? labelOf(found.name, id) : id;
  }

  function shortDateTime(iso) {
    if (!iso) return "—";
    var d = new Date(iso);
    if (isNaN(d.getTime())) return "—";
    return d.toLocaleDateString(I.lang, { day: "2-digit", month: "2-digit", year: "numeric" }) + " " +
      d.toLocaleTimeString(I.lang, { hour: "2-digit", minute: "2-digit", hour12: state.timeFormat === "12h" });
  }

  // ---- a tapped notification: open what it is about ----------------------------------
  // The notification opens Family Hub's page in Home Assistant with ?fh_open=<kind>.<id>[.<day>].
  // This page is in Home Assistant's own frame, on the same address, so it reads that from the
  // top window (or from its own address, when opened by itself); then it takes it away.

  function readOpenRequest() {
    var search = "";
    try { search = window.top.location.search || ""; } catch (e) { search = ""; }
    if (search.indexOf("fh_open=") === -1) search = window.location.search || "";
    var m = /[?&]fh_open=(device|pending|event|expense|letter|load)\.([0-9a-f]{32})(?:\.(\d{4}-\d{2}-\d{2}))?/.exec(search);
    return m ? { kind: m[1], id: m[2], day: m[3] || "" } : null;
  }

  function forgetOpenRequest() {
    [window.top, window].forEach(function (win) {
      try {
        var url = new URL(win.location.href);
        if (!url.searchParams.has("fh_open")) return;
        url.searchParams.delete("fh_open");
        win.history.replaceState(win.history.state, "", url.pathname + url.search + url.hash);
      } catch (e) { /* another address: nothing to take away */ }
    });
  }

  function handleOpenRequest() {
    var open = state.openRequest;
    if (!open || state.openHandled) return;
    state.openHandled = true;
    forgetOpenRequest();
    if (open.kind === "event") {
      openEventFromNotification(open.id, open.day);
      return;
    }
    if (/^(expense|letter|load)$/.test(open.kind)) {
      if (!$("menu-expenses").hidden) window.FHExpenses.openAt(open.id, open.kind);
      return;
    }
    if (state.role !== "adult") return;
    state.highlight = open.id;
    request({ op: "share_get" }).then(function (data) {
      state.share = data;
      renderApprovalBanner();
      if (open.kind === "device") {
        state.shareTab = "devices";
        openShare();
      } else {
        openApprovals();
      }
    }).catch(function () { /* the notice and the menu stay */ });
  }

  // A reminder: the day of the event, and its card open.
  function openEventFromNotification(uid, day) {
    var parts = day.split("-").map(Number);
    var date = new Date(parts[0], parts[1] - 1, parts[2]);
    if (state.mode === "phone") {
      var today = new Date();
      state.dayOffset = Math.round((date - new Date(today.getFullYear(), today.getMonth(), today.getDate())) / 86400000);
    } else {
      state.weekStart = viewStart(date);
    }
    refreshEvents();
    var next = addDays(date, 1);
    request({ op: "events", start: ymd(date) + " 00:00:00", end: ymd(next) + " 00:00:00" }).then(function (events) {
      Object.keys(events).forEach(function (entityId) {
        (events[entityId] || []).forEach(function (ev) {
          if (ev.record_id !== uid) return;
          var cal = (state.calendars || []).filter(function (c) { return c.entity_id === entityId; })[0] || {};
          var color = cal.color || "#64748B";
          openCard({ ev: ev, color: color, colors: [color], type: "" });
        });
      });
    }).catch(function () { /* the day is shown anyway */ });
  }

  function refreshGuestSummary() {
    if (state.role !== "adult") { $("approval-banner").hidden = true; return; }
    request({ op: "share_get" }).then(function (data) {
      state.share = data;
      renderApprovalBanner();
      if (!$("share-overlay").hidden) renderShare();
      if (!$("approvals-overlay").hidden) renderApprovals();
      openWhatWaits(data);
    }).catch(function () { $("approval-banner").hidden = true; });
  }

  // Opened from a notification on an adult's phone (a phone waits, or an appointment to approve):
  // the page opens it by itself, once, as it loads.
  state.openRequest = readOpenRequest();

  function openWhatWaits(data) {
    if (state.attentionShown || state.openRequest) return;
    state.attentionShown = true;
    if (data.attention === "devices") {
      state.shareTab = "devices";
      openShare();
    } else if (data.attention === "approvals") {
      openApprovals();
    }
  }

  function renderApprovalBanner() {
    var count = state.share && state.role === "adult" ? state.share.pending.length : 0;
    var banner = $("approval-banner");
    banner.hidden = count === 0;
    banner.textContent = count === 1 ? I.f("shareApproveOne") : I.f("shareApproveMany").replace("{n}", String(count));
    if (count === 0 && !$("approvals-overlay").hidden) $("approvals-overlay").hidden = true;
  }

  function openShare() {
    state.shareTab = state.shareTab || "invites";
    $("share-error").hidden = true;
    $("share-overlay").hidden = false;
    $("share-body").textContent = "";
    // The family's lists, which an adult may give a guest (asked each time: the guide may change).
    var lists = request({ op: "todo_lists" }).then(function (found) { state.shareLists = found || []; })
      .catch(function () { state.shareLists = []; });
    Promise.all([request({ op: "share_get" }), lists]).then(function (answers) {
      state.share = answers[0];
      renderShare();
      renderApprovalBanner();
    }).catch(showShareError);
  }

  function closeShare() {
    $("share-overlay").hidden = true;
    state.newLink = null;
  }

  function showShareError(err) {
    $("share-error").textContent = errorText(err);
    $("share-error").hidden = false;
  }

  function shareCall(payload) {
    $("share-error").hidden = true;
    return request(payload).then(function (data) {
      if (data && data.invites) state.share = data;
      renderShare();
      renderApprovalBanner();
      return data;
    }).catch(function (err) { showShareError(err); throw err; });
  }

  function renderShare() {
    var data = state.share;
    if (!data) return;
    ["invites", "devices"].forEach(function (tab) {
      $("share-tab-" + tab).setAttribute("aria-selected", state.shareTab === tab ? "true" : "false");
    });
    var body = $("share-body");
    body.textContent = "";
    if (state.shareTab === "invites") renderInvites(body, data);
    else renderDevices(body, data);
  }

  // 0.10: ready-made choices. Only a starting point: every field below stays editable. The
  // integration checks everything again (and answers 403 to whatever is off).
  var GUEST_FEATURES = ["calendar", "reminders", "lists", "waste", "weather"];
  var GUEST_TEMPLATES = {
    grandparents: { mode: "simple", permission: "add", approval: "approve", notify: true,
      has_shifts: true, family_events: false, features: { calendar: true, reminders: true },
      categories: ["famiglia", "scuola"], school: true },
    babysitter: { mode: "simple", permission: "view", approval: "approve", notify: false,
      has_shifts: false, family_events: false, features: { calendar: true },
      categories: ["famiglia", "scuola"], school: true },
    relative: { mode: "full", permission: "edit_own", approval: "direct", notify: true,
      has_shifts: false, family_events: false,
      features: { calendar: true, reminders: true, waste: true, weather: true },
      categories: ["famiglia"] },
    adult: { mode: "full", permission: "edit_own", approval: "direct", notify: true,
      has_shifts: false, family_events: true, expenses: "edit",
      features: { calendar: true, reminders: true, waste: true, weather: true },
      categories: ["famiglia"] },
    custom: { mode: "simple", permission: "view", approval: "approve", notify: false,
      has_shifts: false, family_events: false, features: { calendar: true }, categories: [] }
  };
  var TEMPLATE_KEYS = { grandparents: "shareTplGrandparents", babysitter: "shareTplBabysitter",
    relative: "shareTplRelative", adult: "shareTplAdult", custom: "shareTplCustom" };

  function shareExternals() {
    return (state.calendars || []).filter(function (c) { return c.external && c.type !== "rifiuti" && !isExpenses(c); });
  }

  function guestFeatures(on) {
    var result = {};
    GUEST_FEATURES.forEach(function (name) { result[name] = !!(on && on[name]); });
    return result;
  }

  function applyTemplate(draft, id) {
    var preset = GUEST_TEMPLATES[id];
    draft.template = id;
    ["mode", "permission", "approval", "notify", "has_shifts", "family_events"].forEach(function (key) {
      draft[key] = preset[key];
    });
    draft.features = guestFeatures(preset.features);
    draft.expenses = preset.expenses || "none";
    draft.lists = [];
    draft.lists_edit = false;
    // Family Hub's own calendars of the first install (their ids never change with the
    // language). Only when none is chosen yet, and only those that still exist.
    if (!draft.categories.length) {
      var existing = shareCategories().map(function (c) { return c.id; });
      draft.categories = preset.categories.filter(function (id) { return existing.indexOf(id) !== -1; });
      if (!draft.categories.length && preset.categories.length && existing.length) {
        draft.categories = [existing[0]];
      }
    }
    // Nonni and Babysitter: the school's calendar (its type, never its name) is proposed.
    if (!(draft.externals || []).length) {
      draft.externals = preset.school ? shareExternals().filter(function (c) {
        return c.type === "vacanze_scuola";
      }).map(function (c) { return c.entity_id; }) : [];
    }
  }

  function scopeFields(draft) {
    var box = el("div", { class: "share-scope" });
    if (!draft.features) draft.features = guestFeatures({ calendar: true });
    if (!draft.lists) draft.lists = [];
    if (!draft.externals) draft.externals = [];
    if (!draft.template) draft.template = "custom";
    if (!draft.mode) draft.mode = "simple";
    function redraw() { box.replaceWith(scopeFields(draft)); }
    box.appendChild(el("p", { class: "share-label" }, I.f("shareTemplate")));
    var templates = el("div", { class: "share-templates", role: "group", "data-field": "template" });
    Object.keys(GUEST_TEMPLATES).forEach(function (id) {
      var chip = el("button", { type: "button", class: "btn share-template", "data-template": id,
        "aria-pressed": draft.template === id ? "true" : "false" }, I.f(TEMPLATE_KEYS[id]));
      chip.addEventListener("click", function () { applyTemplate(draft, id); redraw(); });
      templates.appendChild(chip);
    });
    box.appendChild(templates);
    box.appendChild(el("p", { class: "hint" }, I.f("shareTplHint")));
    box.appendChild(fieldRow(I.f("shareMode"), selectInput([
      ["simple", I.f("shareModeSimple")], ["full", I.f("shareModeFull")]
    ], draft.mode, function (v) { draft.mode = v; }, { "data-field": "mode" })));
    box.appendChild(el("p", { class: "share-label" }, I.f("sharePersons")));
    var persons = el("div", { class: "share-checks", "data-field": "persons" });
    personList().forEach(function (p) {
      persons.appendChild(checkRow(p.name, draft.persons.indexOf(p.id) !== -1, function (on) {
        draft.persons = on ? draft.persons.concat([p.id]) : draft.persons.filter(function (x) { return x !== p.id; });
        if (draft.shifts_person && draft.persons.indexOf(draft.shifts_person) === -1) draft.shifts_person = "";
        fillShiftsPerson();
        paintExpenses();
      }));
    });
    box.appendChild(persons);
    box.appendChild(el("p", { class: "share-label" }, I.f("shareCalendars")));
    var cats = el("div", { class: "share-checks", "data-field": "categories" });
    shareCategories().forEach(function (c) {
      cats.appendChild(checkRow(labelOf(c.name, c.id), draft.categories.indexOf(c.id) !== -1, function (on) {
        draft.categories = on ? draft.categories.concat([c.id]) : draft.categories.filter(function (x) { return x !== c.id; });
      }));
    });
    box.appendChild(cats);
    // External calendars (school, Google, ICS...), one by one, off by default. Read only.
    var outside = shareExternals();
    if (outside.length) {
      var ext = el("div", { class: "share-externals", "data-field": "externals" });
      ext.appendChild(el("p", { class: "hint" }, I.f("shareExternals")));
      outside.forEach(function (cal) {
        var row = switchRow(shownName(cal.name, cal.entity_id), draft.externals.indexOf(cal.entity_id) !== -1, function (on) {
          draft.externals = on ? draft.externals.concat([cal.entity_id])
            : draft.externals.filter(function (x) { return x !== cal.entity_id; });
        });
        row.setAttribute("data-external", cal.entity_id);
        ext.appendChild(row);
      });
      box.appendChild(ext);
    }
    box.appendChild(fieldRow(I.f("sharePermission"), selectInput([
      ["view", I.f("sharePermView")], ["add", I.f("sharePermAdd")], ["edit_own", I.f("sharePermEdit")]
    ], draft.permission, function (v) { draft.permission = v; }, { "data-field": "permission" })));
    box.appendChild(fieldRow(I.f("shareApproval"), selectInput([
      ["approve", I.f("shareApprovalQueue")], ["direct", I.f("shareApprovalDirect")]
    ], draft.approval, function (v) { draft.approval = v; }, { "data-field": "approval" })));
    box.appendChild(switchRow(I.f("shareFamilyEvents"), !!draft.family_events, function (on) {
      draft.family_events = on;
    }));
    box.appendChild(el("p", { class: "hint share-warning-text" }, I.f("shareFamilyEventsHint")));
    // A guest who still works: its own shifts, as a guest person with a colour, in a calendar.
    var shiftsBox = el("div", { class: "share-shifts", "data-field": "shifts-box" });
    // Whose shifts: a guest person of its own (default), or a person of the family (her models
    // and shifts, the panel's), among the persons this guest sees.
    var whoseShifts = el("select", { "data-field": "shifts_person" });
    function fillShiftsPerson() {
      whoseShifts.textContent = "";
      whoseShifts.appendChild(el("option", { value: "" }, I.f("shareShiftsPersonNew")));
      personList().filter(function (p) { return draft.persons.indexOf(p.id) !== -1; }).forEach(function (p) {
        whoseShifts.appendChild(el("option", { value: p.id }, p.name));
      });
      whoseShifts.value = draft.shifts_person || "";
    }
    whoseShifts.addEventListener("change", function () { draft.shifts_person = whoseShifts.value; paintExpenses(); });
    fillShiftsPerson();
    shiftsBox.appendChild(fieldRow(I.f("shareShiftsPerson"), whoseShifts));
    shiftsBox.appendChild(el("p", { class: "hint" }, I.f("shareShiftsPersonHint")));
    shiftsBox.appendChild(fieldRow(I.f("shareShiftColor"), (function () {
      var input = el("input", { type: "color", "data-field": "shift_color" });
      input.value = draft.shift_color || "#8B5CF6";
      input.addEventListener("input", function () { draft.shift_color = input.value; });
      return input;
    })()));
    var cats = shareCategories();
    if (!draft.shifts_category && cats.length) draft.shifts_category = cats[0].id;
    shiftsBox.appendChild(fieldRow(I.f("shareShiftCalendar"), selectInput(cats.map(function (c) {
      return [c.id, c.name];
    }), draft.shifts_category || "", function (v) { draft.shifts_category = v; }, { "data-field": "shifts_category" })));
    shiftsBox.appendChild(el("p", { class: "hint" }, I.f("shareShiftsHint")));
    shiftsBox.hidden = !draft.has_shifts;
    box.appendChild(switchRow(I.f("shareHasShifts"), !!draft.has_shifts, function (on) {
      draft.has_shifts = on;
      shiftsBox.hidden = !on;
      paintExpenses();
    }));
    box.appendChild(shiftsBox);
    box.appendChild(featureFields(draft));
    // "Spese di casa": never for the grandparents, the babysitter or a child's phone (the
    // integration refuses it as well).
    var expenses = el("div", { class: "share-expenses" });
    function paintExpenses() {
      var may = mayHaveExpenses(draft);
      if (!may) draft.expenses = "none";
      expenses.textContent = "";
      var choice = selectInput([["none", I.f("shareExpNone")], ["view", I.f("shareExpView")], ["edit", I.f("shareExpEdit")]],
        draft.expenses || "none", function (v) { draft.expenses = v; }, { "data-field": "expenses" });
      choice.disabled = !may;
      expenses.appendChild(fieldRow(window.FHExpenses.word("title"), choice));
      expenses.appendChild(el("p", { class: "hint" }, I.f(may ? "shareExpHint" : "shareExpNever")));
    }
    paintExpenses();
    box.appendChild(expenses);
    box.appendChild(switchRow(I.f("shareNotify"), draft.notify, function (on) { draft.notify = on; }));
    box.appendChild(el("p", { class: "hint" }, I.f("shareNever")));
    return box;
  }

  // The same rule as may_have_expenses in the integration (guest_features.py).
  function mayHaveExpenses(draft) {
    if (draft.template === "grandparents" || draft.template === "babysitter") return false;
    function child(id) { return personList().some(function (p) { return p.id === id && p.role === "child"; }); }
    if ((draft.has_shifts && child(draft.shifts_person)) || child(draft.person_id)) return false;
    return draft.template === "adult" || !(draft.persons.length === 1 && child(draft.persons[0]));
  }

  // What the guest may use besides seeing: each one on or off for this guest only.
  function featureFields(draft) {
    var box = el("div", { class: "share-features", "data-field": "features" });
    box.appendChild(el("p", { class: "share-label" }, I.f("shareFeatures")));
    function feature(name, key) {
      var row = switchRow(I.f(key), !!draft.features[name], function (on) {
        draft.features[name] = on;
        if (name === "lists") listsBox.hidden = !on;
      });
      row.setAttribute("data-feature", name);
      box.appendChild(row);
    }
    feature("calendar", "shareFeatCalendar");
    feature("reminders", "shareReminders");
    feature("lists", "shareFeatLists");
    var listsBox = el("div", { class: "share-checks share-lists", "data-field": "lists" });
    var lists = state.shareLists || [];
    if (!lists.length) listsBox.appendChild(el("p", { class: "hint" }, I.f("shareNoLists")));
    lists.forEach(function (list) {
      listsBox.appendChild(checkRow(shownName(list.name, list.entity_id), draft.lists.indexOf(list.entity_id) !== -1, function (on) {
        draft.lists = on ? draft.lists.concat([list.entity_id])
          : draft.lists.filter(function (x) { return x !== list.entity_id; });
      }));
    });
    if (lists.length) listsBox.appendChild(el("p", { class: "hint" }, I.f("shareListsPick")));
    listsBox.appendChild(switchRow(I.f("shareListsEdit"), !!draft.lists_edit, function (on) {
      draft.lists_edit = on;
    }));
    listsBox.hidden = !draft.features.lists;
    box.appendChild(listsBox);
    feature("waste", "shareFeatWaste");
    feature("weather", "shareFeatWeather");
    return box;
  }

  // The fields of mode, template and functions, as the integration takes them.
  function featurePayload(draft) {
    return { template: draft.template || "custom", mode: draft.mode || "simple",
      features: guestFeatures(draft.features), lists: (draft.lists || []).slice(),
      lists_edit: !!draft.lists_edit, externals: (draft.externals || []).slice(),
      expenses: draft.expenses || "none" };
  }

  // A part of the form still to fill in: outlined, with what to do next to it; the first one
  // is brought into view. It goes away as soon as something is chosen.
  function markMissing(form, missing) {
    var first = null;
    Object.keys(missing).forEach(function (field) {
      var box = form.querySelector("[data-field='" + field + "']");
      if (!box) return;
      var wrap = field === "name" ? box.closest("label") || box : box;
      wrap.classList.toggle("share-missing", !!missing[field]);
      if (missing[field] && !first) first = wrap;
      if (missing[field]) {
        box.addEventListener("change", function () { wrap.classList.remove("share-missing"); }, { once: true });
        box.addEventListener("input", function () { wrap.classList.remove("share-missing"); }, { once: true });
      }
    });
    if (first) {
      first.scrollIntoView({ block: "center" });
      var input = first.querySelector("input") || (first.matches("input") ? first : null);
      if (input) input.focus({ preventScroll: true });
    }
  }

  function checkRow(text, checked, onChange) {
    var label = el("label", { class: "check share-check" });
    var input = el("input", { type: "checkbox" });
    input.checked = checked;
    input.addEventListener("change", function () { onChange(input.checked); });
    label.appendChild(input);
    label.appendChild(el("span", {}, text));
    return label;
  }

  function inviteStatus(invite) {
    if (invite.status === "open") {
      return I.f("shareInviteOpen").replace("{date}", shortDateTime(invite.expires_at));
    }
    return I.f(INVITE_STATUS_KEYS[invite.status] || "shareInvite_used");
  }

  function renderInvites(body, data) {
    if (!data.external_url) {
      body.appendChild(el("p", { class: "share-warning" }, I.f("shareNoExternal")));
    }
    if (state.newLink) body.appendChild(linkBox(state.newLink));
    var draft = state.inviteDraft = state.inviteDraft || {
      name: "", persons: [], categories: [], permission: "view", approval: "approve", notify: false,
      family_events: false, has_shifts: false, shift_color: "#8B5CF6", shifts_category: "",
      expires_days: 7, template: "custom", mode: "simple",
      features: guestFeatures({ calendar: true }), lists: [], lists_edit: false, externals: [], expenses: "none"
    };
    var form = el("div", { class: "share-card share-new", id: "share-new" });
    form.appendChild(el("h3", {}, I.f("shareNewInvite")));
    form.appendChild(fieldRow(I.f("shareName"), textInput(draft.name, function (v) { draft.name = v; },
      { maxlength: "40", placeholder: I.f("shareNameHint"), "data-field": "name" })));
    form.appendChild(scopeFields(draft));
    form.appendChild(fieldRow(I.f("shareExpiry"), selectInput([1, 3, 7, 14, 30].map(function (n) {
      return [String(n), n === 1 ? I.f("shareDay") : I.f("shareDays").replace("{n}", String(n))];
    }), String(draft.expires_days), function (v) { draft.expires_days = parseInt(v, 10); },
    { "data-field": "expires_days" })));
    form.appendChild(button(I.f("shareCreate"), "btn btn-primary", function () {
      if (!draft.name.trim() || !draft.persons.length || !draft.categories.length) {
        markMissing(form, { name: !draft.name.trim(), persons: !draft.persons.length,
          categories: !draft.categories.length });
        showShareError({ code: "share_incomplete" });
        return;
      }
      request({ op: "share_invite_create", invite: Object.assign({
        name: draft.name.trim(), persons: draft.persons, categories: draft.categories,
        permission: draft.permission, approval: draft.approval, notify: draft.notify,
        family_events: draft.family_events, expires_days: draft.expires_days,
        has_shifts: draft.has_shifts, shift_color: draft.shift_color,
        shifts_category: draft.shifts_category || undefined,
        shifts_person: draft.has_shifts ? draft.shifts_person || "" : ""
      }, featurePayload(draft)) }).then(function (answer) {
        state.newLink = answer.link;
        state.inviteDraft = null;
        return request({ op: "share_get" });
      }).then(function (list) {
        state.share = list;
        renderShare();
        var box = $("share-link");
        if (box) box.scrollIntoView({ block: "nearest" });
      }).catch(showShareError);
    }));
    body.appendChild(form);
    if (data.invites.length) body.appendChild(el("h3", {}, I.f("shareInvites")));
    // An invite in use by an active phone is never deleted: it keeps that phone's permissions.
    var closed = data.invites.filter(function (invite) {
      return invite.status !== "open" && !invite.in_use;
    });
    if (closed.length) {
      body.appendChild(button(I.f("shareCleanup"), "btn share-cleanup", function () {
        shareCall({ op: "share_invite_cleanup" }).catch(function () {});
      }));
    }
    data.invites.forEach(function (invite) {
      var card = el("div", { class: "share-card share-invite", "data-invite": invite.id });
      card.appendChild(el("strong", {}, invite.name));
      if (invite.replaces) card.appendChild(el("p", { class: "hint" }, I.f("shareReplaceFor").replace("{name}", invite.name)));
      card.appendChild(el("p", { class: "hint" }, inviteStatus(invite)));
      if (invite.in_use) {
        card.appendChild(el("p", { class: "hint share-in-use" }, I.f("shareInUse")));
      } else if (invite.status !== "open") {
        card.appendChild(button(I.f("shareDelete"), "btn", function () {
          shareCall({ op: "share_invite_delete", invite_id: invite.id }).catch(function () {});
        }));
      }
      var phone = invite.device_id ? (data.devices || []).filter(function (d) {
        return d.id === invite.device_id;
      })[0] : null;
      if (phone) {
        // What the phone may do today (changed with "Modifica permessi"), not the invite's.
        card.appendChild(el("p", { class: "hint share-current", "data-current": phone.id },
          I.f("shareCurrentScope").replace("{name}", phone.name) + ": " + scopeText(phone)));
      } else {
        card.appendChild(el("p", { class: "hint" }, scopeText(invite)));
      }
      if (invite.status === "open") {
        card.appendChild(button(I.f("shareRevoke"), "btn", function () {
          shareCall({ op: "share_invite_revoke", invite_id: invite.id }).catch(function () {});
        }));
      }
      body.appendChild(card);
    });
    body.appendChild(recipientsCard(data));
  }

  function recipientsCard(data) {
    var chosen = data.recipients || { mode: "adults", persons: [] };
    var draft = { mode: chosen.mode, persons: (chosen.persons || []).slice(), shifts: chosen.shifts !== false };
    var card = el("div", { class: "share-card share-recipients", id: "share-recipients" });
    card.appendChild(el("h3", {}, I.f("shareRecipients")));
    card.appendChild(el("p", { class: "hint" }, I.f("shareRecipientsHint")));
    var personsBox = el("div", { class: "share-checks", "data-field": "recipients" });
    [["adults", "shareRecipientsAdults"], ["persons", "shareRecipientsPersons"]].forEach(function (option) {
      var label = el("label", { class: "check share-check" });
      var input = el("input", { type: "radio", name: "share-recipients", value: option[0] });
      input.checked = draft.mode === option[0];
      input.addEventListener("change", function () {
        draft.mode = option[0];
        personsBox.hidden = draft.mode !== "persons";
      });
      label.appendChild(input);
      label.appendChild(el("span", {}, I.f(option[1])));
      card.appendChild(label);
    });
    personList().forEach(function (p) {
      personsBox.appendChild(checkRow(p.name, draft.persons.indexOf(p.id) !== -1, function (on) {
        draft.persons = on ? draft.persons.concat([p.id]) : draft.persons.filter(function (x) { return x !== p.id; });
      }));
    });
    personsBox.hidden = draft.mode !== "persons";
    card.appendChild(personsBox);
    card.appendChild(switchRow(I.f("shareShiftsNotice"), draft.shifts, function (on) { draft.shifts = on; }));
    card.appendChild(button(I.f("save"), "btn btn-primary", function () {
      shareCall({ op: "share_recipients_save", recipients: draft }).then(function () {
        showStatusNote(I.f("shareRecipientsSaved"));
      }).catch(function () {});
    }));
    return card;
  }

  function scopeText(item) {
    var persons = (item.persons || []).map(personName).join(", ");
    var outside = shareExternals();
    var cats = (item.categories || []).map(categoryName).concat((item.externals || []).map(function (id) {
      var cal = outside.filter(function (c) { return c.entity_id === id; })[0];
      return cal ? cal.name : null;
    }).filter(Boolean)).join(", ");
    var perm = I.f({ view: "sharePermView", add: "sharePermAdd", edit_own: "sharePermEdit" }[item.permission] || "sharePermView");
    var text = persons + " · " + cats + " · " + perm;
    if (item.template) {
      var modeKey = item.mode === "full" ? "shareModeFullShort" : "shareModeSimpleShort";
      text += " · " + I.f(TEMPLATE_KEYS[item.template] || "shareTplCustom") + " (" + I.f(modeKey) + ")";
    }
    if (item.expenses && item.expenses !== "none") {
      var level = item.expenses === "edit" ? "shareExpEdit" : "shareExpView";
      text += " · " + window.FHExpenses.word("title") + ": " + I.f(level);
    }
    return text;
  }

  function linkBox(link) {
    var box = el("div", { class: "share-card share-link", id: "share-link" });
    box.appendChild(el("h3", {}, I.f("shareLinkTitle")));
    box.appendChild(el("p", { class: "hint" }, I.f("shareLinkOnce")));
    var input = el("input", { type: "text", readonly: "readonly", id: "share-link-text" });
    input.value = link;
    box.appendChild(input);
    var actions = el("div", { class: "actions share-link-actions" });
    actions.appendChild(button(I.f("shareCopy"), "btn btn-primary", function () {
      var done = function () { showStatusNote(I.f("shareCopied")); };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(link).then(done).catch(function () {
          input.select(); document.execCommand("copy"); done();
        });
      } else {
        input.select(); document.execCommand("copy"); done();
      }
    }));
    if (navigator.share) {
      actions.appendChild(button(I.f("shareShare"), "btn", function () {
        navigator.share({ title: "Family Hub", text: I.f("shareShareText"), url: link }).catch(function () {});
      }));
    }
    actions.appendChild(button(I.f("shareDone"), "btn", function () {
      state.newLink = null;
      renderShare();
    }));
    box.appendChild(actions);
    var qr = el("div", { class: "share-qr", id: "share-qr" });
    try {
      var picture = window.FH_QR.svg(link);
      picture.setAttribute("aria-label", I.f("shareQr"));
      qr.appendChild(picture);
    } catch (e) { qr.hidden = true; }
    box.appendChild(qr);
    return box;
  }

  var INVITE_STATUS_KEYS = {
    used: "shareInvite_used", expired: "shareInvite_expired", revoked: "shareInvite_revoked"
  };
  var DEVICE_STATUS_KEYS = {
    pending: "shareDevice_pending", active: "shareDevice_active",
    rejected: "shareDevice_rejected", disabled: "shareDevice_disabled"
  };
  var LOG_KEYS = {
    invite_created: "shareLog_invite_created", invite_revoked: "shareLog_invite_revoked",
    activated: "shareLog_activated", confirmed: "shareLog_confirmed",
    rejected: "shareLog_rejected", renamed: "shareLog_renamed",
    permissions: "shareLog_permissions", disabled: "shareLog_disabled",
    event_pending: "shareLog_event_pending", event_added: "shareLog_event_added",
    event_changed: "shareLog_event_changed", event_deleted: "shareLog_event_deleted",
    approved: "shareLog_approved", declined: "shareLog_declined", replaced: "shareLog_replaced",
    attempt_used: "shareLog_attempt_used", attempt_expired: "shareLog_attempt_expired",
    attempt_revoked: "shareLog_attempt_revoked", list_added: "shareLog_list_added"
  };

  function deviceStatus(device) {
    return I.f(DEVICE_STATUS_KEYS[device.status] || "shareDevice_disabled");
  }

  function renderDevices(body, data) {
    if (!data.devices.length) body.appendChild(el("p", { class: "hint" }, I.f("shareNoDevices")));
    data.devices.forEach(function (device) {
      var card = el("div", { class: "share-card share-device share-" + device.status, "data-device": device.id });
      if (state.highlight === device.id) card.classList.add("share-highlight");
      card.appendChild(el("strong", {}, device.name));
      card.appendChild(el("p", { class: "hint" }, device.label + " · " + deviceStatus(device)));
      card.appendChild(el("p", { class: "hint" }, I.f("shareActivated") + ": " + shortDateTime(device.activated_at)
        + " · " + I.f("shareLastSeen") + ": " + shortDateTime(device.last_seen)));
      card.appendChild(el("p", { class: "hint" }, scopeText(device)));
      var pushes = device.notify || !!(device.features && device.features.reminders);
      if (device.status === "active" && pushes) {
        card.appendChild(el("p", { class: "hint share-push share-push-" + (device.push_status || "off") },
          I.f("sharePushLabel") + ": " + I.f(PUSH_STATUS_KEYS[device.push_status] || "sharePush_off")
          + " · " + ownNotifyText(device)));
      }
      var actions = el("div", { class: "actions" });
      if (device.status === "pending") {
        actions.appendChild(button(I.f("shareConfirm"), "btn btn-primary", function () {
          shareCall({ op: "share_device_confirm", device_id: device.id, accept: true }).catch(function () {});
        }));
        actions.appendChild(button(I.f("shareReject"), "btn", function () {
          shareCall({ op: "share_device_confirm", device_id: device.id, accept: false }).catch(function () {});
        }));
      }
      if (device.status === "active" || device.status === "disabled") {
        actions.appendChild(button(I.f("shareReplace"), "btn", function () {
          askConfirm(I.f("shareReplaceAsk").replace("{name}", device.name), I.f("shareReplace")).then(function (yes) {
            if (!yes) return;
            request({ op: "share_device_replace", device_id: device.id }).then(function (answer) {
              state.share = answer;
              state.newLink = answer.link;
              state.shareTab = "invites";
              renderShare();
              renderApprovalBanner();
              var box = $("share-link");
              if (box) box.scrollIntoView({ block: "nearest" });
            }).catch(showShareError);
          });
        }));
      }
      if (device.status === "active" && pushes) {
        actions.appendChild(button(I.f("shareTestPush"), "btn", function () {
          request({ op: "share_device_test_push", device_id: device.id }).then(function () {
            showStatusNote(I.f("shareTestSent"));
          }).catch(showShareError);
        }));
      }
      if (device.status === "active") {
        actions.appendChild(button(I.f("shareRename"), "btn", function () { editDevice(card, device, "name"); }));
        actions.appendChild(button(I.f("sharePermissions"), "btn", function () { editDevice(card, device, "scope"); }));
        actions.appendChild(button(I.f("shareDisable"), "btn", function () {
          askConfirm(I.f("shareDisableAsk").replace("{name}", device.name), I.f("shareDisable")).then(function (yes) {
            if (yes) shareCall({ op: "share_device_disable", device_id: device.id }).catch(function () {});
          });
        }));
      } else if (device.status !== "pending") {
        actions.appendChild(button(I.f("shareRemove"), "btn", function () {
          if (!device.person_id || device.shifts_person) {
            askConfirm(I.f("shareRemoveAsk").replace("{name}", device.name), I.f("shareRemove")).then(function (yes) {
              if (yes) shareCall({ op: "share_device_remove", device_id: device.id }).catch(function () {});
            });
            return;
          }
          var ask = el("div", { class: "share-edit share-keep-shifts" });
          ask.appendChild(el("p", {}, I.f("shareKeepShiftsAsk").replace("{name}", device.name)));
          var row = el("div", { class: "actions" });
          row.appendChild(button(I.f("shareKeepShifts"), "btn btn-primary", function () {
            shareCall({ op: "share_device_remove", device_id: device.id, keep_shifts: true }).catch(function () {});
          }));
          row.appendChild(button(I.f("shareDeleteShifts"), "btn", function () {
            shareCall({ op: "share_device_remove", device_id: device.id, keep_shifts: false }).catch(function () {});
          }));
          row.appendChild(button(t("cancel"), "btn", renderShare));
          ask.appendChild(row);
          card.appendChild(ask);
        }));
      }
      card.appendChild(actions);
      body.appendChild(card);
    });
    var log = el("details", { class: "share-log" });
    log.appendChild(el("summary", {}, I.f("shareLog")));
    if (!data.log.length) log.appendChild(el("p", { class: "hint" }, I.f("shareLogEmpty")));
    data.log.forEach(function (entry) {
      var kind = LOG_KEYS[entry.kind] ? I.f(LOG_KEYS[entry.kind]) : entry.kind;
      var text = shortDateTime(entry.at) + " · " + kind + " · " + entry.name
        + (entry.detail ? " · " + entry.detail : "");
      log.appendChild(el("p", { class: "share-log-row" }, text));
    });
    body.appendChild(log);
  }

  function editDevice(card, device, what) {
    var form = el("div", { class: "share-edit" });
    var draft = {
      name: device.name, persons: device.persons.slice(), categories: device.categories.slice(),
      permission: device.permission, approval: device.approval, notify: device.notify,
      family_events: !!device.family_events, notify_new: device.notify_new !== false,
      has_shifts: !!device.has_shifts, shift_color: device.shift_color || "#8B5CF6",
      shifts_category: device.shifts_category || "", shifts_person: device.shifts_person || "",
      own: device.reminder_offsets ? device.reminder_offsets.join(", ") : "",
      ownOn: !!device.reminder_offsets,
      quiet_start: device.quiet_start || "", quiet_end: device.quiet_end || "",
      template: device.template || "custom", mode: device.mode || "simple",
      features: guestFeatures(device.features || { calendar: true }),
      lists: (device.lists || []).slice(), lists_edit: !!device.lists_edit,
      externals: (device.externals || []).slice(), expenses: device.expenses || "none",
      person_id: device.person_id || ""
    };
    if (what === "name") {
      form.appendChild(fieldRow(I.f("shareName"), textInput(draft.name, function (v) { draft.name = v; },
        { maxlength: "40", "data-field": "rename" })));
    } else {
      form.appendChild(scopeFields(draft));
      form.appendChild(ownNotifyFields(draft));
    }
    var actions = el("div", { class: "actions" });
    actions.appendChild(button(I.f("save"), "btn btn-primary", function () {
      var changes = what === "name" ? { name: draft.name.trim() } : Object.assign({
        persons: draft.persons, categories: draft.categories, permission: draft.permission,
        approval: draft.approval, notify: draft.notify,
        family_events: draft.family_events, notify_new: draft.notify_new,
        has_shifts: draft.has_shifts, shift_color: draft.shift_color,
        shifts_category: draft.shifts_category || undefined,
        shifts_person: draft.has_shifts ? draft.shifts_person || "" : "",
        reminder_offsets: draft.ownOn ? minutesFrom(draft.own) : null,
        quiet_start: draft.quiet_start, quiet_end: draft.quiet_end
      }, featurePayload(draft));
      if (draft.ownOn && !changes.reminder_offsets) { showShareError({ code: "invalid_offsets" }); return; }
      shareCall({ op: "share_device_update", device_id: device.id, changes: changes }).catch(function () {});
    }));
    actions.appendChild(button(t("cancel"), "btn", renderShare));
    form.appendChild(actions);
    card.appendChild(form);
    var first = form.querySelector("input, select");
    if (first) first.focus();
  }

  var PUSH_STATUS_KEYS = { active: "sharePush_active", off: "sharePush_off", blocked: "sharePush_blocked" };

  function minutesFrom(text) {
    var list = String(text || "").split(/[^0-9]+/).filter(Boolean).map(Number);
    return list.length ? list : null;
  }

  function ownNotifyText(device) {
    var minutes = device.reminder_offsets
      ? I.f("shareOwnMinutes").replace("{m}", device.reminder_offsets.join(", "))
      : I.f("shareAsFamily");
    var quiet = device.quiet_start && device.quiet_end
      ? " · " + I.f("shareQuiet") + " " + device.quiet_start + "–" + device.quiet_end : "";
    return minutes + quiet;
  }

  // The phone's own reminders (minutes before) and quiet hours; empty = as the family.
  function ownNotifyFields(draft) {
    var box = el("div", { class: "share-scope share-own" });
    box.appendChild(el("p", { class: "share-label" }, I.f("shareOwnTitle")));
    box.appendChild(fieldRow(I.f("shareOwnReminders"), selectInput([
      ["family", I.f("shareAsFamily")], ["own", I.f("shareOwnChoose")]
    ], draft.ownOn ? "own" : "family", function (v) {
      draft.ownOn = v === "own";
      minutes.hidden = !draft.ownOn;
    }, { "data-field": "own-mode" })));
    var minutes = fieldRow(I.f("shareOwnMinutesLabel"), textInput(draft.own, function (v) { draft.own = v; },
      { placeholder: "60, 15", "data-field": "own-minutes", inputmode: "numeric" }));
    minutes.hidden = !draft.ownOn;
    box.appendChild(minutes);
    ["quiet_start", "quiet_end"].forEach(function (key) {
      var input = el("input", { type: "time", "data-field": key });
      input.value = draft[key];
      input.addEventListener("input", function () { draft[key] = input.value; });
      var label = key === "quiet_start" ? I.f("shareQuietFrom") : I.f("shareQuietTo");
      box.appendChild(fieldRow(label, input));
    });
    box.appendChild(el("p", { class: "hint" }, I.f("shareQuietHint")));
    box.appendChild(switchRow(I.f("shareNotifyNew"), draft.notify_new, function (on) { draft.notify_new = on; }));
    return box;
  }

  // ---- appointments waiting for approval ----

  function openApprovals() {
    $("approvals-error").hidden = true;
    $("approvals-overlay").hidden = false;
    renderApprovals();
  }

  function approvalWhen(item) {
    if (item.all_day) return showDate(item.start.slice(0, 10)) + " · " + I.f("allDayLabel");
    return showDate(dayKey(item.start)) + " · " + timeOf(item.start) + " – " + timeOf(item.end);
  }

  function renderApprovals() {
    var body = $("approvals-body");
    body.textContent = "";
    var items = state.share ? state.share.pending : [];
    if (!items.length) body.appendChild(el("p", { class: "hint" }, I.f("shareNothingToApprove")));
    items.forEach(function (item) {
      var card = el("div", { class: "share-card share-pending", "data-pending": item.id });
      if (state.highlight === item.id) card.classList.add("share-highlight");
      card.appendChild(el("strong", {}, item.title));
      // A series of chosen dates: every date is listed, all of them are confirmed together.
      if (item.dates && item.dates.length) {
        item.dates.forEach(function (d) { card.appendChild(el("p", {}, approvalWhen(d))); });
      } else {
        card.appendChild(el("p", {}, approvalWhen(item)));
      }
      card.appendChild(el("p", { class: "hint" }, item.persons.map(personName).join(", ") + " · " + categoryName(item.category)));
      if (item.location) card.appendChild(el("p", { class: "hint" }, item.location));
      if (item.note) card.appendChild(el("p", { class: "card-text" }, item.note));
      card.appendChild(el("p", { class: "hint added-by" }, I.f("addedBy").replace("{name}", item.device)));
      var actions = el("div", { class: "actions" });
      actions.appendChild(button(I.f("shareApprove"), "btn btn-primary", function () { decide(item, true); }));
      actions.appendChild(button(I.f("shareEdit"), "btn", function () { editPending(card, item); }));
      actions.appendChild(button(I.f("shareDecline"), "btn", function () { decide(item, false); }));
      card.appendChild(actions);
      body.appendChild(card);
    });
  }

  function decide(item, accept, changes) {
    var payload = { op: "share_pending_decide", pending_id: item.id, accept: accept };
    if (changes) payload.changes = changes;
    request(payload).then(function (data) {
      state.share = data;
      renderApprovalBanner();
      renderApprovals();
      showStatusNote(accept ? I.f("shareApproved") : I.f("shareDeclined"));
      refreshEvents();
    }).catch(function (err) {
      $("approvals-error").textContent = errorText(err);
      $("approvals-error").hidden = false;
    });
  }

  function editPending(card, item) {
    var day = item.start.slice(0, 10);
    var draft = {
      title: item.title, date: day, all_day: item.all_day,
      start: item.all_day ? "09:00" : timeOfHHMM(item.start), end: item.all_day ? "10:00" : timeOfHHMM(item.end),
      person: item.persons[0], category: item.category, location: item.location || "", note: item.note || ""
    };
    var form = el("div", { class: "share-edit" });
    form.appendChild(fieldRow(I.f("shareTitle"), textInput(draft.title, function (v) { draft.title = v; }, { maxlength: "80", "data-field": "title" })));
    var date = el("input", { type: "date", "data-field": "date" });
    date.value = draft.date;
    date.addEventListener("input", function () { draft.date = date.value; });
    form.appendChild(fieldRow(I.f("shareDate"), date));
    form.appendChild(switchRow(I.f("allDayLabel"), draft.all_day, function (on) { draft.all_day = on; }));
    ["start", "end"].forEach(function (key) {
      var input = el("input", { type: "time", "data-field": key });
      input.value = draft[key];
      input.addEventListener("input", function () { draft[key] = input.value; });
      var label = key === "start" ? I.f("shareStart") : I.f("shareEnd");
      form.appendChild(fieldRow(label, input));
    });
    form.appendChild(fieldRow(I.f("sharePerson"), selectInput(personList().map(function (p) { return [p.id, p.name]; }),
      draft.person, function (v) { draft.person = v; })));
    form.appendChild(fieldRow(I.f("shareCalendar"), selectInput(shareCategories().map(function (c) { return [c.id, c.name]; }),
      draft.category, function (v) { draft.category = v; })));
    var actions = el("div", { class: "actions" });
    actions.appendChild(button(I.f("shareApprove"), "btn btn-primary", function () {
      var changes = {
        title: draft.title.trim(), person: draft.person, category: draft.category, date: draft.date,
        all_day: draft.all_day, location: draft.location, note: draft.note
      };
      if (!draft.all_day) { changes.start = draft.start; changes.end = draft.end; }
      decide(item, true, changes);
    }));
    actions.appendChild(button(t("cancel"), "btn", renderApprovals));
    form.appendChild(actions);
    card.appendChild(form);
  }

  // ---- to-do lists and external sources ---------------------------------------
  // Lists and calendars come from the entities the guide chose. The server checks every request.

  function openTodos() {
    $("todos-error").hidden = true;
    $("todo-overlay").hidden = false;
    loadTodos();
    $("todos-close").focus();
  }

  function closeTodos() {
    $("todo-overlay").hidden = true;
  }

  function showTodoError(err) {
    $("todos-error").textContent = errorText(err);
    $("todos-error").hidden = false;
  }

  function loadTodos() {
    request({ op: "todo_lists" }).then(function (lists) {
      state.todoLists = lists;
      return Promise.all(lists.map(function (list) {
        return request({ op: "todo_items", entity_id: list.entity_id }).then(function (items) {
          return { list: list, items: items };
        });
      }));
    }).then(renderTodos).catch(showTodoError);
  }

  function todoChange(payload) {
    request(payload).then(loadTodos).catch(showTodoError);
  }

  function renderTodos(groups) {
    var body = $("todos-body");
    body.textContent = "";
    if (groups.length === 0) {
      body.appendChild(el("p", { class: "hint" }, I.f("noLists")));
      return;
    }
    groups.forEach(function (group) {
      var section = el("section", { class: "todo-list", "aria-label": group.list.name });
      section.appendChild(el("h3", {}, group.list.name));
      if (group.items.length === 0) section.appendChild(el("p", { class: "hint" }, I.f("listEmpty")));
      group.items.forEach(function (item) {
        var row = el("div", { class: "todo-row" });
        var box = el("input", { type: "checkbox" });
        box.checked = item.status === "completed";
        box.setAttribute("aria-label", item.summary);
        box.disabled = listsReadOnly();
        box.addEventListener("change", function () {
          todoChange({ op: "todo_update", entity_id: group.list.entity_id, item: item.uid, done: box.checked });
        });
        row.appendChild(box);
        row.appendChild(el("span", { class: box.checked ? "done" : "" }, item.summary));
        if (state.role === "adult") {
          row.appendChild(button(I.f("remove"), "btn", function () {
            todoChange({ op: "todo_remove", entity_id: group.list.entity_id, item: item.uid });
          }));
        }
        section.appendChild(row);
      });
      if (!listsReadOnly()) section.appendChild(addItemForm(group.list.entity_id));
      body.appendChild(section);
    });
  }

  function addItemForm(entityId) {
    var form = el("form", { class: "todo-add" });
    var input = el("input", { type: "text", maxlength: "255", placeholder: I.f("itemPlaceholder") });
    input.setAttribute("aria-label", I.f("itemPlaceholder"));
    form.appendChild(input);
    form.appendChild(el("button", { type: "submit", class: "btn btn-primary" }, I.f("listAdd")));
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var text = input.value.trim();
      if (text) todoChange({ op: "todo_add", entity_id: entityId, summary: text });
    });
    return form;
  }

  var ICS_TYPES = ["rifiuti", "vacanze_scuola", "vacanze_asilo", "festivita", "altro"];

  // The name shown, its type (rubbish, holidays, ...) and colour of a calendar from Home Assistant.
  function calendarStyleRow(entity, sources) {
    // Not created here: only a calendar that is ticked gets a style (the integration refuses
    // styles of calendars that are not chosen).
    var kept = sources.calendar_styles && sources.calendar_styles[entity.entity_id];
    var style = kept || { name: "", type: "altro", color: "#64748B" };
    var row = el("div", { class: "cal-style" });
    row.styleObj = style;
    row.appendChild(fieldRow(I.f("icsName"), textInput(style.name, function (v) { style.name = v; }, { placeholder: entity.name, maxlength: 60 })));
    var types = ICS_TYPES.map(function (k) { return [k, icsTypeName(k)]; });
    row.appendChild(fieldRow(I.f("icsType"), selectInput(types, style.type, function (v) { style.type = v; })));
    var colour = el("input", { type: "color", value: style.color, "aria-label": I.f("icsColor") });
    colour.addEventListener("input", function () { style.color = colour.value; });
    row.appendChild(fieldRow(I.f("icsColor"), colour));
    var people = (state.draft && state.draft.persons) || [];
    if (people.length) {
      if (!Array.isArray(style.persons)) style.persons = [];
      var who = el("div", { class: "switch-list cal-persons", role: "group", "aria-label": I.f("calPersons") });
      who.appendChild(el("span", { class: "hint" }, I.f("calPersons")));
      people.forEach(function (person) {
        who.appendChild(switchRow(person.name, style.persons.indexOf(person.id) !== -1, function (on) {
          var rest = style.persons.filter(function (id) { return id !== person.id; });
          style.persons = on ? rest.concat([person.id]) : rest;
        }));
      });
      row.appendChild(who);
    }
    return row;
  }

  // The "Fonti" step: adults pick the to-do lists and calendars to show.
  function buildSourceFields(box) {
    box.appendChild(button(I.f("manualOpen"), "btn", openManual));
    var f = I.f, sources = state.draft.sources;
    var status = el("p", { class: "hint" }, f("loading"));
    box.appendChild(status);
    // The external calendars (ICS) are managed in their own window, for adults.
    if (state.role === "adult") box.appendChild(button(I.f("icsOpen"), "btn", openIcs));
    request({ op: "entities" }).then(function (entities) {
      status.textContent = entities.length ? "" : f("noSources");
      if (!sources.weather) sources.weather = [];
      var weatherEntities = entities.filter(function (e) { return e.domain === "weather"; });
      // Only one weather entity: when there is just one, it is proposed.
      if (weatherEntities.length === 1 && sources.weather.length === 0) {
        sources.weather.push(weatherEntities[0].entity_id);
      }
      [["todo", "todo", f("sourcesTodo")], ["calendars", "calendar", f("sourcesCalendars")],
        ["weather", "weather", I.w.sources]]
        .forEach(function (group) {
          var card = el("fieldset", { class: "card" });
          card.appendChild(el("legend", {}, group[2]));
          entities.filter(function (e) { return e.domain === group[1]; }).forEach(function (entity) {
            var label = el("label", { class: "check" });
            var input = el("input", { type: "checkbox", value: entity.entity_id });
            input.checked = sources[group[0]].indexOf(entity.entity_id) !== -1;
            var styleBox = group[0] === "calendars" ? calendarStyleRow(entity, sources) : null;
            if (styleBox) styleBox.hidden = !input.checked;
            input.addEventListener("change", function () {
              var list = sources[group[0]];
              var pos = list.indexOf(entity.entity_id);
              if (styleBox) {
                styleBox.hidden = !input.checked;
                if (!input.checked && sources.calendar_styles) delete sources.calendar_styles[entity.entity_id];
                if (input.checked) {
                  if (!sources.calendar_styles) sources.calendar_styles = {};
                  sources.calendar_styles[entity.entity_id] = styleBox.styleObj;
                }
              }
              if (group[0] === "weather" && input.checked) {
                // One weather entity at a time: the others are unticked.
                list.splice(0, list.length);
                card.querySelectorAll("input").forEach(function (other) { other.checked = false; });
                input.checked = true;
                list.push(entity.entity_id);
                return;
              }
              if (input.checked && pos === -1) list.push(entity.entity_id);
              if (!input.checked && pos !== -1) list.splice(pos, 1);
            });
            label.appendChild(input);
            label.appendChild(document.createTextNode(" " + shownName(entity.name, entity.entity_id)));
            card.appendChild(label);
            if (styleBox) card.appendChild(styleBox);
          });
          box.appendChild(card);
        });
    }).catch(function (err) {
      status.textContent = errorText(err);
    });
    if (state.role === "adult") buildImportCard(box);
  }

  // Old calendars (Home Assistant calendars that are not Family Hub's) are copied into a
  // category, once: a preview first, then the copy. Events already there are skipped, so the
  // copy can be repeated. Adults only.
  function buildImportCard(box) {
    var f = I.f;
    var card = el("fieldset", { class: "card" });
    card.appendChild(el("legend", {}, f("importTitle")));
    card.appendChild(el("p", { class: "hint" }, f("importHint")));
    var body = el("div", {});
    var out = el("p", { class: "hint" });
    var list = el("ul", { class: "import-list" });
    var run = button(f("importRun"), "btn btn-primary", function () { doImport(); });
    run.hidden = true;
    var choice = { entity: "", category: "", person: "" };
    card.appendChild(body);
    box.appendChild(card);

    function clearPreview() {
      out.textContent = "";
      list.textContent = "";
      run.hidden = true;
    }

    function preview() {
      clearPreview();
      out.textContent = f("loading");
      request({ op: "import_preview", entity_id: choice.entity, category_id: choice.category, person: choice.person })
        .then(function (r) {
          out.textContent = r.total ? f("importCount").replace("{n}", r.total).replace("{s}", r.skipped) : f("importNone");
          r.items.forEach(function (item) {
            list.appendChild(el("li", {}, item.summary + " · " + showDate(item.start.slice(0, 10))));
          });
          if (r.total > r.items.length) list.appendChild(el("li", {}, f("importMore").replace("{n}", r.total - r.items.length)));
          run.hidden = r.total === 0;
        })
        .catch(function (err) { out.textContent = errorText(err); });
    }

    function doImport() {
      request({ op: "import_run", entity_id: choice.entity, category_id: choice.category, person: choice.person })
        .then(function (r) {
          showStatusNote(f("importDone").replace("{n}", r.copied).replace("{s}", r.skipped));
          preview();
        })
        .catch(function (err) { out.textContent = errorText(err); });
    }

    Promise.all([request({ op: "import_sources" }), request({ op: "calendars" }), request({ op: "config_get" })])
      .then(function (res) {
        var sources = res[0];
        var categories = res[1].filter(function (c) { return !c.external; });
        var persons = res[2].persons || [];
        if (!sources.length) {
          body.appendChild(el("p", { class: "hint" }, f("importNoSource")));
          return;
        }
        choice.entity = sources[0].entity_id;
        choice.category = categories.length ? categories[0].category_id : "";
        body.appendChild(fieldRow(f("importSource"), selectInput(sources.map(function (s) { return [s.entity_id, shownName(s.name, s.entity_id)]; }), choice.entity, function (v) { choice.entity = v; clearPreview(); })));
        body.appendChild(fieldRow(f("importCategory"), selectInput(categories.map(function (c) { return [c.category_id, labelOf(c.name, c.category_id)]; }), choice.category, function (v) { choice.category = v; clearPreview(); })));
        body.appendChild(fieldRow(f("importPerson"), selectInput([["", f("importNobody")]].concat(persons.map(function (p) { return [p.id, p.name]; })), "", function (v) { choice.person = v; clearPreview(); })));
        body.appendChild(button(f("importPreview"), "btn", preview));
        body.appendChild(out);
        body.appendChild(list);
        body.appendChild(run);
      })
      .catch(function (err) { body.appendChild(el("p", { class: "hint" }, errorText(err))); });
  }

  // The menu opens under the Menu button, over the page, never over the top bar.
  function toggleMenu(open) {
    var menu = $("menu");
    menu.hidden = !open;
    $("menu-btn").setAttribute("aria-expanded", open ? "true" : "false");
    if (open) {
      var bar = document.querySelector(".topbar").getBoundingClientRect();
      var top = Math.round(bar.bottom + 8);
      menu.style.top = top + "px";
      // Never taller than what is left of the screen: it scrolls inside itself.
      menu.style.maxHeight = Math.max(160, window.innerHeight - top - 12) + "px";
      menu.scrollTop = 0;
    }
  }

  // ---- shifts ("turni") -----------------------------------------------------------
  // Models per person (name, times, calendar). Days get a shift by tapping them; a shift can
  // run past midnight. The server checks who may change whose shifts.

  function openShifts() {
    $("shifts-error").hidden = true;
    $("shifts-overlay").hidden = false;
    showShiftTab("models");
    loadShifts();
  }

  function closeShifts() {
    $("shifts-overlay").hidden = true;
  }

  function showShiftError(err) {
    $("shifts-error").textContent = errorText(err);
    $("shifts-error").hidden = false;
  }

  function showShiftTab(tab) {
    $("shifts-models").hidden = tab !== "models";
    $("shifts-calendar").hidden = tab !== "calendar";
    $("shifts-photo").hidden = tab !== "photo";
    $("tab-models").setAttribute("aria-selected", tab === "models" ? "true" : "false");
    $("tab-calendar").setAttribute("aria-selected", tab === "calendar" ? "true" : "false");
    $("tab-photo").setAttribute("aria-selected", tab === "photo" ? "true" : "false");
    if (tab === "calendar") loadShiftMarks();
    if (tab === "photo") loadPhoto();
    window.FHManual.refresh();
  }

  function loadShifts() {
    request({ op: "shifts" }).then(function (data) {
      state.shiftData = data;
      if (!state.shiftPerson || !data.shifts[state.shiftPerson]) {
        state.shiftPerson = data.persons.length ? data.persons[0].id : null;
      }
      renderPersonPicker();
      renderShiftModels();
      if (!$("shifts-calendar").hidden) loadShiftMarks();
    }).catch(showShiftError);
  }

  function renderPersonPicker() {
    var select = $("shift-person");
    select.textContent = "";
    state.shiftData.persons.forEach(function (p) {
      select.appendChild(el("option", { value: p.id }, p.name));
    });
    select.value = state.shiftPerson || "";
  }

  // Times are stored as HH:MM. The screen shows them the way the family set it (24 h or 12 h).
  // What is typed is read loosely: "1030", "10.30", "10:30", "7" (7:00), "930", "8 pm".
  function parseTime(text) {
    var raw = String(text || "").trim().toLowerCase();
    var suffix = /(am|pm)$/.exec(raw);
    if (suffix) raw = raw.slice(0, -2).trim();
    var h;
    var min;
    var m = /^(\d{1,2})[:.](\d{1,2})$/.exec(raw);
    if (m) {
      h = parseInt(m[1], 10);
      min = parseInt(m[2], 10);
      if (m[2].length !== 2) return null;
    } else if ((m = /^(\d{3,4})$/.exec(raw))) {
      h = parseInt(raw.slice(0, raw.length - 2), 10);
      min = parseInt(raw.slice(-2), 10);
    } else if ((m = /^(\d{1,2})$/.exec(raw))) {
      h = parseInt(m[1], 10);
      min = 0;
    } else {
      return null;
    }
    if (suffix) {
      if (h < 1 || h > 12) return null;
      h = h % 12 + (suffix[1] === "pm" ? 12 : 0);
    }
    if (h > 23 || min > 59) return null;
    return pad(h) + ":" + pad(min);
  }

  function showTime(hhmm, format) {
    if (format !== "12h") return hhmm;
    var h = parseInt(hhmm.slice(0, 2), 10);
    return pad(h % 12 || 12) + ":" + hhmm.slice(3) + (h < 12 ? " AM" : " PM");
  }

  // A time field in the family's clock. An empty field means "no time". Typed times are
  // completed when the field is left ("1030" -> 10:30). A wrong time is shown in red with a
  // message under the field, and the window does not save until it is right.
  function timeInput(value, label, onChange, example) {
    var format = state.timeFormat;
    var input = el("input", {
      type: "text",
      autocomplete: "off",
      inputmode: "numeric",
      "aria-label": label,
      placeholder: showTime(example || "07:30", format)
    });
    input.value = value ? showTime(value, format) : "";
    bindTimeField(input, onChange);
    return input;
  }

  // Makes any time field (built here or already in the page) complete what is typed, show a
  // wrong time in red with a message, and open the touch picker on a tap.
  function bindTimeField(input, onChange) {
    var format = state.timeFormat;
    if (!input.errorEl) {
      input.errorEl = el("span", { class: "field-error", role: "alert", hidden: "" }, I.f("shiftBadTime"));
      input.insertAdjacentElement("afterend", input.errorEl);
    }
    function check() {
      var text = input.value.trim();
      if (!text) {
        input.removeAttribute("aria-invalid");
        input.errorEl.hidden = true;
        if (onChange) onChange("");
        return true;
      }
      var parsed = parseTime(text);
      if (parsed) {
        input.removeAttribute("aria-invalid");
        input.errorEl.hidden = true;
        if (onChange) onChange(parsed);
        return true;
      }
      input.setAttribute("aria-invalid", "true");
      input.errorEl.hidden = false;
      return false;
    }
    input.addEventListener("input", check);
    input.addEventListener("change", function () {
      var parsed = parseTime(input.value);
      if (parsed) input.value = showTime(parsed, format);
      check();
    });
    input.addEventListener("click", function () {
      var touch = navigator.maxTouchPoints > 0 || (window.matchMedia && window.matchMedia("(pointer: coarse)").matches);
      if (touch) openTimePicker(input, format, check);
    });
    input.timeCheck = check;
    return input;
  }

  // The name of a time field, without its error message or its control: "Inizio".
  function fieldTitle(input) {
    if (input.getAttribute("aria-label")) return input.getAttribute("aria-label");
    var label = input.labels && input.labels[0];
    if (!label) return "";
    var copy = label.cloneNode(true);
    copy.querySelectorAll(".field-error, input, select, textarea, button").forEach(function (n) { n.remove(); });
    return copy.textContent.trim();
  }

  // A glass picker for touch screens: hours 00 to 23, minutes in steps of 5, and "Fatto".
  function openTimePicker(input, format, check) {
    var parsed = parseTime(input.value) || "09:00";
    var hour = parseInt(parsed.slice(0, 2), 10);
    var minute = Math.round(parseInt(parsed.slice(3), 10) / 5) * 5 % 60;
    var box = el("div", { class: "overlay timepick-overlay", role: "dialog", "aria-label": input.getAttribute("aria-label") });
    var panel = el("div", { class: "dialog timepick" });
    var columns = el("div", { class: "timepick-columns" });
    var hours = el("div", { class: "timepick-col" });
    var minutes = el("div", { class: "timepick-col" });
    var hourCells = [];
    var minuteCells = [];
    // The cells are built once; a tap only moves the "on" mark, so the columns keep their scroll.
    function mark() {
      hourCells.forEach(function (b, h) { setOn(b, h === hour); });
      minuteCells.forEach(function (b, i) { setOn(b, i * 5 === minute); });
    }
    function setOn(b, selected) {
      b.classList.toggle("on", selected);
      b.setAttribute("aria-pressed", selected ? "true" : "false");
    }
    function pickCell(text, onPick) {
      var b = el("button", { type: "button", class: "timepick-cell", "aria-pressed": "false" }, text);
      b.addEventListener("click", function () { onPick(); mark(); });
      return b;
    }
    for (var h = 0; h < 24; h++) {
      hourCells.push(pickCell(pad(h), (function (value) { return function () { hour = value; }; })(h)));
      hours.appendChild(hourCells[h]);
    }
    for (var m = 0; m < 60; m += 5) {
      minuteCells.push(pickCell(pad(m), (function (value) { return function () { minute = value; }; })(m)));
      minutes.appendChild(minuteCells[minuteCells.length - 1]);
    }
    mark();
    // The values already written are shown selected, and scrolled into view.
    function scrollTo(col, cell) {
      if (!cell) return;
      var c = col.getBoundingClientRect();
      var b = cell.getBoundingClientRect();
      col.scrollTop += b.top - c.top - (c.height - b.height) / 2;
    }
    scrollTo(hours, hourCells[hour]);
    scrollTo(minutes, minuteCells[minute / 5]);
    columns.appendChild(hours);
    columns.appendChild(minutes);
    // Title, the two columns, and the buttons in a foot below them (never over the columns).
    var titleText = fieldTitle(input);
    panel.appendChild(el("h2", {}, titleText));
    panel.appendChild(columns);
    var cancel = button(t("cancel"), "btn", function () {
      box.remove();
      input.focus();
    });
    var done = button(I.f("timeDone"), "btn btn-primary", function () {
      input.value = showTime(pad(hour) + ":" + pad(minute), format);
      check();
      box.remove();
      input.focus();
    });
    var foot = el("div", { class: "dialog-foot actions timepick-foot" });
    foot.appendChild(cancel);
    foot.appendChild(done);
    panel.appendChild(foot);
    box.appendChild(panel);
    document.body.appendChild(box);
    scrollTo(hours, hourCells[hour]);
    scrollTo(minutes, minuteCells[minute / 5]);
  }

  // Models of the chosen person: one compact row each (name, start, end, calendar, remove).
  function renderShiftModels() {
    var box = $("shifts-models");
    box.textContent = "";
    var f = I.f;
    var models = state.shiftData.shifts[state.shiftPerson] || (state.shiftData.shifts[state.shiftPerson] = []);
    drawShiftRows(box, models, state.shiftData.categories.map(function (c) { return [c.id, c.name]; }), renderShiftModels);
    box.appendChild(button(f("saveShifts"), "btn btn-primary", saveShiftModels));
  }

  // The shifts of a person, one row each, and "Aggiungi turno": in "Turni" and in the guide.
  function drawShiftRows(box, models, cats, redraw) {
    var f = I.f;
    var head = el("div", { class: "shift-row shift-head" });
    [f("shiftName"), f("shiftCode"), f("shiftStart"), f("shiftEnd"), t("calendar"), ""].forEach(function (text) {
      head.appendChild(el("span", {}, text));
    });
    box.appendChild(head);
    models.forEach(function (model, index) {
      var row = el("div", { class: "shift-row" });
      row.appendChild(textInput(model.name, function (v) { model.name = v; }, { maxlength: 60, "aria-label": f("shiftName") }));
      row.appendChild(textInput(model.code || "", function (v) { model.code = v; }, { maxlength: 20, "aria-label": f("shiftCode"), placeholder: f("shiftCode"), class: "shift-code" }));
      row.appendChild(timeInput(model.start, f("shiftStart"), function (v) { model.start = v; }));
      row.appendChild(timeInput(model.end, f("shiftEnd"), function (v) { model.end = v; }));
      row.appendChild(selectInput(cats, model.category, function (v) { model.category = v; }, { "aria-label": t("calendar") }));
      row.appendChild(button(f("remove"), "btn", function () {
        models.splice(index, 1);
        redraw();
      }));
      box.appendChild(row);
    });
    box.appendChild(button(f("addShift"), "btn", function () {
      models.push({ id: "", name: "", start: "07:00", end: "15:00", category: cats.length ? cats[0][0] : "" });
      redraw();
    }));
  }

  function saveShiftModels() {
    var models = state.shiftData.shifts[state.shiftPerson] || [];
    if (document.querySelector("#shifts-models [aria-invalid='true']")) {
      $("shifts-error").textContent = I.f("shiftBadTime");
      $("shifts-error").hidden = false;
      return;
    }
    var payload = { op: "shifts_save", person: state.shiftPerson, shifts: models };
    request(payload).then(function (reply) {
      // The server answers "confirm" only when changed times reach events already entered.
      // Nothing is saved yet: the answer decides whether those events change too.
      if (reply.confirm === undefined) return finishShiftSave(0, false);
      return askFutureUpdate(reply.confirm).then(function (answer) {
        if (answer === "cancel") return;
        var update = answer === "yes";
        return request({ op: "shifts_save", person: state.shiftPerson, shifts: models, apply_future: update })
          .then(function () { finishShiftSave(reply.confirm, update); });
      });
    }).catch(showShiftError);
  }


  // ----- shifts from a photo ----------------------------------------------------------------
  // Settings of the person chosen above, the "Foto turni" button (the photo is made smaller here,
  // then sent), the secret address (adults only, never on a guest's phone), the questions and the
  // last imports with "Annulla". The photo is read by the AI the family chose and never kept.

  // The connection of the panel takes 4 MB at most, and base64 makes a photo a third bigger.
  var PHOTO_BYTES = 2700000;

  function photoMonth(key) {
    var p = String(key).split("-");
    return new Intl.DateTimeFormat(I.lang, { month: "long" }).format(new Date(+p[0], +p[1] - 1, 1));
  }

  function photoLine(row) {
    var f = I.f;
    var months = (row.months || []).map(photoMonth).join(" / ") || "?";
    var fill = function (text, v) { return text.replace(/\{(\w+)\}/g, function (_, k) { return v[k]; }); };
    if (row.status === "pending") return fill(f("photoPendingLine"), { months: months, days: row.planned || 0 });
    if (row.status === "needs_month") return f("photoNeedsMonth");
    if (row.status === "undone") return f("photoUndone");
    if (row.status === "reading") return f("photoReading");
    if (row.status === "failed") {
      var why = { model: "photoFailedModel", key: "photoFailedKey", permission: "photoFailedPermission" }[row.reason];
      return f(why || "photoFailed");
    }
    if (row.status === "retry") {
      var wait = Math.max(1, Math.ceil((new Date(row.retry_at).getTime() - Date.now()) / 60000));
      return fill(f("photoRetry"), { n: wait });
    }
    return row.doubts ? fill(f("photoDoneDoubts"), { months: months, days: row.days, doubts: row.doubts })
      : fill(f("photoDone"), { months: months, days: row.days });
  }

  function photoFail(err) {
    var map = { no_name: "photoNoName", no_ai: "photoNoAi", too_large: "photoTooLarge", not_image: "photoNotImage", heic_large: "photoHeicLarge" };
    var key = map[err && err.code] || "photoError";
    var missing = key === "photoNoAi";
    if (missing && (state.role !== "adult" || invitedPanel())) key = "photoNoAiOther";
    $("shifts-error").textContent = I.f(key) + (missing ? " " : "");
    if (missing) $("shifts-error").appendChild(window.FHPhoto.guideLink(I.f, I.lang));
    $("shifts-error").hidden = false;
  }

  // Asked again by itself: not while a field has the keyboard, or the secret address is on screen
  // (it is shown once).
  function refreshPhoto() {
    var box = $("shifts-photo");
    if (box.hidden || $("shifts-overlay").hidden) return;
    var at = document.activeElement;
    if ($("photo-secret") || (box.contains(at) && /^(INPUT|SELECT)$/.test(at.tagName))) {
      window.clearTimeout(state.photoWatch);
      state.photoWatch = window.setTimeout(refreshPhoto, 5000);
      return;
    }
    loadPhoto();
  }

  function loadPhoto() {
    if (!state.shiftPerson) return;
    request({ op: "shift_photo_state", person: state.shiftPerson }).then(function (data) {
      state.photoData = data;
      renderPhoto();
      // While the AI is busy the row says so; the list is asked again until it is settled.
      window.clearTimeout(state.photoWatch);
      if ((data.history || []).some(function (r) { return r.status === "reading" || r.status === "retry"; })) {
        state.photoWatch = window.setTimeout(refreshPhoto, 15000);
      }
    }).catch(showShiftError);
  }

  function photoBlockQuestions(box, data) {
    var f = I.f;
    var models = (state.shiftData && state.shiftData.shifts[state.shiftPerson]) || [];
    (data.questions || []).filter(function (q) { return q.person === state.shiftPerson || !q.person; }).forEach(function (q) {
      var date = q.dates && q.dates[0] ? new Date(q.dates[0] + "T00:00:00").toLocaleDateString(I.lang, { day: "numeric", month: "numeric" }) : "";
      var fill = function (text) { return text.replace("{date}", date).replace("{code}", q.code); };
      var asked = q.kind === "month" ? "photoNeedsMonth" : q.kind === "read" ? "photoAskRead" : "photoAskCode";
      var text = fill(f(asked));
      var options = q.kind === "month"
        ? (q.candidates || []).map(function (c) { return [c, photoMonth(c) + " " + c.slice(0, 4)]; })
        : (data.types || models).map(function (m) { return [m.id, m.name]; })
          .concat([["rest", f("photoRest")], ["ignore", f("photoIgnore")]]);
      var choice = options.length ? options[0][0] : "";
      var select = selectInput(options, choice, function (v) { choice = v; }, { "aria-label": text });
      var row = el("div", { class: "photo-question", "data-question": q.id });
      row.appendChild(el("p", {}, text));
      row.appendChild(select);
      row.appendChild(button(f("photoAnswer"), "btn btn-primary", function () {
        request({ op: "shift_photo_answer", item: q.id, choice: choice }).then(function () { window.setTimeout(loadPhoto, 600); }).catch(photoFail);
      }));
      box.appendChild(row);
    });
  }

  function renderPhoto() {
    var f = I.f;
    var data = state.photoData || {};
    var box = $("shifts-photo");
    box.textContent = "";
    var mine = (data.persons || {})[state.shiftPerson] || {};
    var adult = state.role === "adult" && !invitedPanel();
    box.appendChild(el("p", { class: "photo-hint" }, f("photoHint")));
    box.appendChild(window.FHPhoto.buttons({ t: f, camera: $("photo-camera"), gallery: $("photo-file"), onFile: sendPhoto }));

    // The AI that reads the photos (adults; a guest never sees it).
    if (adult) {
      var entities = data.entities || [];
      if (!entities.length) {
        box.appendChild(window.FHPhoto.noAi(f, I.lang, f("photoNoEntity")));
      } else {
        box.appendChild(el("label", { for: "photo-entity" }, f("photoEntity")));
        // Nothing chosen: Home Assistant's default AI, when it has one that reads pictures.
        var standard = data.default ? f("photoDefaultAi").replace("{name}", function () { return data.default.name; }) : "—";
        var options = [["", standard]].concat(entities.map(function (e) { return [e.entity_id, e.name]; }));
        if (data.default || data.entity === "off") options.push(["off", f("photoAiOff")]);
        var sel = selectInput(options, data.entity || "", function (v) {
          request({ op: "shift_photo_save", person: state.shiftPerson, entity: v }).then(function () { data.entity = v; }).catch(photoFail);
        }, { id: "photo-entity" });
        box.appendChild(sel);
      }
      box.appendChild(button(f("aiOpen"), "btn", openAiGuide));
    } else if (mine.ready === "no_ai") {
      box.appendChild(window.FHPhoto.noAi(f, I.lang, f("photoNoAiOther")));
    }

    // What is being written survives the list drawn again while the AI is reading.
    var draft = state.photoDraft && state.photoDraft.person === state.shiftPerson ? state.photoDraft
      : { person: state.shiftPerson, name: mine.name || "", aliases: (mine.aliases || []).join(", "), auto: mine.auto !== false };
    state.photoDraft = draft;
    box.appendChild(el("label", { for: "photo-name" }, f("photoName")));
    box.appendChild(textInput(draft.name, function (v) { draft.name = v; }, { id: "photo-name", maxlength: 60 }));
    box.appendChild(el("label", { for: "photo-aliases" }, f("photoAliases")));
    box.appendChild(textInput(draft.aliases, function (v) { draft.aliases = v; }, { id: "photo-aliases" }));
    var auto = el("input", { type: "checkbox", id: "photo-auto" });
    auto.checked = draft.auto;
    auto.addEventListener("change", function () { draft.auto = auto.checked; });
    var line = el("label", { class: "check-line" });
    line.appendChild(auto);
    line.appendChild(el("span", {}, f("photoAuto")));
    box.appendChild(line);
    var actions = el("div", { class: "actions" });
    actions.appendChild(button(f("photoSave"), "btn btn-primary", function () {
      var aliases = draft.aliases.split(",").map(function (x) { return x.trim(); }).filter(Boolean);
      request({ op: "shift_photo_save", person: state.shiftPerson, name: draft.name.trim(), aliases: aliases, auto: draft.auto })
        .then(function () { $("shifts-error").hidden = true; state.photoDraft = null; showStatusNote(f("photoSaved")); loadPhoto(); }).catch(photoFail);
    }));
    box.appendChild(actions);

    photoBlockQuestions(box, data);

    // The secret address: adults only.
    if (adult) {
      box.appendChild(el("h3", {}, f("photoUrlTitle")));
      box.appendChild(el("p", { class: "photo-warn" }, f("photoUrlWarn")));
      var urlBox = el("div", { id: "photo-url-box" });
      if (mine.url) urlBox.appendChild(el("p", { class: "photo-hint" }, f("photoUrlExists")));
      box.appendChild(urlBox);
      var bar = el("div", { class: "actions" });
      bar.appendChild(button(mine.url ? f("photoUrlRenew") : f("photoUrlNew"), "btn", function () {
        request({ op: "shift_photo_token", person: state.shiftPerson }).then(function (r) {
          var full = window.location.origin + r.path;
          urlBox.textContent = "";
          urlBox.appendChild(el("p", { class: "photo-hint" }, f("photoUrlOnce")));
          urlBox.appendChild(el("div", { class: "photo-secret", id: "photo-secret" }, full));
          urlBox.appendChild(button(f("photoUrlCopy"), "btn", function () {
            if (navigator.clipboard) navigator.clipboard.writeText(full).then(function () { showStatusNote(f("photoUrlCopied")); });
          }));
        }).catch(photoFail);
      }));
      if (mine.url) {
        bar.appendChild(button(f("photoUrlRemove"), "btn", function () {
          request({ op: "shift_photo_token", person: state.shiftPerson, remove: true }).then(loadPhoto).catch(photoFail);
        }));
      }
      box.appendChild(bar);
    }

    // The last imports.
    box.appendChild(el("h3", {}, f("photoHistory")));
    var history = (data.history || []).filter(function (r) { return !r.person || r.person === state.shiftPerson; });
    if (!history.length) box.appendChild(el("p", { class: "photo-hint" }, f("photoNone")));
    history.slice(0, 10).forEach(function (r) {
      var when = new Intl.DateTimeFormat(I.lang, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(new Date(r.at));
      var text = when + " · " + photoLine(r) + (r.who ? " · " + f("photoSource").replace("{who}", r.who) : "");
      var row = el("div", { class: "photo-row", "data-photo": r.id });
      row.appendChild(el("span", {}, text));
      if (r.can_undo) row.appendChild(button(f("photoUndo"), "btn", function () {
        request({ op: "shift_photo_undo", item: r.id }).then(function () { loadPhoto(); loadShifts(); }).catch(photoFail);
      }));
      if (r.can_confirm) row.appendChild(button(f("photoInsert"), "btn btn-primary", function () {
        request({ op: "shift_photo_confirm", item: r.id }).then(function () { window.setTimeout(loadPhoto, 600); }).catch(photoFail);
      }));
      box.appendChild(row);
    });
  }

  // ---- "Come attivo l'AI in Home Assistant?" (adults) ------------------------------------
  // Four steps, each with the button that goes to the right place. Opened from "Foto turni"; any
  // other place that needs the AI calls openAiGuide().

  var AI_KEY_URL = "https://aistudio.google.com/apikey";
  var AI_ADD_URL = "/config/integrations/dashboard/add?domain=google_generative_ai_conversation";
  var AI_BACK = "fh-ai-guide";
  var AI_BACK_MS = 3600000;

  function aiIds(data) { return (data.entities || []).map(function (e) { return e.entity_id; }); }

  // ``known``: the AIs there were before, so that the new one can be told apart.
  function openAiGuide(known) {
    if (state.role !== "adult" || invitedPanel()) return;
    var guide = state.aiGuide = { known: Array.isArray(known) ? known : null, open: true };
    drawAiGuide();
    $("ai-overlay").hidden = false;
    $("ai-close").focus();
    if (!guide.known) {
      guide.first = request({ op: "shift_photo_state" }).then(function (data) {
        guide.known = aiIds(data);
      }).catch(function () { guide.known = null; });
    }
  }

  function closeAiGuide() {
    if (state.aiGuide) state.aiGuide.open = false;
    $("ai-overlay").hidden = true;
    if (!$("shifts-overlay").hidden && !$("shifts-photo").hidden) loadPhoto();
  }

  // "Apri in Home Assistant" leaves this page (it opens in the main tab, out of the frame): the
  // guide is there again when the person comes back.
  function rememberAiGuide() {
    try {
      window.sessionStorage.setItem(AI_BACK, JSON.stringify({ at: Date.now(), known: state.aiGuide.known, wizard: packWizard() }));
    } catch (e) { /* no storage: the guide is opened again by hand */ }
  }

  function resumeAiGuide() {
    var kept = null;
    try {
      kept = JSON.parse(window.sessionStorage.getItem(AI_BACK) || "null");
      window.sessionStorage.removeItem(AI_BACK);
    } catch (e) { kept = null; }
    if (!kept || Date.now() - kept.at >= AI_BACK_MS) return;
    if (kept.wizard) unpackWizard(kept.wizard);
    openAiGuide(kept.known);
  }

  // The setup guide that was open under it, with what was not saved yet.
  function packWizard() {
    if (!state.draft || $("wizard-overlay").hidden) return null;
    var draft = Object.assign({}, state.draft);
    if (draft.turns) {
      draft.turns = Object.assign({}, draft.turns, { rows: draft.turns.rows.map(function (r) {
        return Object.assign({}, r, { person: draft.persons.indexOf(r.person) });
      }) });
    }
    return { draft: draft, step: state.wizardStep, theme: state.savedTheme, language: state.savedLanguage,
      configured: state.draftConfigured, dirty: state.draftDirty };
  }

  function unpackWizard(kept) {
    var draft = kept.draft;
    if (draft.turns) draft.turns.rows.forEach(function (r) { r.person = draft.persons[r.person]; });
    state.savedTheme = kept.theme;
    state.savedLanguage = kept.language;
    state.draftConfigured = kept.configured;
    state.draftDirty = kept.dirty;
    state.wizardStep = kept.step;
    request({ op: "notify_get" }).then(loadNotifyOptions).catch(function () { /* the choices kept show */ });
    state.draft = draft;
    showWizard();
  }

  function drawAiGuide() {
    var f = I.f;
    var body = $("ai-body");
    $("ai-title").textContent = f("aiTitle");
    $("ai-close").textContent = f("closeLists");
    body.textContent = "";
    var list = el("ol", { class: "ai-steps" });
    function step(title, text, action, note) {
      var item = el("li", {});
      item.appendChild(el("h3", {}, title));
      item.appendChild(el("p", {}, text));
      item.appendChild(action);
      if (note) item.appendChild(note);
      list.appendChild(item);
    }
    step(f("aiKeyTitle"), f("aiKeyText"),
      el("a", { class: "btn", id: "ai-key", href: AI_KEY_URL, target: "_blank", rel: "noopener noreferrer" }, f("aiKeyButton")));
    var add = el("a", { class: "btn", id: "ai-add", href: AI_ADD_URL, target: "_top" }, f("aiAddButton"));
    add.addEventListener("click", rememberAiGuide);
    step(f("aiAddTitle"), f("aiAddText"), add);
    var check = button(f("aiCheckButton"), "btn btn-primary", checkAi);
    check.id = "ai-check";
    step(f("aiCheckTitle"), f("aiCheckText"), check, el("div", { class: "ai-note", id: "ai-found", role: "status" }));
    var attempt = button(f("aiTryButton"), "btn", tryAi);
    attempt.id = "ai-try";
    step(f("aiTryTitle"), f("aiTryText"), attempt, el("div", { class: "ai-note", id: "ai-result", role: "status" }));
    body.appendChild(list);
    var other = el("p", { class: "hint" }, f("aiOther") + " ");
    other.appendChild(window.FHPhoto.guideLink(f, I.lang, f("aiGuide")));
    body.appendChild(other);
    body.appendChild(el("p", { class: "hint", id: "ai-privacy" }, f("aiPrivacy")));
  }

  // The new AI is selected by itself. One that already works is left alone; with several and none
  // new, the person chooses.
  function checkAi() {
    var f = I.f;
    var guide = state.aiGuide;
    var note = $("ai-found");
    $("ai-check").disabled = true;
    note.textContent = f("aiChecking");
    $("ai-result").textContent = "";
    function choose(entity) {
      return request({ op: "shift_photo_save", entity: entity.entity_id }).then(function () {
        note.textContent = f("aiFound").replace("{name}", function () { return entity.name; });
      });
    }
    Promise.resolve(guide.first).then(function () { return request({ op: "shift_photo_state" }); }).then(function (data) {
      if (state.aiGuide !== guide) return null;
      var all = data.entities || [];
      var fresh = guide.known ? all.filter(function (e) { return guide.known.indexOf(e.entity_id) < 0; }) : [];
      var used = data.entity ? all.filter(function (e) { return e.entity_id === data.entity; })[0] : data.default;
      guide.known = aiIds(data);
      if (!all.length) { note.textContent = f("aiNone"); return null; }
      if (fresh.length === 1) return choose(fresh[0]);
      if (!fresh.length && used) {
        note.textContent = f("aiInUse").replace("{name}", function () { return used.name; });
        return null;
      }
      if (all.length === 1) return choose(all[0]);
      note.textContent = f("aiMany");
      var row = el("div", { class: "ai-choices" });
      (fresh.length ? fresh : all).forEach(function (e) {
        row.appendChild(button(e.name, "btn", function () { choose(e).catch(failed); }));
      });
      note.appendChild(row);
      return null;
    }).catch(failed).then(function () { if (state.aiGuide === guide) $("ai-check").disabled = false; });
    function failed(err) { note.textContent = errorText(err); }
  }

  // The AI may need longer than the connection waits: the add-on starts the trial, then asks.
  function tryAi() {
    var f = I.f;
    var guide = state.aiGuide;
    var note = $("ai-result");
    var why = { ok: "aiWorks", no_ai: "aiNoAi", key: "aiBadKey", permission: "aiBadPermission", model: "aiBadModel", vision: "aiBadVision" };
    var until = Date.now() + 120000;
    $("ai-try").disabled = true;
    note.textContent = f("aiTrying");
    function done(text) {
      if (state.aiGuide !== guide) return;
      note.textContent = text;
      $("ai-try").disabled = false;
    }
    function ask() {
      if (state.aiGuide !== guide || !guide.open) return;
      request({ op: "shift_photo_state" }).then(function (data) {
        var status = (data.test || {}).status;
        if (status === "running" && Date.now() < until) { window.setTimeout(ask, 1500); return; }
        done(f(why[status] || "aiBusy"));
      }).catch(function (err) { done(errorText(err)); });
    }
    request({ op: "shift_photo_test" }).then(ask).catch(function (err) { done(errorText(err)); });
  }

  // The photo is drawn again smaller (photo.js) and sent as base64; the AI's answer arrives as a
  // notice and in the list.
  function sendPhoto(file) {
    if (!file) return;
    var person = state.shiftPerson;
    $("shifts-error").hidden = true;
    showStatusNote(I.f("photoSending"));
    window.FHPhoto.prepare(file, PHOTO_BYTES).then(function (blob) {
      return new Promise(function (resolve, reject) {
        var reader = new FileReader();
        reader.onload = function () { resolve(String(reader.result)); };
        reader.onerror = reject;
        reader.readAsDataURL(blob);
      });
    }).then(function (url) {
      return request({ op: "shift_photo_import", person: person, image: url.slice(url.indexOf(",") + 1) });
    }).then(function (reply) {
      var note = reply && reply.status === "queued" ? "photoQueued" : "photoReceived";
      showStatusNote(I.f(note));
      [500, 4000, 10000, 20000].forEach(function (ms) { window.setTimeout(refreshPhoto, ms); });
    }).catch(photoFail);
  }

  function pickedPhoto(event) {
    var input = event.target;
    var file = input.files && input.files[0];
    sendPhoto(file);
    input.value = "";
  }

  // Family Hub's own dialog (not a browser prompt, which the app may not show).
  // Resolves with "yes", "no" or "cancel".
  function askFutureUpdate(count) {
    return new Promise(function (resolve) {
      $("confirm-text").textContent = I.f("confirmFuture").replace("{n}", String(count));
      $("confirm-overlay").hidden = false;
      function answer(value) {
        $("confirm-overlay").hidden = true;
        resolve(value);
      }
      $("confirm-yes").onclick = function () { answer("yes"); };
      $("confirm-no").onclick = function () { answer("no"); };
      $("confirm-cancel").onclick = function () { answer("cancel"); };
    });
  }

  function finishShiftSave(count, updated) {
    $("shifts-error").hidden = true;
    loadShifts();
    showStatusNote(I.f("shiftSaved") + (updated ? " " + I.f("shiftUpdated").replace("{n}", String(count)) : ""));
  }

  // Calendar of one person's shifts: tap days, choose a shift, apply to the chosen days.
  function renderShiftCalendar() {
    var box = $("shifts-calendar");
    box.textContent = "";
    var month = state.shiftMonth;
    var controls = el("div", { class: "month-nav" });
    controls.appendChild(button("←", "btn", function () { moveMonth(-1); }));
    controls.appendChild(el("span", { class: "month-title" }, month.toLocaleDateString(I.lang, { month: "long", year: "numeric" })));
    controls.appendChild(button("→", "btn", function () { moveMonth(1); }));
    box.appendChild(controls);

    var pick = el("div", { class: "shift-pick" });
    var options = [["", I.f("shiftNone")]];
    (state.shiftData.shifts[state.shiftPerson] || []).forEach(function (m) { options.push([m.id, labelOf(m.name)]); });
    state.shiftChoice = state.shiftChoice || "";
    pick.appendChild(fieldRow(I.f("shiftChoose"), selectInput(options, state.shiftChoice, function (v) { state.shiftChoice = v; })));
    box.appendChild(pick);

    var grid = el("div", { class: "month-grid", role: "grid" });
    t("days").forEach(function (name) { grid.appendChild(el("div", { class: "wd" }, name)); });
    var first = new Date(month.getFullYear(), month.getMonth(), 1);
    var offset = (first.getDay() + 6) % 7;
    for (var i = 0; i < offset; i++) grid.appendChild(el("div", { class: "blank" }));
    var days = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
    for (var d = 1; d <= days; d++) {
      var key = ymd(new Date(month.getFullYear(), month.getMonth(), d));
      var label = state.shiftMarks[key] || "";
      var cell = el("button", { type: "button", class: "day-cell", "aria-pressed": state.shiftSelected[key] ? "true" : "false" });
      cell.appendChild(el("span", { class: "dnum" }, String(d)));
      if (label) cell.appendChild(el("span", { class: "dshift" }, label));
      cell.addEventListener("click", function (dayKey) {
        return function () {
          if (state.shiftSelected[dayKey]) delete state.shiftSelected[dayKey];
          else state.shiftSelected[dayKey] = true;
          renderShiftCalendar();
        };
      }(key));
      grid.appendChild(cell);
    }
    box.appendChild(grid);

    var chosen = Object.keys(state.shiftSelected).length;
    box.appendChild(el("p", { class: "hint" }, chosen ? I.f("selectedDays").replace("{n}", String(chosen)) : I.f("pickDays")));
    box.appendChild(button(I.f("applyDays"), "btn btn-primary", applyShiftDays));
  }

  function moveMonth(step) {
    var m = state.shiftMonth;
    state.shiftMonth = new Date(m.getFullYear(), m.getMonth() + step, 1);
    state.shiftSelected = {};
    loadShiftMarks();
  }

  // Marks: the shift name of each day of the month, for this person.
  function loadShiftMarks() {
    var m = state.shiftMonth;
    var start = ymd(new Date(m.getFullYear(), m.getMonth(), 1)) + " 00:00:00";
    var end = ymd(new Date(m.getFullYear(), m.getMonth() + 1, 1)) + " 00:00:00";
    request({ op: "events", start: start, end: end }).then(function (events) {
      var marks = {};
      Object.keys(events).forEach(function (entity) {
        events[entity].forEach(function (ev) {
          if (ev.shift_id && ev.person_ids.indexOf(state.shiftPerson) !== -1) {
            marks[dayKey(ev.start)] = ev.summary;
          }
        });
      });
      state.shiftMarks = marks;
      renderShiftCalendar();
    }).catch(showShiftError);
  }

  function applyShiftDays() {
    var days = Object.keys(state.shiftSelected);
    if (!days.length) return;
    request({ op: "shifts_apply", person: state.shiftPerson, shift_id: state.shiftChoice, days: days })
      .then(function (result) {
        state.shiftSelected = {};
        $("shifts-error").hidden = true;
        showStatusNote(I.f("shiftApplied").replace("{n}", String(result.inserted)));
        refreshEvents();
        loadShiftMarks();
      })
      .catch(showShiftError);
  }

  // ---- external calendars (ICS) ---------------------------------------------------
  // Adults only. A calendar comes from a link (kept up to date every 12 hours, and "Update now")
  // or from an uploaded .ics file. The server checks everything; errors are translated.

  var ICS_TYPES = ["rifiuti", "vacanze_scuola", "vacanze_asilo", "festivita", "altro"];
  var ICS_MAX_BYTES = 5 * 1024 * 1024;
  var WASTE_PATHS = {
    wallet: '<path d="M4 7a2 2 0 0 1 2-2h11v3M4 7v10a2 2 0 0 0 2 2h13a1 1 0 0 0 1-1V9a1 1 0 0 0-1-1H6"/><path d="M16 13.5h.01"/>',
    calendar: '<rect x="4" y="5" width="16" height="15" rx="3"/><path d="M4 10h16M9 3v4M15 3v4"/>',
    beach: '<path d="M4 13a8 8 0 0 1 16 0z"/><path d="M12 13v7M12 5v0"/>',
    star: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>',
    trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
    leaf: '<path d="M5 19c0-8 5-13 14-14-1 9-6 14-14 14z"/><path d="M5 19l7-7"/>',
    paper: '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
    bag: '<path d="M6 8h12l-1 12H7z"/><path d="M9 8a3 3 0 0 1 6 0"/>',
    bottle: '<path d="M10 3h4v3l2 3v11H8V9l2-3z"/><path d="M8 14h8"/>'
  };

  // The icon of each rubbish kind, and its colour (the family can change colours).
  var WASTE_ICON = { restmuell: "trash", bio: "leaf", papier: "paper", gelb: "bag", glas: "bottle" };

  // An icon by name, drawn in the current colour.
  function iconSvg(name) {
    var span = el("span", { class: "wx-icon waste-icon", "aria-hidden": "true" });
    span.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" ' +
      'stroke-linecap="round" stroke-linejoin="round">' + (WASTE_PATHS[name] || WASTE_PATHS.calendar) + "</svg>";
    return span;
  }

  // The icon of an external calendar, by its type.
  function typeIcon(type) {
    var names = { rifiuti: "trash", vacanze_scuola: "beach", vacanze_asilo: "beach", festivita: "star", spese: "wallet", altro: "calendar" };
    return iconSvg(names[type] || "calendar");
  }

  function wasteIcon(kind) {
    var span = el("span", { class: "wx-icon waste-icon", "aria-hidden": "true" });
    var mdi = window.FH_MDI || {};
    if (String(kind).indexOf("mdi:") === 0) {
      span.classList.add("mdi");
      span.innerHTML = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="' +
        (mdi[kind] || mdi["mdi:trash-can-outline"]) + '"/></svg>';
      return span;
    }
    var icon = WASTE_ICON[kind] || "trash";
    span.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" ' +
      'stroke-linecap="round" stroke-linejoin="round">' + (WASTE_PATHS[icon] || WASTE_PATHS.trash) + "</svg>";
    return span;
  }

  function icsTypeName(kind) {
    var keys = { rifiuti: "typeRifiuti", vacanze_scuola: "typeVacanzeScuola", vacanze_asilo: "typeVacanzeAsilo",
      festivita: "typeFestivita", altro: "typeAltro" };
    return I.f(keys[kind] || "typeAltro");
  }

  function openIcs() {
    $("ics-error").hidden = true;
    $("ics-overlay").hidden = false;
    state.icsMode = state.icsMode || "link";
    loadIcs();
  }

  // ---- rubbish pickups made by hand ---------------------------------------------------
  // A rule per rubbish type (weekday from the first date, frequency), then single extra dates,
  // dates to skip and moved pickups. The integration checks it and writes the pickups out.

  var MANUAL_FREQUENCIES = ["weekly", "biweekly", "four_weeks", "monthly"];
  var MANUAL_WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
  // The words for each refusal and each frequency, by their own keys (the key of a text is
  // checked by name, so no key is built from a piece of a name).
  var MANUAL_ERROR_KEYS = {
    weekday_mismatch: "manualErr_weekday_mismatch", invalid_date: "manualErr_invalid_date",
    move_not_found: "manualErr_move_not_found", type_twice: "manualErr_type_twice",
    unknown_type: "manualErr_unknown_type", invalid_frequency: "manualErr_invalid_frequency",
    too_many: "manualErr_too_many"
  };
  var MANUAL_FREQUENCY_KEYS = {
    weekly: "manualFreq_weekly", biweekly: "manualFreq_biweekly",
    four_weeks: "manualFreq_four_weeks", monthly: "manualFreq_monthly"
  };
  var manual = { types: [], extra: [], skip: [], moves: [] };

  // 0 = Monday ... 6 = Sunday, for a date written YYYY-MM-DD.
  function weekdayOf(iso) {
    return (new Date(iso + "T12:00:00").getDay() + 6) % 7;
  }

  function openManual() {
    $("manual-error").hidden = true;
    $("manual-overlay").hidden = false;
    $("manual-body").textContent = "";
    request({ op: "manual_get" }).then(function (data) {
      fillManual(data);
      drawManual();
    }).catch(showManualError);
  }

  function closeManual() {
    $("manual-overlay").hidden = true;
    // The guide, if it is open underneath, is drawn again: its list of calendars is up to date.
    if (!$("wizard-overlay").hidden) renderWizard();
  }

  function showManualError(err) {
    var box = $("manual-error");
    var code = err && err.message;
    box.textContent = MANUAL_ERROR_KEYS.hasOwnProperty(code)
      ? I.f(MANUAL_ERROR_KEYS[code])
      : I.f("manualErrInvalid") + " " + errorText(err);
    box.hidden = false;
  }

  // The stored schedule as the page edits it: one row per type, and lists of the other parts.
  function fillManual(data) {
    var s = data.schedule;
    manual = {
      types: data.types.map(function (kind) {
        var rule = (s.rules || []).filter(function (r) { return r.type === kind.id; })[0];
        return { id: kind.id, label: kind.label, on: !!rule,
          frequency: rule ? rule.frequency : "weekly", first: rule ? rule.first : "" };
      }),
      extra: (s.extra || []).map(function (x) { return { type: x.type, date: x.date }; }),
      skip: (s.skip || []).map(function (x) { return { type: x.type, date: x.date }; }),
      moves: (s.moves || []).map(function (x) { return { type: x.type, from: x.from, to: x.to }; })
    };
  }

  function typeSelect(item, withAll) {
    var options = manual.types.map(function (kind) { return [kind.id, kind.label]; });
    if (withAll) options.unshift(["", I.f("manualAllTypes")]);
    return selectInput(options, item.type, function (v) { item.type = v; });
  }

  function dateInput(item, key) {
    var input = el("input", { type: "date" });
    input.value = item[key] || "";
    input.addEventListener("input", function () { item[key] = input.value; });
    return input;
  }

  function manualRow(pairs, remove) {
    var box = el("div", { class: "manual-row" });
    pairs.forEach(function (pair) { box.appendChild(fieldRow(pair[0], pair[1])); });
    box.appendChild(button(I.f("manualRemove"), "btn", remove));
    return box;
  }

  // A list of items with an "Aggiungi" button; each row is built by rowFor(item, remove).
  function manualList(body, title, items, blank, rowFor) {
    body.appendChild(el("h3", { class: "manual-title" }, title));
    var holder = el("div", { class: "manual-list" });
    body.appendChild(holder);
    function redraw() {
      holder.textContent = "";
      items.forEach(function (item, index) {
        holder.appendChild(rowFor(item, function () { items.splice(index, 1); redraw(); }));
      });
    }
    body.appendChild(button(I.f("manualAdd"), "btn", function () { items.push(blank()); redraw(); }));
    redraw();
  }

  function drawManual() {
    var body = $("manual-body");
    body.textContent = "";
    body.appendChild(el("p", { class: "hint" }, I.f("manualHint")));
    manual.types.forEach(function (kind) {
      var card = el("fieldset", { class: "card" });
      card.appendChild(el("legend", {}, kind.label));
      var toggle = el("input", { type: "checkbox" });
      toggle.checked = kind.on;
      toggle.addEventListener("change", function () { kind.on = toggle.checked; });
      var label = el("label", { class: "check" });
      label.appendChild(toggle);
      label.appendChild(document.createTextNode(" " + I.f("manualOn")));
      card.appendChild(label);
      card.appendChild(fieldRow(I.f("manualFrequency"),
        selectInput(MANUAL_FREQUENCIES.map(function (f) { return [f, I.f(MANUAL_FREQUENCY_KEYS[f])]; }),
          kind.frequency, function (v) { kind.frequency = v; })));
      var first = dateInput(kind, "first");
      var weekday = el("p", { class: "hint" });
      function showWeekday() {
        weekday.textContent = kind.first ? t("days")[weekdayOf(kind.first)] : "";
      }
      first.addEventListener("input", showWeekday);
      showWeekday();
      card.appendChild(fieldRow(I.f("manualFirst"), first));
      card.appendChild(weekday);
      body.appendChild(card);
    });
    manualList(body, I.f("manualExtra"), manual.extra,
      function () { return { type: manual.types[0] ? manual.types[0].id : "", date: "" }; },
      function (item, remove) {
        return manualRow([[I.f("manualType"), typeSelect(item, false)],
          [I.f("manualDate"), dateInput(item, "date")]], remove);
      });
    manualList(body, I.f("manualSkip"), manual.skip,
      function () { return { type: "", date: "" }; },
      function (item, remove) {
        return manualRow([[I.f("manualType"), typeSelect(item, true)],
          [I.f("manualDate"), dateInput(item, "date")]], remove);
      });
    manualList(body, I.f("manualMoved"), manual.moves,
      function () { return { type: manual.types[0] ? manual.types[0].id : "", from: "", to: "" }; },
      function (item, remove) {
        return manualRow([[I.f("manualType"), typeSelect(item, false)],
          [I.f("manualFrom"), dateInput(item, "from")], [I.f("manualTo"), dateInput(item, "to")]], remove);
      });
  }

  function collectManual() {
    var dated = function (list, key) { return list.filter(function (x) { return x[key]; }); };
    return {
      rules: manual.types.filter(function (k) { return k.on; }).map(function (k) {
        return { type: k.id, frequency: k.frequency,
          weekday: MANUAL_WEEKDAYS[weekdayOf(k.first)], first: k.first };
      }),
      extra: dated(manual.extra, "date").map(function (x) { return { type: x.type, date: x.date }; }),
      skip: dated(manual.skip, "date").map(function (x) { return { type: x.type, date: x.date }; }),
      moves: manual.moves.filter(function (x) { return x.from && x.to; })
        .map(function (x) { return { type: x.type, from: x.from, to: x.to }; })
    };
  }

  function saveManual() {
    $("manual-error").hidden = true;
    var missing = manual.types.some(function (k) { return k.on && !k.first; });
    if (missing) { showManualError({ message: "invalid_date" }); return; }
    request({ op: "manual_save", schedule: collectManual() }).then(function () {
      closeManual();
      showStatusNote(I.f("manualSaved"));
      // The external calendars list, if open underneath, shows "Ritiri a mano" at once.
      if (!$("ics-overlay").hidden) loadIcs();
      // Home Assistant rebuilds the calendar of the pickups; the page reads it again after that.
      window.setTimeout(function () {
        refreshCalendars();
        if (!$("ics-overlay").hidden) loadIcs();
      }, 2500);
    }).catch(showManualError);
  }


  function closeIcs() {
    $("ics-overlay").hidden = true;
    if (!$("wizard-overlay").hidden) renderWizard();
  }

  function showIcsError(err) {
    $("ics-error").textContent = errorText(err);
    $("ics-error").hidden = false;
  }

  function loadIcs() {
    Promise.all([request({ op: "ics_list" }), request({ op: "config_get" })]).then(function (both) {
      state.icsCalendars = both[0].calendars || [];
      state.icsStyles = both[0].waste_styles || {};
      state.icsKinds = both[0].waste_kinds || {};
      state.icsTypes = (both[0].waste_types || []).map(function (t) { return Object.assign({}, t); });
      state.icsPersons = both[1].persons || [];
      renderIcs();
    }).catch(showIcsError);
  }

  function formatDay(iso) {
    var d = new Date(iso);
    var sep = dateSeparator();
    return pad(d.getDate()) + sep + pad(d.getMonth() + 1) + sep + d.getFullYear() + " " +
      showTime(pad(d.getHours()) + ":" + pad(d.getMinutes()), state.timeFormat);
  }

  function renderIcs() {
    var box = $("ics-body");
    box.textContent = "";
    if (!state.icsCalendars.length) box.appendChild(el("p", { class: "hint" }, I.f("icsEmpty")));
    state.icsCalendars.forEach(function (cal) { box.appendChild(icsCard(cal)); });
    box.appendChild(el("h3", {}, I.f("icsAddCalendar")));
    box.appendChild(icsForm());
    box.appendChild(el("h3", {}, I.f("wasteTypesTitle")));
    box.appendChild(wasteTypesForm());
  }

  // A glass button that opens the file chooser, with the chosen file's name beside it.
  function fileChooser(label, onFile) {
    var wrap = el("div", { class: "file-choice" });
    var input = el("input", { type: "file", accept: ".ics,text/calendar", class: "visually-hidden" });
    var name = el("span", { class: "file-name" }, I.f("icsNoFile"));
    var choose = button(label, "btn file-button", function () { input.click(); });
    input.addEventListener("change", function () {
      var file = input.files[0];
      name.textContent = file ? file.name : I.f("icsNoFile");
      if (file) onFile(file);
    });
    wrap.appendChild(choose);
    wrap.appendChild(name);
    wrap.appendChild(input);
    return wrap;
  }

  function icsCard(cal) {
    var card = el("section", { class: "notify-card ics-card" });
    card.style.setProperty("--ev", cal.color);
    var head = el("div", { class: "ics-head" });
    head.appendChild(el("span", { class: "ics-dot", "aria-hidden": "true" }));
    head.appendChild(el("h3", {}, cal.name));
    card.appendChild(head);
    card.appendChild(el("p", { class: "hint" }, icsTypeName(cal.type)));
    var actions = el("div", { class: "notify-tests" });
    if (cal.source === "manual") {
      // The pickups made by hand: no link, no file, nothing to refresh. "Modifica" reopens their window.
      // The list stays open underneath: closing the pickups returns to it.
      actions.appendChild(button(I.f("manualEdit"), "btn btn-primary", openManual));
      card.appendChild(actions);
      return card;
    }
    var status = cal.updated ? I.f("icsUpdated").replace("{d}", formatDay(cal.updated)) : I.f("icsNever");
    card.appendChild(el("p", { class: "hint" }, status));
    if (cal.error) card.appendChild(el("p", { class: "error", role: "alert" }, errorText({ code: cal.error })));
    if (cal.source === "link") {
      card.appendChild(el("p", { class: "hint ics-url" }, cal.url));
      actions.appendChild(button(I.f("icsRefresh"), "btn", function () {
        request({ op: "ics_refresh", calendar_id: cal.id }).then(function () {
          showStatusNote(I.f("icsRefreshed"));
          loadIcs();
        }).catch(showIcsError);
      }));
    } else {
      actions.appendChild(fileChooser(I.f("icsReplace"), function (file) {
        readIcsFile(file, function (text) {
          request({ op: "ics_replace", calendar_id: cal.id, content: text }).then(loadIcs).catch(showIcsError);
        });
      }));
    }
    actions.appendChild(button(I.f("icsRemove"), "btn", function () {
      askConfirm(I.f("icsRemoveAsk").replace("{name}", cal.name), I.f("icsRemove")).then(function (yes) {
        if (!yes) return;
        request({ op: "ics_remove", calendar_id: cal.id }).then(function () {
          showStatusNote(I.f("icsRemoved"));
          loadIcs();
        }).catch(showIcsError);
      });
    }));
    card.appendChild(actions);
    return card;
  }

  // A question in Family Hub's own window (the confirm window), with two answers.
  function askConfirm(text, yesLabel) {
    return new Promise(function (resolve) {
      $("confirm-text").textContent = text;
      $("confirm-yes").textContent = yesLabel;
      $("confirm-no").hidden = true;
      $("confirm-overlay").hidden = false;
      function done(value) {
        $("confirm-overlay").hidden = true;
        $("confirm-no").hidden = false;
        $("confirm-yes").textContent = I.f("confirmYes");
        resolve(value);
      }
      $("confirm-yes").onclick = function () { done(true); };
      $("confirm-cancel").onclick = function () { done(false); };
    });
  }

  // The file as text, if it is not too large. Too large: the server's error text is shown.
  function readIcsFile(file, done) {
    if (!file) return;
    if (file.size > ICS_MAX_BYTES) {
      showIcsError({ code: "too_large" });
      return;
    }
    var reader = new FileReader();
    reader.onload = function () { done(String(reader.result)); };
    reader.readAsText(file, "utf-8");
  }

  // iOS-style segmented control: "Da link" | "Da file".
  // 5, 10, 15, 30 and 60 minutes. A value saved before (for example 105 from the old number
  // field) is added as one more choice, "105 min", so it is seen and can be changed.
  function snoozeChoices(current) {
    var choices = [["5", "5"], ["10", "10"], ["15", "15"], ["30", "30"], ["60", "60"]];
    var value = Number(current);
    if (value > 0 && !choices.some(function (c) { return Number(c[0]) === value; })) {
      choices.push([String(value), value + " min"]);
    }
    return choices;
  }

  function segmented(options, value, onChange) {
    var group = el("div", { class: "segmented", role: "group" });
    options.forEach(function (opt) {
      var b = el("button", { type: "button", class: "segment", "aria-pressed": opt[0] === value ? "true" : "false" }, opt[1]);
      b.addEventListener("click", function () {
        Array.prototype.forEach.call(group.children, function (c) { c.setAttribute("aria-pressed", "false"); });
        b.setAttribute("aria-pressed", "true");
        onChange(opt[0]);
      });
      group.appendChild(b);
    });
    return group;
  }

  function icsForm() {
    var f = I.f;
    var form = el("form", { class: "notify-card ics-form" });
    var name = textInput("", function () {}, { maxlength: 60, "aria-label": f("icsName") });
    var kind = selectInput(ICS_TYPES.map(function (k) { return [k, icsTypeName(k)]; }), "altro", function () {});
    var color = colorInput("#64748B", function () {});
    var url = textInput("", function () {}, { type: "url", "aria-label": f("icsUrl"), placeholder: "https://" });
    var chosenFile = null;
    var mode = state.icsMode || "link";
    var linkRow = fieldRow(f("icsUrl"), url);
    var seg = segmented([["link", f("icsFromLink")], ["file", f("icsFromFile")]], mode, function (v) {
      mode = v;
      state.icsMode = v;
      showMode();
    });
    function showMode() {
      linkRow.hidden = mode !== "link";
      fileBox.hidden = mode !== "file";
    }
    // Choosing a file switches the form to "Da file", so the file is the one that is sent.
    var fileBox = fileChooser(f("icsChooseFile"), function (file) {
      chosenFile = file;
      mode = "file";
      state.icsMode = "file";
      Array.prototype.forEach.call(seg.children, function (c, i) {
        c.setAttribute("aria-pressed", i === 1 ? "true" : "false");
      });
      showMode();
    });
    form.appendChild(seg);
    form.appendChild(fieldRow(f("icsName"), name));
    form.appendChild(fieldRow(f("icsType"), kind));
    form.appendChild(fieldRow(f("icsColor"), color));
    var persons = el("div", { class: "switch-list" });
    var chosen = {};
    state.icsPersons.forEach(function (p) {
      persons.appendChild(switchRow(p.name, false, function (on) { chosen[p.id] = on; }));
    });
    form.appendChild(el("p", { class: "hint" }, f("icsPersons")));
    form.appendChild(persons);
    form.appendChild(linkRow);
    form.appendChild(fileBox);
    showMode();
    form.appendChild(button(f("icsSave"), "btn btn-primary", function () {
      var calendar = {
        name: name.value.trim(), type: kind.value, color: color.value,
        icon: "calendar", persons: Object.keys(chosen).filter(function (id) { return chosen[id]; })
      };
      var send = function (extra) {
        request(Object.assign({ op: "ics_add", calendar: calendar }, extra)).then(function () {
          showStatusNote(f("icsSaved"));
          loadIcs();
        }).catch(showIcsError);
      };
      if (mode === "link") {
        if (url.value.trim()) send({ url: url.value.trim() });
        else showIcsError({ code: "no_source" });
      } else if (chosenFile) {
        readIcsFile(chosenFile, function (text) { send({ content: text }); });
      } else {
        showIcsError({ code: "no_source" });
      }
    }));
    return form;
  }

  // The rubbish types, for the ICS calendars and the Home Assistant ones alike: label, icon
  // (Material Design icons included in the add-on), the text to look for in the title, colour.
  // "Importa da TrashCard" fills the list from a TrashCard on a dashboard; "Salva tipi" keeps it.
  var WASTE_ICON_CHOICES = ["mdi:trash-can-outline", "mdi:trash-can", "mdi:flower", "mdi:leaf",
    "mdi:sprout", "mdi:tree", "mdi:recycle", "mdi:newspaper-variant", "mdi:package-variant-closed",
    "mdi:bottle-wine-outline", "mdi:glass-fragile", "mdi:dump-truck"];

  function wasteTypesForm() {
    var f = I.f;
    var form = el("div", { class: "notify-card ics-form waste-types" });
    form.appendChild(el("p", { class: "hint" }, f("wtHint")));
    var list = el("div", { class: "waste-type-list" });
    form.appendChild(list);
    function paint() {
      list.textContent = "";
      state.icsTypes.forEach(function (type, index) { list.appendChild(wasteTypeRow(type, index, paint)); });
    }
    paint();
    var actions = el("div", { class: "actions" });
    actions.appendChild(button(f("wtAdd"), "btn", function () {
      state.icsTypes.push({ id: "", label: "", icon: "mdi:trash-can-outline", pattern: "", color: "#9C27B0" });
      paint();
    }));
    actions.appendChild(button(f("wtImport"), "btn", function () {
      request({ op: "trashcard_import" }).then(function (r) {
        if (!r.types || !r.types.length) { showStatusNote(f("wtNoCard")); return; }
        state.icsTypes = r.types;
        paint();
        showStatusNote(f("wtImported"));
      }).catch(showIcsError);
    }));
    actions.appendChild(button(f("wtSave"), "btn btn-primary", function () {
      request({ op: "ics_waste_types", types: state.icsTypes }).then(function () {
        showStatusNote(f("wtSaved"));
        loadIcs();
        refreshCalendars();
        refreshEvents();
      }).catch(function (err) {
        $("ics-error").textContent = errorText(err) + (err.message && err.message !== err.code ? " " + err.message : "");
        $("ics-error").hidden = false;
      });
    }));
    form.appendChild(actions);
    return form;
  }

  function wasteTypeRow(type, index, repaint) {
    var f = I.f;
    var row = el("div", { class: "waste-type" });
    row.style.setProperty("--ev", type.color);
    var preview = wasteIcon(type.icon);
    preview.classList.add("waste-preview");
    row.appendChild(preview);
    row.appendChild(fieldRow(f("wtLabel"), textInput(type.label, function (v) { type.label = v; }, { maxlength: 30 })));
    var icons = WASTE_ICON_CHOICES.slice();
    if (icons.indexOf(type.icon) === -1) icons.push(type.icon);
    row.appendChild(fieldRow(f("wtIcon"), selectInput(icons.map(function (i) { return [i, i.slice(4)]; }), type.icon, function (v) {
      type.icon = v;
      repaint();
    })));
    row.appendChild(fieldRow(f("wtPattern"), textInput(type.pattern, function (v) { type.pattern = v; }, { maxlength: 200, placeholder: "Bioabfall, Bio" })));
    row.appendChild(fieldRow(f("wtColor"), colorInput(type.color, function (v) {
      type.color = v;
      row.style.setProperty("--ev", v);
    })));
    row.appendChild(button(f("wtRemove"), "btn", function () {
      state.icsTypes.splice(index, 1);
      repaint();
    }));
    return row;
  }

  // The colour of each rubbish kind (kept for older integrations without types).
  function wasteColorsForm() {
    var f = I.f;
    var form = el("form", { class: "notify-card ics-form" });
    var inputs = {};
    Object.keys(state.icsKinds || {}).forEach(function (kind) {
      var input = colorInput((state.icsStyles || {})[kind] || "#64748B", function () {});
      inputs[kind] = input;
      var row = el("div", { class: "waste-row" });
      row.appendChild(wasteIcon(kind));
      row.appendChild(el("span", { class: "waste-label" }, state.icsKinds[kind].label));
      row.appendChild(input);
      form.appendChild(row);
    });
    form.appendChild(button(f("icsSaveColors"), "btn btn-primary", function () {
      var styles = {};
      Object.keys(inputs).forEach(function (kind) { styles[kind] = inputs[kind].value; });
      request({ op: "ics_styles", styles: styles }).then(function () {
        showStatusNote(f("icsColorsSaved"));
        loadIcs();
        // The week shows the new colours at once.
        refreshCalendars();
        refreshEvents();
      }).catch(showIcsError);
    }));
    return form;
  }


  // ---- month view: find the free time --------------------------------------------
  // "Settimana | Mese" in the top bar; the choice stays on this screen. Each day of the month
  // shows up to three appointments and a bar of how busy it is between 07:00 and 21:00.
  // Rubbish, holidays and other external calendars are shown but do not count; shifts do.
  // A person filter keeps that person's events, their shifts and the family's (no persons).
  // Tapping a day opens it hour by hour, with the free slots of 30 minutes or more; tapping a
  // free slot opens "Nuovo evento" with the date and time filled in.

  var DAY_FROM = 7 * 60;
  var DAY_TO = 21 * 60;
  var MIN_FREE = 30;

  function loadPerson() {
    try {
      return window.localStorage.getItem("fh_person") || "";
    } catch (err) {
      return "";
    }
  }

  // "Tutti · Mamma · Papà …": the person chosen filters every view (that person's events and
  // shifts, and the family's events without persons). Guests are not offered.
  function renderPersonsBar() {
    var box = $("persons-bar");
    if (!box) return;
    box.textContent = "";
    box.setAttribute("aria-label", I.f("personFilter"));
    var people = personList().filter(function (p) { return p.role !== "guest" || p.has_shifts; });
    if (state.monthPerson && !people.some(function (p) { return p.id === state.monthPerson; })) state.monthPerson = "";
    [{ id: "", name: I.f("personAll") }].concat(people).forEach(function (p, i) {
      var on = (state.monthPerson || "") === p.id;
      var chip = el("button", { type: "button", class: "person-chip" + (on ? " on" : ""), "data-person": p.id,
        "aria-pressed": on ? "true" : "false" });
      if (p.id) chip.style.setProperty("--person", personColor(p, i - 1));
      if (p.id) chip.appendChild(el("span", { class: "person-dot", "aria-hidden": "true" }));
      chip.appendChild(document.createTextNode(p.name));
      chip.addEventListener("click", function () { choosePerson(p.id); });
      box.appendChild(chip);
    });
  }

  function choosePerson(id) {
    state.monthPerson = id;
    try {
      window.localStorage.setItem("fh_person", id);
    } catch (err) {
      /* a private window: the choice lasts this visit only */
    }
    renderPersonsBar();
    if (state.view === "month" && $("month-scroll")) {
      repaintMonths();
      if ($("month-day-panel") && state.selectedDay) selectDay(state.selectedDay);
    } else {
      renderWeek();
    }
  }

  function personColor(p, index) {
    return (p && p.color) || PALETTE[(index < 0 ? 0 : index) % PALETTE.length];
  }

  // The coloured dots of an event's persons.
  function personDots(ids) {
    var box = el("span", { class: "person-dots", "aria-hidden": "true" });
    var people = personList();
    (ids || []).forEach(function (id) {
      var i = people.map(function (p) { return p.id; }).indexOf(id);
      if (i === -1) return;
      var dot = el("span", { class: "person-dot" });
      dot.style.background = personColor(people[i], i);
      dot.setAttribute("title", people[i].name);
      box.appendChild(dot);
    });
    return box;
  }

  function loadView() {
    try {
      var saved = window.localStorage.getItem("fh_view");
      return saved === "month" || saved === "list" ? saved : "week";
    } catch (err) {
      return "week";
    }
  }

  function saveView(view) {
    try {
      window.localStorage.setItem("fh_view", view);
    } catch (err) {
      /* a private window: the choice lasts this visit only */
    }
  }

  function firstOfMonth(d) {
    return new Date(d.getFullYear(), d.getMonth(), 1);
  }

  // The 6 weeks shown for the month, starting on the family's first day of the week.
  function monthGridStart(month) {
    return addDays(month, -weekdayOffset(month));
  }

  function setView(view) {
    toggleMenu(false);
    state.view = view;
    window.scrollTo(0, 0);  // each view starts at its top (the phone's page may have scrolled)
    saveView(view);
    paintViewSwitch();
    refreshEvents();
  }

  function paintViewSwitch() {
    var box = $("view-switch");
    if (!box) return;
    Array.prototype.forEach.call(box.querySelectorAll("[data-view]"), function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-view") === state.view ? "true" : "false");
    });
    Array.prototype.forEach.call(document.querySelectorAll("#tabbar [data-tab]"), function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-tab") === state.view ? "true" : "false");
    });
  }

  // Events with this person, events without persons (the family's), and every external event.
  var NOT_BUSY = ["rifiuti", "vacanze_scuola", "vacanze_asilo", "festivita", "spese"];

  function notBusyType(it) {
    return NOT_BUSY.indexOf(it.type || "") !== -1;
  }

  // Rubbish and holidays are everyone's; any other event belongs to its persons, or to the
  // family when it has none (Home Assistant calendars get theirs in Fonti).
  function forPerson(items) {
    var person = state.monthPerson;
    if (!person) return items;
    return items.filter(function (it) {
      var ids = it.ev.person_ids || [];
      return notBusyType(it) || !ids.length || ids.indexOf(person) !== -1;
    });
  }

  function counts(it) {
    return !notBusyType(it) && !isAllDay(it.ev.start);
  }

  // Minutes from midnight of the day, kept between 07:00 and 21:00.
  function minutesIn(key, iso) {
    var dayStart = new Date(key + "T00:00:00").getTime();
    var m = Math.round((new Date(iso).getTime() - dayStart) / 60000);
    return Math.max(DAY_FROM, Math.min(DAY_TO, m));
  }

  // The busy stretches of a day (merged), between 07:00 and 21:00.
  function busyIntervals(items, key) {
    var spans = items.filter(counts).map(function (it) {
      return [minutesIn(key, it.ev.start), minutesIn(key, it.ev.end || it.ev.start)];
    }).filter(function (s) { return s[1] > s[0]; }).sort(function (a, b) { return a[0] - b[0]; });
    var merged = [];
    spans.forEach(function (s) {
      var last = merged[merged.length - 1];
      if (last && s[0] <= last[1]) last[1] = Math.max(last[1], s[1]);
      else merged.push([s[0], s[1]]);
    });
    return merged;
  }

  function busyMinutes(items, key) {
    return busyIntervals(items, key).reduce(function (sum, s) { return sum + s[1] - s[0]; }, 0);
  }

  // Free stretches of at least 30 minutes between the busy ones.
  function freeSlots(items, key) {
    var slots = [];
    var at = DAY_FROM;
    busyIntervals(items, key).forEach(function (s) {
      if (s[0] - at >= MIN_FREE) slots.push([at, s[0]]);
      at = Math.max(at, s[1]);
    });
    if (DAY_TO - at >= MIN_FREE) slots.push([at, DAY_TO]);
    return slots;
  }

  function hhmm(minutes) {
    return pad(Math.floor(minutes / 60)) + ":" + pad(minutes % 60);
  }

  function hoursText(minutes) {
    var h = minutes / 60;
    return (Math.round(h * 10) / 10).toLocaleString(I.lang);
  }

  // Months one under the other, from 3 months back to 12 ahead (more are added at the end).
  // Each month's events are read when the month comes near the screen; its title stays at
  // the top while its days scroll. "Oggi" goes back to this month; the arrows jump one month.
  var MONTHS_BACK = 3;
  var MONTHS_AHEAD = 12;

  function monthKey(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1); }

  function monthOf(key) {
    var p = key.split("-");
    return new Date(Number(p[0]), Number(p[1]) - 1, 1);
  }

  // Every loaded month's events together (the months do not overlap): for the days and the
  // day view.
  function monthEvents() {
    var all = {};
    Object.keys(state.monthLoaded).forEach(function (key) {
      var events = state.monthLoaded[key];
      Object.keys(events).forEach(function (entity) {
        all[entity] = (all[entity] || []).concat(events[entity]);
      });
    });
    return all;
  }

  function renderMonth(week) {
    var compact = state.mode === "phone";
    week.className = "week month" + (compact ? " compact" : "");
    var scroller = el("div", { class: "month-scroll", id: "month-scroll", tabindex: "0",
      "aria-label": I.f("viewMonth") });
    week.appendChild(scroller);
    var now = firstOfMonth(new Date());
    var from = new Date(now.getFullYear(), now.getMonth() - MONTHS_BACK, 1);
    for (var i = 0; i <= MONTHS_BACK + MONTHS_AHEAD; i++) {
      scroller.appendChild(monthBlock(new Date(from.getFullYear(), from.getMonth() + i, 1)));
    }
    fitToScreen(scroller);
    if (compact) scroller.style.maxHeight = Math.round(parseInt(scroller.style.maxHeight, 10) * 0.55) + "px";
    // The height of a day cell, so that a month's weeks fill the scrolling area.
    state.cellHeight = scroller.clientHeight - (compact ? 70 : 96);
    Array.prototype.forEach.call(scroller.querySelectorAll(".month-view"), function (grid) {
      grid.style.setProperty("--cell-h", cellHeightFor(monthOf(grid.parentNode.getAttribute("data-month"))) + "px");
    });
    watchMonths(scroller);
    // The user scrolls: no month is kept at the top any more.
    ["wheel", "touchstart", "pointerdown"].forEach(function (type) {
      scroller.addEventListener(type, function () { state.monthPin = null; }, { passive: true });
    });
    scroller.addEventListener("keydown", function (e) {
      if (e.key === "PageDown") { e.preventDefault(); jumpMonth(1); }
      if (e.key === "PageUp") { e.preventDefault(); jumpMonth(-1); }
    });
    scroller.addEventListener("scroll", function () { window.requestAnimationFrame(updatePeriodTitle); }, { passive: true });
    if (compact) {
      var panel = el("div", { class: "month-day-panel", id: "month-day-panel" });
      week.appendChild(panel);
      selectDay(state.selectedDay || ymd(new Date()));
    }
    scrollToMonth(monthKey(state.monthStart), false);
  }

  function fitToScreen(box) {
    var top = box.getBoundingClientRect().top;
    box.style.maxHeight = Math.max(240, window.innerHeight - top - 8) + "px";
  }

  function monthBlock(month) {
    var key = monthKey(month);
    var block = el("section", { class: "month-block", "data-month": key });
    block.appendChild(el("h2", { class: "month-title" },
      month.toLocaleDateString(I.lang, { month: "long", year: "numeric" })));
    var grid = el("div", { class: "month-view" });
    block.appendChild(grid);
    paintMonthGrid(grid, month);
    if (state.monthLoaded[key]) block.classList.add("loaded");
    return block;
  }

  // Load the months that come near the screen; add more months at the end.
  function watchMonths(scroller) {
    if (state.monthObserver) state.monthObserver.disconnect();
    if (!("IntersectionObserver" in window)) {
      Array.prototype.forEach.call(scroller.children, function (b) { loadMonth(b); });
      return;
    }
    state.monthObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        loadMonth(entry.target);
        if (entry.target === scroller.lastElementChild) {
          var last = monthOf(entry.target.getAttribute("data-month"));
          for (var i = 1; i <= 6; i++) {
            var block = monthBlock(new Date(last.getFullYear(), last.getMonth() + i, 1));
            scroller.appendChild(block);
            state.monthObserver.observe(block);
          }
        }
      });
    }, { root: scroller, rootMargin: "400px 0px" });
    Array.prototype.forEach.call(scroller.children, function (b) { state.monthObserver.observe(b); });
  }

  function loadMonth(block) {
    var key = block.getAttribute("data-month");
    if (state.monthLoaded[key] || state.monthLoading[key]) return;
    state.monthLoading[key] = true;
    var month = monthOf(key);
    var next = new Date(month.getFullYear(), month.getMonth() + 1, 1);
    request({ op: "events", start: ymd(month) + " 00:00:00", end: ymd(next) + " 00:00:00" })
      .then(function (events) {
        var scroller = $("month-scroll");
        var anchorKey = scroller ? (state.monthPin || monthAtTop()) : null;
        var anchor = anchorKey && scroller.querySelector(".month-block[data-month='" + anchorKey + "']");
        var before = anchor ? anchor.getBoundingClientRect().top : 0;
        state.monthLoaded[key] = events;
        delete state.monthLoading[key];
        paintMonthGrid(block.querySelector(".month-view"), month);
        block.classList.add("loaded");
        if (state.selectedDay && state.selectedDay.slice(0, 7) === key && $("month-day-panel")) selectDay(state.selectedDay);
        // The month in view stays where it was, whatever loads above it.
        if (anchor) scroller.scrollTop += anchor.getBoundingClientRect().top - before;
      })
      .catch(function () { delete state.monthLoading[key]; });
  }

  function repaintMonths() {
    Array.prototype.forEach.call(document.querySelectorAll(".month-block"), function (block) {
      paintMonthGrid(block.querySelector(".month-view"), monthOf(block.getAttribute("data-month")));
    });
  }

  function scrollToMonth(key, smooth) {
    var scroller = $("month-scroll");
    var block = scroller && scroller.querySelector(".month-block[data-month='" + key + "']");
    if (!block) return;
    state.monthStart = monthOf(key);
    // Kept at the top while the months around it are read (until the user scrolls).
    state.monthPin = smooth ? null : key;
    var top = scroller.scrollTop + block.getBoundingClientRect().top - scroller.getBoundingClientRect().top;
    scroller.scrollTo({ top: top, behavior: smooth ? "smooth" : "auto" });
  }

  // The month whose title is at the top now.
  function monthAtTop() {
    var scroller = $("month-scroll");
    if (!scroller) return monthKey(state.monthStart);
    var top = scroller.getBoundingClientRect().top + 2;
    var found = null;
    Array.prototype.forEach.call(scroller.querySelectorAll(".month-block"), function (b) {
      if (b.getBoundingClientRect().top <= top) found = b;
    });
    return found ? found.getAttribute("data-month") : monthKey(state.monthStart);
  }

  function jumpMonth(direction) {
    var at = monthOf(monthAtTop());
    scrollToMonth(monthKey(new Date(at.getFullYear(), at.getMonth() + direction, 1)), false);
  }

  function paintMonthGrid(grid, month) {
    var f = I.f;
    var compact = state.mode === "phone";
    grid.textContent = "";
    orderedDays(t("days")).forEach(function (name) {
      grid.appendChild(el("div", { class: "month-dow" }, name));
    });
    var events = state.monthLoaded[monthKey(month)] || {};
    var byDay = eventsByDay(events);
    var today = ymd(new Date());
    var lead = weekdayOffset(month);
    for (var p = 0; p < lead; p++) grid.appendChild(el("span", { class: "month-pad", "aria-hidden": "true" }));
    var days = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
    for (var i = 0; i < days; i++) {
      var day = addDays(month, i);
      var key = ymd(day);
      var items = forPerson(byDay[key] || []);
      var busy = busyMinutes(items, key);
      var cell = el("button", { type: "button", class: "month-day" + (key === today ? " today" : ""),
        "data-day": key, "data-busy": String(busy),
        "aria-label": day.toLocaleDateString(I.lang, { weekday: "long", day: "numeric", month: "long" }) });
      var top = el("span", { class: "month-top" });
      top.appendChild(el("span", { class: "month-num" }, String(day.getDate())));
      var bar = el("span", { class: "occ", title: f("busyHours").replace("{h}", hoursText(busy)) });
      var fill = el("span", { class: "occ-fill" });
      fill.style.width = Math.round(busy / (DAY_TO - DAY_FROM) * 100) + "%";
      bar.appendChild(fill);
      top.appendChild(bar);
      cell.appendChild(top);
      if (compact) {
        var dots = el("span", { class: "month-dots" });
        var colors = [];
        items.forEach(function (it) { (it.colors || [it.color]).forEach(function (c) { colors.push(c); }); });
        colors.slice(0, 5).forEach(function (color) {
          var dot = el("span", { class: "month-dot" });
          dot.style.background = color;
          dots.appendChild(dot);
        });
        cell.appendChild(dots);
      } else {
        // Every event is drawn; fitMonthCells hides the ones that do not fit and counts them.
        items.forEach(function (it) {
          var line = el("span", { class: "month-ev" + (it.ev.external ? " external" : "") + (isHoliday(it) ? " holiday" : "") });
          line.style.setProperty("--ev", eventColor(it));
          var time = isAllDay(it.ev.start) ? "" : timeOf(it.ev.start) + " ";
          line.textContent = time + shownTitle(it.ev);
          if ((it.colors || []).length > 1) line.appendChild(calendarDots(it));
          line.setAttribute("role", "button");
          line.addEventListener("click", function (e) {
            e.stopPropagation();
            openCard(it);
          });
          cell.appendChild(line);
        });
        // "+N altri" sits in the day's top row, beside the number: it takes no line of its own.
        var more = el("span", { class: "month-more" }, "");
        more.hidden = true;
        top.appendChild(more);
      }
      if (compact && key === state.selectedDay) cell.classList.add("selected");
      cell.addEventListener("click", (function (k) {
        return function () {
          // Phone: the day below the month; tablet: the day in a window.
          if (state.mode === "phone" && $("month-day-panel")) selectDay(k);
          else openDay(k);
        };
      })(key));
      grid.appendChild(cell);
    }
    if (state.cellHeight) grid.style.setProperty("--cell-h", cellHeightFor(month) + "px");
    if (!compact) window.requestAnimationFrame(function () { fitMonthCells(grid); });
  }

  // Each day shows as many of its appointments as its cell has room for, then "+N altri" with
  // the number that are not shown. Measured on the screen, so it fits whatever the font is.
  function fitMonthCells(grid) {
    Array.prototype.forEach.call(grid.querySelectorAll(".month-day"), function (cell) {
      var lines = Array.prototype.slice.call(cell.querySelectorAll(".month-ev"));
      var more = cell.querySelector(".month-more");
      if (!more) return;
      var shown = lines.length;
      function paint() {
        lines.forEach(function (line, i) { line.hidden = i >= shown; });
        var hidden = lines.length - shown;
        more.hidden = hidden === 0;
        more.textContent = I.f("moreEvents").replace("{n}", String(hidden));
      }
      paint();
      while (shown > 0 && cell.scrollHeight > cell.clientHeight + 1) {
        shown -= 1;
        paint();
      }
    });
  }

  // The month's weeks fill the screen (then the next month follows).
  function cellHeightFor(month) {
    var rows = Math.ceil((weekdayOffset(month) + new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate()) / 7);
    return Math.max(state.mode === "phone" ? 40 : 64, Math.floor(state.cellHeight / rows) - 6);
  }

  // Phone: the chosen day under the month, with its appointments and free time.
  function selectDay(key) {
    state.selectedDay = key;
    Array.prototype.forEach.call(document.querySelectorAll(".month-day.selected"), function (c) { c.classList.remove("selected"); });
    var cell = document.querySelector(".month-day[data-day='" + key + "']");
    if (cell) cell.classList.add("selected");
    var panel = $("month-day-panel");
    if (!panel) return;
    panel.textContent = "";
    panel.appendChild(el("h3", { class: "panel-title" }, fmtDay(parseLocalDay(key), { weekday: "long", day: "numeric", month: "long" })));
    panel.appendChild(dayBody(key, function () {}));
  }

  // ---- list view: every appointment of the next 12 months --------------------------
  // By month and day, with time, title, calendar colour and persons. The person filter of the
  // month view applies; rubbish is hidden unless "Mostra rifiuti" is on. A tap opens the card.

  function renderList(week) {
    var f = I.f;
    week.className = "week list-view";
    var head = el("div", { class: "month-head" });
    head.appendChild(switchRow(f("showWaste"), !!state.listWaste, function (on) {
      state.listWaste = on;
      renderWeek();
    }));
    // Adults only: the appointments marked "Privato", to check them and take the mark off where it
    // is not wanted. Nothing is changed by the list itself.
    if (state.role === "adult") {
      head.appendChild(switchRow(f("listPrivateOnly"), !!state.listPrivate, function (on) {
        state.listPrivate = on;
        renderWeek();
      }));
    }
    week.appendChild(head);
    var body = el("div", { class: "list-scroll", id: "list-scroll", tabindex: "0" });
    week.appendChild(body);
    fitToScreen(body);
    var byDay = eventsByDay(state.events);
    var today = ymd(new Date());
    var keys = Object.keys(byDay).filter(function (k) { return k >= today; }).sort();
    var shownMonth = "";
    var count = 0;
    keys.forEach(function (key) {
      var items = forPerson(byDay[key]).filter(function (it) {
        return (state.listWaste || !(it.ev.waste || it.type === "rifiuti")) && (!state.listPrivate || !!it.ev.private);
      });
      if (!items.length) return;
      var day = parseLocalDay(key);
      var mk = key.slice(0, 7);
      if (mk !== shownMonth) {
        shownMonth = mk;
        body.appendChild(el("h2", { class: "list-month" }, day.toLocaleDateString(I.lang, { month: "long", year: "numeric" })));
      }
      var section = el("section", { class: "list-day", "data-day": key });
      section.appendChild(el("h3", { class: "list-date" + (key === today ? " today" : "") },
        day.toLocaleDateString(I.lang, { weekday: "long", day: "numeric", month: "long" })));
      items.forEach(function (it) {
        count++;
        var row = el("button", { type: "button", class: "list-row" });
        row.style.setProperty("--ev", eventColor(it));
        row.appendChild(el("span", { class: "list-time" }, isAllDay(it.ev.start) ? I.f("allDayLabel") : timeOf(it.ev.start)));
        var title = el("span", { class: "list-title" });
        if (it.ev.waste) title.appendChild(wasteIcon(it.ev.waste_icon || it.ev.waste));
        title.appendChild(document.createTextNode(shownTitle(it.ev)));
        if ((it.colors || []).length > 1) title.appendChild(calendarDots(it));
        row.appendChild(title);
        var names = (it.ev.person_ids || []).map(personName).filter(function (n) { return n; });
        row.appendChild(el("span", { class: "list-persons" }, names.join(", ")));
        row.addEventListener("click", function () { openCard(it); });
        section.appendChild(row);
      });
      body.appendChild(section);
    });
    if (!count) body.appendChild(el("p", { class: "hint" }, f("listEmpty")));
  }

  function canAdd() {
    if (state.role === "invited") return !!(state.me && state.me.caps && state.me.caps.add);
    return state.role === "adult" || state.role === "shared" || state.role === "child";
  }

  // The lists of an invited guest that may only read them.
  function listsReadOnly() {
    return state.role === "guest"
      || (state.role === "invited" && !(state.me && state.me.caps && state.me.caps.lists_edit));
  }

  // One day, hour by hour from 07:00 to 21:00: busy blocks and free slots.
  function openDay(key) {
    var f = I.f;
    var old = document.querySelector(".day-overlay");
    if (old) old.remove();
    var box = el("div", { class: "overlay day-overlay", role: "dialog", "aria-label": key });
    var panel = el("div", { class: "dialog dayview" });
    panel.appendChild(el("h2", {}, new Date(key + "T12:00:00").toLocaleDateString(I.lang,
      { weekday: "long", day: "numeric", month: "long" })));
    var body = el("div", { class: "dialog-body dayview-body" });
    body.appendChild(dayBody(key, function () { box.remove(); }));
    panel.appendChild(body);
    var foot = el("div", { class: "dialog-foot actions" });
    foot.appendChild(button(f("cardClose"), "btn", function () { box.remove(); }));
    panel.appendChild(foot);
    box.appendChild(panel);
    box.addEventListener("click", function (e) { if (e.target === box) box.remove(); });
    document.body.appendChild(box);
  }

  // The day hour by hour (07:00-21:00): appointments (tap: the card) and free time of 30 minutes
  // or more (tap: "Nuovo evento" at that time). ``leave`` closes what shows the day.
  function dayBody(key, leave) {
    var f = I.f;
    var source = state.view === "month" ? monthEvents() : state.events;
    var items = forPerson(eventsByDay(source)[key] || []);
    var body = el("div", { class: "day-body" });
    function card(it) {
      return function () {
        leave();
        openCard(it);
      };
    }
    // All-day and external events: shown, but they do not take time.
    items.filter(function (it) { return !counts(it); }).forEach(function (it) {
      var line = el("button", { type: "button", class: "day-note" });
      line.style.setProperty("--ev", eventColor(it));
      if (it.ev.waste) line.appendChild(wasteIcon(it.ev.waste_icon || it.ev.waste));
      line.appendChild(document.createTextNode((isAllDay(it.ev.start) ? "" : timeOf(it.ev.start) + " ") + shownTitle(it.ev)));
      line.addEventListener("click", card(it));
      body.appendChild(line);
    });
    var timed = items.filter(counts);
    var free = freeSlots(items, key);
    var busy = busyIntervals(items, key);
    var parts = busy.map(function (s) { return { kind: "busy", from: s[0], to: s[1] }; })
      .concat(free.map(function (s) { return { kind: "free", from: s[0], to: s[1] }; }))
      .sort(function (a, b) { return a.from - b.from; });
    if (!free.length) body.appendChild(el("p", { class: "hint" }, f("noFreeSlot")));
    else if (canAdd()) body.appendChild(el("p", { class: "hint" }, f("dayHint")));
    var timeline = el("div", { class: "timeline" });
    parts.forEach(function (part) {
      var height = Math.max(44, Math.round((part.to - part.from) * 0.45)) + "px";
      var range = showTime(hhmm(part.from), state.timeFormat) + "–" + showTime(hhmm(part.to), state.timeFormat);
      if (part.kind === "busy") {
        var block = el("div", { class: "busy-block" });
        block.style.minHeight = height;
        block.appendChild(el("span", { class: "slot-time" }, range));
        timed.filter(function (it) {
          return minutesIn(key, it.ev.start) < part.to && minutesIn(key, it.ev.end || it.ev.start) > part.from;
        }).forEach(function (it) {
          var name = el("button", { type: "button", class: "busy-name" }, timeOf(it.ev.start) + " " + shownTitle(it.ev));
          name.style.setProperty("--ev", eventColor(it));
          name.addEventListener("click", card(it));
          block.appendChild(name);
        });
        timeline.appendChild(block);
      } else {
        var slot = el("button", { type: "button", class: "free-slot", "data-from": hhmm(part.from), "data-to": hhmm(part.to) },
          f("freeSlot") + " " + range);
        slot.style.minHeight = height;
        if (!canAdd()) slot.disabled = true;
        slot.addEventListener("click", function () {
          leave();
          openFormAt(key, part.from, Math.min(part.from + 60, part.to));
        });
        timeline.appendChild(slot);
      }
    });
    body.appendChild(timeline);
    return body;
  }

  // "Nuovo evento" on a day (a tap on the free part of a day in the week).
  function openFormOnDay(key) {
    openForm(null);
    var form = $("event-form");
    form.elements.date.value = showDate(key);
    loadDayCache(parseLocalDay(key)).then(function () { updateDayInfo(form); });
  }

  // "Nuovo evento" for a free slot: the date and times are filled in (and the person chosen).
  function openFormAt(key, from, to) {
    openForm(null);
    var form = $("event-form");
    form.elements.all_day.checked = false;
    form.elements.all_day.dispatchEvent(new Event("change"));
    form.elements.date.value = showDate(key);
    form.elements.start_time.value = showTime(hhmm(from), state.timeFormat);
    form.elements.end_time.value = showTime(hhmm(to), state.timeFormat);
    if (state.monthPerson) {
      renderEventPersons([state.monthPerson]);
      ensureNotifyData().then(function () {
        state.eventNotify = notifyFromPersons([state.monthPerson]);
        renderEventNotify();
      });
    }
    loadDayCache(parseLocalDay(key)).then(function () { updateDayInfo(form); });
  }

  // ---- weather -------------------------------------------------------------------
  // The weather entity the guide chose: now (top bar) and the daily forecast (each day's
  // column, and the phone's Today and Tomorrow). Icons are drawn here, in the page itself.

  var WX_PATHS = {
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    moon: '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    cloud: '<path d="M7 18h10a4 4 0 0 0 0-8 5.5 5.5 0 0 0-10.6 1.5A3.2 3.2 0 0 0 7 18z"/>',
    partly: '<circle cx="9" cy="8" r="3"/><path d="M9 2v1.2M3 8h1.2M4.6 3.6l.9.9M13.4 3.6l-.9.9"/><path d="M9 18h9a3.5 3.5 0 0 0 0-7 4.8 4.8 0 0 0-9.1 1.3A2.8 2.8 0 0 0 9 18z"/>',
    rain: '<path d="M7 15h10a4 4 0 0 0 0-8 5.5 5.5 0 0 0-10.6 1.5A3.2 3.2 0 0 0 7 15z"/><path d="M8 18l-1 3M12 18l-1 3M16 18l-1 3"/>',
    snow: '<path d="M7 15h10a4 4 0 0 0 0-8 5.5 5.5 0 0 0-10.6 1.5A3.2 3.2 0 0 0 7 15z"/><path d="M8 19h.01M12 20h.01M16 19h.01" stroke-width="2.6"/>',
    fog: '<path d="M3 8h18M5 12h14M3 16h18M6 20h12"/>',
    thunder: '<path d="M7 15h10a4 4 0 0 0 0-8 5.5 5.5 0 0 0-10.6 1.5A3.2 3.2 0 0 0 7 15z"/><path d="M13 14l-2 4h3l-2 4"/>',
    wind: '<path d="M3 8h11a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h7"/>',
    hail: '<path d="M7 15h10a4 4 0 0 0 0-8 5.5 5.5 0 0 0-10.6 1.5A3.2 3.2 0 0 0 7 15z"/><circle cx="8" cy="19" r="1"/><circle cx="12" cy="20" r="1"/><circle cx="16" cy="19" r="1"/>'
  };

  var WX_KIND = {
    sunny: "sun", "clear-night": "moon", cloudy: "cloud", exceptional: "cloud",
    partlycloudy: "partly", rainy: "rain", pouring: "rain", snowy: "snow", "snowy-rainy": "snow",
    fog: "fog", lightning: "thunder", "lightning-rainy": "thunder", windy: "wind",
    "windy-variant": "wind", hail: "hail"
  };

  function weatherIcon(condition) {
    var span = el("span", { class: "wx-icon", "aria-hidden": "true" });
    var kind = WX_KIND[condition] || "cloud";
    span.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" ' +
      'stroke-linecap="round" stroke-linejoin="round">' + WX_PATHS[kind] + "</svg>";
    return span;
  }

  function loadWeather() {
    request({ op: "weather" }).then(function (weather) {
      state.weather = weather;
      renderWeatherNow();
      renderWeatherDays();
      renderWeek();
    }).catch(function () {
      state.weather = null;
      renderWeatherNow();
      renderWeatherDays();
    });
  }

  function renderWeatherNow() {
    var box = $("weather-now");
    box.textContent = "";
    var w = state.weather;
    box.hidden = !w || w.temperature == null;
    if (box.hidden) return;
    box.appendChild(weatherIcon(w.condition));
    var text = el("span", { class: "wx-text" });
    text.appendChild(el("strong", {}, Math.round(w.temperature) + w.unit));
    text.appendChild(el("span", { class: "wx-cond" }, " " + I.w.cond(w.condition)));
    box.appendChild(text);
  }

  // The next three days in the top bar, beside the current weather: short day name, icon,
  // high and low. Always shown when there is a forecast for them.
  function renderWeatherDays() {
    paintWeatherDays($("weather-days"));
    paintWeatherDays($("weather-days-sub"));
  }

  function paintWeatherDays(box) {
    if (!box) return;
    box.textContent = "";
    var today = ymd(new Date());
    var list = state.weather && state.weather.forecast ? state.weather.forecast : [];
    var next = list.filter(function (f) { return String(f.datetime).slice(0, 10) > today; }).slice(0, 3);
    box.hidden = next.length === 0;
    next.forEach(function (f) {
      var day = new Date(String(f.datetime).slice(0, 10) + "T12:00:00");
      var cell = el("div", { class: "wx-day", title: I.w.cond(f.condition) });
      cell.appendChild(el("span", { class: "wx-day-name" }, day.toLocaleDateString(I.lang, { weekday: "short" })));
      cell.appendChild(weatherIcon(f.condition));
      var temps = el("span", { class: "wx-temps" });
      if (f.temperature != null) temps.appendChild(el("span", { class: "wx-max" }, Math.round(f.temperature) + "°"));
      if (f.templow != null) temps.appendChild(el("span", { class: "wx-min" }, Math.round(f.templow) + "°"));
      cell.appendChild(temps);
      box.appendChild(cell);
    });
  }

  // Forecast by day (yyyy-mm-dd): the high and low, and the condition.
  function forecastOn(key) {
    var list = state.weather && state.weather.forecast ? state.weather.forecast : [];
    for (var i = 0; i < list.length; i++) {
      if (String(list[i].datetime).slice(0, 10) === key) return list[i];
    }
    return null;
  }

  // The day's weather under its number: icon, high and low. Days without a forecast: nothing.
  function dayWeather(key) {
    var f = forecastOn(key);
    if (!f) return null;
    var row = el("div", { class: "day-weather" });
    row.appendChild(weatherIcon(f.condition));
    if (f.temperature != null) row.appendChild(el("span", { class: "wx-max" }, Math.round(f.temperature) + "°"));
    if (f.templow != null) row.appendChild(el("span", { class: "wx-min" }, Math.round(f.templow) + "°"));
    row.setAttribute("title", I.w.cond(f.condition));
    return row;
  }

  // ---- notification settings ("Avvisi") ------------------------------------------
  // Each person's phone, Echo speakers, channels, volume and quiet hours. Adults see everyone,
  // a child only their own, a guest nothing. The server checks every save.

  var CHANNEL_KEYS = ["phone", "alexa", "tablet"];

  function loadNotifyOptions(data) {
    state.notifyServices = data.services;
    state.notifyUsers = data.users || [];
  }

  // A choice list that still shows a value the family once chose, even if it has gone missing.
  function withCurrent(options, value) {
    if (value && !options.some(function (o) { return o[0] === value; })) {
      options.push([value, value + " · " + I.f("missingService")]);
    }
    return options;
  }

  function userSelect(value, onChange) {
    var options = [["", I.f("noUser")]];
    state.notifyUsers.forEach(function (u) { options.push([u.id, u.name]); });
    return selectInput(withCurrent(options, value), value || "", onChange);
  }

  function phoneSelect(value, onChange) {
    var options = [["", I.f("noService")]];
    state.notifyServices.phone.forEach(function (s) { options.push([s.name, s.label]); });
    return selectInput(withCurrent(options, value), value || "", onChange);
  }

  function echoSelect(value, onChange) {
    var options = [["", I.f("noService")], ["all", I.f("allEchos")]];
    state.notifyServices.alexa.forEach(function (s) { options.push([s.entity_id, s.name]); });
    return selectInput(withCurrent(options, value), value || "", onChange);
  }

  // Volume of the announcement on Echo speakers: a slider 0 to 100, or "predefinito" (the
  // speaker's own level, sent as null).
  // One slider with its value in %, and one switch "Predefinito" (on: the speaker's own level).
  function volumeControl(value, onChange) {
    var wrap = el("div", { class: "volume" });
    var slider = el("input", { type: "range", min: 0, max: 100, step: 1, "aria-label": I.f("alexaVolume") });
    var readout = el("span", { class: "volume-value" });
    var level = value == null ? 60 : value;
    var isDefault = value == null;
    var sliderRow = el("div", { class: "volume-slider" });
    sliderRow.appendChild(slider);
    sliderRow.appendChild(readout);
    var defaultSwitch = null;
    function paint() {
      slider.value = String(level);
      wrap.classList.toggle("is-default", isDefault);
      readout.textContent = level + " %";
      if (defaultSwitch) {
        defaultSwitch.checked = isDefault;
        defaultSwitch.setAttribute("aria-checked", isDefault ? "true" : "false");
      }
    }
    // Touching or dragging the slider means a volume of its own: "predefinito" goes off.
    function own() {
      level = Number(slider.value);
      if (isDefault) isDefault = false;
      paint();
      onChange(level);
    }
    slider.addEventListener("input", own);
    slider.addEventListener("pointerdown", function () { if (isDefault) { isDefault = false; paint(); onChange(level); } });
    wrap.appendChild(sliderRow);
    var row = switchRow(I.f("volumeDefault"), isDefault, function (on) {
      isDefault = on;
      paint();
      onChange(on ? null : level);
    });
    defaultSwitch = row.querySelector("input");
    wrap.appendChild(row);
    paint();
    return wrap;
  }

  // A full-width row as in the iOS Settings app: text on the left, switch on the right.
  function switchRow(text, checked, onChange) {
    var label = el("label", { class: "switch switch-row" });
    var input = el("input", { type: "checkbox", role: "switch" });
    input.checked = checked;
    input.setAttribute("aria-checked", checked ? "true" : "false");
    input.addEventListener("change", function () { onChange(input.checked); });
    label.appendChild(el("span", {}, text));
    label.appendChild(input);
    return label;
  }

  function openNotify() {
    $("notify-error").hidden = true;
    $("notify-overlay").hidden = false;
    $("notify-body").textContent = "";
    request({ op: "notify_get" }).then(function (data) {
      state.notifyData = data;
      loadNotifyOptions(data);
      renderNotify();
    }).catch(showNotifyError);
  }

  function closeNotify() { $("notify-overlay").hidden = true; }

  function showNotifyError(err) {
    $("notify-error").textContent = errorText(err);
    $("notify-error").hidden = false;
  }

  function renderNotify() {
    var box = $("notify-body");
    box.textContent = "";
    state.notifyData.persons.forEach(function (person) {
      box.appendChild(notifyCard(person));
    });
    if (state.role === "adult") box.appendChild(summaryCard());
    var bar = el("div", { class: "notify-savebar" });
    bar.appendChild(button(I.f("saveNotify"), "btn btn-primary", saveNotify));
    var dirty = el("span", { class: "unsaved", id: "notify-dirty" }, I.f("unsavedChanges"));
    dirty.hidden = true;
    bar.appendChild(dirty);
    box.appendChild(bar);
    if (state.role === "adult") box.appendChild(sharedCard());
    // What the screen shows, as it would be saved: a change from it shows the marker.
    state.notifySaved = JSON.stringify(notifyPayload());
    box.onchange = updateNotifyDirty;
    box.oninput = updateNotifyDirty;
  }

  function updateNotifyDirty() {
    var dirty = $("notify-dirty");
    if (dirty) dirty.hidden = JSON.stringify(notifyPayload()) === state.notifySaved;
  }

  // The summaries: their times and switches, and the channels each goes on (Alexa is off unless
  // chosen). Saved on their own, with the "summary_save" request.
  function summaryCard() {
    var f = I.f;
    var summary = state.notifyData.summary || {};
    var card = el("section", { class: "notify-card summary-card" });
    card.appendChild(el("h3", {}, f("summaryTitle")));
    card.appendChild(el("p", { class: "hint" }, f("summaryHint")));
    ["morning", "evening"].forEach(function (kind) {
      var label = kind === "morning" ? f("summaryMorning") : f("summaryEvening");
      card.appendChild(el("h4", { class: "summary-kind" }, label));
      card.appendChild(switchRow(f("summaryOn"), summary[kind + "_summary_on"] !== false, function (on) {
        summary[kind + "_summary_on"] = on;
      }));
      card.appendChild(fieldRow(f("summaryAt"), timeInput(summary[kind + "_summary"], f("summaryAt"), function (v) {
        summary[kind + "_summary"] = v || null;
      }, kind === "morning" ? "07:00" : "20:00")));
    });
    card.appendChild(el("p", { class: "summary-channels-title" }, f("summaryOn2")));
    var chosen = (summary.summary_channels || ["phone", "tablet"]).slice();
    var labels = { phone: f("chPhone"), alexa: f("chAlexa"), tablet: f("chTablet") };
    var list = el("div", { class: "switch-list" });
    ["phone", "alexa", "tablet"].forEach(function (key) {
      list.appendChild(switchRow(labels[key], chosen.indexOf(key) !== -1, function (on) {
        chosen = on ? chosen.concat([key]) : chosen.filter(function (c) { return c !== key; });
        summary.summary_channels = chosen;
      }));
    });
    card.appendChild(list);
    card.appendChild(button(f("summarySave"), "btn", function () {
      request({ op: "summary_save", reminders: summary }).then(function () {
        showStatusNote(f("summarySaved"));
        openNotify();
      }).catch(showNotifyError);
    }));
    return card;
  }

  // Home Assistant users that are no person (the kitchen tablet): they may add, change and
  // tick events and lists, but not open the settings. Only users not linked to a person.
  function sharedCard() {
    var f = I.f;
    var card = el("section", { class: "notify-card" });
    card.appendChild(el("h3", {}, f("sharedTitle")));
    card.appendChild(el("p", { class: "hint" }, f("sharedHint")));
    var linked = {};
    state.notifyData.persons.forEach(function (p) { if (p.ha_user_id) linked[p.ha_user_id] = true; });
    var chosen = (state.notifyData.shared_users || []).slice();
    var list = el("div", { class: "switch-list" });
    state.notifyUsers.filter(function (u) { return !linked[u.id]; }).forEach(function (u) {
      list.appendChild(switchRow(u.name, chosen.indexOf(u.id) !== -1, function (on) {
        chosen = on ? chosen.concat([u.id]) : chosen.filter(function (c) { return c !== u.id; });
      }));
    });
    card.appendChild(list);
    card.appendChild(button(f("saveShared"), "btn", function () {
      request({ op: "shared_save", users: chosen }).then(function () {
        showStatusNote(f("sharedSaved"));
        openNotify();
      }).catch(showNotifyError);
    }));
    return card;
  }

  function notifyCard(person) {
    var f = I.f;
    var card = el("section", { class: "notify-card" });
    card.appendChild(el("h3", {}, person.name));
    if (state.role === "adult") {
      card.appendChild(fieldRow(f("haUser"), userSelect(person.ha_user_id, function (v) { person.ha_user_id = v; })));
    }
    card.appendChild(fieldRow(f("phone"), phoneSelect(person.phone_notify, function (v) { person.phone_notify = v; })));
    card.appendChild(fieldRow(f("alexa"), echoSelect(person.alexa_notify, function (v) { person.alexa_notify = v; })));
    card.appendChild(fieldRow(f("alexaVolume"), volumeControl(person.alexa_volume, function (v) { person.alexa_volume = v; })));
    card.appendChild(fieldRow(f("phoneSound"), soundSelect(person.phone_sound, function (v) { person.phone_sound = v; })));
    card.appendChild(el("p", { class: "hint" }, f("soundHint")));
    var labels = { phone: f("chPhone"), alexa: f("chAlexa"), tablet: f("chTablet") };
    var list = el("div", { class: "switch-list" });
    CHANNEL_KEYS.forEach(function (key) {
      list.appendChild(switchRow(labels[key], person.channels.indexOf(key) !== -1, function (on) {
        var rest = person.channels.filter(function (c) { return c !== key; });
        person.channels = on ? rest.concat([key]) : rest;
      }));
    });
    card.appendChild(list);
    card.appendChild(fieldRow(f("quietStart"), timeInput(person.quiet_start, f("quietStart"), function (v) { person.quiet_start = v; }, "22:00")));
    card.appendChild(fieldRow(f("quietEnd"), timeInput(person.quiet_end, f("quietEnd"), function (v) { person.quiet_end = v; }, "07:00")));
    card.appendChild(el("p", { class: "hint" }, f("quietHint")));
    // Tests use the saved settings: they appear once a service is saved.
    var tests = el("div", { class: "notify-tests" });
    if (person.phone_notify) tests.appendChild(button(f("testPhone"), "btn", function () { testNotify(person, "phone"); }));
    tests.appendChild(button(f("testEcho"), "btn", function () { testNotify(person, "alexa"); }));
    card.appendChild(tests);
    card.appendChild(el("p", { class: "hint" }, f("testHint")));
    return card;
  }

  function saveNotify() {
    if ($("notify-body").querySelector("[aria-invalid='true']")) {
      $("notify-error").textContent = I.f("shiftBadTime");
      $("notify-error").hidden = false;
      return;
    }
    request({ op: "notify_save", persons: notifyPayload() }).then(function () {
      showStatusNote(I.f("notifySaved"));
      openNotify();
    }).catch(showNotifyError);
  }

  // The persons' settings as the screen shows them (what saving sends).
  function notifyPayload() {
    var persons = {};
    state.notifyData.persons.forEach(function (p) {
      var change = {
        phone_notify: p.phone_notify || "",
        alexa_notify: p.alexa_notify || "",
        alexa_volume: p.alexa_volume == null ? null : p.alexa_volume,
        phone_sound: p.phone_sound || "important",
        channels: p.channels,
        quiet_start: p.quiet_start || "",
        quiet_end: p.quiet_end || ""
      };
      if (state.role === "adult") change.ha_user_id = p.ha_user_id || "";
      persons[p.id] = change;
    });
    return persons;
  }

  // Prova Echo uses the speaker and the volume on the screen, saved or not.
  function testNotify(person, kind) {
    var extra = kind === "alexa"
      ? { alexa_notify: person.alexa_notify || "", alexa_volume: person.alexa_volume == null ? null : person.alexa_volume }
      : {};
    request(Object.assign({ op: "notify_test", person: person.id, kind: kind }, extra)).then(function (result) {
      showStatusNote(I.f("testSent").replace("{n}", String(result.sent)));
    }).catch(showNotifyError);
  }

  // "Riduci trasparenza": solid panels instead of glass. Kept on this screen only.
  function applyTransparency(reduce) {
    document.body.classList.toggle("reduce-transparency", reduce);
    $("menu-transparency").checked = reduce;
  }

  function storedTransparency() {
    try {
      return window.localStorage.getItem("fh_reduce_transparency") === "1";
    } catch (err) {
      return false;
    }
  }

  function saveTransparency(reduce) {
    try {
      window.localStorage.setItem("fh_reduce_transparency", reduce ? "1" : "0");
    } catch (err) {
      /* a private window: the choice lasts this visit only */
    }
  }

  // ---- wiring ----------------------------------------------------------------

  var TAB_ICONS = {
    week: '<path d="M4 6h16M4 12h16M4 18h10"/>',
    month: '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    list: '<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/>',
    lists: '<path d="M5 12l3 3 6-6"/><rect x="3" y="3" width="18" height="18" rx="3"/>'
  };

  function applyTexts() {
    document.documentElement.lang = I.lang;
    $("this-week").textContent = t("today");
    [["week", "viewWeek", "viewWeekShort"], ["month", "viewMonth", "viewMonthShort"],
      ["list", "viewList", "viewListShort"]].forEach(function (v) {
      var b = document.querySelector("#view-switch [data-view='" + v[0] + "']");
      b.textContent = "";
      b.appendChild(el("span", { class: "label-full" }, I.f(v[1])));
      b.appendChild(el("span", { class: "label-short", "aria-hidden": "true" }, I.f(v[2])));
    });
    $("view-switch").setAttribute("aria-label", I.f("viewChoice"));
    $("todo-btn").textContent = I.f("listsButton");
    $("menu-btn").textContent = I.f("menu");
    $("menu-btn").setAttribute("aria-label", I.f("menu"));
    $("menu-lists").textContent = I.f("listsButton");
    $("event-category-hint").textContent = I.f("evPersonsHint");
    $("menu-wizard").textContent = t("wizardStart");
    $("menu-shifts").textContent = I.f("menuShifts");
    $("menu-notify").textContent = I.f("menuNotify");
    $("menu-expenses").textContent = window.FHExpenses.word("title");
    $("menu-settings").textContent = window.FHExpenses.word("settings");
    $("menu-transparency-label").textContent = I.f("reduceTransparency");
    $("notify-title").textContent = I.f("menuNotify");
    $("notify-close").textContent = I.f("closeLists");
    $("menu-ics").textContent = I.f("menuIcs");
    $("menu-share").textContent = I.f("menuShare");
    $("share-title").textContent = I.f("shareHeader");
    $("share-tab-invites").textContent = I.f("shareTabInvites");
    $("share-tab-devices").textContent = I.f("shareTabDevices");
    $("share-close").textContent = I.f("shareClose");
    $("approvals-title").textContent = I.f("approvalsTitle");
    $("approvals-close").textContent = I.f("shareClose");
    if (state.share) renderApprovalBanner();
    $("ics-title").textContent = I.f("icsTitle");
    $("ics-close").textContent = I.f("closeLists");
    $("shifts-title").textContent = I.f("shiftsTitle");
    $("tab-models").textContent = I.f("tabModels");
    $("tab-calendar").textContent = I.f("tabCalendar");
    $("tab-photo").textContent = I.f("tabPhoto");
    $("shifts-close").textContent = I.f("closeLists");
    $("shift-person-label").textContent = I.f("personLabel") + " ";
    $("confirm-yes").textContent = I.f("confirmYes");
    $("confirm-no").textContent = I.f("confirmNo");
    $("confirm-cancel").textContent = I.f("confirmCancel");
    $("todos-title").textContent = I.f("listsTitle");
    $("todos-close").textContent = I.f("closeLists");
    applyStatic();
    $("wizard-start").textContent = t("wizardStart");
    $("menu-support").textContent = I.f("menuSupport");
    $("ics-manual-open").textContent = I.f("manualOpen");
    $("manual-title").textContent = I.f("manualTitle");
    $("manual-cancel").textContent = t("cancel");
    $("manual-save").textContent = t("save");
    $("guide-start").textContent = I.f("guideStart");
    $("wizard-close").setAttribute("aria-label", I.f("wizardClose"));
    $("wizard-leave-title").textContent = I.f("leaveTitle");
    $("wizard-leave-stay").textContent = I.f("leaveStay");
    $("wizard-leave-exit").textContent = I.f("leaveExit");
    $("prev-week").setAttribute("aria-label", t("prevWeek"));
    $("next-week").setAttribute("aria-label", t("nextWeek"));
    $("add-btn").setAttribute("aria-label", t("newEvent"));
    document.querySelector("#add-btn .add-label").textContent = I.f("addNew");
    $("menu-calendars").textContent = I.f("calendarsTitle");
    $("menu-pickups").textContent = I.f("pickupsTitle");
    $("pickups-title").textContent = I.f("pickupsTitle");
    $("pickups-close").textContent = I.f("cardClose");
    $("tabbar").setAttribute("aria-label", I.f("viewChoice"));
    [["week", "tabDays"], ["month", "viewMonth"], ["list", "viewList"], ["lists", "listsButton"]].forEach(function (tab) {
      document.querySelector("#tabbar [data-tab='" + tab[0] + "'] .tab-label").textContent = I.f(tab[1]);
    });
    Object.keys(TAB_ICONS).forEach(function (key) {
      document.querySelector("#tabbar [data-tab='" + key + "'] .tab-icon").innerHTML =
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' + TAB_ICONS[key] + "</svg>";
    });
    paintCalendarsButton();
    $("event-cancel").textContent = t("cancel");
    document.querySelector("#event-form button[type='submit']").textContent = t("save");
    document.querySelectorAll("#event-form label").forEach(function (label) {
      if (label.querySelector("input[name='summary']")) label.firstChild.textContent = t("title") + " ";
      if (label.querySelector("select[name='category']")) label.firstChild.textContent = t("calendar") + " ";
      if (label.querySelector("input[name='date']")) label.firstChild.textContent = t("date") + " ";
      if (label.querySelector("input[name='all_day']")) label.lastChild.textContent = " " + t("wholeDay");
    });
    var times = document.querySelectorAll(".row label");
    times[0].firstChild.textContent = t("start") + " ";
    times[1].firstChild.textContent = t("end") + " ";
    document.querySelector("#reminder-overlay [data-act='done']").textContent = t("done");
    document.querySelector("#reminder-overlay [data-act='close']").textContent = t("close");
    document.querySelector("[data-act='snooze'][data-minutes='10']").textContent = t("snooze10");
    document.querySelector("[data-act='snooze'][data-minutes='60']").textContent = t("snooze1h");
  }

  // ---- "Guarda come si fa" (manual.js): the video and the text of each window ----------------

  // The guide's steps, in order: each has its own video (the last one is about the AI and the photo).
  var GUIDE_HELP = ["setup", "people", "calendars", "reminders", "external", "screen", "shift-photo"];

  function helpWho() {
    if (invitedPanel()) return { caps: (state.me && state.me.caps) || {} };
    if (state.role === "adult") return { adult: true };
    // A child and the shared screen: not the windows their menu does not have.
    var hidden = [];
    if ($("menu-shifts").hidden) hidden.push("shifts", "shift-photo");
    if ($("menu-notify").hidden) hidden.push("reminders");
    hidden.push("expenses");
    return { hidden: hidden };
  }

  function placeHelp() {
    window.FHManual.init({ lang: function () { return I.lang; }, who: helpWho });
    [["event-title", "events"], ["shifts-title", function () { return $("shifts-photo").hidden ? "shifts" : "shift-photo"; }],
      ["ai-title", "shift-photo"], ["ics-title", "external"], ["manual-title", "waste"], ["pickups-title", "waste"],
      ["notify-title", "reminders"], ["share-title", "phone"], ["approvals-title", "phone"], ["todos-title", "lists"],
      ["wizard-title", function () { return GUIDE_HELP[state.wizardStep] || null; }]].forEach(function (pair) {
      window.FHManual.place($(pair[0]), pair[1]);
    });
    window.FHManual.place($("repeat-kind").closest("label"), "repeats");
    $("menu-help").addEventListener("click", function () { toggleMenu(false); window.FHManual.list(); });
    paintHelp();
  }

  function paintHelp() {
    $("menu-help").textContent = window.FHManual.title();
    window.FHManual.refresh();
  }

  function init() {
    setupExpenses();
    placeHelp();
    applyTexts();
    // Hyphenation (hyphens: auto in the CSS) follows the page language.
    document.documentElement.lang = I.lang;
    // Every switch reports its state to assistive technology.
    document.addEventListener("change", function (e) {
      if (e.target.matches && e.target.matches(".switch input[type='checkbox'], .check input[type='checkbox']")) {
        e.target.setAttribute("aria-checked", e.target.checked ? "true" : "false");
      }
    });
    updateClock();
    window.setInterval(updateClock, 15000);
    window.addEventListener("resize", function () {
      fitWastePills($("week"));
      ["month-scroll", "list-scroll"].forEach(function (id) { if ($(id)) fitToScreen($(id)); });
    });
    window.addEventListener("resize", function () {
      var mode = layoutMode();
      if (mode !== state.mode) {
        state.mode = mode;
        refreshEvents();
      }
    });

    // On the phone the arrows step one day; on the tablet and PC they step one week.
    function step(direction) {
      if (state.view === "month") { jumpMonth(direction); return; }
      if (state.view === "list") return;
      if (state.mode === "phone") state.dayOffset += direction;
      else state.weekStart = addDays(state.weekStart, 7 * direction);
      refreshEvents();
    }
    // A finger swiped sideways over the week: the next or the previous week (or day on the phone).
    var swipe = null;
    $("week").addEventListener("pointerdown", function (e) {
      if (state.view !== "week" || e.pointerType === "mouse") return;
      swipe = { x: e.clientX, y: e.clientY };
    });
    $("week").addEventListener("pointerup", function (e) {
      if (!swipe || state.view !== "week") { swipe = null; return; }
      var dx = e.clientX - swipe.x;
      var dy = e.clientY - swipe.y;
      swipe = null;
      if (Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy) * 1.5) step(dx < 0 ? 1 : -1);
    });
    $("week").addEventListener("pointercancel", function () { swipe = null; });
    $("prev-week").addEventListener("click", function () { step(-1); });
    $("next-week").addEventListener("click", function () { step(1); });
    $("this-week").addEventListener("click", function () {
      state.dayOffset = 0;
      state.weekStart = viewStart(new Date());
      state.monthStart = firstOfMonth(new Date());
      // Straight to this month (a smooth scroll would be moved by the months read on the way).
      if (state.view === "month" && $("month-scroll")) { scrollToMonth(monthKey(state.monthStart), false); return; }
      if (state.view === "list" && $("list-scroll")) { $("list-scroll").scrollTo({ top: 0 }); return; }
      refreshEvents();
    });
    Array.prototype.forEach.call(document.querySelectorAll("#view-switch [data-view]"), function (b) {
      b.addEventListener("click", function () { setView(b.getAttribute("data-view")); });
    });
    paintViewSwitch();
    Array.prototype.forEach.call(document.querySelectorAll("#tabbar [data-tab]"), function (b) {
      b.addEventListener("click", function () {
        var tab = b.getAttribute("data-tab");
        if (tab === "lists") openTodos();
        else setView(tab);
      });
    });
    $("period-title").addEventListener("click", function () { $("this-week").click(); });
    $("calendars-btn").addEventListener("click", function () { toggleCalendars($("filters").hidden); });
    $("menu-calendars").addEventListener("click", function () {
      toggleMenu(false);
      toggleCalendars(true);
    });
    $("menu-pickups").addEventListener("click", function () {
      toggleMenu(false);
      $("pickups-overlay").hidden = false;
    });
    $("pickups-close").addEventListener("click", function () { $("pickups-overlay").hidden = true; });
    $("todo-btn").addEventListener("click", openTodos);
    $("todos-close").addEventListener("click", closeTodos);
    $("menu-btn").addEventListener("click", function () { toggleMenu($("menu").hidden); });
    // The menu closes with a tap or click anywhere outside it (also on the view buttons, an
    // event or "+ Nuovo", which then do their own work) and with Esc.
    document.addEventListener("pointerdown", function (e) {
      if ($("menu").hidden) return;
      if (e.target.closest && (e.target.closest("#menu") || e.target.closest("#menu-btn"))) return;
      toggleMenu(false);
    }, true);
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !$("menu").hidden) {
        toggleMenu(false);
        $("menu-btn").focus();
      }
    });
    $("menu-shifts").addEventListener("click", function () {
      toggleMenu(false);
      openShifts();
    });
    $("menu-expenses").addEventListener("click", function () { toggleMenu(false); window.FHExpenses.open(); });
    $("menu-settings").addEventListener("click", function () { toggleMenu(false); window.FHExpenses.settings(); });
    // On the phone the lists are in the menu (the top bar has no room for their button).
    $("menu-lists").addEventListener("click", function () {
      toggleMenu(false);
      openTodos();
    });
    $("shifts-close").addEventListener("click", closeShifts);
    $("ai-close").addEventListener("click", closeAiGuide);
    $("menu-notify").addEventListener("click", function () {
      toggleMenu(false);
      openNotify();
    });
    $("notify-close").addEventListener("click", closeNotify);
    $("menu-share").addEventListener("click", function () {
      toggleMenu(false);
      openShare();
    });
    $("share-close").addEventListener("click", closeShare);
    $("share-tab-invites").addEventListener("click", function () { state.shareTab = "invites"; renderShare(); });
    $("share-tab-devices").addEventListener("click", function () { state.shareTab = "devices"; renderShare(); });
    $("approval-banner").addEventListener("click", openApprovals);
    $("approvals-close").addEventListener("click", function () { $("approvals-overlay").hidden = true; });
    $("event-repeat").addEventListener("change", function () {
      repeatTouched = true;
      ensureRepeatDay();
      if ($("repeat-kind").value === "chosen") chosenStartIfEmpty();
      refreshRepeatVisibility();
    });
    $("event-repeat").addEventListener("input", function () { repeatTouched = true; });
    $("event-scope").addEventListener("change", refreshChosenBox);
    $("event-form").elements.date.addEventListener("input", refreshRepeatLabels);
    $("scope-this").addEventListener("click", function () { resolveScope(""); });
    $("scope-future").addEventListener("click", function () { resolveScope("THISANDFUTURE"); });
    $("scope-all").addEventListener("click", function () { resolveScope("ALL"); });
    $("scope-cancel").addEventListener("click", function () { resolveScope(null); });
    $("ics-manual-open").addEventListener("click", openManual);
    $("manual-cancel").addEventListener("click", closeManual);
    $("manual-save").addEventListener("click", saveManual);
    $("menu-ics").addEventListener("click", function () {
      toggleMenu(false);
      openIcs();
    });
    $("ics-close").addEventListener("click", closeIcs);
    $("menu-transparency").addEventListener("change", function (e) {
      applyTransparency(e.target.checked);
      saveTransparency(e.target.checked);
    });
    applyTransparency(storedTransparency());
    $("tab-models").addEventListener("click", function () { showShiftTab("models"); });
    $("tab-calendar").addEventListener("click", function () { showShiftTab("calendar"); });
    $("tab-photo").addEventListener("click", function () { showShiftTab("photo"); });
    $("photo-file").addEventListener("change", pickedPhoto);
    $("photo-camera").addEventListener("change", pickedPhoto);
    window.FHPhoto.dropAndPaste(function () {
      return $("shifts-overlay").hidden || $("shifts-photo").hidden ? null : $("shifts-photo");
    }, sendPhoto);
    $("shift-person").addEventListener("change", function (e) {
      state.shiftPerson = e.target.value;
      state.shiftSelected = {};
      renderShiftModels();
      loadShiftMarks();
      if (!$("shifts-photo").hidden) loadPhoto();
    });
    $("menu-wizard").addEventListener("click", function () {
      toggleMenu(false);
      state.draft = null;
      openWizard(0);
    });

    $("add-btn").addEventListener("click", function () { openForm(null); });
    var eventForm = $("event-form");
    eventForm.elements.date.addEventListener("click", function () { openDatePicker(eventForm.elements.date); });
    bindTimeField(eventForm.elements.start_time, null);
    bindTimeField(eventForm.elements.end_time, null);
    ["date", "start_time", "end_time", "all_day"].forEach(function (name) {
      eventForm.elements[name].addEventListener("input", function () { updateDayInfo(eventForm); });
      eventForm.elements[name].addEventListener("change", function () { updateDayInfo(eventForm); });
    });
    $("event-cancel").addEventListener("click", closeForm);
    $("event-form").addEventListener("submit", submitForm);
    $("no-person-choose").addEventListener("click", function () {
      $("no-person-warning").hidden = true;
      var persons = $("event-persons");
      persons.scrollIntoView({ block: "center" });
      var first = persons.querySelector("input, button");
      if (first) first.focus();
    });
    $("no-person-save").addEventListener("click", function () {
      state.noPersonOk = true;
      $("no-person-warning").hidden = true;
      $("event-form").requestSubmit();
    });
    $("event-form").elements.all_day.addEventListener("change", function (e) {
      $("event-form").elements.start_time.disabled = e.target.checked;
      $("event-form").elements.end_time.disabled = e.target.checked;
    });
    document.addEventListener("keydown", function (e) {
      // Over the others: Escape closes only this one.
      if (e.key === "Escape" && !$("ai-overlay").hidden) { closeAiGuide(); return; }
      if (e.key === "Escape" && !$("todo-overlay").hidden) closeTodos();
      if (e.key === "Escape" && !$("shifts-overlay").hidden) closeShifts();
      if (e.key === "Escape" && !$("event-overlay").hidden) closeForm();
      if (e.key === "Escape" && !$("wizard-overlay").hidden) requestClose();
      if (e.key === "Escape" && !$("manual-overlay").hidden) closeManual();
      if (e.key === "Escape" && !$("scope-overlay").hidden) resolveScope(null);
    });

    document.querySelectorAll("#reminder-overlay [data-act]").forEach(function (button) {
      button.addEventListener("click", function () {
        reminderAction(button.getAttribute("data-act"), Number(button.getAttribute("data-minutes")));
      });
    });

    $("wizard-next").addEventListener("click", nextWizardStep);
    $("wizard-skip").addEventListener("click", skipWizard);
    $("wizard-back").addEventListener("click", function () { renderWizardStep(state.wizardStep - 1); });

    $("wizard-start").addEventListener("click", function () { state.draft = null; openWizard(0); });
    $("guide-start").addEventListener("click", function () { state.draft = null; openWizard(0); });
    $("wizard-close").addEventListener("click", requestClose);
    ["input", "change", "click"].forEach(function (type) {
      $("wizard-body").addEventListener(type, markDraftChanged);
    });
    $("wizard-leave-stay").addEventListener("click", function () { $("wizard-leave").hidden = true; });
    $("wizard-leave-exit").addEventListener("click", discardAndClose);
    // A tap on the veil outside the window is a way out too (a tap inside the window is not).
    $("wizard-overlay").addEventListener("click", function (e) {
      if (e.target === $("wizard-overlay")) requestClose();
    });

    keepWindowBehindList();
    connect();
  }

  // An open list drawn by the page: Escape, or a tap outside it, closes only the list, never the
  // window behind it (as with the browser's own list).
  function keepWindowBehindList() {
    if (!window.CSS || !CSS.supports("appearance: base-select") || !CSS.supports("selector(:open)")) return;
    var closing = false;
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && document.querySelector("select:open")) e.stopImmediatePropagation();
    }, true);
    document.addEventListener("pointerdown", function (e) {
      var open = document.querySelector("select:open");
      closing = !!open && !open.contains(e.target);
    }, true);
    document.addEventListener("click", function (e) {
      if (closing) { e.stopImmediatePropagation(); e.preventDefault(); }
      closing = false;
    }, true);
  }

  document.addEventListener("DOMContentLoaded", init);
})();

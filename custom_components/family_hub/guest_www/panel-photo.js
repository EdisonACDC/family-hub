/* Taking and choosing a photo of the shift table, on any device. Shared by the panel and the
 * guests' web app (copied there as panel-photo.js by scripts/sync_guest_panel.py).
 *
 * - Phones and tablets: "Scatta foto" is a file input with capture, which opens the back camera.
 * - PC and Mac: the same button opens the webcam in a window (only when the browser allows it
 *   and there is a camera); a photo can also be dropped or pasted.
 * - Before it leaves the device the photo is drawn again: turned the right way (EXIF), at most
 *   2500 px, JPEG. What the camera wrote in the file (the GPS position too) stays behind.
 *
 * The texts come from the page: t(key).
 */
(function (root) {
  "use strict";

  var SIDE = 2500;
  var QUALITY = 0.85;

  function fail(code) {
    var err = new Error(code);
    err.code = code;
    return err;
  }

  // ----- the device -------------------------------------------------------------------------

  function platform() {
    var nav = root.navigator;
    var ua = nav.userAgent || "";
    // An iPad says it is a Mac: only its touch screen gives it away.
    if (/iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && nav.maxTouchPoints > 1)) return "ios";
    if (/Android/.test(ua)) return "android";
    // An Android tablet that asks for the desktop site says it is a Linux PC.
    if (/Linux/.test(ua) && nav.maxTouchPoints > 1 && root.matchMedia &&
        root.matchMedia("(pointer: coarse)").matches) return "android";
    return "pc";
  }

  function isMobile() { return platform() !== "pc"; }

  // Whether "Scatta foto" can do something here.
  function canTake() {
    if (isMobile()) return Promise.resolve(true);
    var media = root.navigator.mediaDevices;
    if (!media || !media.getUserMedia || !media.enumerateDevices) return Promise.resolve(false);
    return media.enumerateDevices().then(function (list) {
      return list.some(function (d) { return d.kind === "videoinput"; });
    }).catch(function () { return false; });
  }

  function helpText(t) {
    return t({ android: "photoCamAndroid", ios: "photoCamIos", pc: "photoCamPc" }[platform()]);
  }

  // Resolves true when the browser already knows the camera is refused.
  function isDenied() {
    try {
      return root.navigator.permissions.query({ name: "camera" }).then(function (p) {
        return p.state === "denied";
      }).catch(function () { return false; });
    } catch (e) { return Promise.resolve(false); }
  }

  // ----- the picture ------------------------------------------------------------------------

  function readAs(blob, how) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () { resolve(reader.result); };
      reader.onerror = function () { reject(fail("not_image")); };
      reader[how](blob);
    });
  }

  // The type from the first bytes: a HEIC photo often has no type on a PC.
  function sniff(blob) {
    return readAs(blob.slice(0, 16), "readAsArrayBuffer").then(function (buffer) {
      var b = new Uint8Array(buffer);
      function text(from, to) { return String.fromCharCode.apply(null, b.subarray(from, to)); }
      if (b[0] === 0xff && b[1] === 0xd8) return "image/jpeg";
      if (b[0] === 0x89 && text(1, 4) === "PNG") return "image/png";
      if (text(0, 4) === "RIFF" && text(8, 12) === "WEBP") return "image/webp";
      if (text(4, 8) === "ftyp" && /^(heic|heix|hevc|hevx|mif1|msf1|heim|heis)$/.test(text(8, 12))) return "image/heic";
      return "";
    });
  }

  // An <img> turns the photo as the camera held it, in every browser (Safari reads HEIC too).
  function decode(blob, type) {
    return readAs(new Blob([blob], { type: type || blob.type }), "readAsDataURL").then(function (url) {
      return new Promise(function (resolve, reject) {
        var img = new Image();
        img.onload = function () {
          if (img.naturalWidth) resolve(img); else reject(fail("not_image"));
        };
        img.onerror = function () { reject(fail("not_image")); };
        img.src = url;
      });
    });
  }

  function draw(source, width, height, side, quality) {
    var scale = Math.min(1, side / Math.max(width, height));
    var canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(width * scale));
    canvas.height = Math.max(1, Math.round(height * scale));
    var pen = canvas.getContext("2d");
    pen.fillStyle = "#fff";
    pen.fillRect(0, 0, canvas.width, canvas.height);
    pen.drawImage(source, 0, 0, canvas.width, canvas.height);
    return new Promise(function (resolve, reject) {
      canvas.toBlob(function (out) {
        if (out) resolve(out); else reject(fail("not_image"));
      }, "image/jpeg", quality);
    });
  }

  // Resolves a JPEG of maxBytes at most, or the HEIC file itself where the browser cannot read
  // it (the server and the AI can). Rejects with code not_image, too_large or heic_large.
  function prepare(file, maxBytes) {
    var limit = maxBytes || 10 * 1024 * 1024;
    return sniff(file).then(function (type) {
      if (!type && !/^image\//.test(file.type || "")) throw fail("not_image");
      return decode(file, type).then(function (img) {
        function attempt(side, quality) {
          return draw(img, img.naturalWidth, img.naturalHeight, side, quality).then(function (out) {
            if (out.size <= limit) return out;
            if (side < 1000) throw fail("too_large");
            return attempt(Math.round(side * 0.8), 0.8);
          });
        }
        return attempt(SIDE, QUALITY);
      }, function () {
        if (type !== "image/heic") throw fail("not_image");
        if (file.size > limit) throw fail("heic_large");
        return new Blob([file], { type: "image/heic" });
      });
    });
  }

  // ----- the webcam (PC and Mac) --------------------------------------------------------------

  function node(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    return n;
  }

  // A window with the live picture and the button that takes it. onPhoto gets a JPEG.
  function webcam(t, onPhoto) {
    if (document.getElementById("webcam")) return;
    var back = document.activeElement;
    var stream = null;
    var closed = false;
    var overlay = node("div", "webcam");
    overlay.id = "webcam";
    var box = node("section", "webcam-box");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-label", t("photoCamTitle"));
    var video = node("video", "webcam-video");
    video.id = "webcam-video";
    video.muted = true;
    video.autoplay = true;
    video.setAttribute("playsinline", "");
    var note = node("p", "webcam-note", t("photoCamStarting"));
    note.id = "webcam-note";
    note.setAttribute("role", "status");
    var bar = node("div", "webcam-actions");
    var shot = node("button", "btn btn-primary", t("photoCamShot"));
    shot.type = "button";
    shot.id = "webcam-shot";
    shot.disabled = true;
    var cancel = node("button", "btn", t("photoCamCancel"));
    cancel.type = "button";
    cancel.id = "webcam-cancel";
    [shot, cancel].forEach(function (b) { bar.appendChild(b); });
    [video, note, bar].forEach(function (n) { box.appendChild(n); });
    overlay.appendChild(box);

    function stop(s) { s.getTracks().forEach(function (track) { track.stop(); }); }
    function close() {
      if (closed) return;
      closed = true;
      if (stream) stop(stream);
      video.srcObject = null;
      document.removeEventListener("keydown", onKey, true);
      root.removeEventListener("pagehide", close);
      overlay.remove();
      if (back && back.focus) back.focus();
    }
    // Only this window: the page's own Escape must not close what is behind it.
    function onKey(event) {
      if (event.key === "Escape") { event.stopPropagation(); event.preventDefault(); close(); }
      if (event.key === "Tab") {
        event.preventDefault();
        (document.activeElement === shot || shot.disabled ? cancel : shot).focus();
      }
    }
    cancel.addEventListener("click", close);
    overlay.addEventListener("click", function (event) { if (event.target === overlay) close(); });
    document.addEventListener("keydown", onKey, true);
    root.addEventListener("pagehide", close);
    video.addEventListener("loadeddata", function () {
      if (closed) return;
      note.hidden = true;
      shot.disabled = false;
      shot.focus();
    });
    shot.addEventListener("click", function () {
      shot.disabled = true;
      draw(video, video.videoWidth, video.videoHeight, SIDE, 0.92).then(function (blob) {
        close();
        onPhoto(blob);
      }, function () { shot.disabled = false; });
    });
    document.body.appendChild(overlay);
    cancel.focus();
    root.navigator.mediaDevices.getUserMedia({
      audio: false,
      video: { facingMode: { ideal: "environment" }, width: { ideal: 2560 }, height: { ideal: 1440 } }
    }).then(function (got) {
      if (closed) { stop(got); return; }
      stream = got;
      video.srcObject = got;
      var playing = video.play();
      if (playing && playing.catch) playing.catch(function () { /* autoplay does it */ });
    }).catch(function (err) {
      var refused = err && (err.name === "NotAllowedError" || err.name === "SecurityError");
      video.hidden = true;
      note.classList.add("webcam-error");
      note.textContent = refused ? t("photoCamDenied") + " " + helpText(t) : t("photoCamBusy");
    });
  }

  // ----- the two buttons ------------------------------------------------------------------------

  // options: t, camera and gallery (the page's file inputs), onFile(file), cls (the buttons').
  function buttons(options) {
    var t = options.t;
    var box = node("div", "photo-pick");
    var bar = node("div", "photo-buttons");
    var take = node("button", (options.cls || "btn") + " btn-primary", t("photoTake"));
    take.type = "button";
    take.id = "photo-take";
    take.hidden = !isMobile();
    var gallery = node("button", options.cls || "btn", t("photoGallery"));
    gallery.type = "button";
    gallery.id = "photo-pick";
    var denied = node("p", "photo-denied");
    denied.id = "photo-denied";
    denied.setAttribute("role", "status");
    denied.hidden = true;
    take.addEventListener("click", function () {
      if (!isMobile()) { webcam(t, options.onFile); return; }
      options.camera.click();
      isDenied().then(function (yes) {
        denied.hidden = !yes;
        denied.textContent = yes ? t("photoCamDenied") + " " + helpText(t) : "";
      });
    });
    gallery.addEventListener("click", function () {
      // Some PCs do not count HEIC among the pictures; a phone's gallery wants only pictures.
      options.gallery.accept = isMobile() ? "image/*" : "image/*,.heic,.heif";
      options.gallery.click();
    });
    bar.appendChild(take);
    bar.appendChild(gallery);
    box.appendChild(bar);
    box.appendChild(denied);
    if (isMobile()) {
      var help = node("details", "photo-help");
      help.appendChild(node("summary", "", t("photoCamHelp")));
      help.appendChild(node("p", "", helpText(t)));
      box.appendChild(help);
    } else {
      box.appendChild(node("p", "photo-hint", t("photoDropHint")));
      canTake().then(function (yes) { take.hidden = !yes; });
    }
    return box;
  }

  // Dropping a photo on the window, or pasting it. active(): the element of "Foto turni" while it
  // is open, else null: anywhere else dropping and pasting stay as they are.
  function dropAndPaste(active, onFile) {
    function image(transfer) {
      return Array.prototype.filter.call((transfer && transfer.files) || [], function (f) {
        return /^image\//.test(f.type) || /\.hei[cf]$/i.test(f.name || "");
      })[0] || null;
    }
    function mark(on) {
      var place = active();
      if (place) place.classList.toggle("photo-drop", on);
    }
    function hasFiles(event) {
      return event.dataTransfer && Array.prototype.indexOf.call(event.dataTransfer.types || [], "Files") !== -1;
    }
    document.addEventListener("dragover", function (event) {
      if (!active() || !hasFiles(event)) return;
      event.preventDefault();
      event.dataTransfer.dropEffect = "copy";
      mark(true);
    });
    document.addEventListener("dragleave", function (event) { if (!event.relatedTarget) mark(false); });
    document.addEventListener("drop", function (event) {
      if (!active() || !hasFiles(event)) return;
      event.preventDefault();
      mark(false);
      onFile(image(event.dataTransfer) || event.dataTransfer.files[0]);
    });
    document.addEventListener("paste", function (event) {
      var file = active() && image(event.clipboardData);
      if (!file) return;
      event.preventDefault();
      onFile(file);
    });
  }

  // ----- no AI yet ----------------------------------------------------------------------------

  var README = "https://github.com/EdisonACDC/family-hub/blob/main/";
  var GUIDES = { it: "README.it.md#turni-da-foto-ai", de: "README.de.md#schichten-vom-foto-ki",
    en: "README.md#shift-photos-ai" };

  // "Come si fa": the part of the README about adding the AI, in the language of the page.
  function guideLink(t, lang, text) {
    var link = node("a", "photo-guide", text || t("photoHowTo"));
    link.href = README + (GUIDES[lang] || GUIDES.en);
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    return link;
  }

  function noAi(t, lang, text) {
    var box = node("p", "photo-warn", text + " ");
    box.id = "photo-noai";
    box.appendChild(guideLink(t, lang));
    return box;
  }

  root.FHPhoto = {
    guideLink: guideLink, noAi: noAi,
    prepare: prepare, buttons: buttons, dropAndPaste: dropAndPaste, webcam: webcam,
    platform: platform, isMobile: isMobile, canTake: canTake
  };
})(window);

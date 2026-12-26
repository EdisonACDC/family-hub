<p align="center">
  <img src="addon/icon.png" width="96" alt="Family Hub Symbol">
</p>

<h1 align="center">Family Hub</h1>

<p align="center">
  <a href="https://github.com/EdisonACDC/family-hub/releases"><img alt="Downloads" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Ffamily-hub%2Fbadges%2Fdownloads.json&cacheSeconds=3600&label=Downloads"></a>
  <a href="https://analytics.home-assistant.io/custom_integrations.json"><img alt="Aktive Installationen" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Ffamily-hub%2Fbadges%2Finstalls.json&cacheSeconds=3600&label=Aktive%20Installationen"></a>
  <br>
  <sub>Die Downloads enthalten auch Updates; die aktiven Installationen stammen aus Home Assistant Analytics (nur wer die Statistik eingeschaltet hat).</sub>
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.it.md">Italiano</a> · <b>Deutsch</b>
</p>

<p align="center">
  Der Familienkalender, den Home Assistant gefehlt hat: eine Farbe pro Person, Erinnerungen auf dem
  Handy, bei Alexa und auf dem Wand-Tablet, Mülltermine und Schulferien – in wenigen Minuten
  eingerichtet, ohne YAML.
</p>

<p align="center">
  <a href="https://github.com/EdisonACDC/family-hub/releases/latest"><img src="https://img.shields.io/github/v/release/EdisonACDC/family-hub" alt="Version"></a>
  <a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS custom"></a>
  <a href="https://ko-fi.com/edisonacdc"><img src="https://img.shields.io/badge/Ko--fi-Support%20on%20Ko--fi-FF5E5B?logo=kofi&logoColor=white" alt="Auf Ko-fi unterstützen"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=EdisonACDC&repository=family-hub&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Home Assistant öffnen und die Family-Hub-Integration in HACS öffnen"></a>
  &nbsp;
  <a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FEdisonACDC%2Ffamily-hub"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="Home Assistant öffnen und das Family-Hub-Add-on-Repository hinzufügen"></a>
</p>

<p align="center">
  <img src="docs/images/demo.gif" width="720" alt="Family Hub auf dem Wand-Tablet">
</p>

<p align="center">
  <img src="docs/images/screenshots.png" alt="Family-Hub-Bildschirme: Wochenansicht, Erinnerungen, Abholtermine und Wiederholungen">
</p>

## Funktionen

- **Wochenansicht** auf dem Wand-Tablet und am PC, und eine **Agenda** auf dem Handy (heute und morgen).
- **Eine Farbe pro Person**, ganztägige und terminierte Ereignisse, Filter pro Kalender, und die Schaltfläche **+** für neue Termine.
- **Wiederkehrende Termine**: täglich, wöchentlich an gewählten Tagen, alle 2 Wochen, monatlich, jährlich. Sie enden nie, an einem Datum oder nach einer Anzahl. Beim Bearbeiten oder Löschen wird gefragt: *nur dieser*, *dieser und die folgenden* oder *alle*.
- **Erinnerungen**: Hinweise auf dem Tablet (*Erledigt*, *Verschieben*, *Stopp*), Handy-Benachrichtigungen mit Schaltflächen, Alexa oder Sprachausgabe, und Zusammenfassungen am Morgen und am Abend.
- **Mülltermine**: eine Erinnerung pro Abholung, am Abend vorher und am Morgen. Die Arten werden am Titel erkannt (Restmüll, Bio, Papier, Gelber Sack, Glas), die Farben lassen sich ändern. Abholungen können auch von Hand eingetragen werden: wöchentlich, alle 2 oder 4 Wochen oder monatlich, mit zusätzlichen und übersprungenen Daten.
- **Wetter** aus der Entität deiner Wahl: oben, unter jedem Tag und in den Zusammenfassungen.
- **Schichten** pro Person, über mehrere Tage eingetragen.
- **Einkaufslisten** aus den To-do-Listen von Home Assistant.
- **Rollen**: Erwachsene sehen alles, Kinder sehen ihre eigenen Termine und Erinnerungen, Gäste können nur lesen.
- **Haushaltskosten** (freiwillig): Abos, Verträge und Versicherungen, mit dem ausgerechneten letzten Tag zum
  Kündigen, dem druckfertigen Kündigungsschreiben, Verlauf und Jahresübersicht. Nur für Erwachsene.
- **Externe Kalender** (ICS): Schulferien, Feiertage, Müllkalender der Gemeinde. Nur lesen.

## Installation

<p align="center">
  <img src="docs/images/setup.gif" width="720" alt="Family Hub installieren und den Einrichtungsassistenten durchgehen">
  <br>
  <sub>Installation und Einrichtung Schritt für Schritt: <a href="docs/videos/install-and-setup.mp4"><b>Video ansehen (2:30)</b></a>.</sub>
</p>

1. **Integration installieren.** Suche in HACS nach **Family Hub**, installiere sie und starte Home Assistant neu. Falls du sie noch nicht findest, öffne **⋮ → Benutzerdefinierte Repositories**, füge `https://github.com/EdisonACDC/family-hub` als **Integration** hinzu und installiere **Family Hub** von dort. Füge sie dann unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** hinzu.
2. **Add-on installieren.** Nutze die Schaltfläche oben oder gehe zu **Einstellungen → Add-ons → Add-on-Store → ⋮ → Repositories** und füge `https://github.com/EdisonACDC/family-hub` ein. Öffne **Family Hub UI**, drücke **Installieren** und dann **Starten**.
3. **Family Hub öffnen** aus dem Seitenmenü. Die Einrichtungshilfe öffnet sich beim ersten Mal von selbst: Gib der Familie einen Namen, füge die Personen hinzu, wähle die Kalender – fertig.

Das Add-on setzt voraus, dass die Integration schon eingerichtet ist.

> **Achtung beim Namen im Marketplace.** Bei der Suche nach „Family Hub“ erscheint auch **Family Hub Card** eines anderen Autors: das ist nicht dieses Projekt. Wähle **Family Hub** vom Typ **Integration**, Autor **EdisonACDC**.

## Konfiguration

In der Einrichtungshilfe, oder später unter **Einstellungen → Geräte & Dienste → Family Hub → Konfigurieren**:

- **Familie**: Name, Sprache, erster Tag der Woche, 24-h- oder 12-h-Uhr.
- **Personen**: Name, Farbe, Rolle (Erwachsener, Kind, Gast), verknüpfter Home-Assistant-Benutzer, Handy und Lautsprecher für Hinweise, Ruhezeiten.
- **Kalender**: Kategorien wie Familie, Schule, Arzt, Geburtstage oder eigene.
- **Erinnerungen**: Vorlauf, Kanäle, Familienruhe, Zeiten der Zusammenfassung.
- **Quellen**: To-do-Listen, bereits in Home Assistant vorhandene Kalender, eine Wetter-Entität (`weather.*`).
- **Externe Kalender** (nur Erwachsene): eine ICS-Datei per Link oder Datei. Aktualisierung alle 12 Stunden.
- **Hinweise**: pro Person, Handy und Echo, aus denen Home Assistant bekannt sind, Kanäle, Lautstärke der Ansage, Ruhezeit und ein Test.

## Einladungen für die Großeltern

Ab Family Hub 0.9 können Menschen **ohne Home-Assistant-Konto** (zum Beispiel die Großeltern) Family Hub als App auf dem Telefon haben, nur die Termine sehen, die du auswählst, eigene eintragen und Mitteilungen bekommen.

1. Als Erwachsener **☰ → Teilen → Einladungen** öffnen und eine Einladung erstellen: Name („Oma“), sichtbare Personen und Kalender (zum Beispiel Sofia: Schule, Kita, Arzt), Rechte („Nur ansehen“, „Ansehen und eintragen“, „Ansehen, eintragen und eigene ändern“), wohin eingetragene Termine gehen („Erst bestätigen“, voreingestellt, oder „Sofort im Kalender“), Mitteilungen ja oder nein, Ablauf einer unbenutzten Einladung (7 Tage).
2. Den Link mit **Kopieren**, **Teilen** oder per **QR-Code** weitergeben. Der Link ist nur in diesem Moment zu sehen und **persönlich und einmalig**: er gilt für ein einziges Telefon.
3. Das Telefon öffnet den Link: Android/Chrome bietet **App installieren** an; auf dem iPhone (iOS 16.4+) mit **Safari** oder **Chrome**: **Teilen** (in Safari unten, in Chrome in der Adressleiste) **→ Zum Home-Bildschirm**; die Einladung wird beim Öffnen des Symbols auf dem Home-Bildschirm benutzt (im Browser nie). Öffnet sich das Symbol mit „Eine Einladung wird gebraucht“, auf **Einladungslink einfügen** tippen.
4. Das Telefon **wartet**, bis ein Erwachsener es bestätigt: Home Assistant und die Telefone der Erwachsenen bekommen eine Mitteilung mit **Bestätigen / Ablehnen**, und das Telefon erscheint unter **Teilen → Geräte**.
5. Unter **Geräte** kann man ein Telefon umbenennen, seine Rechte ändern oder es **Ausschalten** – sofort. Bei einem Handywechsel erstellt **Neues Telefon** eine Einladung, die das alte ersetzt, mit denselben Einstellungen. Unter **Aktivitäten** stehen die letzten 200 Ereignisse.

Termine, die bestätigt werden müssen, zeigt Family Hub mit **„1 Termin wartet auf Bestätigung“** (Annehmen / Ändern / Ablehnen); angenommene tragen den Vermerk „eingetragen von Oma“.

**Eine externe Adresse ist nötig.** Die Web-App kommt von der Integration (nicht vom Add-on, weil Ingress eine Anmeldung verlangt) unter `/api/family_hub/guest/`. Damit sie unterwegs funktioniert, braucht Home Assistant eine **externe URL**: Home Assistant Cloud (Nabu Casa) oder eine eigene Domain mit HTTPS, einzustellen unter **Einstellungen → System → Netzwerk**. Ohne sie geht der Link nur im Heimnetz, und die Seite Teilen sagt das.

**Sicherheit.** Die Tokens der Einladungen und Telefone sind zufällig (256 Bit), werden nur als Prüfsumme (SHA-256) gespeichert und nie protokolliert; das Einladungs-Token steht hinter dem `#` des Links und erreicht daher nie die Server-Logs. Der Filter nach Personen und Kalendern läuft immer in Home Assistant: ein Gast bekommt nie andere Termine, andere Personen, Entitäten oder Einstellungen. Anfragen sind pro Telefon und pro Adresse begrenzt, eine Adresse wird nach 10 falschen Aktivierungen gesperrt, und das Telefon-Token wird alle 30 Tage erneuert. Wer keine Einladung erstellt, hat keine neue erreichbare Adresse.

**Mitteilungen auf dem Telefon der Großeltern.** Sie werden mit **🔔 Mitteilungen einschalten** in der App eingeschaltet (nie von selbst): Erinnerungen an die sichtbaren Termine (gleiche Minuten vorher und gleiche Ruhezeiten wie die Familie), Änderungen und Absagen, und das Ergebnis ihrer Anfragen. Das iPhone braucht **iOS 16.4 oder neuer**, mit der App über ihr Symbol auf dem Home-Bildschirm geöffnet (hinzugefügt aus Safari oder Chrome).

**In der Web-App.** Die Woche und die nächsten Tage in den Farben der Familie, **+ Hinzufügen** (wenn die Rechte es erlauben) und für jedes Telefon eigene Erinnerungen und Ruhezeiten (leer: die der Familie). Die Termine bleiben auch ohne Netz lesbar (eine Kopie auf dem Telefon, gelöscht, wenn der Zugang endet).

**Was jeder Gast nutzen darf (ab Family Hub 0.10).** Unter **Teilen**, in der neuen Einladung und in **Rechte ändern**, wählst du für jeden Gast eine Vorlage (**Großeltern**, **Babysitter**, **Verwandte**, **Eigene Auswahl**), den Modus (**Einfach**: große Schrift und wenige Punkte; **Vollständig**: dasselbe Family-Hub-Panel mit Woche, Monat, Liste, Personenfiltern, Müll und Wetter) und jede Funktion einzeln: Kalender, Termine hinzufügen und ändern, Schichten, Listen (welche, und ob hinzufügen und abhaken erlaubt ist), Erinnerungen, Benachrichtigungen, Mülltage, Wetter und die **externen Kalender** (Schule, Google, ICS), nur lesend. Standardmäßig ist nur der Kalender an, nur lesend. Home Assistant prüft jedes Recht: Eine ausgeschaltete Funktion antwortet nicht, und Gäste bekommen nie Teilen, den Assistenten, die Seite der externen Kalender oder Einstellungen. Einladungen und Telefone aus 0.9 funktionieren weiter und werden zu „Großeltern (Einfach)“ mit ihren bisherigen Rechten.

**Schichten der Großeltern.** Ist die Einladung für eine Person mit **„Hat eigene Arbeitsschichten“**, zeigt die Web-App **Meine Schichten**: eine Monatstafel wie in Family Hub (Schicht wählen, Tage antippen, **Speichern**) und einen Wechsel zum Wiederholen. Im Familienkalender heißen die Schichten „Oma · Früh“.

**Funktioniert auch ohne Internet.** Die Web-App (Einfach und Komplett) öffnet sich auch ohne Verbindung: das Handy zeigt die letzte Kopie der Termine (30 Tage zurück, 90 voraus) mit dem Hinweis „Nicht aktuell – keine Verbindung“ und der Zeit der letzten Aktualisierung. **+ Hinzufügen** geht weiter: der Termin bleibt auf dem Handy, als „Wartet auf Senden“ markiert, und wird von selbst und nur einmal gesendet, sobald das Handy wieder online ist (die Erwachsenen werden benachrichtigt, wenn Family Hub ihn wirklich erhält). Erlaubt die Familie es inzwischen nicht mehr, bleibt er als „Nicht gesendet“ auf dem Handy, zum Korrigieren, Wiederholen oder Löschen. Bereits in Family Hub vorhandene Termine ändern oder löschen braucht eine Verbindung. Die Kopie enthält nur, was Family Hub diesem Handy gegeben hat, wird bei jeder Aktualisierung ersetzt und (samt Warteschlange) gelöscht, wenn der Zugang endet.

**Privatsphäre.** Ein Gast sieht nur die Personen aus seiner Einladung; Termine anderer erreichen ihn nie, weder in der App noch in Mitteilungen noch in der Kopie auf dem Telefon. Ein als **Privat** markierter Termin geht nie an Gäste, auch wenn er eine Person betrifft, die sie sehen.

## Schichten vom Foto

*Seit 0.13.0.* Eine Person schreibt **einmal**, wie sie im Schichtplan steht; danach wird jedes Foto des Plans, das Family Hub erreicht, von **deiner eigenen KI** gelesen und ihre Schichten kommen von allein in den Kalender, ohne Bestätigungsbildschirm. Es funktioniert mit jedem Plan: monatlich oder wöchentlich, Personen in Zeilen oder Spalten, in jeder Sprache.

1. **Füge Home Assistant eine KI hinzu** (einmalig): Die Anleitung Schritt für Schritt steht unter [Schichten vom Foto: die KI hinzufügen](#schichten-vom-foto-ki). Family Hub nutzt deren **AI-Task**-Entität; angeboten werden nur Entitäten, die Bilder lesen können.
2. Unter **☰ → Schichten → Schicht-Foto** (oder auf dem Handy eines Gastes mit Schichten: **Meine Schichten → Schicht-Foto**) wähle die KI, schreibe **den Namen, wie er im Plan steht** (und andere Schreibweisen) und gib jeder Schichtart ihr **Kürzel im Plan** (F, S, N, „Früh“, „6-14“…). Eine Schichtart ohne Kürzel gilt mit ihrem **Namen**. Großbuchstaben, Leerzeichen, Punkte, Striche und Schrägstriche zählen nicht: „M.P“, „MP“ und „m-p“ sind dasselbe Kürzel. **Automatisch eintragen** ist standardmäßig an.
3. **Foto senden**, wie es am bequemsten ist:
   - **Android „Teilen“**: mit installierter Web-App das Bild aus WhatsApp, Galerie oder Kamera mit **Family Hub** teilen. Ohne Internet bleibt es auf dem Handy und wird gesendet, sobald das Netz wieder da ist.
   - die Schaltfläche **📷 Schicht-Foto** (Web-App Einfach und Komplett, und Panel) mit zwei Möglichkeiten (siehe Tabelle unten).
   - die **geheime Adresse** der Person (`/api/family_hub/shifts_photo/<geheim>`, einmal angezeigt, erneuerbar oder entfernbar): jede App, die ein Bild per POST senden kann, kann sie nutzen. Grenze 10 MB, nur Bilder.
   - die Aktion **`family_hub.import_shifts_from_image`** (Person, Datei oder Media-Source, optional Monat und Jahr), die mit den eingetragenen Tagen und den Zweifeln antwortet.

   | Gerät | 📸 Foto aufnehmen | 🖼️ Aus Galerie / Datei | Aus WhatsApp teilen |
   |---|---|---|---|
   | **Android**-Handy oder -Tablet | öffnet die Rückkamera | öffnet deine Fotos | **Teilen → Family Hub**, mit installierter Web-App |
   | **iPhone / iPad** | öffnet die Rückkamera | öffnet deine Fotos (auch HEIC) | nicht möglich: iOS erlaubt kein „Teilen“ an Web-Apps. **Nutze die beiden Schaltflächen**: Bild aus WhatsApp sichern, dann **Aus Galerie / Datei** |
   | **PC / Mac** | öffnet die Webcam (nur über `https` und mit Kamera; sonst erscheint die Schaltfläche nicht) | Datei wählen, auf das Fenster ziehen oder mit Strg+V (⌘V) einfügen | – |

   Bevor das Foto das Gerät verlässt, wird es verkleinert (höchstens 2500 px), richtig gedreht und von Metadaten samt GPS-Position befreit. Ist die Kamera blockiert, sagt Family Hub, wie du sie auf deinem Gerät erlaubst.

4. Family Hub trägt **nur sichere Schichten, nur an den Tagen des Fotos** ein und ersetzt, was an diesen Tagen stand, und benachrichtigt die Person und die Erwachsenen: „Schichten für Januar eingetragen: 22 Tage (2 zu prüfen)“ mit **Rückgängig** (7 Tage gültig, stellt genau die vorherigen Schichten wieder her). Ein unklarer Tag oder ein unbekanntes Kürzel wird **nicht eingetragen**: eine Benachrichtigung fragt („Am 14.01 steht „SP“: Welche Schicht ist das?“) und die Antwort lehrt das Kürzel. Dasselbe Foto zweimal bewirkt nichts. Ein Foto, das kein Schichtplan ist oder die Person nicht enthält, wird still ignoriert. Das Panel führt den Verlauf der Importe.

   **Ist die KI ausgelastet** (zum Beispiel „hohe Nachfrage“), versucht Family Hub es von selbst nach 1, 5 und 15 Minuten erneut; bis dahin bleibt das Foto nur im Speicher. Klappt es trotzdem nicht oder ist die gewählte KI nicht nutzbar (Modell nicht verfügbar, Schlüssel ungültig, Zugriff verweigert), werden die Person und die Erwachsenen benachrichtigt. Startet Home Assistant inzwischen neu, ist das Foto weg und du wirst gebeten, es noch einmal zu senden.

**Datenschutz.** Das Foto zeigt Namen von Kollegen: Es geht **nur an die KI, die du gewählt hast**, wird nie auf der Platte oder im Speicher abgelegt (auch nicht bei einem Fehler) und nur die Zeile der Person bleibt erhalten. In den Logs stehen weder Namen noch Foto-Inhalte. Das Handy eines Gastes kann Fotos nur für die eigene Person senden und nur mit eingeschalteter Schichtfunktion.

### WhatsApp-Fotos automatisch senden (Android, mit Automate)

WhatsApp hat keine offizielle Schnittstelle, deshalb verbindet sich Family Hub nie damit. Unter Android kann die kostenlose App **Automate** (LlamaLab) jedes neue Bild an die geheime Adresse senden:

1. Erstelle in Family Hub die **geheime Adresse** der Person (Schichten → Schicht-Foto → Adresse erstellen) und kopiere sie.
2. Installiere **Automate** aus Google Play und erstelle einen Ablauf mit: **File monitor** (oder *Content observe*) auf dem WhatsApp-Bilderordner (`Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Images`), Ereignis *erstellt*, dann **HTTP request** mit Methode `POST`, deiner Adresse und der neuen Datei als Inhalt (Typ `image/jpeg`). Die Namen der Blöcke können sich zwischen Automate-Versionen ändern; die Idee ist „neue Datei im Ordner → an die Adresse senden“. Erlaube Automate den Zugriff auf den Ordner, wenn es danach fragt.
3. Starte den Ablauf und lass ihn im Hintergrund laufen.

⚠️ **Jedes** in WhatsApp empfangene Bild in diesem Ordner (Familienfotos, Memes, Dokumente …) wird dann an deine KI gesendet, nicht nur der Schichtplan. Family Hub ignoriert, was kein Plan ist, aber die KI sieht es trotzdem. Wenn du das nicht willst, teile nur den Schichtplan mit **Teilen → Family Hub**.

<a id="schichten-vom-foto-ki"></a>

## Schichten vom Foto: die KI hinzufügen

Um Schicht-Fotos zu lesen, braucht Home Assistant eine KI. Du fügst sie **nur einmal** hinzu, und bei Google ist der Schlüssel kostenlos. Dieselben Schritte, jeweils mit einer Schaltfläche und einem Test der KI, stehen im Panel: **☰ › Schichten › Schicht-Foto › Wie aktiviere ich die KI in Home Assistant?**

1. **Schlüssel erstellen**: Öffne <https://aistudio.google.com/apikey> mit deinem Google-Konto, erstelle einen kostenlosen Schlüssel und kopiere ihn.
2. **In Home Assistant hinzufügen**: Einstellungen › Geräte & Dienste › Integration hinzufügen › **Google Gemini**, Schlüssel einfügen und absenden. Dabei entsteht die Entität **Google AI Task** (`ai_task.…`).
3. **In Family Hub wählen**: im Panel unter **☰ › Schichten › Schicht-Foto** bei **KI, die die Fotos liest**. Ohne Auswahl nutzt Family Hub die Standard-KI von Home Assistant (Einstellungen › System › KI, Datengenerierung), wenn sie Bilder lesen kann; dann kannst du diesen Schritt überspringen. Mit **Keine** werden die Fotos nicht gelesen.
4. **Auf dem Handy der Person, die die Schichten bekommt**: **Meine Schichten › Schicht-Foto**, schreibe, wie du im Plan stehst, und tippe auf **Speichern**.

**Gut zu wissen**

- **Auch eine andere KI geht**, wenn sie AI Task mit Anhängen unterstützt: OpenAI, Anthropic oder Ollama mit einem Modell, das Bilder liest. Family Hub bietet nur passende an.
- **Datenschutz beim kostenlosen Schlüssel**: Im kostenlosen Tarif darf Google die Daten, also auch das Foto mit den Namen der Kollegen, zur Verbesserung seiner Dienste nutzen. Mit aktivierter Abrechnung in AI Studio geschieht das nicht, und ein Foto kostet meist weniger als 1 Cent.
- **„Ausgelastet“**: Manchmal meldet der kostenlose Schlüssel zu hohe Nachfrage. Family Hub versucht es von selbst erneut.
- **„Das Modell ist nicht mehr verfügbar“**: Schalte unter Google Gemini › **Google AI Task** › Neu konfigurieren die **empfohlenen Einstellungen** aus und wähle ein verfügbares Modell (zum Beispiel `gemini-3.5-flash-lite`).

## Haushaltskosten

*Seit 0.14.0.* Abos, Verträge, Versicherungen und Rechnungen an einem Ort. Die Funktion ist **aus**, bis ein Erwachsener sie unter **☰ → Einstellungen** (oder in der Anleitung unter *Familie*) einschaltet; wer sie nicht nutzt, sieht nichts davon.

**Was du einträgst.** Name, Kategorie (die Liste ist änderbar), Anbieter, Betrag und Häufigkeit, Abbuchungstag, Vertrag (Beginn, Mindestlaufzeit, Ende, ob und um wie viel er sich verlängert, Kündigungsfrist), wer zahlt, wer die Hinweise bekommt, und Anhänge (Fotos oder PDF). Für die häufigsten Fälle gibt es Vorlagen. Die Zahlungsart steht in Worten („Gemeinschaftskonto“): **Kartennummern und IBAN werden abgelehnt**.

**Der letzte Tag zum Kündigen** wird aus Ende, Verlängerungen und Frist berechnet. Jeder Eintrag setzt seine Tage in den Kalender „Kosten“ des Panels (letzter Kündigungstag, Vertragsende und auf Wunsch Abbuchungen); sie wandern oder verschwinden mit dem Eintrag. Erinnert wird **30 Tage vorher, 7 Tage vorher und am Tag selbst um 9:00**, auf dem Handy derer, die die Hinweise bekommen, und auf ihrem Echo, unter Beachtung der Ruhezeiten. Alexa und Tablet nennen nie Beträge oder Nummern. Alexa lässt sich für einen Eintrag oder für alle ausschalten.

**Vertrag laden.** Mit einer KI in Home Assistant ([dieselbe wie für die Schicht-Fotos](#shift-photos-ai)) tippe auf **📸 Vertrag laden** und wähle Fotos oder PDF, auch mehrere Seiten: Die KI liest, und der Eintrag wird **von selbst gespeichert**. Eine Mitteilung sagt es, mit **Rückgängig** (7 Tage). Was nicht sicher ist, wird **nie erfunden**: Der Eintrag ist „Unvollständig“, und du bekommst eine Frage mit den wahrscheinlichsten Antworten; solange Frist oder Ende fehlen, wird kein Kündigungstag gezeigt. Gleicher Anbieter und gleiche Vertragsnummer aktualisieren den vorhandenen Eintrag; eine Rechnung kommt in den Verlauf ihres Eintrags. Ist die KI ausgelastet, wird nach 1, 5 und 15 Minuten neu versucht, und die Datei bleibt erhalten. Willst du lieber erst prüfen, schalte das automatische Speichern aus. Steht die KI auf **Keine**, wird nie etwas gesendet.

**Kündigung vorbereiten.** Ein A4-Brief mit Absender, Anbieter, Vertragsnummer und Enddatum in der Sprache deines Landes (Deutschland: ordentliche Kündigung; Italien: *disdetta / recesso*; sonst ein allgemeiner Text), für die ordentliche Kündigung, bei Preiserhöhung, Umzug oder Todesfall. Du kannst den Text ändern und dann das PDF herunterladen oder drucken, ihn als E-Mail öffnen oder die Kündigungsschaltfläche des Anbieters öffnen. Nach **Als verschickt markieren** läuft die Kündigung: Nach 14 Tagen ohne Bestätigung wirst du ans Nachfassen erinnert, und am Enddatum wird der Eintrag geschlossen und nicht mehr mitgezählt. *Allgemeine Vorlage, keine Rechtsberatung.*

**Verlauf und Übersicht.** Feste Beträge kommen am Abbuchungstag von selbst in den Verlauf. Die Übersicht zeigt Monat, Jahr, Monatsdurchschnitt, Vorjahr, Diagramme nach Monat und Kategorie und die 5 teuersten Einträge. CSV lässt sich exportieren und mit Vorschau importieren (zum Beispiel ein Kontoauszug). Eine Preiserhöhung wird mit dem Unterschied pro Jahr gemeldet. Vier freiwillige Sensoren (Kosten im Monat, im Jahr, nächstes Ende, nächste Kündigung) sehen **alle** Benutzer von Home Assistant.

**Alternativen suchen** öffnet die Vergleichsseiten deines Landes; Family Hub empfiehlt niemanden.

**Auf dem Handy (Web-App).** Unter **Freigabe** hat jedes Handy „Haushaltskosten“: **Nichts** (Standard), **Ansehen**, **Ansehen und ändern**. Die Vorlage **Erwachsenes Familienmitglied** setzt das Letzte. Großeltern, Babysitter und Handys von Kindern können es nie bekommen, und Home Assistant prüft das jedes Mal. Die Kosten sind ohne Internet lesbar; neue Einträge, Zahlungen und Dokumente warten auf dem Handy, werden von selbst gesendet, und das PDF wird danach vom Handy gelöscht. Unter Android nimmt **Teilen → Family Hub** auch PDFs und mehrere Dateien an. Mitteilungen auf dem Sperrbildschirm zeigen weder Namen noch Beträge, außer du erlaubst es. Wird die Erlaubnis entzogen, wird die Kopie auf dem Handy gelöscht.

**Automationen.** Die geheime Adresse in den Einstellungen der Kosten (`/api/family_hub/expenses_files/<geheim>`) nimmt ein Dokument per POST an: bis zu 10 Dateien mit je 10 MB. Wer sie kennt, kann Dokumente senden, aber nichts lesen.

**Datenschutz.** Einträge, Briefe und Anhänge bleiben in Home Assistant (Speicher der Integration und ein privater Ordner, beide im Backup). Kinder und Eingeladene sehen weder das Menü noch die Tage. In den Protokollen stehen keine Beträge, Namen, Adressen oder Nummern. Ein Dokument verlässt das Haus nur für die KI, die du gewählt hast.

**Eigene Seiten und Briefe.** Lege im Konfigurationsordner von Home Assistant eine Datei `family_hub/compare_sites.json` oder `family_hub/letters.json` mit nur deinen Änderungen an; die Originale liegen in [`custom_components/family_hub/expenses/data`](custom_components/family_hub/expenses/data).

## Handbuch und Videos

Jedes Fenster von Family Hub hat den Knopf **▶ So geht's**: ein kurzes Video der echten Bildschirme und darunter dieselben Schritte als Text. Im Menü ☰ steht unter **Handbuch und Videos** die ganze Liste. Die Videos sind ohne Ton, eines je Sprache: Bildschirme und Untertitel auf Deutsch, Englisch oder Italienisch, mit einer erfundenen Familie. Der Text ist Teil der App und auch ohne Internet lesbar; die Videos liegen auf den GitHub Pages dieses Projekts und laden erst, wenn du auf Wiedergabe tippst. Keine Cookies, kein Tracking: GitHub sieht nur die IP-Adresse, nicht, wo Family Hub geöffnet ist.

1. [Anleitung in 7 Schritten](https://edisonacdc.github.io/family-hub/tutorials/?v=setup&l=de)
2. [Personen, Farben und Rollen](https://edisonacdc.github.io/family-hub/tutorials/?v=people&l=de)
3. [Kalender und Kategorien](https://edisonacdc.github.io/family-hub/tutorials/?v=calendars&l=de)
4. [Neuer Termin, ändern und verschieben](https://edisonacdc.github.io/family-hub/tutorials/?v=events&l=de)
5. [Wiederholungen und ausgewählte Termine](https://edisonacdc.github.io/family-hub/tutorials/?v=repeats&l=de)
6. [Erinnerungen, Mitteilungen und Alexa](https://edisonacdc.github.io/family-hub/tutorials/?v=reminders&l=de)
7. [Müllabfuhr](https://edisonacdc.github.io/family-hub/tutorials/?v=waste&l=de)
8. [Listen: Einkauf und Aufgaben](https://edisonacdc.github.io/family-hub/tutorials/?v=lists&l=de)
9. [Schichten: Arten und Eintragen](https://edisonacdc.github.io/family-hub/tutorials/?v=shifts&l=de)
10. [Schicht-Foto und KI in Home Assistant](https://edisonacdc.github.io/family-hub/tutorials/?v=shift-photo&l=de)
11. [Haushaltskosten, Verträge und Kündigungen](https://edisonacdc.github.io/family-hub/tutorials/?v=expenses&l=de)
12. [Web-App für das Handy](https://edisonacdc.github.io/family-hub/tutorials/?v=phone&l=de)
13. [Ohne Internet nutzen](https://edisonacdc.github.io/family-hub/tutorials/?v=offline&l=de)
14. [Externer Kalender und ICS-Link](https://edisonacdc.github.io/family-hub/tutorials/?v=external&l=de)
15. [Bildschirm, Design und Sprache](https://edisonacdc.github.io/family-hub/tutorials/?v=screen&l=de)

## Häufige Fragen

**Brauche ich Alexa?** Nein. Lautsprecher sind optional; ohne sie funktionieren die anderen Kanäle.

**Brauche ich die Home-Assistant-App auf dem Handy?** Nein. Für Handy-Benachrichtigungen schon; ohne sie sind diese Optionen einfach ausgeblendet.

**Brauche ich YAML?** Nein. Alles wird in der Oberfläche eingerichtet.

**Brauche ich das Add-on?** Kalender und Erinnerungen funktionieren mit der Integration allein. Die Bildschirmansicht fürs Tablet ist das Add-on.

**Wo werden die Daten gespeichert?** Es gibt keine Datenbank. Die Einstellungen stehen in den Optionen der Integration, der Inhalt externer Kalender im Speicher von Home Assistant.

**In welchen Sprachen gibt es es?** Italienisch, Deutsch und Englisch, je nach Sprache von Home Assistant.

## Stand und Grenzen

- Getestet mit Home Assistant 2026.10.4 auf einer Testinstallation (automatische Tests) und auf einem Tablet im Browser. Noch zu prüfen in einem echten Zuhause: den Download eines externen Kalenders über einen Link, die Schaltflächen der Handy-Benachrichtigungen (Ereignis `mobile_app_notification_action` der Companion-App) und Alexa-Ansagen.
- Die Wetter- und Müll-Symbole wurden für dieses Projekt gezeichnet.
- Die Personen und Kalender in den Tests sind erfunden.

## Unterstützung

Wenn Family Hub deiner Familie hilft, kannst du mir einen Kaffee spendieren ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

Wenn es deiner Familie hilft, gib dem Repository einen ⭐ – so finden andere Familien es.

## Entwicklung

Integration (aus dem Hauptordner, mit einer Test-Instanz von Home Assistant):

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements_test.txt
pytest
ruff check . && ruff format --check .
mypy
```

Add-on (mit einem Fake-Home-Assistant und dem Browser Microsoft Edge):

```bash
cd addon
pip install -r requirements.txt pytest playwright
pytest
```

## Lizenz

MIT, siehe [LICENSE](LICENSE). Changelog des Add-ons: [addon/CHANGELOG.md](addon/CHANGELOG.md).

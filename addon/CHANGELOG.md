# Changelog: Family Hub UI (add-on)

## 0.14.1b1

### Italiano

Beta. Nessuna modifica incompatibile.

- **Correzione**: nel modulo dell'evento gli elenchi aperti di «Si ripete» e «Fine» erano illeggibili, scritti in nero su nero. Ora si leggono e hanno l'aspetto della finestra: stesso colore, angoli arrotondati, voce scelta in chiaro. (Su iPhone e Firefox l'elenco è quello del dispositivo.)
- **Tutte le tendine controllate**: evento, turni, impostazioni, procedura guidata, condivisione, Spese di casa e web app (Completa e Semplice) hanno colori espliciti e si leggono con il tema chiaro e con quello scuro.

### English

Beta. No breaking changes.

- **Fix**: in the event window the open lists of "Repeat" and "End" could not be read, black on black. They can now be read and look like the window: same colour, round corners, the chosen entry in light. (On iPhone and Firefox the list is the device's own.)
- **Every drop-down list checked**: event, shifts, settings, setup guide, sharing, Household expenses and the web app (Full and Simple) have colours of their own and can be read with the light and the dark theme.

### Deutsch

Beta. Keine inkompatiblen Änderungen.

- **Korrektur**: Im Terminfenster waren die geöffneten Listen „Wiederholen“ und „Ende“ nicht lesbar, Schwarz auf Schwarz. Jetzt sind sie lesbar und sehen aus wie das Fenster: gleiche Farbe, runde Ecken, der gewählte Eintrag hell. (Auf dem iPhone und in Firefox ist es die Liste des Geräts.)
- **Alle Auswahllisten geprüft**: Termin, Schichten, Einstellungen, Einrichtungsassistent, Teilen, Haushaltskosten und die Web-App (vollständig und einfach) haben eigene Farben und sind mit hellem und dunklem Design lesbar.

☕ Se Family Hub ti è utile, offrimi un caffè: https://ko-fi.com/edisonacdc

## 0.14.0

### Italiano

Stabile. Riassume le beta 0.13.1b1–b4 e 0.14.0b1; nessuna modifica incompatibile. Il modulo «Spese di casa» è spento finché un adulto non lo accende.

- **Spese di casa** (☰ › Impostazioni, o nella procedura guidata): abbonamenti, contratti, assicurazioni e bollette, solo per gli adulti. Family Hub calcola da solo l'ultimo giorno per disdire, anche con i rinnovi automatici. I numeri di carta e gli IBAN sono rifiutati.
- **Carica contratto**: da foto o PDF, anche più pagine, l'AI già usata per i turni legge e la voce viene salvata da sola, con «Annulla» per 7 giorni. Ciò che non è certo non viene inventato: la voce è «Da completare» e arriva una domanda. Le bollette entrano nello storico della loro voce. L'opzione si può spegnere: allora controlli tu prima di salvare.
- **Prepara la disdetta**: una lettera A4 in PDF, già compilata, nella lingua e secondo l'uso del Paese, con testo modificabile, email pronta, «Segna come spedita», sollecito dopo 14 giorni e chiusura alla data di fine.
- **Scadenze nel calendario del pannello**, con promemoria 30 giorni prima, 7 giorni prima e il giorno stesso alle 9:00, sul telefono e su Alexa (che non dice mai importi). Valgono gli orari di silenzio.
- **Storico, riepilogo con grafici, CSV** da esportare e importare, avviso di aumento di prezzo, quattro sensori facoltativi, «Cerca alternative» con i siti di confronto del tuo Paese.
- **Web app**: permesso «Spese di casa» per ogni telefono (Nessuno, Vedere, Vedere e modificare) e modello «Familiare adulto». Mai per bambini, nonni e babysitter. Funziona senza internet, e «Condividi» su Android accetta PDF e più file.
- **Correzione**: nella web app «Semplice», dopo «Condividi» di una foto dei turni ora compare davvero il messaggio che dice che cosa è successo.
- **▶ Guarda come si fa**: accanto al titolo di ogni finestra, e in ogni passo della procedura guidata, un pulsante apre un breve video delle schermate vere, in italiano, tedesco o inglese, con i sottotitoli e gli stessi passi scritti. Nel menu ☰ c'è l'elenco **Manuale e video** con 15 sezioni; bambini e invitati vedono solo le loro. I video sono sulle GitHub Pages di questo progetto e si caricano solo quando premi play: niente cookie, niente tracciamento; GitHub, come ogni sito, vede l'indirizzo IP di chi guarda.
- **Foto turni con l'AI predefinita**: se in «AI che legge le foto» non hai scelto niente, Family Hub usa l'AI predefinita di Home Assistant, purché sappia leggere le immagini. **Da sapere**: chi non aveva scelto un'AI, ma ne ha una predefinita, ora può mandare foto e queste vanno a quell'AI. Per non farlo scegli **Nessuna: non leggere le foto**.
- **Come attivo l'AI in Home Assistant?** In Foto turni quattro passi con un pulsante ciascuno, compresa una prova con un'immagine senza dati tuoi. La procedura guidata ha un nuovo passo facoltativo, «Turni e foto turni».
- **Altre correzioni**: con «Riduci trasparenza» i pulsanti principali si leggono di nuovo; sugli schermi larghi circa 1280 px il meteo non copre più il periodo.

### English

Stable. Sums up the betas 0.13.1b1–b4 and 0.14.0b1; no breaking changes. The "Household expenses" module is off until an adult turns it on.

- **Household expenses** (☰ › Settings, or in the guide): subscriptions, contracts, insurance and bills, for adults only. Family Hub works out the last day to cancel by itself, automatic renewals included. Card numbers and IBANs are refused.
- **Upload contract**: from photos or a PDF, several pages too, the AI already used for the shifts reads it and the entry is saved by itself, with "Undo" for 7 days. What is not certain is never made up: the entry is "To be completed" and you get a question. Bills go into the history of their entry. The option can be turned off: then you check before saving.
- **Prepare the cancellation**: an A4 letter in PDF, already filled in, in the language and manner of your country, with a text you can change, an e-mail ready to send, "Mark as sent", a reminder to chase after 14 days, and closing on the end date.
- **Deadlines in the panel's calendar**, with reminders 30 days before, 7 days before and on the day at 9:00, on the phone and on Alexa (which never says amounts). Quiet hours apply.
- **History, summary with charts, CSV** export and import, a notice when a price goes up, four optional sensors, "Find alternatives" with the comparison sites of your country.
- **Web app**: a "Household expenses" permission for each phone (Nothing, See, See and change) and an "Adult of the family" template. Never for children, grandparents and babysitters. It works without internet, and "Share" on Android takes PDFs and several files.
- **Fix**: in the "Simple" web app, after sharing a shift photo the message that says what happened is now really shown.
- **▶ See how it works**: beside the title of every window, and in every step of the setup guide, a button opens a short video of the real screens, in English, German or Italian, with subtitles and the same steps written. The menu ☰ has the list **Manual and videos** with 15 sections; children and invited people see only theirs. The videos are on this project's GitHub Pages and load only when you press play: no cookies, no tracking; GitHub, like any site, sees the viewer's IP address.
- **Shift photos with the default AI**: if nothing is chosen under "AI that reads the photos", Family Hub uses Home Assistant's default AI, as long as it can read pictures. **Good to know**: if you had not chosen an AI but have a default one, photos can now be sent and go to that AI. To prevent it choose **None: do not read the photos**.
- **How do I add the AI to Home Assistant?** In Shift photo, four steps with a button each, including a try with a picture that has none of your data. The setup guide has a new, optional step, "Shifts and shift photo".
- **Other fixes**: with "Reduce transparency" the main buttons can be read again; on screens about 1280 px wide the weather no longer covers the period.

### Deutsch

Stabil. Fasst die Betas 0.13.1b1–b4 und 0.14.0b1 zusammen; keine inkompatiblen Änderungen. Das Modul „Haushaltskosten“ ist aus, bis ein Erwachsener es einschaltet.

- **Haushaltskosten** (☰ › Einstellungen oder in der Anleitung): Abos, Verträge, Versicherungen und Rechnungen, nur für Erwachsene. Family Hub berechnet den letzten Tag zum Kündigen selbst, auch bei automatischer Verlängerung. Kartennummern und IBAN werden abgelehnt.
- **Vertrag laden**: Aus Fotos oder PDF, auch mit mehreren Seiten, liest die KI, die schon die Schichten liest, und der Eintrag wird von selbst gespeichert, mit „Rückgängig“ für 7 Tage. Was nicht sicher ist, wird nie erfunden: Der Eintrag ist „Unvollständig“, und du bekommst eine Frage. Rechnungen kommen in den Verlauf ihres Eintrags. Die Option lässt sich ausschalten: Dann prüfst du vor dem Speichern.
- **Kündigung vorbereiten**: ein fertig ausgefüllter A4-Brief als PDF in Sprache und Form deines Landes, mit änderbarem Text, fertiger E-Mail, „Als verschickt markieren“, Erinnerung ans Nachfassen nach 14 Tagen und Schließen am Enddatum.
- **Fristen im Kalender des Panels**, mit Erinnerungen 30 Tage vorher, 7 Tage vorher und am Tag selbst um 9:00, auf dem Handy und über Alexa (die nie Beträge nennt). Ruhezeiten gelten.
- **Verlauf, Übersicht mit Diagrammen, CSV** zum Exportieren und Importieren, Hinweis bei Preiserhöhung, vier freiwillige Sensoren, „Alternativen suchen“ mit den Vergleichsseiten deines Landes.
- **Web-App**: Erlaubnis „Haushaltskosten“ für jedes Handy (Nichts, Ansehen, Ansehen und ändern) und die Vorlage „Erwachsenes Familienmitglied“. Nie für Kinder, Großeltern und Babysitter. Sie funktioniert ohne Internet, und „Teilen“ unter Android nimmt PDFs und mehrere Dateien an.
- **Korrektur**: In der „einfachen“ Web-App erscheint nach dem Teilen eines Schicht-Fotos jetzt wirklich die Meldung, was passiert ist.
- **▶ So geht's**: Neben dem Titel jedes Fensters und in jedem Schritt des Einrichtungsassistenten öffnet ein Knopf ein kurzes Video der echten Bildschirme, auf Deutsch, Englisch oder Italienisch, mit Untertiteln und denselben Schritten als Text. Im Menü ☰ gibt es die Liste **Handbuch und Videos** mit 15 Abschnitten; Kinder und Eingeladene sehen nur ihre. Die Videos liegen auf den GitHub Pages dieses Projekts und laden erst bei der Wiedergabe: keine Cookies, kein Tracking; GitHub sieht wie jede Website die IP-Adresse.
- **Schicht-Fotos mit der Standard-KI**: Ist bei „KI, die die Fotos liest“ nichts gewählt, nutzt Family Hub die Standard-KI von Home Assistant, sofern sie Bilder lesen kann. **Gut zu wissen**: Wer keine KI gewählt hatte, aber eine Standard-KI hat, kann jetzt Fotos senden, und sie gehen an diese KI. Um das zu verhindern, wähle **Keine: Fotos nicht lesen**.
- **Wie aktiviere ich die KI in Home Assistant?** Unter Schicht-Foto vier Schritte mit je einem Knopf, samt Probe mit einem Bild ohne deine Daten. Der Einrichtungsassistent hat einen neuen, freiwilligen Schritt „Schichten und Schicht-Foto“.
- **Weitere Korrekturen**: Mit „Transparenz verringern“ sind die Hauptknöpfe wieder lesbar; bei rund 1280 px Breite verdeckt das Wetter den Zeitraum nicht mehr.

☕ Se Family Hub ti è utile, offrimi un caffè: https://ko-fi.com/edisonacdc

## 0.14.0b1

### Italiano

Beta. Nessuna modifica incompatibile. Il modulo nuovo è spento finché un adulto non lo accende.

- **Spese di casa** (☰ › Impostazioni, o nella procedura guidata): abbonamenti, contratti, assicurazioni e bollette, solo per gli adulti. Family Hub calcola da solo l'ultimo giorno per disdire, anche con i rinnovi automatici. I numeri di carta e gli IBAN sono rifiutati.
- **Carica contratto**: da foto o PDF, anche più pagine, l'AI già usata per i turni legge e la voce viene salvata da sola, con «Annulla» per 7 giorni. Ciò che non è certo non viene inventato: la voce è «Da completare» e arriva una domanda. Le bollette entrano nello storico della loro voce. L'opzione si può spegnere: allora controlli tu prima di salvare.
- **Prepara la disdetta**: una lettera A4 in PDF, già compilata, nella lingua e secondo l'uso del Paese, con testo modificabile, email pronta, «Segna come spedita», sollecito dopo 14 giorni e chiusura alla data di fine.
- **Scadenze nel calendario del pannello**, con promemoria 30 giorni prima, 7 giorni prima e il giorno stesso alle 9:00, sul telefono e su Alexa (che non dice mai importi). Valgono gli orari di silenzio.
- **Storico, riepilogo con grafici, CSV** da esportare e importare, avviso di aumento di prezzo, quattro sensori facoltativi, «Cerca alternative» con i siti di confronto del tuo Paese.
- **Web app**: permesso «Spese di casa» per ogni telefono (Nessuno, Vedere, Vedere e modificare) e modello «Familiare adulto». Mai per bambini, nonni e babysitter. Funziona senza internet, e «Condividi» su Android accetta PDF e più file.
- **Correzione**: nella web app «Semplice», dopo «Condividi» di una foto dei turni ora compare davvero il messaggio che dice che cosa è successo.
- **Manuale**: nuovo video «Spese di casa, contratti e disdette» (15 sezioni).

### English

Beta. No breaking changes. The new module is off until an adult turns it on.

- **Household expenses** (☰ › Settings, or in the guide): subscriptions, contracts, insurance and bills, for adults only. Family Hub works out the last day to cancel by itself, automatic renewals included. Card numbers and IBANs are refused.
- **Upload contract**: from photos or a PDF, several pages too, the AI already used for the shifts reads it and the entry is saved by itself, with "Undo" for 7 days. What is not certain is never made up: the entry is "To be completed" and you get a question. Bills go into the history of their entry. The option can be turned off: then you check before saving.
- **Prepare the cancellation**: an A4 letter in PDF, already filled in, in the language and manner of your country, with a text you can change, an e-mail ready to send, "Mark as sent", a reminder to chase after 14 days, and closing on the end date.
- **Deadlines in the panel's calendar**, with reminders 30 days before, 7 days before and on the day at 9:00, on the phone and on Alexa (which never says amounts). Quiet hours apply.
- **History, summary with charts, CSV** export and import, a notice when a price goes up, four optional sensors, "Find alternatives" with the comparison sites of your country.
- **Web app**: a "Household expenses" permission for each phone (Nothing, See, See and change) and an "Adult of the family" template. Never for children, grandparents and babysitters. It works without internet, and "Share" on Android takes PDFs and several files.
- **Fix**: in the "Simple" web app, after sharing a shift photo the message that says what happened is now really shown.
- **Manual**: a new video, "Household expenses, contracts and cancelling" (15 sections).

### Deutsch

Beta. Keine inkompatiblen Änderungen. Das neue Modul ist aus, bis ein Erwachsener es einschaltet.

- **Haushaltskosten** (☰ › Einstellungen oder in der Anleitung): Abos, Verträge, Versicherungen und Rechnungen, nur für Erwachsene. Family Hub berechnet den letzten Tag zum Kündigen selbst, auch bei automatischer Verlängerung. Kartennummern und IBAN werden abgelehnt.
- **Vertrag laden**: Aus Fotos oder PDF, auch mit mehreren Seiten, liest die KI, die schon die Schichten liest, und der Eintrag wird von selbst gespeichert, mit „Rückgängig“ für 7 Tage. Was nicht sicher ist, wird nie erfunden: Der Eintrag ist „Unvollständig“, und du bekommst eine Frage. Rechnungen kommen in den Verlauf ihres Eintrags. Die Option lässt sich ausschalten: Dann prüfst du vor dem Speichern.
- **Kündigung vorbereiten**: ein fertig ausgefüllter A4-Brief als PDF in Sprache und Form deines Landes, mit änderbarem Text, fertiger E-Mail, „Als verschickt markieren“, Erinnerung ans Nachfassen nach 14 Tagen und Schließen am Enddatum.
- **Fristen im Kalender des Panels**, mit Erinnerungen 30 Tage vorher, 7 Tage vorher und am Tag selbst um 9:00, auf dem Handy und über Alexa (die nie Beträge nennt). Ruhezeiten gelten.
- **Verlauf, Übersicht mit Diagrammen, CSV** zum Exportieren und Importieren, Hinweis bei Preiserhöhung, vier freiwillige Sensoren, „Alternativen suchen“ mit den Vergleichsseiten deines Landes.
- **Web-App**: Erlaubnis „Haushaltskosten“ für jedes Handy (Nichts, Ansehen, Ansehen und ändern) und die Vorlage „Erwachsenes Familienmitglied“. Nie für Kinder, Großeltern und Babysitter. Sie funktioniert ohne Internet, und „Teilen“ unter Android nimmt PDFs und mehrere Dateien an.
- **Korrektur**: In der „einfachen“ Web-App erscheint nach dem Teilen eines Schicht-Fotos jetzt wirklich die Meldung, was passiert ist.
- **Handbuch**: neues Video „Haushaltskosten, Verträge und Kündigungen“ (15 Abschnitte).

☕ Se Family Hub ti è utile, offrimi un caffè: https://ko-fi.com/edisonacdc

## 0.13.1b4

### Italiano

Beta. Nessuna modifica incompatibile. I video del manuale sono stati rifatti.

- **Un video per lingua**: le schermate filmate ora sono in italiano, tedesco o inglese come i sottotitoli, con le date scritte come in quella lingua. Per le altre lingue, inglese.
- **Sottotitoli a tempo**: ogni sottotitolo compare quando si vede ciò che descrive. Ora si vedono davvero il passo 7 della procedura guidata, il passo 6 con il tema, «Conferma» e la striscia delle notifiche sul telefono, la foto dei turni e i turni letti. Un controllo automatico guarda l'immagine a metà di ogni sottotitolo.
- **Niente schermate sovrapposte**: tra una schermata e l'altra c'è un taglio netto.
- **Privacy**: GitHub non riceve più l'indirizzo da cui è aperto Family Hub. Vede solo l'indirizzo IP di chi guarda, come ogni sito.
- I sottotitoli sono accesi da subito; si spengono con il pulsante del video.

### English

Beta. No breaking changes. The manual's videos have been made again.

- **One video for each language**: the filmed screens are now in English, German or Italian like the subtitles, with dates written as in that language. English for any other language.
- **Subtitles in time**: each subtitle appears when what it describes is on screen. Step 7 of the setup guide, step 6 with the theme, "Confirm" and the notification strip on the phone, the shift photo and the shifts read from it are now really shown. An automatic check looks at the picture halfway through every subtitle.
- **No more overlapping screens**: one screen follows another with a clean cut.
- **Privacy**: GitHub no longer receives the address Family Hub is opened from. It only sees the viewer's IP address, like any site.
- Subtitles are on from the start; the video's own button turns them off.

### Deutsch

Beta. Keine inkompatiblen Änderungen. Die Videos des Handbuchs wurden neu gemacht.

- **Ein Video je Sprache**: Die gefilmten Bildschirme sind jetzt auf Deutsch, Englisch oder Italienisch wie die Untertitel, mit dem Datumsformat der Sprache. Für andere Sprachen auf Englisch.
- **Untertitel zur richtigen Zeit**: Jeder Untertitel erscheint, wenn zu sehen ist, was er beschreibt. Schritt 7 der Anleitung, Schritt 6 mit dem Design, „Bestätigen“ und der Streifen für Mitteilungen auf dem Handy, das Schicht-Foto und die gelesenen Schichten sind jetzt wirklich zu sehen. Eine automatische Prüfung schaut sich das Bild in der Mitte jedes Untertitels an.
- **Keine überlagerten Bildschirme mehr**: Zwischen zwei Bildschirmen liegt ein klarer Schnitt.
- **Datenschutz**: GitHub erfährt nicht mehr, unter welcher Adresse Family Hub geöffnet ist. Es sieht nur die IP-Adresse, wie jede Website.
- Die Untertitel sind von Anfang an eingeschaltet; der Knopf im Video schaltet sie aus.

## 0.13.1b3

### Italiano

Beta. Nessuna modifica incompatibile. (La 0.13.1b2 non è mai uscita: è tutta qui.)

- **▶ Guarda come si fa**: accanto al titolo di ogni finestra, e in ogni passo della procedura guidata, un pulsante apre un breve video delle schermate vere, senza voce e con i sottotitoli nella lingua di Family Hub (italiano, tedesco, inglese; per le altre lingue, inglese). Sotto ci sono gli stessi passi, scritti.
- **Manuale e video**: nel menu ☰, e in fondo alla web app, l'elenco delle 14 sezioni. Bambini e invitati vedono solo quelle delle funzioni che possono usare.
- **Senza internet** il testo c'è sempre; al posto del video compare «Serve internet per il video».
- **Privacy**: i video sono sulle GitHub Pages di questo progetto, e nessun altro servizio viene contattato. Aprendo una sezione si scarica la copertina, il video solo quando premi play. Niente cookie, niente tracciamento. GitHub, come ogni sito, vede l'indirizzo IP di chi guarda e l'indirizzo da cui è aperto Family Hub.
- **Come attivo l'AI in Home Assistant?** In Foto turni quattro passi con un pulsante ciascuno: crea la chiave, aggiungi l'AI, controlla, provala con un'immagine di prova senza dati tuoi. Gli errori dicono che cosa fare.
- **Procedura guidata**: nuovo passo 7, facoltativo, «Turni e foto turni».
- **Correzioni**: con «Riduci trasparenza» i pulsanti principali si leggono di nuovo; il campo dell'indirizzo nei calendari esterni ha lo stile degli altri; sugli schermi larghi circa 1280 px il meteo non copre più il periodo.

### English

Beta. No breaking changes. (0.13.1b2 was never released: all of it is here.)

- **▶ See how it works**: beside the title of every window, and in every step of the setup guide, a button opens a short video of the real screens, with no voice and with subtitles in Family Hub's language (English, German, Italian; English for any other). Below it are the same steps, written. The filmed screens are in Italian.
- **Manual and videos**: in the menu ☰, and at the bottom of the web app, the list of the 14 sections. Children and invited people see only those about the functions they can use.
- **Without internet** the text is always there; in place of the video it says "The video needs internet".
- **Privacy**: the videos are on this project's GitHub Pages, and no other service is contacted. Opening a section downloads its picture; the video only loads when you press play. No cookies, no tracking. GitHub, like any site, sees the viewer's IP address and the address Family Hub is opened from.
- **How do I add the AI to Home Assistant?** In Shift photo, four steps with a button each: create the key, add the AI, check, try it with a test picture that has none of your data. Errors say what to do.
- **Setup guide**: a new, optional step 7, "Shifts and shift photo".
- **Fixes**: with "Reduce transparency" the main buttons can be read again; the address field of external calendars looks like the others; on screens about 1280 px wide the weather no longer covers the period.

### Deutsch

Beta. Keine inkompatiblen Änderungen. (Die 0.13.1b2 ist nie erschienen: Alles daraus ist hier.)

- **▶ So geht's**: Neben dem Titel jedes Fensters und in jedem Schritt des Einrichtungsassistenten öffnet ein Knopf ein kurzes Video der echten Bildschirme, ohne Ton und mit Untertiteln in der Sprache von Family Hub (Deutsch, Englisch, Italienisch; sonst Englisch). Darunter stehen dieselben Schritte als Text. Die gefilmten Bildschirme sind auf Italienisch.
- **Handbuch und Videos**: im Menü ☰ und unten in der Web-App die Liste der 14 Abschnitte. Kinder und Eingeladene sehen nur die zu den Funktionen, die sie nutzen können.
- **Ohne Internet** ist der Text immer da; statt des Videos steht dort „Für das Video brauchst du Internet“.
- **Datenschutz**: Die Videos liegen auf den GitHub Pages dieses Projekts, kein anderer Dienst wird angesprochen. Beim Öffnen eines Abschnitts lädt das Vorschaubild, das Video erst bei der Wiedergabe. Keine Cookies, kein Tracking. GitHub sieht wie jede Website die IP-Adresse und die Adresse, unter der Family Hub geöffnet ist.
- **Wie aktiviere ich die KI in Home Assistant?** Unter Schicht-Foto vier Schritte mit je einem Knopf: Schlüssel anlegen, KI hinzufügen, prüfen, mit einem Testbild ohne deine Daten ausprobieren. Fehlermeldungen sagen, was zu tun ist.
- **Einrichtungsassistent**: neuer, freiwilliger Schritt 7 „Schichten und Schicht-Foto“.
- **Korrekturen**: Mit „Transparenz verringern“ sind die Hauptknöpfe wieder lesbar; das Adressfeld der externen Kalender sieht aus wie die anderen; bei rund 1280 px Breite verdeckt das Wetter den Zeitraum nicht mehr.

## 0.13.1b1

### Italiano

Beta. Nessuna modifica incompatibile.

- **Foto turni con l'AI predefinita**: se in «AI che legge le foto» non hai scelto niente, Family Hub usa l'AI predefinita di Home Assistant (Impostazioni › Sistema › AI, generazione di dati), purché sappia leggere le immagini. Il pannello mostra quale. Un'AI scelta in Family Hub ha sempre la precedenza.
- **Da sapere**: chi non aveva scelto un'AI, ma ne ha una predefinita in Home Assistant, ora può mandare foto e queste vanno a quell'AI. Per non farlo scegli **Nessuna: non leggere le foto**.

### English

Beta. No breaking changes.

- **Shift photos with the default AI**: if nothing is chosen under "AI that reads the photos", Family Hub uses Home Assistant's default AI (Settings › System › AI, data generation), as long as it can read pictures. The panel shows which one. An AI chosen in Family Hub always comes first.
- **Good to know**: if you had not chosen an AI but have a default one in Home Assistant, photos can now be sent and go to that AI. To prevent it choose **None: do not read the photos**.

### Deutsch

Beta. Keine inkompatiblen Änderungen.

- **Schicht-Fotos mit der Standard-KI**: Ist bei „KI, die die Fotos liest“ nichts gewählt, nutzt Family Hub die Standard-KI von Home Assistant (Einstellungen › System › KI, Datengenerierung), sofern sie Bilder lesen kann. Das Panel zeigt, welche. Eine in Family Hub gewählte KI hat immer Vorrang.
- **Gut zu wissen**: Wer keine KI gewählt hatte, aber in Home Assistant eine Standard-KI hat, kann jetzt Fotos senden, und sie gehen an diese KI. Um das zu verhindern, wähle **Keine: Fotos nicht lesen**.

## 0.13.0

### Italiano

Stabile. Riassume le beta 0.13.0b1–b3; nessuna modifica incompatibile.

- **Turni inseriti in automatico da una foto**: ogni persona scrive una volta il suo nome nella tabella dei turni; poi basta una foto della tabella e i suoi turni entrano nel calendario, senza conferma (si può disattivare). Va bene qualsiasi tabella, mensile o settimanale, in qualsiasi lingua. Entrano solo i turni certi, solo nei giorni della foto.
- **La foto si manda da qualsiasi dispositivo**: **Condividi** da WhatsApp su Android (con la web app installata), i pulsanti **📸 Scatta foto** e **🖼️ Dalla galleria / file** su Android, iPhone e PC; al computer anche con la **webcam** (in `https`), **trascinando** la foto o **incollandola** con Ctrl+V. Su iPhone si usano i due pulsanti: iOS non permette «Condividi» verso le web app. Ci sono anche un indirizzo segreto per persona e l'azione `family_hub.import_shifts_from_image`.
- **La legge l'AI Task che scegli tu** (Google Gemini, OpenAI, Anthropic, Ollama…). La guida passo passo, con la chiave gratuita di Google, è nel README: [Turni da foto: aggiungere l'AI](https://github.com/EdisonACDC/family-hub/blob/main/README.it.md#turni-da-foto-ai). Il link «Come si fa» compare anche nella web app e nel pannello finché manca l'AI.
- **Codici sconosciuti**: arriva una domanda («che turno è?») e la risposta viene ricordata per le foto successive.
- **Codici con il punto**: maiuscole, spazi, punti, trattini e barre non contano («M.P» = «MP»). Un tipo senza codice vale con il suo nome. Si riconoscono gli scambi 1/I/l e 0/O se va bene un solo tipo; due tipi uguali senza punti restano una domanda.
- **Annulla per 7 giorni**: ripristina esattamente i turni di prima.
- **AI occupata**: Family Hub riprova da solo dopo 1, 5 e 15 minuti e lo mostra in «Ultime foto». Se non riesce, o se l'AI scelta non si può usare, avvisa la persona e gli adulti con il motivo.
- **Privacy**: la foto va solo all'AI scelta e non viene mai salvata: resta in memoria, con un file temporaneo privato solo durante la lettura. Prima dell'invio dall'app viene ridotta e ripulita della posizione GPS (tranne le HEIC che il browser non sa leggere, inviate così come sono). Il telefono di un ospite manda foto solo per la propria persona e solo con i turni attivi.

### English

Stable. Sums up the betas 0.13.0b1–b3; no breaking changes.

- **Shifts put in the calendar automatically from a photo**: each person writes once her name in the shift table; then a photo of the table is enough and her shifts go into the calendar with no confirmation (this can be turned off). Any table works, monthly or weekly, in any language. Only certain shifts go in, only on the days in the photo.
- **Send the photo from any device**: **Share** from WhatsApp on Android (with the web app installed), the **📸 Take a photo** and **🖼️ From gallery / file** buttons on Android, iPhone and PC; on a computer also with the **webcam** (over `https`), by **dropping** the photo or **pasting** it with Ctrl+V. On iPhone use the two buttons: iOS does not allow "Share" to web apps. There are also a secret address per person and the `family_hub.import_shifts_from_image` action.
- **It is read by the AI Task you choose** (Google Gemini, OpenAI, Anthropic, Ollama…). The step-by-step guide, with Google's free key, is in the README: [Shifts from a photo: add the AI](https://github.com/EdisonACDC/family-hub/blob/main/README.md#shift-photos-ai). The "How to do it" link is also in the web app and the panel as long as the AI is missing.
- **Unknown codes**: a question arrives ("which shift is that?") and the answer is remembered for the next photos.
- **Codes with a dot**: capital letters, spaces, dots, dashes and slashes do not matter ("M.P" = "MP"). A type without a code goes by its name. Mixed-up 1/I/l and 0/O are recognised if only one type fits; two types equal without dots stay a question.
- **Undo for 7 days**: puts back exactly the previous shifts.
- **AI busy**: Family Hub tries again by itself after 1, 5 and 15 minutes and shows it in "Latest photos". If it cannot read the photo, or the chosen AI cannot be used, the person and the adults are told why.
- **Privacy**: the photo goes only to the chosen AI and is never saved: it stays in memory, with a private temporary file only while it is read. Before the app sends it, it is made smaller and cleaned of its GPS position (except HEIC photos the browser cannot read, sent as they are). A guest's phone sends photos only for its own person and only with shifts on.

### Deutsch

Stabil. Fasst die Betas 0.13.0b1–b3 zusammen; keine inkompatiblen Änderungen.

- **Schichten automatisch aus einem Foto**: Jede Person schreibt einmal ihren Namen im Schichtplan; danach genügt ein Foto des Plans und ihre Schichten kommen ohne Rückfrage in den Kalender (abschaltbar). Jeder Plan funktioniert, monatlich oder wöchentlich, in jeder Sprache. Eingetragen werden nur sichere Schichten, nur an den Tagen des Fotos.
- **Foto von jedem Gerät senden**: **Teilen** aus WhatsApp unter Android (mit installierter Web-App), die Schaltflächen **📸 Foto aufnehmen** und **🖼️ Aus Galerie / Datei** auf Android, iPhone und PC; am Computer auch mit der **Webcam** (über `https`), durch **Hineinziehen** oder **Einfügen** mit Strg+V. Auf dem iPhone nutzt man die beiden Schaltflächen: iOS erlaubt kein „Teilen“ an Web-Apps. Dazu gibt es eine geheime Adresse pro Person und die Aktion `family_hub.import_shifts_from_image`.
- **Gelesen wird es von der AI Task deiner Wahl** (Google Gemini, OpenAI, Anthropic, Ollama …). Die Anleitung Schritt für Schritt, mit dem kostenlosen Schlüssel von Google, steht in der README: [Schichten vom Foto: die KI hinzufügen](https://github.com/EdisonACDC/family-hub/blob/main/README.de.md#schichten-vom-foto-ki). Der Link „So geht es“ erscheint auch in der Web-App und im Panel, solange die KI fehlt.
- **Unbekannte Kürzel**: Es kommt eine Frage („Welche Schicht ist das?“) und die Antwort wird für die nächsten Fotos gemerkt.
- **Kürzel mit Punkt**: Großbuchstaben, Leerzeichen, Punkte, Striche und Schrägstriche zählen nicht („M.P“ = „MP“). Eine Schichtart ohne Kürzel gilt mit ihrem Namen. Verwechslungen von 1/I/l und 0/O werden erkannt, wenn nur eine Schichtart passt; zwei ohne Punkte gleiche Schichtarten bleiben eine Frage.
- **7 Tage lang rückgängig**: stellt genau die vorherigen Schichten wieder her.
- **KI ausgelastet**: Family Hub versucht es von selbst nach 1, 5 und 15 Minuten erneut und zeigt es in „Letzte Fotos“. Klappt es nicht oder ist die gewählte KI nicht nutzbar, erfahren die Person und die Erwachsenen den Grund.
- **Datenschutz**: Das Foto geht nur an die gewählte KI und wird nie gespeichert: Es bleibt im Speicher, mit einer privaten temporären Datei nur während des Lesens. Vor dem Senden aus der App wird es verkleinert und von der GPS-Position befreit (außer HEIC-Fotos, die der Browser nicht lesen kann; sie werden unverändert gesendet). Das Handy eines Gastes sendet Fotos nur für die eigene Person und nur mit eingeschalteten Schichten.

## 0.13.0b3 (beta)

### Italiano

Beta. **Foto turni: codici con il punto**; nessuna modifica incompatibile.

- Un tipo di turno senza «Codice nella tabella» vale con il suo **nome**: viene mandato all'AI nell'elenco dei codici e usato per il confronto.
- Nel confronto non contano maiuscole, spazi, punti, trattini e barre: «M.P», «MP», «M P» e «m-p» sono lo stesso codice.
- Se il codice letto non corrisponde a nessun tipo, si prova scambiando 1/I/l e 0/O («M1P» → «MI.P»), ma solo se va bene **un solo** tipo; altrimenti resta una domanda.
- Due tipi che diventano uguali senza punti («M.P» e «MP») restano sempre una domanda, giorno per giorno: la risposta vale solo per quel giorno.
- All'AI viene chiesto di copiare il codice esattamente come stampato, punti compresi.

### English

Beta. **Shift photos: codes with a dot**; no breaking changes.

- A shift type without a "Code in the table" goes by its **name**: it is given to the AI in the list of codes and used for the comparison.
- Capital letters, spaces, dots, dashes and slashes do not matter in the comparison: "M.P", "MP", "M P" and "m-p" are the same code.
- If the code read matches no type, 1/I/l and 0/O are tried in each other's place ("M1P" → "MI.P"), but only if **one** type fits; otherwise it stays a question.
- Two types that become equal without dots ("M.P" and "MP") always stay a question, day by day: the answer counts for that day only.
- The AI is asked to copy the code exactly as printed, dots included.

### Deutsch

Beta. **Schicht-Fotos: Kürzel mit Punkt**; keine inkompatiblen Änderungen.

- Eine Schichtart ohne „Kürzel im Plan“ gilt mit ihrem **Namen**: Er wird der KI in der Liste der Kürzel mitgegeben und für den Vergleich verwendet.
- Beim Vergleich zählen Großbuchstaben, Leerzeichen, Punkte, Striche und Schrägstriche nicht: „M.P“, „MP“, „M P“ und „m-p“ sind dasselbe Kürzel.
- Passt das gelesene Kürzel zu keiner Schichtart, werden 1/I/l und 0/O vertauscht probiert („M1P“ → „MI.P“), aber nur, wenn **genau eine** Schichtart passt; sonst bleibt es eine Frage.
- Zwei Schichtarten, die ohne Punkte gleich werden („M.P“ und „MP“), bleiben immer eine Frage, Tag für Tag: Die Antwort gilt nur für diesen Tag.
- Die KI soll das Kürzel genau wie gedruckt abschreiben, einschließlich der Punkte.

## 0.13.0b2 (beta)

### Italiano

Beta. **Foto turni: affidabile e su tutti i dispositivi**; nessuna modifica incompatibile.

- Se l'AI Task fallisce (503 «alta richiesta», timeout, errore passeggero) Family Hub **riprova da solo dopo 1, 5 e 15 minuti**. Nel frattempo la foto resta **solo in memoria** (il file temporaneo privato esiste solo durante ogni tentativo) e sparisce appena letta o dopo l'ultimo tentativo.
- In «Ultime foto» la riga compare **subito**: «In lettura…», poi «AI occupata, riprovo tra X min», poi il risultato. Vale anche per la card della web app e per il pannello.
- Se anche l'ultimo tentativo fallisce, notifica alla persona e agli adulti: «Non sono riuscito a leggere la foto dei turni: mandala di nuovo» (anche per l'indirizzo segreto, che prima non avvisava). Se Home Assistant si riavvia durante l'attesa la foto è persa (era solo in memoria): al riavvio arriva la stessa notifica. Mai in silenzio.
- Le foto già in attesa non si duplicano: la stessa foto mandata due volte mentre si riprova non viene riletta.
- Errori definitivi (modello AI non disponibile, chiave non valida, permesso negato): nessun tentativo inutile, notifica **subito** con il motivo in parole semplici, visibile anche in «Ultime foto».
- Due pulsanti in «Foto turni» (web app Semplice e Completa, pannello): **📸 Scatta foto** e **🖼️ Dalla galleria / file**. Su telefoni e tablet (Android, iPhone, iPad) «Scatta foto» apre la fotocamera posteriore; su PC e Mac apre la **webcam** con anteprima (solo in `https` e se c'è una fotocamera). Al computer la foto si può anche **trascinare** o **incollare** con Ctrl+V.
- Prima dell'invio la foto viene ridotta sul dispositivo (massimo 2500 px, JPEG), raddrizzata e ripulita dei metadati, **posizione GPS compresa**. Le foto **HEIC** sono convertite se il browser le sa leggere, altrimenti accettate così come sono.
- Se la fotocamera è bloccata, un messaggio dice come consentirla su Android, iPhone e PC. Le pagine degli invitati possono ora chiedere la fotocamera (`Permissions-Policy: camera=(self)`); microfono e posizione restano vietati.
- Su iPhone «Condividi» verso le web app non è permesso da iOS: si usano i due pulsanti.
- Limiti: non provato con un'AI reale né su iPhone, telefoni Android e webcam reali (solo simulati nei test).

### English

Beta. **Shift photos: reliable and on every device**; no breaking changes.

- If the AI Task fails (503 "high demand", timeout, a passing error) Family Hub **tries again by itself after 1, 5 and 15 minutes**. Meanwhile the photo stays **only in memory** (the private temporary file exists only during each try) and is gone as soon as it is read or after the last try.
- In "Latest photos" the row appears **at once**: "Reading…", then "AI busy, trying again in X min", then the result. The same in the web app card and in the panel.
- If the last try fails too, the person and the adults are notified: "I could not read the photo of the shifts: please send it again" (also for the secret address, which did not tell before). If Home Assistant restarts while waiting the photo is lost (it was only in memory): at startup the same notice arrives. Never in silence.
- Photos already waiting are not duplicated: the same photo sent twice while retrying is not read again.
- Final errors (AI model not available, key not valid, access denied): no useless tries, a notification **at once** with the reason in plain words, also shown in "Latest photos".
- Two buttons in "Shift photo" (Simple and Full web app, panel): **📸 Take a photo** and **🖼️ From gallery / file**. On phones and tablets (Android, iPhone, iPad) "Take a photo" opens the back camera; on PC and Mac it opens the **webcam** with a preview (only over `https` and with a camera). On a computer the photo can also be **dropped** or **pasted** with Ctrl+V.
- Before sending, the photo is made smaller on the device (2500 px at most, JPEG), turned the right way and cleaned of its metadata, **GPS position included**. **HEIC** photos are converted when the browser can read them, otherwise accepted as they are.
- If the camera is blocked, a message says how to allow it on Android, iPhone and PC. The guests' pages may now ask for the camera (`Permissions-Policy: camera=(self)`); microphone and position stay forbidden.
- On iPhone, iOS does not allow "Share" to web apps: use the two buttons.
- Limits: not tried with a real AI, nor on real iPhones, Android phones and webcams (only simulated in the tests).

### Deutsch

Beta. **Schicht-Fotos: zuverlässig und auf allen Geräten**; keine inkompatiblen Änderungen.

- Schlägt die AI Task fehl (503 „hohe Nachfrage“, Timeout, vorübergehender Fehler), versucht Family Hub es **von selbst nach 1, 5 und 15 Minuten** erneut. Währenddessen bleibt das Foto **nur im Speicher** (die private temporäre Datei existiert nur während jedes Versuchs) und ist weg, sobald es gelesen wurde oder nach dem letzten Versuch.
- In „Letzte Fotos“ erscheint die Zeile **sofort**: „Wird gelesen…“, dann „KI ausgelastet, neuer Versuch in X Min.“, dann das Ergebnis. Genauso in der Karte der Web-App und im Panel.
- Schlägt auch der letzte Versuch fehl, werden die Person und die Erwachsenen benachrichtigt: „Ich konnte das Foto mit den Schichten nicht lesen: Sende es bitte noch einmal“ (auch bei der geheimen Adresse, die vorher nichts meldete). Startet Home Assistant während des Wartens neu, ist das Foto verloren (es war nur im Speicher): beim Start kommt dieselbe Meldung. Nie stillschweigend.
- Wartende Fotos werden nicht doppelt gelesen: dasselbe Foto, während es erneut versucht wird, wird nicht noch einmal gelesen.
- Endgültige Fehler (KI-Modell nicht verfügbar, Schlüssel ungültig, Zugriff verweigert): keine unnötigen Versuche, **sofort** eine Benachrichtigung mit dem Grund in einfachen Worten, auch in „Letzte Fotos“ sichtbar.
- Zwei Schaltflächen in „Schicht-Foto“ (Web-App Einfach und Komplett, Panel): **📸 Foto aufnehmen** und **🖼️ Aus Galerie / Datei**. Auf Handys und Tablets (Android, iPhone, iPad) öffnet „Foto aufnehmen“ die Rückkamera; auf PC und Mac die **Webcam** mit Vorschau (nur über `https` und mit Kamera). Am Computer lässt sich das Foto auch **hineinziehen** oder mit Strg+V **einfügen**.
- Vor dem Senden wird das Foto auf dem Gerät verkleinert (höchstens 2500 px, JPEG), richtig gedreht und von Metadaten befreit, **auch der GPS-Position**. **HEIC**-Fotos werden umgewandelt, wenn der Browser sie lesen kann, sonst unverändert angenommen.
- Ist die Kamera blockiert, erklärt eine Meldung, wie man sie auf Android, iPhone und PC erlaubt. Die Seiten der Gäste dürfen jetzt nach der Kamera fragen (`Permissions-Policy: camera=(self)`); Mikrofon und Standort bleiben verboten.
- Auf dem iPhone erlaubt iOS kein „Teilen“ an Web-Apps: Dort nutzt man die beiden Schaltflächen.
- Grenzen: nicht mit einer echten KI und nicht auf echten iPhones, Android-Handys und Webcams getestet (nur in den Tests simuliert).

## 0.13.0b1 (beta)

### Italiano

Beta. **Turni inseriti in automatico da una foto**; nessuna modifica incompatibile.

- Ogni persona scrive una volta il **nome nella tabella turni** (e le altre grafie); ogni tipo di turno ha un **codice nella tabella**. Ogni foto della tabella che arriva a Family Hub viene letta con l'**AI Task** scelta (Google Gemini, OpenAI, Ollama…) e i turni di quella persona entrano nel calendario, senza conferma (**Inserisci in automatico**, attivo di default). Funziona con qualsiasi tabella: mensile o settimanale, persone in righe o colonne, qualsiasi lingua.
- Quattro modi per mandare la foto: **«Condividi» di Android** (la web app è un *share target*; senza internet la foto resta sul telefono e parte da sola), il pulsante **📷 Foto turni** (web app Semplice e Completa, pannello), un **indirizzo segreto** per persona (rigenerabile, 10 MB, solo immagini) con la guida per **Automate** nel README, e l'azione **`family_hub.import_shifts_from_image`**.
- Si inseriscono solo i turni **certi**, solo nei giorni della foto. I giorni incerti o i codici sconosciuti vengono **chiesti con una notifica** e la risposta insegna il codice. Stessa foto due volte: nulla. Foto che non è una tabella o senza quella persona: ignorata. Dopo ogni importazione una notifica con **Annulla** (7 giorni, ripristina esattamente i turni di prima) e lo storico nel pannello.
- **Privacy**: la foto va solo all'AI scelta, non viene mai salvata (nemmeno in caso di errore), nei log non ci sono né nomi né contenuti. Il telefono di un ospite manda foto solo per la propria persona e solo con i turni attivi (403 altrimenti).
- Limiti: non verificato con un'AI Task reale (solo simulata nei test); le notifiche con pulsanti propongono al massimo due tipi di turno più «Riposo» (le altre risposte nel pannello o nella web app).

### English

Beta. **Shifts put in the calendar automatically from a photo**; no breaking changes.

- Each person writes once her **name in the shift table** (and other spellings); each shift type has a **code in the table**. Every photo of the table that reaches Family Hub is read with the chosen **AI Task** (Google Gemini, OpenAI, Ollama…) and that person's shifts go into the calendar with no confirmation (**Add automatically**, on by default). Any table works: monthly or weekly, persons in rows or columns, any language.
- Four ways to send the photo: **Android "Share"** (the web app is a *share target*; without internet the photo waits on the phone and is sent by itself), the **📷 Shift photo** button (Simple and Full web app, panel), a **secret address** per person (renewable, 10 MB, images only) with the **Automate** guide in the README, and the **`family_hub.import_shifts_from_image`** action.
- Only **certain** shifts go in, only on the days in the photo. Unclear days or unknown codes are **asked with a notification** and the answer teaches the code. Same photo twice: nothing. A photo that is not a table, or without that person: ignored. After each import a notification with **Undo** (7 days, restores exactly the previous shifts) and a history in the panel.
- **Privacy**: the photo goes only to the chosen AI, is never saved (not even on an error), and the logs hold no names or contents. A guest's phone sends photos only for its own person and only with shifts on (403 otherwise).
- Limits: not tried against a real AI Task (simulated in the tests); notification buttons offer at most two shift types plus "Day off" (other answers in the panel or the web app).

### Deutsch

Beta. **Schichten werden automatisch aus einem Foto eingetragen**; keine inkompatiblen Änderungen.

- Jede Person schreibt einmal ihren **Namen im Schichtplan** (und andere Schreibweisen); jede Schichtart hat ein **Kürzel im Plan**. Jedes Foto des Plans, das Family Hub erreicht, wird mit der gewählten **AI Task** gelesen (Google Gemini, OpenAI, Ollama …) und die Schichten dieser Person kommen ohne Rückfrage in den Kalender (**Automatisch eintragen**, standardmäßig an). Jeder Plan funktioniert: monatlich oder wöchentlich, Personen in Zeilen oder Spalten, jede Sprache.
- Vier Wege für das Foto: **Android „Teilen“** (die Web-App ist ein *Share Target*; ohne Internet wartet das Foto auf dem Handy und wird von selbst gesendet), die Schaltfläche **📷 Schicht-Foto** (Web-App Einfach und Komplett, Panel), eine **geheime Adresse** pro Person (erneuerbar, 10 MB, nur Bilder) mit der **Automate**-Anleitung in der README und die Aktion **`family_hub.import_shifts_from_image`**.
- Eingetragen werden nur **sichere** Schichten, nur an den Tagen des Fotos. Unklare Tage oder unbekannte Kürzel werden **per Benachrichtigung erfragt** und die Antwort lehrt das Kürzel. Dasselbe Foto zweimal: nichts. Ein Foto, das kein Plan ist oder die Person nicht enthält: ignoriert. Nach jedem Import eine Benachrichtigung mit **Rückgängig** (7 Tage, stellt genau die vorherigen Schichten wieder her) und ein Verlauf im Panel.
- **Datenschutz**: Das Foto geht nur an die gewählte KI, wird nie gespeichert (auch nicht bei einem Fehler), die Logs enthalten weder Namen noch Inhalte. Das Handy eines Gastes sendet Fotos nur für die eigene Person und nur mit eingeschalteten Schichten (sonst 403).
- Grenzen: nicht mit einer echten AI Task getestet (in den Tests simuliert); Schaltflächen in Benachrichtigungen bieten höchstens zwei Schichtarten plus „Frei“ (weitere Antworten im Panel oder in der Web-App).

## 0.12.0

### Italiano

Stabile. Riassume le beta 0.12.0b1–b4; nessuna modifica incompatibile.

- **Lingua «Come Home Assistant»**: in Impostazioni famiglia è la nuova scelta predefinita. Il pannello
  e il tablet usano la lingua del profilo dell'utente di Home Assistant che li apre (altrimenti quella di
  Home Assistant; una lingua senza testi diventa l'inglese). I promemoria sul telefono di una persona
  collegata a un utente arrivano nella lingua del suo profilo. Gli invitati usano la lingua del loro
  invito, altrimenti quella della famiglia. Le installazioni esistenti tengono la lingua già salvata.
- **Nomi e date nella lingua della pagina**: le categorie, i ritiri e i turni predefiniti sono mostrati
  nella lingua della pagina finché non vengono rinominati (il nome salvato non cambia); le date seguono
  la lingua (01.12.2026 in tedesco, 01/12/2026 in italiano e inglese).
- **Web app che funziona senza internet** (Semplice e Completa): si apre anche offline con l'ultima copia
  degli appuntamenti (30 giorni indietro, 90 avanti, più turni, liste, rifiuti e meteo) e la striscia
  «Non aggiornato – senza connessione». Si possono aggiungere appuntamenti: restano sul telefono come
  «In attesa di invio» e partono da soli, in ordine e una volta sola, quando torna la rete, senza
  doppioni (`client_id`). Se Family Hub li rifiuta restano come «Non inviato», con il motivo. La copia ha
  solo ciò che Family Hub ha dato a quel telefono e si cancella, con la coda, quando l'accesso termina.

### English

Stable. Sums up the betas 0.12.0b1–b4; no breaking changes.

- **"Same as Home Assistant" language**: in Family settings it is the new default. The panel and the
  tablet use the language of the profile of the Home Assistant user who opens them (otherwise Home
  Assistant's; a language without texts becomes English). Phone reminders for a person linked to a user
  arrive in that user's profile language. Guests use their invite's language, otherwise the family's.
  Existing installations keep the language already saved.
- **Names and dates in the page's language**: default categories, pickups and shifts show in the page's
  language until renamed (the stored name does not change); dates follow the language (01.12.2026 in
  German, 01/12/2026 in Italian and English).
- **Web app that works without internet** (Simple and Full): it opens offline with the last copy of the
  appointments (30 days back, 90 ahead, plus shifts, lists, rubbish and weather) and the strip "Not up
  to date – no connection". Appointments can be added: they stay on the phone as "Waiting to send" and
  are sent by themselves, in order and only once, when the network returns, with no duplicates
  (`client_id`). If Family Hub refuses them they stay "Not sent", with the reason. The copy only holds
  what Family Hub gave that phone and is wiped, with the queue, when access ends.

### Deutsch

Stabil. Fasst die Betas 0.12.0b1–b4 zusammen; keine inkompatiblen Änderungen.

- **Sprache „Wie Home Assistant“**: In den Familieneinstellungen ist sie die neue Standardwahl. Panel und
  Tablet verwenden die Sprache im Profil des Home-Assistant-Benutzers, der sie öffnet (sonst die von
  Home Assistant; eine Sprache ohne Texte wird Englisch). Erinnerungen auf dem Telefon einer mit einem
  Benutzer verknüpften Person kommen in dessen Profilsprache. Gäste nutzen die Sprache ihrer Einladung,
  sonst die der Familie. Bestehende Installationen behalten ihre gespeicherte Sprache.
- **Namen und Daten in der Seitensprache**: Standardkategorien, Abholungen und Schichten erscheinen in der
  Seitensprache, bis sie umbenannt werden (der gespeicherte Name bleibt); Daten folgen der Sprache
  (01.12.2026 auf Deutsch, 01/12/2026 auf Italienisch und Englisch).
- **Web-App, die auch ohne Internet funktioniert** (Einfach und Komplett): Sie öffnet sich offline mit der
  letzten Kopie der Termine (30 Tage zurück, 90 voraus, dazu Schichten, Listen, Müll und Wetter) und dem
  Hinweis „Nicht aktuell – keine Verbindung“. Termine lassen sich hinzufügen: Sie bleiben als „Wartet auf
  Senden“ auf dem Handy und werden von selbst, der Reihe nach und nur einmal gesendet, sobald das Netz
  wieder da ist, ohne Doppelte (`client_id`). Lehnt Family Hub sie ab, bleiben sie „Nicht gesendet“ mit
  Grund. Die Kopie enthält nur, was Family Hub diesem Handy gab, und wird samt Warteschlange gelöscht,
  wenn der Zugang endet.

## 0.12.0b4 (beta)

### Italiano

Beta. Nessuna modifica incompatibile.

- **Web app offline**: la web app per il telefono (Semplice e Completa) si apre anche senza internet.
  Mostra l'ultima copia salvata degli appuntamenti (da 30 giorni fa a 90 giorni avanti, più turni,
  liste, rifiuti e meteo) con la striscia «Non aggiornato – senza connessione» e la data
  dell'ultimo aggiornamento. La Completa non torna più alla Semplice.
- **Aggiungere senza internet**: l'appuntamento resta sul telefono, segnato «In attesa di invio»
  (nuvola e bordo tratteggiato), e si può ancora modificare o cancellare. Parte da solo, in ordine
  e una volta sola, quando torna la rete (all'avvio, quando il telefono torna online o l'app torna
  visibile, ogni minuto, e con la sincronizzazione in background dove c'è). Se Family Hub dice no
  (dati non validi, permesso tolto) resta «Non inviato», con il motivo. Modificare o cancellare
  appuntamenti già in Family Hub richiede la rete.
- **Niente doppioni**: `POST /api/events` accetta un `client_id` casuale del telefono; lo stesso
  `client_id` dà l'evento già creato (anche in attesa di approvazione). Si ricorda 30 giorni per
  telefono e sopravvive al riavvio.
- **Privacy**: la copia ha solo ciò che Family Hub ha dato a quel telefono, viene sostituita a ogni
  risposta e, con l'accesso revocato, si cancellano copia, coda e schermata.

### English

Beta. No breaking changes.

- **Offline web app**: the phone's web app (Simple and Full) opens without internet. It shows the
  last saved copy of the appointments (from 30 days back to 90 days ahead, plus shifts, lists,
  rubbish and weather) with the strip "Not up to date – no connection" and the time of the last
  update. Full no longer falls back to Simple.
- **Adding without internet**: the appointment stays on the phone, marked "Waiting to send" (cloud
  and dashed border), and can still be changed or deleted. It is sent by itself, in order and only
  once, when the network returns (at start, when the phone goes online or the app becomes visible,
  every minute, and with background sync where available). If Family Hub says no (invalid data,
  permission removed) it stays "Not sent", with the reason. Changing or deleting appointments
  already in Family Hub needs the network.
- **No duplicates**: `POST /api/events` takes a random `client_id` made on the phone; the same
  `client_id` gives back the event already created (also one waiting for approval). It is
  remembered for 30 days per phone and survives a restart.
- **Privacy**: the copy only holds what Family Hub gave that phone, is replaced at every answer and,
  when access is revoked, the copy, the queue and the screen are wiped.

### Deutsch

Beta. Keine inkompatiblen Änderungen.

- **Web-App offline**: Die Web-App fürs Handy (Einfach und Komplett) öffnet sich auch ohne
  Internet. Sie zeigt die zuletzt gespeicherte Kopie der Termine (30 Tage zurück bis 90 Tage
  voraus, dazu Schichten, Listen, Müll und Wetter) mit dem Hinweis „Nicht aktuell – keine
  Verbindung“ und der Zeit der letzten Aktualisierung. „Komplett“ fällt nicht mehr auf „Einfach“
  zurück.
- **Hinzufügen ohne Internet**: Der Termin bleibt auf dem Handy, markiert als „Wartet auf Senden“
  (Wolke, gestrichelter Rand), und lässt sich weiter ändern oder löschen. Er wird von selbst,
  der Reihe nach und nur einmal gesendet, sobald das Netz wieder da ist (beim Start, wenn das
  Handy online geht oder die App sichtbar wird, jede Minute und mit Hintergrund-Sync, wo es ihn
  gibt). Sagt Family Hub nein (ungültige Daten, Recht entzogen), bleibt er „Nicht gesendet“ mit
  Grund. Bereits vorhandene Termine ändern oder löschen braucht Netz.
- **Keine Doppelten**: `POST /api/events` nimmt eine zufällige `client_id` vom Handy; dieselbe
  `client_id` liefert den schon erstellten Termin (auch bei Genehmigung). Sie wird 30 Tage pro
  Handy gemerkt und übersteht einen Neustart.
- **Datenschutz**: Die Kopie enthält nur, was Family Hub diesem Handy gab, wird bei jeder Antwort
  ersetzt; bei entzogenem Zugang werden Kopie, Warteschlange und Bildschirm gelöscht.

## 0.12.0b3 (beta)

### Italiano

Beta. Nessuna modifica incompatibile.

- **Nomi predefiniti**: le categorie «Famiglia», «Scuola», «Dottore», «Compleanni», il calendario
  «Ritiri a mano» e i turni «Mattina», «Pomeriggio», «Notte» sono mostrati nella lingua della pagina
  finché non vengono rinominati. Un nome scelto dalla famiglia resta com'è. Il nome salvato non
  cambia.
- **Formato delle date**: le date sullo schermo seguono la lingua della pagina: 01.12.2026 in
  tedesco, 01/12/2026 in italiano e inglese, come il segnaposto del campo data.

### English

Beta. No breaking changes.

- **Default names**: the categories "Famiglia", "Scuola", "Dottore", "Compleanni", the "Ritiri a
  mano" calendar and the shifts "Mattina", "Pomeriggio", "Notte" are shown in the page's language
  until they are renamed. A name the family chose stays as it is. The stored name does not change.
- **Date format**: dates on screen follow the page's language: 01.12.2026 in German, 01/12/2026 in
  Italian and English, like the date field's placeholder.

### Deutsch

Beta. Keine inkompatiblen Änderungen.

- **Standardnamen**: Die Kategorien „Famiglia", „Scuola", „Dottore", „Compleanni", der Kalender
  „Ritiri a mano" und die Schichten „Mattina", „Pomeriggio", „Notte" werden in der Seitensprache
  angezeigt, solange sie nicht umbenannt wurden. Ein von der Familie gewählter Name bleibt
  unverändert. Der gespeicherte Name ändert sich nicht.
- **Datumsformat**: Die Daten auf dem Bildschirm folgen der Seitensprache: 01.12.2026 auf Deutsch,
  01/12/2026 auf Italienisch und Englisch, wie der Platzhalter im Datumsfeld.

## 0.12.0b2 (beta)

### Italiano

Beta. Nessuna modifica incompatibile.

- **Profilo utente**: con «Come Home Assistant», il pannello usa davvero la lingua del profilo
  dell'utente di Home Assistant. Nella 0.12.0b1 restava sempre quella di sistema.
- **Notifiche sul telefono**: con «Come Home Assistant», il promemoria di una persona collegata a un
  utente di Home Assistant arriva nella lingua del profilo di quell'utente. Senza profilo, o per una
  persona non collegata, nella lingua della famiglia. Alexa, il tablet e i riepiloghi restano nella
  lingua di Home Assistant.
- **Invitati**: la web app usa la lingua dell'invito, se ne ha una, altrimenti quella della famiglia.
  Gli invitati non sono utenti di Home Assistant, quindi non hanno un profilo.
- **Aggiornamento in tempo reale**: il cambio di lingua nel profilo si vede al prossimo caricamento
  della pagina, non subito.

### English

Beta. No breaking changes.

- **User profile**: with "Come Home Assistant", the panel now really uses the language of the Home
  Assistant user's profile. In 0.12.0b1 it always kept the system language.
- **Phone notifications**: with "Come Home Assistant", a reminder for a person linked to a Home
  Assistant user arrives in that user's profile language. Without a profile, or for a person not
  linked to a user, it uses the family's language. Alexa, the tablet and the summaries stay in Home
  Assistant's language.
- **Guests**: the web app uses the invite's language if it has one, otherwise the family's. Guests
  are not Home Assistant users, so they have no profile.
- **Live update**: a change of language in the profile shows on the next page load, not at once.

### Deutsch

Beta. Keine inkompatiblen Änderungen.

- **Benutzerprofil**: Mit „Wie Home Assistant" verwendet das Panel jetzt tatsächlich die Sprache
  im Profil des Home-Assistant-Benutzers. In 0.12.0b1 blieb immer die Systemsprache.
- **Benachrichtigungen auf dem Telefon**: Mit „Wie Home Assistant" kommt eine Erinnerung für eine
  Person, die mit einem Home-Assistant-Benutzer verknüpft ist, in der Profilsprache dieses
  Benutzers an. Ohne Profil oder für eine nicht verknüpfte Person in der Familiensprache. Alexa,
  das Tablet und die Zusammenfassungen bleiben in der Sprache von Home Assistant.
- **Gäste**: Die Web-App verwendet die Sprache der Einladung, falls vorhanden, sonst die der
  Familie. Gäste sind keine Home-Assistant-Benutzer und haben daher kein Profil.
- **Live-Aktualisierung**: Eine Sprachänderung im Profil wird erst beim nächsten Laden der Seite
  sichtbar, nicht sofort.

## 0.12.0b1 (beta)

Beta. Nessuna modifica incompatibile. Le installazioni esistenti tengono la lingua già salvata.

- **Come Home Assistant**: in Impostazioni famiglia, la lingua ha una nuova scelta predefinita,
  «Come Home Assistant», oltre a Italiano, Deutsch e English. La famiglia può ancora scegliere
  una lingua precisa; quella resta anche se cambi la lingua di Home Assistant.
- **Pannello e tablet**: con «Come Home Assistant» ogni schermo usa la lingua del profilo
  dell'utente di Home Assistant che lo apre; se non ne ha una, la lingua di Home Assistant. Una
  lingua senza testi (per esempio francese) diventa l'inglese.
- **Notifiche, promemoria, Alexa e testi generati**: con «Come Home Assistant» usano la lingua di
  Home Assistant.
- **Web app degli invitati**: usa la lingua dell'invito, se ne ha una, altrimenti quella della
  famiglia.
- **Nuove famiglie**: iniziano con «Come Home Assistant». Le installazioni che hanno già una lingua
  la conservano.

## 0.11.2

Stabile. Correzione alla 0.11.1; nessuna modifica incompatibile.

- **Calendari ICS**: il file di un calendario (fino a 5 MB) si legge fuori dal ciclo degli eventi,
  all'avvio, all'aggiornamento, al caricamento e alla sostituzione. Ogni aggiornamento legge il file
  una volta sola.
- **Web app degli invitati, rifiuti**: la vista chiede a Home Assistant gli eventi di ogni calendario
  una volta per tutto il periodo, non una volta per giorno.
- **Installazione**: il README dice di cercare Family Hub in HACS; il repository personalizzato è
  l'alternativa, se non lo trovi ancora.

## 0.11.1

Stabile. Correzione alla 0.11.0; nessuna modifica incompatibile.

- **Icone**: rimosse le icone dark identiche a quelle normali, richiesto da hassfest (il controllo
  di HACS). Restano i loghi dark, che sono diversi. Un test impedisce di rimettere un'icona
  identica o un file di icona sconosciuto.
- **Controlli**: il job hassfest del workflow Validate usa ora la stessa immagine e lo stesso
  controllo di hacs/default.

## 0.11.0

Stabile. Riassume le beta 0.11.0b1–b4; nessuna modifica incompatibile.

- **Date scelte**: nel modulo Nuovo evento, in «Si ripete» scegli «Date scelte». Un tocco sul
  giorno nel calendario lo sceglie, un altro lo toglie (fino a 50 date, anche passate). Ogni
  data ha il suo inizio, la sua fine e «Tutto il giorno»: un appuntamento su più date, con un
  orario per ogni data. «Stesso orario per tutte» copia l'orario principale su tutte le righe.
- **Pannello e web app degli invitati**: le date scelte funzionano in entrambi, anche in
  modalità Semplice. Chi ha il permesso di aggiungere appuntamenti crea una serie di date, e il
  genitore la conferma. Le date che l'invitato non può scegliere (prima di ieri, oltre due anni)
  sono grigie, e il server le rifiuta con un messaggio chiaro.
- **Modifica ed eliminazione**: «Solo questo», «Questo e i successivi» e «Tutti» valgono anche
  per le date scelte, nel pannello e nella web app. «Tutti» cambia titolo, persone, calendario,
  descrizione, luogo e promemoria di tutte le date; gli orari restano quelli di ogni data.
- **Scheda evento**: una serie di date mostra le sue date, per esempio «Date scelte: 17/11, 19/11
  (2 date)». Con più di cinque date elenca le prime cinque e aggiunge «+N».
- **Appuntamenti privati**: Home Assistant scrive i valori sì/no come testo («True», «False»), e
  il pannello li legge correttamente. Un appuntamento normale non risulta più privato né mostra
  la scelta delle date. Come nella 0.10.6, un appuntamento diventato privato per l'errore
  precedente si corregge aprendolo e togliendo «Privato».
- **Elenco**: per gli adulti c'è «Solo privati», che mostra solo gli appuntamenti privati, per
  controllarli. Non cambia nulla da solo.
- **Servizi**: `family_hub.add_event` e `family_hub.update_event` accettano `dates`, una lista di
  `{start, end}`. Non si può usare insieme a una ripetizione (`rrule`).

## 0.11.0b4

Beta. Ultime correzioni prima della prova; nessuna modifica incompatibile.

- **Web app degli invitati, date**: i giorni che il server non accetta (prima di ieri, e oltre due
  anni) sono grigi e non si possono toccare, nel calendario di «Date scelte» e nel campo «Giorno».
  Se il server rifiuta comunque una data, il messaggio dice quali date sono permesse («Puoi
  scegliere solo da ieri in poi, e fino a due anni avanti») invece di «Dati non validi».
- **Modalità Semplice, scheda**: un appuntamento con date scelte mostra le sue date, come nel
  pannello: «Date scelte: 15/12, 22/12 (2 date)».
- **Modalità Semplice, calendario**: il titolo del mese («Novembre 2026») sta su una riga.
- **Pannello, date scelte**: il messaggio «La fine deve essere dopo l'inizio» sparisce appena la
  riga diventa valida, senza aspettare il salvataggio. L'interruttore «Tutto il giorno» ha uno
  spazio prima della ×.

## 0.11.0b3

Beta. Correzioni dopo la prova della 0.11.0b2, e la correzione «Privato» della 0.10.6; nessuna
modifica incompatibile.

- **Appuntamenti privati**: come nella 0.10.6, Home Assistant scrive «False» come testo, e il
  pannello non lo legge più come «sì». Ogni appuntamento non privato non mostra più il lucchetto,
  non si apre con «Privato» acceso e non diventa privato al salvataggio. Un appuntamento che
  risulta privato per questo errore si corregge aprendolo e togliendo «Privato».
- **Date scelte**: un appuntamento normale non mostra più «Date scelte» né la scelta delle date
  (Solo questo, Questo e i successivi, Tutti). Ancora su «Questo e i successivi»: le date rimaste
  restano date singole, senza ripetizione.
- **Elenco**: per gli adulti c'è «Solo privati», che mostra solo gli appuntamenti privati, per
  controllarli. Non cambia nulla da solo.
- **Date scelte, orario**: l'ora di ogni data (per esempio «09:00») è sempre per intero, sul pannello
  e sul telefono.

## 0.11.0b2

Beta. Correzioni dopo la prova della 0.11.0b1; nessuna modifica incompatibile.

- **Elimina**: su una serie di date scelte la cancellazione chiede «Solo questo», «Questo e i
  successivi» o «Tutti», come per gli appuntamenti che si ripetono. Vale per il pannello e per la
  web app degli invitati, in modalità Semplice e Completa. «Questo e i successivi» lascia le date
  prima di quella scelta, senza trasformarle in una ripetizione.
- **Scheda evento**: una serie di date mostra le sue date, per esempio «Date scelte: 17/11, 19/11
  (2 date)». Con più di cinque date elenca le prime cinque e aggiunge «+N».
- **Righe delle date**: ogni data sta su una riga sola (data, Inizio, Fine, «Tutto il giorno», ×).
  Sul telefono interruttore e × vanno sulla riga sotto. Con «Tutto il giorno» gli orari di quella
  data non si vedono.

## 0.11.0b1

Beta. Un evento su più date scelte a mano, ognuna con il suo orario.

- **Date scelte**: nel modulo Nuovo evento, in «Si ripete» scegli «Date scelte». Un tocco sul
  giorno nel calendario lo sceglie, un altro lo toglie (fino a 50 date, anche passate). Ogni
  data ha il suo inizio, la sua fine e «Tutto il giorno». «Stesso orario per tutte» copia
  l'orario principale su tutte le righe. Una fine prima dell'inizio è segnata sulla sua riga e
  non si salva.
- **Modifica**: «Solo questo» cambia una sola data. «Tutti» cambia titolo, persone, calendario,
  descrizione, luogo e promemoria di tutte le date; gli orari restano quelli di ogni data, e nel
  modulo si possono aggiungere o togliere date.
- **Web app degli invitati**: «Date scelte» c'è anche lì, nella modalità Completa (come il
  pannello) e in quella Semplice (caratteri grandi: il calendario per toccare le date, sotto le
  date con il loro orario). Chi ha il permesso di aggiungere appuntamenti crea una serie di date;
  il genitore la conferma tutta insieme, con le date elencate. «Solo questo», «Questo e i
  successivi» e «Tutti» valgono come per gli altri appuntamenti. Un invitato senza permesso non
  vede l'opzione, e il server la rifiuta lo stesso. Le date private non arrivano agli invitati.
  Per gli invitati «Si ripete» offre solo «Mai» e «Date scelte».
- **Promemoria, viste e invitati**: ogni data è un evento a sé, quindi promemoria, vista
  Settimana, Mese ed Elenco, filtri per persona e web app degli invitati funzionano come per gli
  altri eventi.
- **Servizi**: `family_hub.add_event` e `family_hub.update_event` accettano `dates`, una lista di
  `{start, end}`. Non si può usare insieme a una ripetizione (`rrule`).

## 0.10.6

Stabile. Correzione alla 0.10.5; nessuna modifica incompatibile.

- **Appuntamenti privati**: un appuntamento modificato dal pannello poteva diventare privato, e
  sparire agli invitati. Sulla scheda compariva il lucchetto su ogni evento, e il modulo di modifica
  si apriva con «Privato» acceso. Ora «Privato» resta spento finché non lo accendi tu. Se un
  appuntamento è diventato privato per questo errore, aprilo e togli «Privato»: la correzione non
  cambia da sola ciò che è già salvato, perché non si può sapere quali privati sono voluti.
>
## 0.10.5

Stabile. Riassume la 0.10.5b1: nessuna modifica incompatibile.

- **Guida**: l'esempio del passo «Famiglia» è scritto per ogni lingua: «Famiglia Rossi» in
  italiano, «Familie Müller» in tedesco, «The Smith family» in inglese.
- **Vista settimana**: un nome non si spezza più dentro una parola; le parole troppo lunghe si
  sillabano dove la lingua lo permette. I pallini delle persone vanno su una riga propria.
- **Periodo in alto**: resta su una riga sola da 600 px in su, nelle viste Settimana, Mese ed
  Elenco. Sul telefono può ancora andare a capo.

## 0.10.5b1

Beta. Tre correzioni trovate registrando la demo; nessuna modifica incompatibile.

- **Guida**: l'esempio del passo «Famiglia» è scritto per ogni lingua: «Famiglia Rossi» in
  italiano, «Familie Müller» in tedesco, «The Smith family» in inglese.
- **Vista settimana**: un nome non si spezza più dentro una parola; le parole troppo lunghe si
  sillabano dove la lingua lo permette. I pallini delle persone vanno su una riga propria.
- **Periodo in alto**: resta su una riga sola da 600 px in su, nelle viste Settimana, Mese ed
  Elenco. Sul telefono può ancora andare a capo.

## 0.10.4

Stabile. Un solo ritocco, nessuna modifica incompatibile.

- **API degli invitati, eventi**: `GET /api/family_hub/guest/api/events` con `days` oltre il
  massimo (62) dà il massimo invece di un errore: mai una lista vuota e mai di più di quello che
  l'invitato può vedere (stesse persone e stessi calendari). `days` minore di 1 o non numerico
  resta una richiesta non valida.

## 0.10.3

Stabile. Nessuna modifica incompatibile.

- **Modifiche contemporanee**: ogni appuntamento ha una versione. Modifica ed eliminazione dal
  pannello, dalla web app degli invitati (Semplice e Completa) e dai servizi
  (`update_event`, `delete_event`, `move_event`: campo facoltativo `version`) mandano la versione
  che hanno letto. Se nel frattempo l'appuntamento è cambiato, non si scrive niente e compare
  «Questo appuntamento è stato modificato da qualcun altro. Ricarica.» (it/en/de); il pannello e
  la web app rileggono. Senza versione (un'automazione, un telefono vecchio) funziona come prima.
  Un promemoria fermato o rimandato non conta come modifica.
- **Barra in alto a larghezza media** (per esempio 767 px con la barra laterale di Home Assistant
  aperta): sotto i 900 px la seconda riga è tutta per le pillole delle persone, che scorrono
  nel loro spazio; «Calendari» e «Prossimi ritiri» sono nel menu ☰ come sul telefono. «+ Nuovo» e il
  menu ☰ restano sempre visibili.
- **Finestre su schermo stretto** (360, 390, 430 px, anche nella web app degli invitati):
  Condivisione, Modifica permessi, Avvisi, Turni, Calendari esterni e Procedura guidata non hanno più
  la barra di scorrimento orizzontale; le etichette lunghe vanno a capo e l'interruttore resta a
  destra, dentro lo schermo. Il menu ☰ si adatta all'altezza dello schermo e scorre se non ci sta.
- **Nomi, non codici**: calendari e liste senza nome in Home Assistant mostrano il nome
  leggibile («Weekend festivi bw»), non «calendar.weekend_festivi_bw».
- **Web app Completa**: modificando un proprio appuntamento il campo dei promemoria non dava più
  errore («usa solo numeri…»): corretto.
- La lingua della Procedura guidata che si salva subito è già nella 0.10.1.

## 0.10.2

Stabile. Due correzioni dall'installazione vera. Nessuna modifica incompatibile.

- **Amministratori di Home Assistant**: un utente che è amministratore (o proprietario) di Home
  Assistant ha sempre i permessi di adulto in Family Hub (menu completo con Condivisione, Procedura
  guidata e Calendari esterni, e le richieste di Condivisione), anche se non è collegato a una
  persona e qualunque ruolo abbia la persona a cui è collegato. Prima poteva restare «ospite» in
  sola lettura, con il menu ridotto e «Non hai il permesso».
- **Turni dell'invitato di una persona di Family Hub**: in «Nuovo invito» e «Modifica permessi», con
  «Ha i suoi turni di lavoro», nuovo campo **«I suoi turni sono di»**: una persona nuova (ospite,
  come prima) oppure una persona tra quelle visibili dall'invitato (per esempio la mamma). Con una
  persona esistente la plancia «I miei turni» della web app usa i suoi modelli e i suoi turni, gli
  stessi del pannello (anche i calendari di ogni modello); quello che salva dalla web app finisce
  nei turni di quella persona, scritto come lo scrive il pannello. Non viene creata nessuna
  persona ospite doppia.
- **Per un invitato che ha già una persona ospite**: in «Modifica permessi» si passa alla persona
  esistente; i modelli (quelli con lo stesso nome restano i suoi) e i turni già messi si spostano
  su di lei (un giorno in cui ha già un turno tiene il suo) e la persona ospite viene tolta.
- Regola zero: collegare una persona non dà altri impegni; di lei passano i turni (in qualunque
  calendario) e il resto solo nei calendari scelti. Se l'invitato viene tolto, la persona
  collegata, i suoi modelli e i suoi turni non si toccano.

## 0.10.1

Stabile. Un solo ritocco, nessuna modifica incompatibile.

- **Procedura guidata, lingua**: la lingua scelta al passo 1 viene salvata subito (non più solo
  con «Salva» al passo 6), così il pannello, gli avvisi della famiglia e la web app degli invitati
  restano sempre nella stessa lingua. Viene scritta solo la lingua: il resto della procedura
  aspetta «Salva». In una famiglia nuova, prima del primo salvataggio, resta un'anteprima.

## 0.10.0

Stabile. Raccoglie le beta 0.10.0b1–b3. Nessuna modifica incompatibile: chi usa solo il pannello
in Home Assistant non vede differenze (a parte il menu ☰ che ora si chiude da solo); dati e
impostazioni restano.

- **Web app completa per gli invitati**: un adulto sceglie, solo da Home Assistant (☰ →
  Condivisione, nel nuovo invito e in «Modifica permessi»), cosa può usare ogni invitato:
  Calendario, aggiungere/modificare appuntamenti, turni con la plancia, Liste (quali, e se può
  aggiungere e spuntare), Promemoria, Notifiche, Giorni dei rifiuti, Meteo. Di default tutto
  spento tranne il calendario in lettura.
- **Modelli**: «Nonni» (Semplice, aggiungere appuntamenti, turni propri, promemoria e notifiche),
  «Babysitter» (Semplice, solo lettura), «Familiare» (Completa), «Personalizzato». Scelgono anche
  i calendari della famiglia; dopo resta tutto modificabile a mano.
- **Due modalità**: «Semplice» (caratteri grandi, poche voci, per i nonni) e «Completa», che è
  il pannello di Family Hub: stessa pagina, stesso script e stesso stile (barra in alto, viste
  Sett./Mese/Elenco, pillole di persone e rifiuti, meteo, tema della famiglia, dettaglio
  dell'appuntamento, plancia Turni dal menu ☰), con i dati presi solo dall'API invitati.
- **Permessi per funzione controllati sul server**: ogni funzione spenta risponde 403; nessun
  token di Home Assistant sul telefono; mai agli invitati Condivisione, procedura guidata,
  pagina dei calendari esterni, avvisi e impostazioni.
- **Calendari esterni per invitato** (scuola, Google, ICS): uno per uno, spenti di default, in
  sola lettura; un calendario non permesso non viene nemmeno letto, e quelli assegnati a persone
  che l'invitato non vede non passano.
- **Regola zero invariata** per ogni funzione nuova: solo le persone scelte, mai i «Privato».
- **Migrazione automatica**: inviti, telefoni e token della 0.9 continuano a funzionare e
  diventano «Nonni (Semplice)» con i permessi che avevano.
- Condivisione: un invito già usato mostra i permessi attuali del telefono; «Elimina» su un
  telefono disattivato chiede conferma; se manca nome, persone o calendari la sezione è
  evidenziata. Menu ☰: si chiude toccando fuori, con Esc, cambiando vista o aprendo un
  appuntamento.

## 0.10.0b3

Beta. Un solo ritocco.

- **Menu ☰**: si chiude toccando o cliccando fuori, con Esc, cambiando vista (Settimana, Mese,
  Elenco) e quando si apre un appuntamento o «+ Nuovo». Vale per il pannello e per la web app
  degli invitati in «Completa» (è lo stesso menu).

## 0.10.0b2

Beta. Chi usa solo il pannello in Home Assistant non vede differenze; la 0.9.0 stabile non cambia.

- **«Completa» è il pannello di Family Hub**: stessa pagina, stesso script e stesso stile (copiati
  senza modifiche dall'app; un test controlla che restino uguali). Barra in alto con ora e data,
  meteo del momento, «Liste», menu ☰ e «+ Nuovo»; viste Sett., Mese, Elenco con ← Oggi →;
  pillole delle persone (Tutti e solo le persone permesse) e dei rifiuti; settimana a colonne con
  il meteo del giorno e le card colorate; tema chiaro/scuro della famiglia e «Riduci
  trasparenza»; stesso dettaglio dell'appuntamento (modifica/elimina solo i propri, con il
  permesso); plancia «Turni» dal menu ☰ per chi ha i suoi turni. Sul telefono come il pannello su
  schermo stretto.
- I dati arrivano solo dall'API invitati, con i controlli e la Regola Zero sul server: nessun
  token di Home Assistant sul telefono, nessuna persona, calendario o lista non permessi, nemmeno
  nascosti. Il menu ☰ dell'invitato non ha mai Condivisione, Procedura guidata, Calendari esterni
  o Avvisi; ogni altra richiesta del pannello è rifiutata.
- «Semplice» resta com'era (caratteri grandi, poche voci). Completa senza calendario, o senza
  rete, apre la Semplice (che ha la copia salvata sul telefono).
- **Calendari esterni** (scuola, Google, ICS) anche per gli invitati: in «Calendari visibili»
  (nuovo invito e «Modifica permessi») ogni calendario esterno ha il suo interruttore, spento di
  default; Nonni e Babysitter propongono acceso quello di tipo «Vacanze scuola». Gli eventi
  compaiono nella web app (Semplice e Completa) in sola lettura. Regola Zero: passa solo un
  calendario permesso a quell'invitato; se il calendario è di alcune persone, almeno una deve
  essere tra le sue; gli eventi privati o riservati di un file ICS non passano mai; un calendario
  non permesso non viene nemmeno letto. I calendari dei rifiuti restano nella funzione «Rifiuti».
  La pagina «Calendari esterni» (collegare, togliere, configurare) resta solo per gli adulti.
- Modello **«Nonni»**: accende anche «Promemoria degli appuntamenti» e «Notifiche».
- I **modelli scelgono i calendari** della famiglia (Famiglia; più Scuola per Nonni e
  Babysitter), se esistono e se non ne è già scelto uno. Se manca qualcosa (nome, persone,
  calendari), la sezione è evidenziata e portata in vista.
- Scheda **Inviti**: un invito già usato mostra i permessi **attuali** del telefono collegato.
- **«Elimina»** su un telefono disattivato chiede conferma.
- **Liste** accese senza nessuna lista scelta: il tasto «Liste» non compare sul telefono e l'API
  risponde 403; in Condivisione un avviso lo dice.

## 0.10.0b1

Beta («web app completa»). Chi resta sulla 0.9.0 stabile non riceve questo aggiornamento; chi usa
solo il pannello in Home Assistant non vede differenze.

- **Cosa può usare ogni invitato**, scelto da un adulto solo da Home Assistant (Condivisione, nel
  nuovo invito e in «Modifica permessi»): Calendario, aggiungere/modificare appuntamenti (i
  permessi di prima), turni con la plancia, Liste (spesa, cose da fare: quali liste e se può
  aggiungere e spuntare), Promemoria degli appuntamenti, Notifiche (nuovi impegni, modifiche,
  risposte), Giorni dei rifiuti, Meteo. Di default tutto spento tranne il calendario in lettura.
- **Due modalità** per invitato: «Semplice» (caratteri grandi, poche voci, per i nonni) e
  «Completa» (come il pannello: vista Mese, filtro per persona, caratteri più piccoli).
- **Modelli** quando si crea un invito: «Nonni» (Semplice, calendario dei bambini scelti,
  aggiungere appuntamenti, turni propri), «Babysitter» (Semplice, solo lettura, niente liste),
  «Familiare» (Completa, funzioni scelte), «Personalizzato». Dopo restano modificabili a mano.
- **Controlli sul server**: ogni funzione spenta risponde 403 dall'API
  `/api/family_hub/guest/...` (calendario, liste, rifiuti, meteo, turni, notifiche); nasconderla
  nell'app non è l'unica protezione. Una lista si apre solo se l'adulto l'ha scelta per quel
  telefono; nell'app ha un codice proprio, mai l'entità di Home Assistant. Le voci delle liste non
  si cancellano dalla web app.
- **Mai agli invitati**: Condivisione e inviti, procedura guidata, impostazioni di Family Hub o di
  Home Assistant, gestione dei dispositivi (nessun indirizzo nella web app).
- **Regola zero invariata** per ogni funzione nuova: solo le persone scelte, mai i «Privato»,
  appuntamenti senza persona solo con l'opzione accesa; i rifiuti di una fonte assegnata ad altre
  persone non arrivano; promemoria e notifiche come prima.
- **Aggiornamento**: inviti, telefoni e token esistenti continuano a funzionare; passano da soli
  al modello «Nonni» con i permessi che hanno oggi (i promemoria restano se avevano le notifiche).
- Web app: «Liste», «Rifiuti» e la riga del meteo quando sono accesi; senza calendario lo dice.

## 0.9.0

Stabile. Raccoglie le beta 0.9.0b1–b9. Nessuna modifica incompatibile: chi non crea inviti ha
Family Hub come nella 0.8.0 (nessun indirizzo nuovo raggiungibile), dati e impostazioni restano.

- **Inviti per i nonni** (☰ → Condivisione, solo adulti): una web app installabile sul telefono
  per chi non ha un account Home Assistant. Invito personale e monouso (link, Condividi, QR) con
  persone e calendari visibili, permessi, appuntamenti «Da approvare» o «Subito nel calendario»,
  notifiche e scadenza. Su iPhone l'invito si attiva solo dall'icona sulla schermata Home, con il
  piano B «Incolla il link dell'invito».
- **Dispositivi**: il telefono resta in attesa finché un adulto non lo conferma; Rinomina, Modifica
  permessi, Disattiva subito, **Nuovo telefono** che sostituisce il vecchio, registro attività.
  Inviti usati o scaduti si eliminano a mano o da soli dopo 30 giorni; quelli in uso sono protetti.
- **Notifiche agli adulti** sul telefono con l'app Companion (Conferma / Rifiuta, Approva / Rifiuta),
  con «Chi riceve le richieste»; toccandole Family Hub si apre nel punto giusto, e la notifica
  sparisce dagli altri telefoni dopo la risposta.
- **Web app**: settimana e prossimi giorni, «+ Aggiungi», IT/EN/DE, tema chiaro/scuro, copia
  offline in IndexedDB (cancellata quando l'accesso finisce), notifiche Web Push attivate solo dal
  pulsante, promemoria e orari di silenzio per telefono, avviso dei nuovi impegni (raggruppati e
  rimandati dopo il silenzio), notifica di prova.
- **Privacy (regola zero)**: un ospite vede solo le persone scelte nel suo invito, in app,
  notifiche, promemoria, copia offline e API; appuntamenti **Privato** mai agli ospiti; «anche gli
  appuntamenti senza persona» solo se acceso nell'invito. Il filtro è sempre lato server.
- **Turni degli ospiti**: «Ha i suoi turni di lavoro» crea una persona ospite con colore e
  calendario; nella web app **I miei turni** è una plancia del mese (scegli il turno, tocca i
  giorni, Salva; «Salva (1 giorno)» / «Salva (n giorni)») con la rotazione; in Family Hub si
  leggono «<nome> · Mattina» e gli adulti ricevono un riepilogo dei giorni cambiati.
- **Sicurezza**: token da 256 bit salvati solo come SHA-256, confronto a tempo costante, token del
  telefono nell'header e rinnovato ogni 30 giorni, limiti di richieste, blocco dopo 10 attivazioni
  sbagliate, CSP restrittiva, nessun CORS, diagnostica senza segreti.
- **Integrazione**: `ical>=14.3.0`, manifest in ordine per hassfest, `CONFIG_SCHEMA` solo da
  interfaccia; validazione HACS e hassfest verde.
- **Rilasci**: ogni release ha l'asset `family_hub.zip` (`hacs.json` con `zip_release`). Badge
  del README solo per le versioni stabili (download delle release non pre-release, installazioni
  attive delle versioni senza b/rc/dev), aggiornati ogni giorno da un workflow, con una nota su
  cosa contano.

## 0.9.0b9

Beta. Chi resta sulla 0.8.0 stabile non riceve questo aggiornamento.

- «I miei turni» nella web app: la stessa plancia dei Turni di Family Hub, adattata al telefono.
  Tipi di turno come pulsanti grandi colorati (con sigla) più Riposo e Cancella; si sceglie un
  turno e si toccano i giorni del mese (Lun–Dom, frecce, oggi evidenziato), un secondo tocco lo
  toglie; «Salva» con «Turni salvati». Sotto, la rotazione che si ripete; «Tipi di turno» in una
  sezione a parte, chiusa di default. Riposo e Cancella lasciano il giorno libero.
- Dopo «Salva i tipi» la plancia si aggiorna subito.
- In Family Hub i turni di una persona ospite si chiamano «<nome> · Mattina» (calendario, Elenco,
  notifiche).
- Web app: un solo pulsante per le notifiche (la striscia in alto); spazio in fondo, così l'ultimo
  appuntamento non finisce sotto «+ Aggiungi».
- Rilasci: ogni release ha l'asset `family_hub.zip` (il contenuto di custom_components/family_hub),
  creato da un workflow; `hacs.json` usa `zip_release` e `filename`, così HACS/Marketplace scarica
  l'asset e GitHub conta i download. README con i badge dei download e delle installazioni attive.
- Web app: se Family Hub si sta ricaricando (un adulto ha salvato le impostazioni) il telefono
  riprova invece di mostrare «Accesso disattivato» e cancellare i propri dati.

## 0.9.0b8

Beta. Chi resta sulla 0.8.0 stabile non riceve questo aggiornamento.

- Turni di lavoro degli ospiti (per esempio una nonna che lavora ancora): nell'invito e in
  «Modifica permessi» «Ha i suoi turni di lavoro», con colore e calendario. Family Hub crea una
  persona ospite con quel nome e colore, senza account di Home Assistant, collegata al telefono;
  con «Nuovo telefono» la persona e i suoi turni restano.
- Web app: «I miei turni» con i tipi di turno (orari, anche la notte), i prossimi 28 giorni uno
  per uno (con «Riposo») e la rotazione che si ripete (es. Mattina, Mattina, Notte, Riposo, per
  1–8 settimane). L'ospite cambia solo i propri turni; tutto il resto risponde 403.
- In Family Hub i turni dell'ospite stanno nel calendario con il suo colore e nel filtro persone,
  e contano per il tempo libero. Gli altri ospiti li vedono solo se quella persona è tra le loro
  «Persone visibili» (non scelta di default). La regola zero non cambia.
- Gli adulti ricevono una notifica riassuntiva («Nonna ha aggiornato i turni della prossima
  settimana»), con l'interruttore in «Chi riceve le richieste».
- Eliminando il telefono di un ospite con turni si sceglie se tenere o cancellare i turni.

## 0.9.0b7

Beta. Chi resta sulla 0.8.0 stabile non riceve questo aggiornamento.

- «L'invito non usato scade dopo»: «1 giorno» (1 day, 1 Tag), non più «1 giorni».
- Un invito usato da un telefono attivo (o in attesa di conferma) non si elimina: la scheda dice
  «In uso da un telefono attivo», «Elimina tutti quelli non attivi» e la pulizia dopo 30 giorni lo
  saltano. Così il telefono tiene i permessi con cui è entrato.
- Regola zero, privacy degli adulti: un ospite vede solo gli appuntamenti delle persone scelte
  nel suo invito (web app, notifiche, promemoria, copia offline, risposte API), con test espliciti
  per «solo Mamma», «solo Papà», «senza persona» e «Mamma + Sofia Privato».
- Interruttore «Privato» nel modulo Nuovo/Modifica evento (quando la famiglia condivide): un
  appuntamento Privato non va mai agli ospiti, anche con una persona che vedono. Se un
  appuntamento non è più visibile (Privato, persona tolta, altro calendario) sparisce subito
  dalle risposte, la copia offline tiene solo l'ultima vista caricata, e i promemoria già
  programmati per quell'ospite vengono annullati.
- Invito e «Modifica permessi»: «Mostra anche gli appuntamenti senza persona, solo nei calendari
  scelti», spento di default, con l'avviso «Attenzione: potrebbero esserci impegni degli adulti»;
  i Privati non passano mai; il filtro resta lato server.
- «Nuovo evento» senza persone, quando la famiglia ha ospiti: avviso leggero «Nessuna persona
  scelta: gli ospiti non vedranno questo appuntamento» con «Scegli persone» e «Salva comunque».
  Senza ospiti il modulo resta come prima.
- Ospiti: notifica per gli appuntamenti nuovi che possono vedere (anche quando uno esistente
  diventa visibile): «Nuovo impegno per Sofia: PEDIATRA, lun 16/11 ore 07:00»; più nuovi in pochi
  minuti, una sola notifica («3 nuovi impegni per Sofia»); niente per quelli aggiunti dallo stesso
  ospite; negli orari di silenzio arriva alla fine del silenzio; toccandola la web app apre
  quell'appuntamento. Interruttore «Avvisa per i nuovi impegni» per telefono (acceso di default).

## 0.9.0b6

Beta. Chi resta sulla 0.8.0 stabile non riceve questo aggiornamento.

- Richieste agli adulti (un telefono apre un invito, appuntamenti da approvare): notifica sul
  telefono con l'app Companion, con Conferma / Rifiuta (o Approva / Rifiuta); senza nessun adulto
  con telefono collegato vanno agli amministratori di Home Assistant che hanno l'app.
- Toccando una notifica si apre Family Hub nel punto giusto: Condivisione › Dispositivi con quel
  telefono evidenziato, «Da approvare» su quell'appuntamento, oppure la scheda dell'evento di un
  promemoria sul suo giorno. Il link porta `?fh_open=…` sull'indirizzo del pannello (ricavato dal
  Supervisor, vale anche per l'app «(beta)»); il pannello lo legge una volta e lo toglie. Se il
  link non arriva, il pannello apre comunque da solo quello che aspetta.
- Dopo una risposta (Conferma, Approva, Fatto, Rimanda…) la stessa notifica (stesso tag) sparisce
  dagli altri telefoni che l'avevano ricevuta; risposta dal tablet: anche dall'unico telefono.
- «Chi riceve le richieste» in Condivisione: gli adulti con un telefono, oppure le persone scelte.
- Inviti usati, scaduti o annullati: «Elimina» e «Elimina tutti quelli non attivi»; si eliminano
  da soli dopo 30 giorni. Il registro resta. Eliminando un dispositivo si elimina anche il suo
  invito usato.
- «Nuovo telefono» su ogni dispositivo: il telefono vecchio si disattiva subito, si crea un invito
  con lo stesso nome e gli stessi permessi (link e QR subito); confermato il nuovo, prende il posto
  del vecchio, gli appuntamenti «aggiunto da» restano collegati, e nel registro «Telefono
  sostituito».
- Notifiche di ogni telefono (Modifica permessi): promemoria con i minuti scelti per quel telefono
  (es. 60, 15) o come la famiglia, orari di silenzio propri; nella scheda lo stato «Attive», «Non
  attivate dal telefono» o «Bloccate» e «Invia notifica di prova» (una al minuto).
- Web app: una striscia ben visibile «Attiva le notifiche per ricevere i promemoria» finché non
  sono attive; se il telefono le blocca lo dice, e gli adulti vedono «Bloccate». Le notifiche web
  non suonano come una sveglia: vibrano e restano visibili finché non si toccano, dove il sistema
  lo permette.

## 0.9.0b5

Beta. Chi resta sulla 0.8.0 stabile non riceve questo aggiornamento.

- iPhone: nel browser (Safari o Chrome) l'invito non viene mai usato; la pagina mostra solo
  «1. Condividi → Aggiungi alla schermata Home  2. Apri Family Hub dall'icona». L'indirizzo
  diventa `.../guest/?i=<invito>`, così l'icona apre l'app con l'invito; su iPhone la pagina non
  usa il manifest (il suo start_url aprirebbe l'icona senza invito). L'attivazione avviene solo
  nell'app sulla schermata Home, che toglie subito `?i=` dall'indirizzo.
- Piano B: in «Serve un invito» (e dopo «Accesso disattivato» / «Invito non valido») il pulsante
  «Incolla il link dell'invito» (legge gli appunti al tocco) e un campo per incollarlo; stesse
  regole: monouso, avviso login HA, In attesa, conferma.
- `?i=`: la pagina con l'invito nell'indirizzo non viene mai salvata (Cache-Control: no-store) e
  il log di accesso di aiohttp (spento di default in Home Assistant) mostra `?i=***`.
- «Usalo comunque»: la conferma è nella pagina, non più una finestra del browser.

## 0.9.0b4

Beta. Chi resta sulla 0.8.0 stabile non riceve questo aggiornamento.

- Web app: un link con un invito nuovo (#i=…) vale sempre, anche su un telefono che aveva
  «Accesso disattivato» o «Invito non valido», o un vecchio token ormai spento. Si segue il
  flusso normale: prima l'avviso se il browser ha il login di Home Assistant, poi l'attivazione,
  «In attesa» e la conferma. Il motivo salvato vale solo aprendo l'app senza invito, e sparisce
  quando il nuovo invito è attivato.
- Web app: un link nuovo aperto nella scheda già aperta (cambia solo la parte dopo #) viene
  preso subito, senza ricaricare la pagina.
- Un telefono che funziona e riapre il suo vecchio link resta com'è.

## 0.9.0b3

Beta. Chi resta sulla 0.8.0 stabile non riceve questo aggiornamento.

- Integrazione: `CONFIG_SCHEMA` solo da interfaccia (`cv.config_entry_only_config_schema`), così
  hassfest non avvisa più; una configurazione YAML `family_hub:` viene segnalata da Home Assistant.
- Validazione GitHub: `actions/checkout@v7` (Node 24 invece di Node 20).
- Web app: dopo «Accesso disattivato» o «Invito non valido» il telefono cancella token,
  appuntamenti salvati e sottoscrizione push (resta solo il motivo, per ridirlo alla riapertura).
- Web app: token e copia offline in IndexedDB («family-hub-guest»), non più in localStorage
  accanto al login di Home Assistant; i dati delle b1/b2 vengono spostati una volta. Se il link
  si apre in un browser già collegato a HA: «Questo link è per il telefono dell'invitato».
- Registro attività: anche i tentativi con un invito già usato, scaduto o annullato, con una
  notifica agli adulti (al massimo una ogni 10 minuti per invito).
- Web app su iPhone: istruzioni per Safari e per Chrome (Condividi nella barra dell'indirizzo →
  «Aggiungi alla schermata Home», iOS 16.4+); le notifiche arrivano solo aprendo Family Hub
  dall'icona sulla schermata Home. Non più «Apri in Safari» come unica strada.
- Web app, vista Settimana: parte da oggi, come «La settimana parte da oggi» della famiglia.
- Ramo beta: repository «Family Hub (beta)» e app «Family Hub UI (beta)»; un test impedisce che
  questi nomi arrivino in una versione stabile.
- «Prossimi 12 mesi» scritto così (non più «Mesi»); dopo aver salvato i «Ritiri a mano»,
  «Calendari esterni» li mostra subito in elenco con Modifica.

## 0.9.0b2

Beta. Chi resta sulla 0.8.0 stabile non riceve questo aggiornamento.

- Web app degli ospiti: passando da «Settimana» a «Prossimi giorni» (soprattutto senza
  connessione) non compare più per un attimo la lista della vista precedente, e una risposta
  arrivata in ritardo non sostituisce quella giusta.
- Integrazione: requisito `ical>=14.3.0` invece di `ical==14.3.0`, compatibile con la versione
  di Home Assistant (14.3.1); chiavi del manifest nell'ordine richiesto da hassfest.
- Validazione GitHub (hassfest e HACS) di nuovo verde.

## 0.9.0b1

Beta. Chi resta sulla 0.8.0 stabile non riceve questo aggiornamento; chi non crea inviti ha Family
Hub come nella 0.8.0.

- **Inviti per i nonni** (nuovo, ☰ → Condivisione, solo adulti): web app installabile (PWA) per chi
  non ha un account Home Assistant. Invito personale e monouso con link (Copia, Condividi, codice
  QR), persone e calendari visibili, permessi («Solo vedere», «Vedere e aggiungere», «Vedere,
  aggiungere e modificare i propri»), appuntamenti «Da approvare» (predefinito) o «Subito nel
  calendario», notifiche sì/no, scadenza dell'invito non usato.
- **Dispositivi**: il telefono che apre l'invito resta in attesa finché un adulto non lo conferma
  (notifica in Home Assistant e sul telefono degli adulti con Conferma / Rifiuta). Rinomina,
  Modifica permessi, Disattiva con effetto immediato; registro attività (ultimi 200 eventi).
- **Approvazione**: avviso «1 appuntamento da approvare» con Approva / Modifica / Rifiuta; gli
  appuntamenti degli ospiti portano la firma «aggiunto da …» nella scheda.
- **Web app** servita dall'integrazione sotto `/api/family_hub/guest/` (funziona da fuori casa con
  Nabu Casa o un URL esterno): caratteri grandi, «Prossimi giorni» e settimana, «+ Aggiungi»,
  IT/EN/DE, tema chiaro/scuro, sola lettura offline («Non aggiornato – senza connessione»),
  notifiche Web Push (VAPID) attivate solo dal pulsante.
- **Sicurezza**: token da 256 bit salvati solo come SHA-256, confronto a tempo costante, token del
  telefono nell'header Authorization e rinnovato ogni 30 giorni; filtro su persone e calendari
  sempre lato server; validazione di ogni campo; limiti di richieste (60/min lettura, 10/min
  scrittura) e blocco dopo 10 attivazioni sbagliate; Content-Security-Policy restrittiva, nessun
  CORS; diagnostica senza token, chiavi o sottoscrizioni.
- Procedura guidata: passando al passo successivo la finestra riparte dall'alto.
- Passo 5 in italiano: «festività della regione» (in tedesco resta Land).
- Icone dell'integrazione per il Marketplace e «Nomina e assegna»: icon, logo, @2x e dark_.
- README: avviso su «Family Hub Card» di un altro autore nel Marketplace.

## 0.8.0b4

- Lingua, tema, orario e primo giorno dopo un riavvio di Home Assistant: finché HA non risponde il
  pannello non riceve una lingua di ripiego; appena risponde, riceve le impostazioni della famiglia
  senza bisogno di ricaricare la pagina.
- «Questo e i successivi» che accorcia una serie: la scheda, la finestra Modifica e le occorrenze
  che restano dicono lo stesso numero di volte (o la stessa data di fine).
- «Modifica» su «Ritiri a mano» in «Calendari esterni» lascia la lista aperta sotto: chiudendo i
  ritiri si torna lì.

## 0.8.0b3

- Ritiri a mano nel pannello: il calendario compare in «Calendari esterni» come «Ritiri a mano»
  (con «Modifica»), e i suoi ritiri si vedono nel mese, nella settimana e in «Prossimi ritiri».
- La scheda di un appuntamento che si ripete lo dice in una riga («Ogni giovedì · 4 volte»).
- «Quali occorrenze eliminare?»: nessun pulsante evidenziato sul «Tutti»; «Solo questo» è quello
  principale.
- Procedura guidata: «Crea a mano» e «Calendari esterni» si aprono sopra la procedura, e chiudendole
  si torna allo stesso passo, con l'elenco dei calendari aggiornato.

## 0.8.0b2

- Occorrenze che si ripetono: una serie scrive le occorrenze solo dopo quella data già scritta.
  Un'occorrenza cancellata o spostata non torna più, né di notte né al riavvio; una serie con
  fine (numero di volte o data) già scritta tutta non si estende più.
- «Tutti» con una regola nuova parte dalla prima occorrenza della serie (data originale, ora e
  durata modificate), non da quella aperta: il passato non sparisce.
- Cambio d'ora: un inizio con un fuso fisso viene riportato all'ora locale, così le occorrenze
  dopo il cambio d'ora restano alla stessa ora locale.
- Finestra Nuovo/Modifica: numeri e date leggibili, giorni della settimana a pillole, scelta
  «solo questo / questo e i successivi / tutti» con il pallino a sinistra, una sola etichetta
  «Si ripete»; con «Ogni settimana» è già scelto il giorno dell'evento.

## 0.8.0

Versione stabile. Riassume le beta 0.8.0b1 → 0.8.0b4.

- Ritiri a mano: per chi non ha un file, ogni tipo di rifiuto ha un giorno, una frequenza (ogni
  settimana, 2, 4, o ogni mese) e un primo ritiro, con date singole, date da saltare e ritiri
  spostati. Si crea da «Calendari esterni» e dalla procedura guidata. Il calendario compare nel
  pannello come «Ritiri a mano»; i ritiri si vedono nel mese, nella settimana e in «Prossimi
  ritiri», e hanno promemoria e riepiloghi come quelli da file.
- Appuntamenti che si ripetono: ogni giorno, ogni settimana (con i giorni scelti), ogni 2
  settimane, ogni mese (lo stesso giorno o «il 2° martedì»), ogni anno; fine: mai, a una data, o
  dopo un numero di volte. Modifica ed eliminazione chiedono: «solo questo», «questo e i
  successivi», «tutti». La scheda dice la ripetizione in una riga («Ogni giovedì · 4 volte»).
  Un'occorrenza cancellata o spostata non torna; un cambio d'ora non sposta l'ora locale.
- Correzioni grafiche: nella vista settimana un nome di rifiuto non si spezza più a metà parola
  (si accorcia con «…»); numeri e date leggibili nella finestra Nuovo/Modifica; le finestre
  aperte dalla procedura guidata (ritiri, calendari esterni) stanno sopra di essa.
- Lingua dopo il riavvio di Home Assistant: finché HA non risponde il pannello non riceve una
  lingua di ripiego; appena risponde riceve la lingua, il tema, l'orario e il primo giorno della
  famiglia, senza ricaricare la pagina.

## 0.7.8

- Sostegno del progetto: una voce discreta in fondo al menu (☕ Supporta il progetto) apre la
  pagina di sostegno (Ko-fi) in una nuova scheda; badge e sezione nel README e nella
  documentazione. Nessun popup né promemoria.
- Aggiornamento automatico della pagina: la pagina è inviata senza cache, i file con la versione
  nell'indirizzo restano in cache un anno. Dopo un aggiornamento un tablet con una pagina vecchia si
  ricarica da solo una volta, senza toccarlo.

## 0.7.7

Versione stabile. Riassume le modifiche dalla 0.7.5 alla beta 0.7.7b3.

- Calendari: il nome dell'entità è calendar.family_hub_<categoria>, anche con il dispositivo in
  un'area; un nome cambiato a mano resta com'è. Il registro trova i calendari, non il loro nome.
- Procedura guidata: si chiude con la X, con Esc o con un tocco fuori; con modifiche non salvate
  chiede «Uscire senza salvare?». Chiudere non salva nulla. Senza calendari la pagina offre
  «Avvia la procedura guidata». Il campo Nome della famiglia occupa tutta la larghezza.
- Pagina prima dell'integrazione: un solo messaggio, con il pulsante giusto (aggiungi, o
  completa la configurazione).
- Lingua: la pagina usa quella della famiglia (poi Home Assistant, poi il browser, infine
  l'inglese). Cambiandola nella procedura guidata, tutta la pagina cambia subito, e torna quella
  salvata se si esce senza salvare. La barra, la vista settimana e la conferma sono tradotte.
- Tema: Chiaro, Scuro e Automatico (segue il sistema). Testo della barra, meteo e titoli leggibili
  nel tema scuro (contrasto di almeno 4,5:1).
- Icona e logo dell'add-on: prima erano file rovinati, ora si vedono nell'elenco di Home Assistant.
- Versioni: integrazione e add-on hanno la stessa versione; il controllo accetta sia 0.7.7 sia
  v0.7.7-beta.N come la stessa versione.

## 0.7.6

- Finestra Calendari su telefono: foglio in basso alto quanto il suo contenuto (scorre solo se lo
  schermo è troppo basso), sfondo pieno come le altre finestre, velo scuro dietro, barra in basso e
  pulsante + nascosti mentre è aperta.
- Versione 0.7.6 di integrazione e add-on.
- Prima che l'integrazione sia aggiunta, la pagina mostra solo il messaggio giusto con il pulsante
  «Aggiungi integrazione» (o «Completa la configurazione»), non più due messaggi insieme.
- Calendari: il nome dell'entità è calendar.family_hub_<categoria> anche con il dispositivo in
  un'area; un nome cambiato a mano resta com'è.
- Prima schermata dell'integrazione: la lingua si sceglie per nome (Italiano, Deutsch, English).
- Procedura guidata: il campo «Nome della famiglia» occupa tutta la larghezza.
- Pagina senza calendari ma già configurata: il pulsante della procedura guidata è visibile.

## 0.7.5

- Calendari: l'add-on trova i calendari di Family Hub nel registro delle entità, non dal nome
  dell'entità: funziona con un'area assegnata al dispositivo e con entità rinominate a mano.
  Un calendario di una categoria tolta esce dal registro. Se Home Assistant non risponde, la
  pagina dice «Family Hub non raggiungibile».
- Prova Echo usa l'altoparlante e il volume a schermo, anche se non sono ancora salvati.
- Riepiloghi (mattina e sera): non si inviano se non c'è niente da dire; includono rifiuti, vacanze
  e i calendari collegati; ogni persona riceve i propri appuntamenti e quelli di famiglia; canali
  scelti (telefono, Alexa, tablet; Alexa spento per default); un interruttore per ciascuno.
- Echo: "tutti gli Echo" esclude gruppi, Fire TV, «This Device», disabilitati e non disponibili;
  l'annuncio parte dopo che il volume è cambiato e il volume precedente torna dopo il messaggio.
- Procedura guidata: piede su una riga; finestra Calendari entro lo schermo con nomi lunghi.
- CLAUDE.md: regole di prodotto (nessuna dipendenza dai nomi, dati di prova generici).
- Lingua: la prima schermata propone la lingua di Home Assistant (inglese se non è it, de o en) e
  il primo giorno della settimana (domenica solo per inglese degli USA, Canada, Giappone, Israele).
  I tipi di rifiuti predefiniti, i testi di riepiloghi, annunci, notifiche e il nome del canale
  del telefono seguono la lingua della famiglia. Nuovo tipo predefinito: vetro (Vetro, Glas, Glass).
  Prima i tipi predefiniti erano tedeschi anche per una famiglia italiana.
- Installazione: un nuovo calendario prende l'id calendar.family_hub_<categoria>, se libero; una
  categoria nuova prende un id leggibile dal nome («Sport» → sport).
- Stato: la pagina dice cosa manca o non coincide (integrazione non risponde, non ancora
  configurata, versioni di add-on e integrazione diverse).

## 0.7.4

- Procedura guidata: i campi dei passi Ruolo, Utente, Telefono ed Echo restano dentro la finestra
  anche a 320 px (il riquadro dei gruppi si restringe, senza larghezza minima).

## 0.7.3

Correzioni sul telefono (nessuna funzione nuova).

- Liste: la riga «Scrivi una voce…» resta dentro la finestra; su telefono il pulsante Aggiungi va
  sotto la riga, a tutta larghezza.
- Turni → Calendario: sette colonne di pari larghezza che entrano nella finestra anche a 320 px; i
  giorni 1–30 si vedono scorrendo in verticale e si toccano.
- Test: ogni campo, pulsante e giorno della finestra resta dentro i suoi bordi, a 320, 360, 390,
  430, 768 e 1024 px; la prova delle Liste scrive una voce e preme Aggiungi.

## 0.7.2

- Vacanze scolastiche, vacanze d'asilo e festività: un giorno di vacanza compare su ogni suo giorno
  (Settimana, Mese, Giorni ed Elenco). La scheda dice per quanto: «26/10 – 30/10/2026 · 5 giorni».
  Nel Mese sono una banda leggera che non riempie la cella. Non contano come impegni e non danno
  promemoria; l'avviso «domani si rientra» resta facoltativo e spento.
- Colore degli appuntamenti: è il colore della persona assegnata (con più persone, un pallino per
  ciascuna). Senza persone vale il colore del calendario. I rifiuti mantengono il loro colore.
- Stile unico per gli appuntamenti: vetro traslucido con barra colorata e testo bianco, in ogni vista
  (Settimana, Mese, Elenco e Giorni).

## 0.7.1

Solo impaginazione (nessuna funzione nuova), su tutte le larghezze da 320 a 1024 px.

- Le finestre stanno sopra la barra in basso, il + e la barra superiore; mentre una finestra è aperta
  la barra in basso e il + non ci sono. Ogni finestra non supera lo schermo, il contenuto scorre e il
  piede con i pulsanti resta sempre visibile; sul telefono le finestre occupano tutta la larghezza.
- Calendari esterni: il pulsante Chiudi si vede a ogni dimensione.
- Titolo del periodo: dimensione che si adatta, forma corta sui telefoni stretti ("nov 2026", "8–14 nov").
- Tablet e PC sotto 1100 px: la barra in alto su due righe (le viste e il periodo sotto); niente si sovrappone.
- Settimana sotto 1100 px: sette colonne di almeno 150 px; la settimana scorre in orizzontale al suo interno.
- Elenco: i titoli vanno a capo (fino a tre righe), non sono più tagliati.
- Mese: il "+N altri" sta nella riga del giorno, accanto al numero; due appuntamenti restano visibili.
- Prossimi ritiri: niente "domani domani"; le etichette vanno a capo.
- Turni: su telefono la riga del turno su tre righe; la scheda Calendario ha sette giorni per riga.
- Test: per ogni schermata a 320, 360, 390, 430, 768 e 1024 px: niente scorrimento orizzontale della pagina,
  i pulsanti del piede raggiungibili e non coperti, il titolo non tagliato, nessun pulsante sotto i 40 px.

## 0.7.0

Nuova impaginazione: il calendario ha almeno l'80% dello schermo.

- Tablet e PC: una sola barra in alto di 64 px (ora e data piccole; Settimana | Mese | Elenco,
  ← Oggi → e il periodo mostrato; meteo compatto, Liste, ☰ Menu e "+ Nuovo"). La procedura guidata
  è nel Menu. Sotto, una riga di 48 px (pulsanti di almeno 40 px): le persone a sinistra, "Calendari ▾" e i prossimi ritiri
  (icone colorate con il giorno abbreviato) a destra; il meteo dei prossimi giorni va in questa riga
  sotto i 1280 px.
- Persone in primo piano: "Tutti · Mamma · Papà …" con il colore di ciascuno. Toccandone una si
  filtrano Settimana, Mese, Elenco e la giornata (i suoi eventi e turni, e quelli della famiglia
  senza persone); la scelta resta sullo schermo. Ogni evento mostra i pallini delle sue persone.
  Il menu "Persona" di Mese ed Elenco non c'è più.
- "Calendari ▾": un pannello con un interruttore per ogni calendario (Family Hub ed esterni), al
  posto dei chip.
- Settimana a tutta altezza; Mese con le settimane del mese intere nello schermo (le righe di ogni
  giorno si adattano), poi scorrimento; "Prossimi 14 giorni" solo da 1400 px.
- Nuovo evento: "+ Nuovo" nella barra in alto; un tocco sullo spazio libero di un giorno della
  settimana apre il modulo con la data, uno spazio libero della giornata anche con l'ora.
- Mese: ogni appuntamento (nel mese e nella giornata) apre la sua scheda (Modifica / Elimina /
  Chiudi; sola lettura per esterni e turni); il tocco sul giorno apre la giornata; dopo una modifica
  tutto si aggiorna e il mese resta dov'era.
- Telefono, stile Calendario iPhone: una barra di una riga (ora e meteo; il periodo, che riporta a
  oggi, e ☰), sotto i chip delle persone che scorrono, e in basso quattro schede: Giorni, Mese,
  Elenco, Liste. Giorni: oggi e i 13 giorni dopo, con meteo e icone dei ritiri nell'intestazione,
  righe grandi; lo scorrimento laterale cambia giorno. Mese: griglia compatta con puntini e sotto il
  giorno scelto con appuntamenti e spazi liberi. Il + da 56 px sta sopra le schede e niente resta
  coperto. Calendari, Prossimi ritiri, Procedura guidata, Avvisi e Turni sono nel Menu.
- Seconda riga del tablet: prima le persone (tutte visibili anche con quattro persone a 894 px);
  "Calendari" è un'icona; i prossimi ritiri sono icone colorate con il giorno. I tre giorni di
  meteo stanno nella barra in alto accanto al meteo attuale da 1280 px, sotto si nascondono.
- Mese: ogni giorno mostra prima gli appuntamenti che ci stanno (almeno due a 894x727), poi
  "+N altri" con il numero di quelli nascosti.
- Telefono: il + sta al centro della barra inferiore, dentro la barra: non copre più le
  intestazioni dei giorni.
- Suono dei promemoria sul telefono, per persona in Avvisi (Normale / Importante, predefinito /
  Critico) e per evento in "Avvisa su". Importante: su iPhone suono e "time-sensitive"; su Android
  priorità alta, ttl 0 e canale "Promemoria Family Hub". Critico: su iPhone avviso critico (serve
  il permesso "Avvisi critici" per l'app Home Assistant); su Android canale "Promemoria Family Hub
  urgenti" e alarm_stream. iPhone o Android si riconoscono dal dispositivo dell'app; se non si sa,
  si mandano entrambi. Anche "Invia avviso di prova" usa il suono scelto.

## 0.6.5

- Vista Mese a scorrimento continuo: i mesi uno sotto l'altro, da 3 mesi indietro a 12 avanti (altri
  si aggiungono in fondo), letti man mano che arrivano sullo schermo. Il titolo del mese resta fisso
  in alto mentre si scorre. "Oggi" torna al mese corrente, le frecce saltano di un mese; funziona con
  il dito, la rotella e la tastiera (Pagina giù / Pagina su).
- Vista Settimana: uno scorrimento laterale del dito passa alla settimana successiva o precedente
  (sul telefono al giorno successivo o precedente, come le frecce).
- Nuova vista "Elenco" (Settimana | Mese | Elenco): gli appuntamenti dei prossimi 12 mesi divisi per
  mese e per giorno, con ora, titolo, colore del calendario e persone. Filtro persona come nel Mese,
  interruttore "Mostra rifiuti" (spento all'inizio); toccando una riga si apre la scheda dell'evento.
- Telefono: "Sett. | Mese | Elenco" su una riga propria, larga quanto lo schermo, e sotto ← Oggi →;
  i nomi stanno nei pulsanti anche con caratteri più larghi.
- Mese: la prima riga di giorni non resta più sotto il titolo fisso; il mese mostrato resta al suo
  posto mentre si caricano quelli vicini, e "Oggi" ci torna direttamente.
- Vista Elenco su tablet e PC: senza il pannello "Prossimi 14 giorni", a tutta larghezza.

## 0.6.4

- Volume Alexa in Avvisi: il cursore non è più bloccato; toccandolo o trascinandolo "predefinito" si spegne e il
  volume si vede in %. Accendendo "predefinito" il cursore torna grigio.
- "Avvisa su" nel modulo evento (sotto Persone): Telefono, Alexa (con Echo e volume), Finestra sul tablet.
  Precompilato dalle persone scelte; se non lo cambi valgono le loro impostazioni. Salvato sull'evento
  (channels, alexa_target, alexa_volume) e usato dai suoi promemoria; gli orari di silenzio valgono sempre.
  La scheda evento mostra "Avvisa su: ...".
- Vista Mese: tolta l'opzione vuota in più nel filtro Persona.

## 0.6.3

- "Prossimi ritiri" sta su una sola riga che scorre in orizzontale, sul tablet e sul telefono:
  i chip non vanno più uno sotto l'altro.
- Nella settimana, se il nome del tipo di rifiuto non sta nella pillola ("Org…"), si vede solo
  l'icona, più grande, nel colore del tipo; toccandola si apre la scheda con il nome intero e il
  titolo del calendario.
- Vista Mese: gli eventi dei calendari di Home Assistant scelti come fonti (per esempio i vecchi
  calendar.papa, calendar.mamma) contano come impegni; non contano solo rifiuti, festività e
  vacanze.
- Fonti: per ogni calendario di Home Assistant si sceglie a chi appartiene (calendar.mamma ->
  Mamma), come per i calendari .ics. Il filtro persona del mese, la giornata e l'occupazione usano
  questa scelta; un calendario senza persone è della famiglia.
- Lo stesso evento in più calendari (stesso titolo, inizio e fine) compare una volta sola nella
  settimana, nel mese e nei prossimi 14 giorni, con un puntino per ogni altro calendario.
- Nuovo evento: nel menu "Calendario" ci sono solo i calendari di Family Hub (i calendari esterni
  sono in sola lettura e non si potevano salvare); sotto, "Per chi? Scegli le persone qui sotto."
- Telefono (anche 360 px): la barra in alto non esce più dallo schermo. Riga 1 ora, data, meteo e
  menu ☰; riga 2 i prossimi tre giorni, più stretti; riga 3 "Settimana | Mese" e ← Oggi →;
  "Liste" è nel menu; i chip dei calendari scorrono in orizzontale; la barra occupa al massimo
  circa un terzo dello schermo.

## 0.6.2

- Dopo un riavvio di Home Assistant il tablet riconosce di nuovo chi lo usa: un tablet avviato
  mentre Home Assistant non risponde mostra "Collegamento a Home Assistant…" e non diventa
  ospite; appena il collegamento c'è, la sua identità viene ricalcolata senza ricaricare.
- Il nome dei calendari Family Hub nel tablet è quello della categoria, non il nome che Home
  Assistant mostra (che può contenere anche il nome del dispositivo).
- Selettore dell'ora: il titolo è il nome del campo (mai il messaggio di errore), l'orario già
  scritto è selezionato e la colonna scorre fino a lui.
- La settimana non resta più vuota se un calendario di Home Assistant è di tipo rifiuti: i colori
  dei rifiuti valgono anche per lui, e un calendario che non si riesce a leggere non svuota gli altri
  (l'errore va nel log).
- Procedura guidata: si salvano solo gli stili dei calendari spuntati; l'integrazione scarta gli
  stili dei calendari non scelti invece di rifiutare tutto. Sotto "Non salvato" si legge il motivo
  dato da Home Assistant (campo e causa).
- Posticipo: un valore salvato prima che non è tra 5/10/15/30/60 (per esempio 105) compare come
  scelta in più ("105 min").
- Tipi di rifiuti come nella TrashCard: Indifferenziato, Organico, Plastica, Carta, Altro, con
  icone Material Design incluse nell'add-on e colori. Nella settimana, nell'agenda e nei promemoria
  si vede l'etichetta con l'icona, non il titolo grezzo ("Abfuhr: Bioabfall" diventa "Organico").
  L'elenco si modifica nella pagina dei calendari esterni (etichetta, icona, testo da cercare,
  colore) e vale per i calendari .ics e per quelli di Home Assistant. "Importa da TrashCard" legge
  i tipi di una custom:trash-card in una plancia e li propone.
- Fila "Prossimi ritiri" nella barra in alto: icona, etichetta e "oggi" / "domani" / "tra N giorni"
  per i ritiri dei prossimi 7 giorni.
- Vista "Mese" (controllo "Settimana | Mese" nella barra in alto; la scelta resta sullo schermo):
  fino a 3 appuntamenti per giorno e "+N altri", una barretta di occupazione tra le 7 e le 21
  (rifiuti, festività e vacanze non contano, i turni sì), filtro per persona. Toccando un giorno si
  vede la giornata con gli spazi liberi di almeno 30 minuti; toccando uno spazio libero si apre
  "Nuovo evento" con data e ora già scritte. Sul telefono il mese è compatto, con puntini.

## 0.6.1

- Nuovo evento: il titolo del modulo è "Nuovo evento" (in tutte e tre le lingue). Un test verifica
  che ogni testo usato dal tablet esista in italiano, tedesco e inglese.
- Avviso di sovrapposizione: modificando un evento non segnala più l'evento stesso.
- Selettore dell'ora: il titolo e i pulsanti Annulla e Fatto stanno in un piede fisso sotto le
  due colonne, e non più sopra la colonna dei minuti.
- "Altri calendari (N)": ha lo stesso aspetto dei chip, non più sbiadito, con contrasto oltre 4,5:1.
- Meteo: nella barra in alto, accanto al meteo attuale, i prossimi tre giorni (giorno, icona,
  massima e minima).
- Opzione dello schermo "La settimana parte da oggi" (predefinita sì sul tablet): la vista mostra
  oggi e i sei giorni seguenti; le frecce spostano di 7 giorni, "Oggi" torna a partire da oggi.
- Promemoria della sera prima e della mattina per i calendari di Home Assistant scelti come
  rifiuti in Fonti (come per i file .ics). Gli orari sono le 19:00 e le 7:00.

## 0.6.0

- "Importa dai vecchi calendari" (Fonti, solo adulti): si sceglie un calendario di Home
  Assistant, il calendario Family Hub e la persona, si vede l'anteprima (primi 10 eventi) e poi si
  copiano gli eventi degli ultimi 30 giorni e quelli futuri. Gli eventi già presenti (stesso titolo,
  inizio e fine) vengono saltati: ripetere l'importazione non crea duplicati.

- Evento: toccandolo si apre una scheda con titolo, calendario, data e ora, persone e promemoria,
  con Modifica (stesso modulo, già compilato) ed Elimina (con conferma). Gli eventi esterni
  (rifiuti, festività, turni) sono di sola lettura.
- Orari: si scrivono anche a mano (1030 diventa 10:30, 930 diventa 09:30, 7 diventa 07:00,
  10.30 diventa 10:30). Il selettore a rotella usa ore 00–23 e minuti a passi di 5. Un orario
  non valido diventa rosso con un messaggio sotto il campo, e non si può andare avanti né salvare.
- Data: toccando il campo si apre un piccolo calendario del mese, con oggi evidenziato, un punto
  colorato per ogni calendario e gli appuntamenti del giorno scelto. Avvisa se un nuovo evento
  si sovrappone a un altro. Si può ancora scrivere la data a mano.
- Pulsanti in basso fissi in ogni finestra: scorre solo il contenuto.
- Esempi leggibili, in riquadri traslucidi.
- Snooze dei promemoria: scelta fra 5, 10, 15, 30 e 60 minuti.
- Avvisi: telefoni ed Echo con un nome leggibile (per esempio "iPhone Luca", "Alexa Cucina"),
  in ordine alfabetico. Il nome è quello che Home Assistant conosce per l'Echo.
- Calendari di Family Hub: il nome è la categoria (per esempio "Sport"), senza prefisso.
  Gli identificativi restano calendar.family_hub_<categoria>.
- Canali dei promemoria: interruttori a destra. "Popup" diventa "Notifica in Home Assistant" e
  "Popup tablet" diventa "Finestra sul tablet", con una riga che spiega la differenza.
- Barra in alto: testo scuro sul colore chiaro, contrasto oltre 4,5:1.
- Ruoli: un amministratore di Home Assistant non legato a una persona ha sempre i permessi di
  adulto, quindi il tablet non diventa più ospite dopo la configurazione.
- Schermi condivisi (in Avvisi, solo adulti): si scelgono utenti di Home Assistant non legati a
  una persona (per esempio il tablet della cucina). Possono aggiungere, modificare e spuntare
  eventi e liste, ma non aprire le impostazioni. Gli schermi condivisi ricevono i popup dei
  promemoria.
- Ospite: una riga in basso dice "Sei collegato come <utente>: solo lettura" invece di nascondere
  i pulsanti senza spiegazione.
- Calendari: in alto solo quelli di Family Hub. Gli altri stanno dietro al pulsante
  "Altri calendari (N)", che apre un elenco con interruttori.
- Fonti: per ogni calendario di Home Assistant si può scegliere il nome da mostrare, il tipo
  (rifiuti, vacanze scolastiche, vacanze d'asilo, festività, altro) e il colore.
- La settimana e il mini calendario partono dal primo giorno scelto nelle impostazioni
  (lunedì o domenica).

Non ancora incluso (rimandato): i promemoria della sera prima e della mattina per i calendari di Home Assistant scelti come fonti (rifiuti). Il nome, il tipo e il colore
si impostano già in Fonti; i promemoria per questi calendari non sono ancora attivi.

## 0.5.2

- Barre di scorrimento in stile iOS (sottili, traslucide, arrotondate) in tutte le finestre e
  i pannelli; grigio pieno con "Riduci trasparenza". Una barra appare solo dove il contenuto scorre.

## 0.5.1

- Corretto avvio: SUPERVISOR_TOKEN non arrivava al programma. L'add-on ora parte come servizio
  s6 (con l'ambiente del Supervisor) e, se un errore lo ferma, il container si arresta
  invece di riavviarsi in loop. Nel log compaiono solo i nomi delle variabili, mai i valori.

## 0.5.0

- Notification settings per person ("Avvisi"): phone and Echo speakers chosen from the
  services Home Assistant has, channels, announcement volume, quiet hours, test messages.
- Weather from a chosen `weather.*` entity: in the top bar, under each day, and on the
  phone's Today and Tomorrow.
- External calendars from a link or an `.ics` file (read only), refreshed every 12 hours,
  with rubbish pickups recognised by their title and reminders with "Fatto" and "Posticipa 1 ora".
- All-day events on one compact row; events always in time order.
- Shifts per person, as models with a calendar of days.
- Glass style with a "Riduci trasparenza" switch; times in the family's 24 h or 12 h clock.
- Guided setup now uses the services Home Assistant has, not free text.

## 0.4.0

- Layouts for the PC and the phone; shopping lists (to-do) and external calendars chosen in
  the guided setup; the theme saved in the setup is applied.

Earlier versions are in the repository history.

/* "Spese di casa": subscriptions, contracts and policies, and the letter to cancel them. Shared by
 * the panel and the guests' web app "Completa" (copied there as panel-expenses.js by
 * scripts/sync_guest_panel.py).
 *
 * One window with its pages (list, entry, form, letter, summary, CSV, settings). Home Assistant
 * works out every date and checks every value and permission; this page only shows and asks.
 * The page around gives the helpers (setup(host)): request, the small form builders, who is
 * looking. An invited phone with the permission does here what the adults do, but the settings:
 * "vedere" only reads. Its files go through host.docs (bridge.js), and wait there without internet.
 */
(function (root) {
  "use strict";

  var ORDER = ["it", "de", "en"];
  // key: [Italiano, Deutsch, English]
  var WORDS = {
    title: ["Spese di casa", "Haushaltskosten", "Household expenses"],
    settings: ["Impostazioni", "Einstellungen", "Settings"],
    close: ["Chiudi", "Schließen", "Close"],
    back: ["Indietro", "Zurück", "Back"],
    save: ["Salva", "Speichern", "Save"],
    saved: ["Salvato", "Gespeichert", "Saved"],
    remove: ["Elimina", "Löschen", "Delete"],
    edit: ["Modifica", "Bearbeiten", "Edit"],
    add: ["+ Nuova voce", "+ Neuer Eintrag", "+ New entry"],
    fromFile: ["📸 Carica contratto", "📸 Vertrag laden", "📸 Upload contract"],
    summary: ["Riepilogo", "Übersicht", "Summary"],
    csv: ["CSV", "CSV", "CSV"],
    active: ["Attive", "Aktiv", "Active"],
    closed: ["Chiuse", "Beendet", "Closed"],
    empty: ["Nessuna voce. Aggiungi la prima: un abbonamento, una bolletta, un'assicurazione.",
      "Noch kein Eintrag. Füge den ersten hinzu: ein Abo, eine Rechnung, eine Versicherung.",
      "No entries yet. Add the first one: a subscription, a bill, an insurance policy."],
    emptyClosed: ["Nessuna voce chiusa.", "Keine beendeten Einträge.", "No closed entries."],
    loading: ["Un momento…", "Einen Moment…", "One moment…"],
    leave: ["Esci senza salvare?", "Ohne Speichern verlassen?", "Leave without saving?"],
    leaveYes: ["Esci", "Verlassen", "Leave"],
    // badges
    bCancel: ["Disdetta entro {n} gg", "Kündigung in {n} Tagen", "Cancel within {n} days"],
    bCancelToday: ["Ultimo giorno per disdire", "Letzter Tag zum Kündigen", "Last day to cancel"],
    bEnds: ["Scade tra {n} gg", "Läuft in {n} Tagen ab", "Ends in {n} days"],
    bEndsToday: ["Scade oggi", "Läuft heute ab", "Ends today"],
    bRenews: ["Rinnovo automatico", "Verlängert sich", "Renews by itself"],
    bKept: ["Lo tieni", "Du behältst ihn", "You keep it"],
    bCancelling: ["Disdetta in corso", "Kündigung läuft", "Being cancelled"],
    bEnded: ["Scaduto", "Abgelaufen", "Ended"],
    bClosed: ["Chiusa", "Beendet", "Closed"],
    bQueued: ["☁ Parte quando torna internet", "☁ Wird mit Internet gesendet", "☁ Sent when online again"],
    bFailed: ["⚠ Non accettata", "⚠ Nicht angenommen", "⚠ Not accepted"],
    // form
    bIncomplete: ["Da completare", "Unvollständig", "To be completed"],
    // what was loaded
    loadIntro: ["Un contratto, una polizza o una bolletta: tutte le pagine insieme.", "Ein Vertrag, eine Police oder eine Rechnung: alle Seiten zusammen.",
      "A contract, a policy or a bill: all its pages together."],
    take: ["📸 Scatta foto", "📸 Foto aufnehmen", "📸 Take photo"],
    gallery: ["🖼️ Galleria", "🖼️ Galerie", "🖼️ Gallery"],
    pickFile: ["📄 File/PDF", "📄 Datei/PDF", "📄 File/PDF"],
    pageN: ["Pagina {n}", "Seite {n}", "Page {n}"],
    noPages: ["Ancora nessuna pagina.", "Noch keine Seite.", "No pages yet."],
    sendPages: ["Invia", "Senden", "Send"],
    attention: ["Attenzione", "Achtung", "Needs attention"],
    others: ["Tutte le altre", "Alle anderen", "All the others"],
    tMonth: ["Questo mese", "Dieser Monat", "This month"],
    tYear: ["Quest'anno", "Dieses Jahr", "This year"],
    tYearly: ["In un anno, tutto", "Pro Jahr, alles", "A whole year of it"],
    bAskOffer: ["Da sollecitare", "Nachfragen", "Ask again"],
    lWhich: ["È un contratto o i turni?", "Vertrag oder Schichtplan?", "A contract, or the work shifts?"],
    isDocument: ["Contratto o bolletta", "Vertrag oder Rechnung", "Contract or bill"],
    isShifts: ["Turni", "Schichten", "Work shifts"],
    wasShifts: ["Era la tabella dei turni: è passata a «Foto turni».", "Es war der Schichtplan: Er ist jetzt bei «Schichtfoto».",
      "It was the shift table: it went to the shift photos."],
    alexaItem: ["Avvisa anche su Alexa", "Auch über Alexa erinnern", "Remind on Alexa too"],
    onPhone: ["🔔 Avvisi qui", "🔔 Hinweise hier", "🔔 Notices here"],
    details: ["Mostra nomi e importi negli avvisi di questo telefono", "Namen und Beträge in den Hinweisen dieses Handys zeigen",
      "Show names and amounts in this phone's notices"],
    detailsHint: ["Spento: sulla schermata bloccata si legge solo «una disdetta scade presto».", "Aus: Auf dem Sperrbildschirm steht nur «eine Kündigungsfrist endet bald».",
      "Off: the locked screen only says “a cancellation is due soon”."],
    loads: ["Ultimi caricamenti", "Letzte Uploads", "Latest uploads"],
    sending: ["Invio il documento…", "Das Dokument wird gesendet…", "Sending the document…"],
    pagesHint: ["Puoi scegliere più pagine insieme, anche le condizioni (AGB) con il contratto.",
      "Du kannst mehrere Seiten auf einmal wählen, auch die AGB zusammen mit dem Vertrag.",
      "You can choose several pages at once, the terms together with the contract too."],
    mayClose: ["Puoi chiudere: ti avviso quando è pronto.", "Du kannst schließen: Du bekommst Bescheid, sobald es fertig ist.",
      "You can close this: you are told when it is ready."],
    undo: ["Annulla", "Rückgängig", "Undo"],
    undone: ["Annullato: tolte la voce e tutto quello che era stato creato.", "Rückgängig gemacht: Alles, was angelegt wurde, ist entfernt.",
      "Undone: everything that was made is gone."],
    askUndo: ["Annullare il caricamento «{name}»? Sparisce quello che ha creato o cambiato.",
      "Upload «{name}» rückgängig machen? Was er angelegt oder geändert hat, verschwindet.",
      "Undo the upload “{name}”? What it made or changed goes away."],
    tryAgain: ["Riprova", "Nochmal versuchen", "Try again"],
    byHand: ["Compila a mano", "Selbst eintragen", "Fill in by hand"],
    newExpense: ["Nuova spesa", "Neue Ausgabe", "New expense"],
    whichOne: ["Bolletta di {name}: nuova spesa o è di una voce che hai già?", "Rechnung von {name}: neue Ausgabe, oder gehört sie zu einem Eintrag?",
      "Bill from {name}: a new expense, or one you already have?"],
    otherOne: ["Un'altra voce…", "Ein anderer Eintrag…", "Another entry…"],
    lReading: ["Lettura in corso…", "Wird gelesen…", "Being read…"],
    lRetry: ["L'AI è occupata: riprovo alle {time}", "Die KI ist beschäftigt: neuer Versuch um {time}", "The AI is busy: next try at {time}"],
    lFailed: ["Non letto", "Nicht gelesen", "Not read"],
    lCheck: ["Da controllare", "Zu prüfen", "To be checked"],
    lAsk: ["Di quale voce è?", "Zu welchem Eintrag?", "Which entry is it for?"],
    lSaved: ["Contratto salvato", "Vertrag gespeichert", "Contract saved"],
    lUpdated: ["Contratto aggiornato", "Vertrag aktualisiert", "Contract updated"],
    lBill: ["Bolletta salvata", "Rechnung gespeichert", "Bill saved"],
    lUndone: ["Annullato", "Rückgängig gemacht", "Undone"],
    lQueued: ["Parte quando torna internet", "Wird mit Internet gesendet", "Sent when online again"],
    document: ["Documento", "Dokument", "Document"],
    fileStays: ["Il file resta qui finché non lo elimini.", "Die Datei bleibt hier, bis du sie löschst.", "The file stays here until you delete it."],
    r_key: ["La chiave dell'AI non è accettata: controllala in Home Assistant.", "Der KI-Schlüssel wird nicht akzeptiert: Prüfe ihn in Home Assistant.",
      "The AI key is not accepted: check it in Home Assistant."],
    r_model: ["Il modello dell'AI non esiste più: scegline un altro in Home Assistant.", "Das KI-Modell gibt es nicht mehr: Wähle ein anderes in Home Assistant.",
      "The AI model is gone: choose another one in Home Assistant."],
    r_permission: ["L'AI rifiuta la richiesta: controlla i permessi in Home Assistant.", "Die KI lehnt die Anfrage ab: Prüfe die Berechtigungen in Home Assistant.",
      "The AI refuses the request: check its permissions in Home Assistant."],
    unsure: ["⚠ Non sicuro: controlla", "⚠ Unsicher: bitte prüfen", "⚠ Not certain: check it"],
    noCancelYet: ["La disdetta non è ancora calcolata: manca {what}.", "Die Kündigung ist noch nicht berechnet: Es fehlt {what}.",
      "The cancellation is not worked out yet: {what} is missing."],
    otherAnswer: ["Altro…", "Anderes…", "Something else…"],
    choose: ["Scegli…", "Bitte wählen…", "Choose…"],
    yes: ["Sì", "Ja", "Yes"],
    no: ["No", "Nein", "No"],
    goBack: ["Aggiungi anche i mesi passati", "Auch die vergangenen Monate eintragen", "Add the past months too"],
    goneBack: ["{n} pagamenti aggiunti.", "{n} Zahlungen eingetragen.", "{n} payments added."],
    noAiGuest: ["In casa non c'è un'AI attiva: il documento non è stato letto. Compila a mano.",
      "Zu Hause ist keine KI eingerichtet: Das Dokument wurde nicht gelesen. Bitte selbst eintragen.",
      "There is no AI at home: the document was not read. Fill in the form yourself."],
    newTitle: ["Nuova voce", "Neuer Eintrag", "New entry"],
    preset: ["Modello pronto", "Vorlage", "Ready-made entry"],
    presetNone: ["Nessuno, la scrivo io", "Keine, ich schreibe selbst", "None, I write it"],
    name: ["Nome", "Name", "Name"],
    category: ["Categoria", "Kategorie", "Category"],
    provider: ["Fornitore", "Anbieter", "Provider"],
    contractNumber: ["Numero contratto", "Vertragsnummer", "Contract number"],
    customerNumber: ["Numero cliente", "Kundennummer", "Customer number"],
    notes: ["Note", "Notizen", "Notes"],
    icon: ["Icona (emoji)", "Symbol (Emoji)", "Icon (emoji)"],
    color: ["Colore", "Farbe", "Colour"],
    hPay: ["Pagamento", "Zahlung", "Payment"],
    amount: ["Importo", "Betrag", "Amount"],
    frequency: ["Ogni quanto", "Wie oft", "How often"],
    f_weekly: ["Ogni settimana", "Wöchentlich", "Every week"],
    f_monthly: ["Ogni mese", "Monatlich", "Every month"],
    f_bimonthly: ["Ogni 2 mesi", "Alle 2 Monate", "Every 2 months"],
    f_quarterly: ["Ogni 3 mesi", "Vierteljährlich", "Every 3 months"],
    f_halfyearly: ["Ogni 6 mesi", "Halbjährlich", "Every 6 months"],
    f_yearly: ["Ogni anno", "Jährlich", "Every year"],
    f_once: ["Una volta sola", "Einmalig", "Once"],
    f_variable: ["Variabile (bollette)", "Variabel (Rechnungen)", "Varies (bills)"],
    variableHint: ["Scrivi ogni bolletta quando arriva, con «Registra un pagamento».",
      "Trage jede Rechnung ein, wenn sie kommt: «Zahlung eintragen».",
      "Write down each bill when it comes, with “Add a payment”."],
    chargeFrom: ["Giorno di un addebito", "Tag einer Abbuchung", "Day of a payment"],
    chargeDue: ["Scadenza del pagamento", "Fällig am", "Payment due on"],
    backfill: ["Aggiungi i pagamenti già passati di quest'anno", "Bisherige Zahlungen dieses Jahres eintragen",
      "Add this year's past payments"],
    method: ["Metodo di pagamento, a parole", "Zahlungsart, in Worten", "Payment method, in words"],
    methodHint: ["Per esempio «conto comune» o «carta di Marco». Mai numeri di carta o IBAN: vengono rifiutati.",
      "Zum Beispiel «Gemeinschaftskonto» oder «Karte von Marco». Nie Kartennummern oder IBAN: Sie werden abgelehnt.",
      "For example “joint account” or “Marco's card”. Never card numbers or IBANs: they are refused."],
    chargeNotice: ["Avviso prima dell'addebito", "Hinweis vor der Abbuchung", "Notice before the payment"],
    cnDefault: ["Come nelle impostazioni", "Wie in den Einstellungen", "As in the settings"],
    cn0: ["Nessuno", "Keiner", "None"],
    cn1: ["1 giorno prima", "1 Tag vorher", "1 day before"],
    cnN: ["{n} giorni prima", "{n} Tage vorher", "{n} days before"],
    hContract: ["Contratto o scadenza", "Vertrag oder Ablauf", "Contract or expiry"],
    start: ["Inizio", "Beginn", "Start"],
    minimum: ["Durata minima", "Mindestlaufzeit", "Minimum length"],
    end: ["Fine o scadenza", "Ende oder Ablauf", "End or expiry"],
    endHint: ["Se la lasci vuota la calcolo da inizio e durata minima.", "Leer: wird aus Beginn und Mindestlaufzeit berechnet.",
      "Empty: worked out from the start and the minimum length."],
    renews: ["Si rinnova da solo", "Verlängert sich automatisch", "Renews by itself"],
    renewEvery: ["Si rinnova di", "Verlängert sich um", "Renews for"],
    notice: ["Preavviso di disdetta", "Kündigungsfrist", "Notice to cancel"],
    one_days: ["giorno", "Tag", "day"],
    one_weeks: ["settimana", "Woche", "week"],
    one_months: ["mese", "Monat", "month"],
    one_years: ["anno", "Jahr", "year"],
    u_days: ["giorni", "Tage", "days"],
    u_weeks: ["settimane", "Wochen", "weeks"],
    u_months: ["mesi", "Monate", "months"],
    u_years: ["anni", "Jahre", "years"],
    hPeople: ["Persone", "Personen", "People"],
    payers: ["Chi paga", "Wer zahlt", "Who pays"],
    beneficiaries: ["Per chi è", "Für wen", "Who it is for"],
    notify: ["Chi riceve gli avvisi (nessuno: tutti gli adulti)", "Wer bekommt Hinweise (niemand: alle Erwachsenen)",
      "Who gets the notices (nobody: all the adults)"],
    hCancel: ["Per la disdetta", "Für die Kündigung", "For the cancellation"],
    cancelAddress: ["Indirizzo per la disdetta", "Adresse für die Kündigung", "Address for the cancellation"],
    cancelEmail: ["Email/PEC per la disdetta", "E-Mail für die Kündigung", "Email for the cancellation"],
    cancelUrl: ["Link al pulsante di disdetta online", "Link zum Kündigungsbutton", "Link to the online cancellation button"],
    holder: ["Intestatario del contratto", "Vertragsinhaber", "Contract holder"],
    holderAuto: ["Chi paga", "Wer zahlt", "Who pays"],
    holderName: ["Altro intestatario (nome)", "Anderer Inhaber (Name)", "Another holder (name)"],
    holderAddress: ["Altro indirizzo del mittente", "Andere Absenderadresse", "Another sender address"],
    fromAi: ["Letto dal documento: controlla ogni campo, poi salva.", "Aus dem Dokument gelesen: bitte prüfen und dann speichern.",
      "Read from the document: check every field, then save."],
    reading: ["Leggo il documento… può volerci un minuto.", "Das Dokument wird gelesen… das kann eine Minute dauern.",
      "Reading the document… this can take a minute."],
    noAi: ["Per leggere una foto o un PDF serve un'AI in Home Assistant. Senza, compila a mano: il file resta allegato alla voce.",
      "Zum Lesen von Foto oder PDF braucht Home Assistant eine KI. Ohne KI trägst du alles selbst ein: Die Datei bleibt beim Eintrag.",
      "Reading a photo or a PDF needs an AI in Home Assistant. Without one, fill in the form yourself: the file stays with the entry."],
    aiGuide: ["Come attivo l'AI?", "Wie aktiviere ich die KI?", "How do I set up the AI?"],
    aiPrivacy: ["Il documento va solo all'AI scelta in Family Hub, dopo che lo scegli qui.",
      "Das Dokument geht nur an die in Family Hub gewählte KI, erst wenn du es hier auswählst.",
      "The document goes only to the AI chosen in Family Hub, once you pick it here."],
    // entry
    yearly: ["Costo in un anno", "Kosten im Jahr", "Cost in a year"],
    nextCharge: ["Prossimo addebito", "Nächste Abbuchung", "Next payment"],
    lastPaid: ["Ultimo pagamento", "Letzte Zahlung", "Last payment"],
    cancelTill: ["disdetta entro il {date}", "kündbar bis {date}", "cancel by {date}"],
    cancelBy: ["Ultimo giorno per disdire", "Letzter Tag zum Kündigen", "Last day to cancel"],
    ends: ["Fine del periodo", "Ende der Laufzeit", "End of the term"],
    addPayment: ["Registra un pagamento", "Zahlung eintragen", "Add a payment"],
    letter: ["📄 Prepara la disdetta", "📄 Kündigung vorbereiten", "📄 Prepare the cancellation"],
    chase: ["📄 Prepara il sollecito", "📄 Erinnerung vorbereiten", "📄 Prepare the reminder"],
    cancelled: ["Ho disdetto", "Ich habe gekündigt", "I cancelled it"],
    renew: ["Rinnova", "Verlängern", "Renew"],
    alternatives: ["Cerca alternative", "Alternativen suchen", "Find alternatives"],
    altHint: ["Si apre il sito in un'altra scheda. Family Hub non riceve nulla in cambio e non consiglia offerte.",
      "Die Seite öffnet sich in einem neuen Tab. Family Hub bekommt nichts dafür und empfiehlt keine Angebote.",
      "The site opens in another tab. Family Hub gets nothing for it and recommends no offers."],
    advice: ["Chiedi all'AI cosa controllare", "KI fragen, was zu prüfen ist", "Ask the AI what to check"],
    adviceSpend: ["Ora spendi {amount} all'anno.", "Du zahlst zurzeit {amount} im Jahr.", "You now spend {amount} a year."],
    disclaimer: ["Informazione generale, non è una consulenza: verifica le condizioni prima di cambiare.",
      "Allgemeine Information, keine Beratung: Prüfe die Bedingungen, bevor du wechselst.",
      "General information, not advice: check the terms before you change."],
    files: ["Allegati", "Anhänge", "Attachments"],
    noFiles: ["Nessun allegato.", "Keine Anhänge.", "No attachments."],
    addFile: ["Aggiungi foto o PDF", "Foto oder PDF hinzufügen", "Add a photo or PDF"],
    open: ["Apri", "Öffnen", "Open"],
    k_contract: ["Contratto o polizza", "Vertrag oder Police", "Contract or policy"],
    k_bill: ["Bolletta", "Rechnung", "Bill"],
    k_letter: ["Lettera", "Brief", "Letter"],
    k_confirmation: ["Conferma", "Bestätigung", "Confirmation"],
    k_other: ["Altro", "Sonstiges", "Other"],
    history: ["Pagamenti", "Zahlungen", "Payments"],
    noHistory: ["Nessun pagamento ancora.", "Noch keine Zahlungen.", "No payments yet."],
    auto: ["automatico", "automatisch", "automatic"],
    askDelete: ["Eliminare «{name}» e i suoi allegati?", "«{name}» mit allen Anhängen löschen?", "Delete “{name}” and its attachments?"],
    askDeletePay: ["Eliminare questo pagamento?", "Diese Zahlung löschen?", "Delete this payment?"],
    askDeleteFile: ["Eliminare questo allegato?", "Diesen Anhang löschen?", "Delete this attachment?"],
    alsoPayments: ["Elimina anche i pagamenti dallo storico", "Auch die Zahlungen aus dem Verlauf löschen", "Also delete its payments from the history"],
    payTitle: ["Pagamento", "Zahlung", "Payment"],
    date: ["Data", "Datum", "Date"],
    note: ["Nota", "Notiz", "Note"],
    billFile: ["Foto o PDF della bolletta (facoltativo)", "Foto oder PDF der Rechnung (optional)", "Photo or PDF of the bill (optional)"],
    readBill: ["Leggi importo e data con l'AI", "Betrag und Datum mit KI lesen", "Read amount and date with the AI"],
    rise: ["Il prezzo è salito da {old} a {new}: {yearly} in più all'anno.", "Der Preis ist von {old} auf {new} gestiegen: {yearly} mehr im Jahr.",
      "The price went up from {old} to {new}: {yearly} more a year."],
    // cancelling
    sentOn: ["Disdetta spedita il {date}", "Kündigung geschickt am {date}", "Cancellation sent on {date}"],
    chasedOn: ["Sollecito del {date}", "Erinnerung vom {date}", "Reminder of {date}"],
    confirmedOn: ["Conferma ricevuta", "Bestätigung erhalten", "Confirmation received"],
    waiting: ["Nessuna conferma ancora. Dopo 14 giorni ti ricordo di sollecitare.",
      "Noch keine Bestätigung. Nach 14 Tagen erinnere ich dich ans Nachfragen.",
      "No confirmation yet. After 14 days you are reminded to ask for it."],
    gotConfirm: ["Conferma ricevuta", "Bestätigung erhalten", "Confirmation received"],
    confirmFile: ["Foto o PDF della conferma (facoltativo)", "Foto oder PDF der Bestätigung (optional)", "Photo or PDF of the confirmation (optional)"],
    confirmEnd: ["Data di fine confermata", "Bestätigtes Ende", "Confirmed end date"],
    reopen: ["Annulla la disdetta", "Kündigung zurücknehmen", "Undo the cancellation"],
    m_registered: ["Raccomandata", "Einschreiben", "Registered letter"],
    m_pec: ["PEC", "PEC", "Certified email (PEC)"],
    m_email: ["Email", "E-Mail", "Email"],
    m_online: ["Online", "Online", "Online"],
    m_hand: ["A mano", "Persönlich", "By hand"],
    // letter
    letterTitle: ["Lettera di disdetta", "Kündigungsschreiben", "Cancellation letter"],
    chaseTitle: ["Sollecito", "Erinnerung", "Reminder"],
    variant: ["Motivo", "Grund", "Reason"],
    v_ordinary: ["Disdetta ordinaria", "Ordentliche Kündigung", "Ordinary cancellation"],
    v_price: ["Aumento di prezzo", "Preiserhöhung", "Price increase"],
    v_move: ["Trasloco", "Umzug", "Moving house"],
    v_death: ["Decesso", "Todesfall", "Death"],
    increase_date: ["Data della comunicazione dell'aumento", "Datum der Preiserhöhungsmitteilung", "Date of the price increase notice"],
    move_date: ["Data del trasloco", "Umzugsdatum", "Moving date"],
    new_address: ["Nuovo indirizzo", "Neue Adresse", "New address"],
    deceased: ["Nome di chi è mancato", "Name der verstorbenen Person", "Name of the person who died"],
    death_date: ["Data del decesso", "Sterbedatum", "Date of death"],
    debit: ["Revoca l'autorizzazione all'addebito", "Einzugsermächtigung widerrufen", "Withdraw the direct debit authorisation"],
    language: ["Lingua della lettera", "Sprache des Briefs", "Language of the letter"],
    sender: ["Mittente", "Absender", "Sender"],
    recipient: ["Destinatario", "Empfänger", "Recipient"],
    placeDate: ["Luogo e data", "Ort und Datum", "Place and date"],
    subject: ["Oggetto", "Betreff", "Subject"],
    body: ["Testo (puoi modificarlo)", "Text (du kannst ihn ändern)", "Text (you can change it)"],
    signature: ["Nome sotto la firma", "Name unter der Unterschrift", "Name under the signature"],
    rewrite: ["Riscrivi il testo dal modello", "Text aus der Vorlage neu erstellen", "Write the text again from the template"],
    missing: ["Manca:", "Es fehlt:", "Missing:"],
    x_holder: ["il nome dell'intestatario", "der Name des Vertragsinhabers", "the holder's name"],
    x_address: ["il tuo indirizzo (Impostazioni › Famiglia)", "deine Adresse (Einstellungen › Familie)", "your address (Settings › Family)"],
    x_provider: ["il nome del fornitore", "der Name des Anbieters", "the provider's name"],
    x_provider_address: ["l'indirizzo del fornitore", "die Adresse des Anbieters", "the provider's address"],
    x_contract_number: ["il numero di contratto", "die Vertragsnummer", "the contract number"],
    fillIn: ["Completa la voce", "Eintrag ergänzen", "Complete the entry"],
    anyway: ["Crea comunque", "Trotzdem erstellen", "Create it anyway"],
    hSend: ["Come spedirla", "Versandwege", "How to send it"],
    pdf: ["Scarica PDF", "PDF herunterladen", "Download PDF"],
    share: ["Condividi PDF", "PDF teilen", "Share PDF"],
    print: ["Stampa", "Drucken", "Print"],
    mail: ["Apri email", "E-Mail öffnen", "Open email"],
    online: ["Apri il pulsante di disdetta online", "Kündigungsbutton öffnen", "Open the online cancellation button"],
    receipt: ["Per le raccomandate conserva la ricevuta.", "Bei Einschreiben den Beleg aufbewahren.", "Keep the receipt of a registered letter."],
    legal: ["Modello generico, non è una consulenza legale: controlla nel contratto forma e termini della disdetta.",
      "Allgemeine Vorlage, keine Rechtsberatung: Prüfe im Vertrag Form und Frist der Kündigung.",
      "General template, not legal advice: check in your contract how and by when to cancel."],
    markSent: ["Segna come spedita", "Als verschickt markieren", "Mark as sent"],
    sentMethod: ["Modo", "Versandart", "Sent by"],
    tracking: ["Numero di spedizione (facoltativo)", "Sendungsnummer (optional)", "Tracking number (optional)"],
    // summary
    month: ["Questo mese", "Dieser Monat", "This month"],
    year: ["Anno", "Jahr", "Year"],
    total: ["Spesa dell'anno", "Ausgaben im Jahr", "Spent in the year"],
    average: ["Media al mese", "Durchschnitt pro Monat", "Average a month"],
    previous: ["Anno prima, stesso periodo", "Vorjahr, gleicher Zeitraum", "Year before, same period"],
    subs: ["Tutti gli abbonamenti, in un anno", "Alle Abos, im Jahr", "All the subscriptions, in a year"],
    allYear: ["Tutte le voci attive, in un anno", "Alle aktiven Einträge, im Jahr", "All active entries, in a year"],
    byMonth: ["Mese per mese", "Monat für Monat", "Month by month"],
    byCategory: ["Per categoria", "Nach Kategorie", "By category"],
    top: ["Le 5 voci più care", "Die 5 teuersten Einträge", "The 5 dearest entries"],
    table: ["Tabella", "Tabelle", "Table"],
    nothingYet: ["Nessun pagamento in quest'anno.", "Keine Zahlungen in diesem Jahr.", "No payments in this year."],
    // CSV
    csvTitle: ["Importa ed esporta (CSV)", "Import und Export (CSV)", "Import and export (CSV)"],
    csvOut: ["Esporta", "Exportieren", "Export"],
    csvAll: ["Tutto", "Alles", "Everything"],
    csvIn: ["Importa", "Importieren", "Import"],
    csvInHint: ["Per esempio un estratto conto. Scegli le colonne: prima vedi un'anteprima, poi confermi.",
      "Zum Beispiel ein Kontoauszug. Wähle die Spalten: erst siehst du eine Vorschau, dann bestätigst du.",
      "For example a bank statement. Choose the columns: you see a preview first, then confirm."],
    csvPick: ["Scegli il file CSV", "CSV-Datei wählen", "Choose the CSV file"],
    csvRows: ["{n} righe trovate", "{n} Zeilen gefunden", "{n} rows found"],
    colNone: ["—", "—", "—"],
    onlyOut: ["Solo le uscite (importi negativi)", "Nur Ausgaben (negative Beträge)", "Only money going out (negative amounts)"],
    monthFirst: ["Nelle date il mese viene prima del giorno", "Im Datum steht der Monat vor dem Tag", "In the dates the month comes before the day"],
    csvDone: ["{added} pagamenti aggiunti, {double} già presenti, {skipped} righe saltate.",
      "{added} Zahlungen hinzugefügt, {double} schon vorhanden, {skipped} Zeilen übersprungen.",
      "{added} payments added, {double} already there, {skipped} rows skipped."],
    // settings
    sFamily: ["Famiglia", "Familie", "Family"],
    sAddress: ["Indirizzo per le lettere", "Adresse für Briefe", "Address for letters"],
    sAddressHint: ["Via e numero, poi CAP e città su un'altra riga. Resta in Home Assistant.",
      "Straße und Nummer, dann PLZ und Ort in einer neuen Zeile. Bleibt in Home Assistant.",
      "Street and number, then postcode and town on another line. It stays in Home Assistant."],
    sOn: ["Usa «Spese di casa»", "«Haushaltskosten» verwenden", "Use “Household expenses”"],
    sOnHint: ["Abbonamenti, contratti, bollette e assicurazioni, solo per gli adulti. Se è spento non si vede niente.",
      "Abos, Verträge, Rechnungen und Versicherungen, nur für Erwachsene. Ausgeschaltet ist nichts zu sehen.",
      "Subscriptions, contracts, bills and insurance, for the adults only. When off, nothing is shown."],
    sCurrency: ["Valuta (tre lettere, es. EUR)", "Währung (drei Buchstaben, z. B. EUR)", "Currency (three letters, e.g. EUR)"],
    sAuto: ["Salva in automatico i contratti caricati", "Hochgeladene Verträge automatisch speichern", "Save uploaded contracts automatically"],
    sAutoHint: ["Contratti e bollette letti dall'AI diventano subito una voce o un pagamento. I dati incerti vengono chiesti, mai inventati, e per 7 giorni puoi annullare. Spento: controlli tu e salvi.",
      "Von der KI gelesene Verträge und Rechnungen werden sofort gespeichert. Unsichere Angaben werden gefragt, nie erfunden, und 7 Tage lang kannst du es rückgängig machen. Aus: Du prüfst und speicherst selbst.",
      "Contracts and bills read by the AI are saved at once. What is not certain is asked, never made up, and you can undo it for 7 days. Off: you check and save."],
    sSecret: ["Indirizzo segreto (per l'invio automatico)", "Geheime Adresse (für automatisches Senden)", "Secret address (for sending automatically)"],
    sSecretHint: ["Per le automazioni che mandano da sole contratti e bollette. Chi lo conosce può mandare documenti, non può leggere niente.",
      "Für Automationen, die Verträge und Rechnungen selbst senden. Wer sie kennt, kann Dokumente senden, aber nichts lesen.",
      "For automations that send contracts and bills by themselves. Whoever knows it can send documents, and read nothing."],
    sSecretNew: ["Crea indirizzo", "Adresse erstellen", "Create the address"],
    sSecretAgain: ["Rigenera indirizzo", "Adresse neu erstellen", "Make a new address"],
    sSecretRemove: ["Rimuovi indirizzo", "Adresse entfernen", "Remove the address"],
    sSecretOnce: ["Copialo adesso: non lo mostrerò più.", "Jetzt kopieren: Sie wird nicht mehr angezeigt.", "Copy it now: it is not shown again."],
    copy: ["Copia", "Kopieren", "Copy"],
    copied: ["Copiato.", "Kopiert.", "Copied."],
    sNotices: ["Avvisi", "Hinweise", "Notices"],
    sCancel: ["Disdetta: giorni prima (0: il giorno stesso)", "Kündigung: Tage vorher (0: am Tag selbst)", "Cancellation: days before (0: the day itself)"],
    sEnd: ["Scadenza: giorni prima (0: il giorno stesso)", "Ablauf: Tage vorher (0: am Tag selbst)", "Expiry: days before (0: the day itself)"],
    sReview: ["«Rivedi questo contratto»: giorni prima (0: mai)", "«Vertrag prüfen»: Tage vorher (0: nie)",
      "“Review this contract”: days before (0: never)"],
    sCharge: ["Addebito", "Abbuchung", "Payment"],
    sChannels: ["Dove", "Wo", "Where"],
    ch_phone: ["Telefono e app", "Handy und App", "Phone and app"],
    ch_tablet: ["Tablet", "Tablet", "Tablet"],
    ch_alexa: ["Alexa (l'Echo di chi riceve gli avvisi)", "Alexa (Echo der Person)", "Alexa (that person's Echo)"],
    sShared: ["Tablet e Alexa li vedono e sentono tutti in casa: dicono il nome della voce, mai gli importi.",
      "Tablet und Alexa sehen und hören alle im Haus: Sie nennen den Namen des Eintrags, nie Beträge.",
      "Everybody at home sees the tablet and hears Alexa: they say the entry's name, never amounts."],
    sSensors: ["Sensori in Home Assistant", "Sensoren in Home Assistant", "Sensors in Home Assistant"],
    sSensorsHint: ["Spesa del mese e dell'anno, prossima scadenza e disdetta. Li vede chiunque usi Home Assistant.",
      "Ausgaben im Monat und Jahr, nächster Ablauf und nächste Kündigung. Sichtbar für alle, die Home Assistant nutzen.",
      "Spent this month and year, next expiry and cancellation. Anybody who uses Home Assistant sees them."],
    sCharges: ["Mostra gli addebiti nel calendario", "Abbuchungen im Kalender zeigen", "Show the payments in the calendar"],
    sCategories: ["Categorie", "Kategorien", "Categories"],
    sAddCategory: ["+ Categoria", "+ Kategorie", "+ Category"],
    sBadFiles: ["Questo file non si può usare ed è ignorato:", "Diese Datei ist unbrauchbar und wird ignoriert:", "This file cannot be used and is ignored:"],
    openExpense: ["Apri in Spese di casa", "In Haushaltskosten öffnen", "Open in Household expenses"],
    notNow: ["Serve internet per questo.", "Dafür brauchst du Internet.", "This needs internet."],
    // errors
    e_card_number: ["Sembra un numero di carta o un IBAN: per sicurezza qui non si salvano mai. Scrivi solo a parole, per esempio «conto comune».",
      "Das sieht nach einer Kartennummer oder IBAN aus: Die werden hier zur Sicherheit nie gespeichert. Schreib nur Worte, zum Beispiel «Gemeinschaftskonto».",
      "This looks like a card number or an IBAN: for safety they are never saved here. Use words only, for example “joint account”."],
    e_name_missing: ["Scrivi un nome.", "Bitte einen Namen eingeben.", "Write a name."],
    e_amount_missing: ["Scrivi l'importo.", "Bitte den Betrag eingeben.", "Write the amount."],
    e_amount_range: ["Questo importo non va bene.", "Dieser Betrag ist nicht gültig.", "This amount is not valid."],
    e_amount: ["Importo non chiaro. Per esempio: 12,50", "Betrag unklar. Zum Beispiel: 12,50", "The amount is not clear. For example: 12.50"],
    e_date_invalid: ["Data non valida.", "Ungültiges Datum.", "The date is not valid."],
    e_end_before_start: ["La fine è prima dell'inizio.", "Das Ende liegt vor dem Beginn.", "The end is before the start."],
    e_email_invalid: ["L'indirizzo email non è valido.", "Die E-Mail-Adresse ist ungültig.", "The email address is not valid."],
    e_url_invalid: ["Il link deve iniziare con https://", "Der Link muss mit https:// beginnen.", "The link must start with https://"],
    e_currency: ["Scrivi tre lettere, per esempio EUR.", "Bitte drei Buchstaben, zum Beispiel EUR.", "Write three letters, for example EUR."],
    e_text_too_long: ["Un testo è troppo lungo.", "Ein Text ist zu lang.", "A text is too long."],
    e_too_large: ["Il file è troppo grande (al massimo 10 MB).", "Die Datei ist zu groß (höchstens 10 MB).", "The file is too large (10 MB at most)."],
    e_file_type: ["Va bene solo una foto o un PDF.", "Nur Foto oder PDF.", "Only a photo or a PDF."],
    e_not_image: ["Va bene solo una foto o un PDF.", "Nur Foto oder PDF.", "Only a photo or a PDF."],
    e_file_gone: ["Il file non c'è più.", "Die Datei gibt es nicht mehr.", "The file is gone."],
    e_upload_gone: ["Il file è scaduto: scegli di nuovo.", "Die Datei ist abgelaufen: bitte neu wählen.", "The file expired: choose it again."],
    e_not_document: ["Non riesco a leggere un contratto o una bolletta qui. Prova una foto più nitida o compila a mano.",
      "Hier ist kein Vertrag und keine Rechnung lesbar. Versuch ein schärferes Foto oder trage alles selbst ein.",
      "No contract or bill can be read here. Try a sharper photo, or fill in the form yourself."],
    e_read_failed: ["L'AI non ha risposto. Riprova tra poco.", "Die KI hat nicht geantwortet. Versuch es gleich noch einmal.", "The AI did not answer. Try again soon."],
    e_csv_empty: ["Il file è vuoto.", "Die Datei ist leer.", "The file is empty."],
    e_csv_unreadable: ["Non sembra un file CSV.", "Das scheint keine CSV-Datei zu sein.", "This does not look like a CSV file."],
    e_csv_columns: ["Scegli le colonne di data, nome e importo.", "Wähle die Spalten für Datum, Name und Betrag.", "Choose the columns of date, name and amount."],
    e_letter_missing: ["Manca ancora qualcosa nella lettera.", "Im Brief fehlt noch etwas.", "Something is still missing in the letter."],
    e_letter_too_long: ["Il testo non sta in una pagina: accorcialo.", "Der Text passt nicht auf eine Seite: bitte kürzen.", "The text does not fit on one page: make it shorter."],
    e_letter_characters: ["Nel testo ci sono caratteri che non si possono stampare (per esempio emoji).",
      "Im Text sind Zeichen, die nicht gedruckt werden können (zum Beispiel Emojis).",
      "The text has characters that cannot be printed (emoji, for example)."],
    e_letter_empty: ["La lettera è vuota.", "Der Brief ist leer.", "The letter is empty."],
    e_undo_over: ["Non si può più annullare.", "Das geht nicht mehr rückgängig.", "This can no longer be undone."],
    e_frequency: ["Scegli ogni quanto si paga questo importo.", "Bitte wählen, wie oft dieser Betrag bezahlt wird.", "Choose how often this amount is paid."],
    e_too_many: ["Hai raggiunto il numero massimo.", "Die Höchstzahl ist erreicht.", "You reached the maximum number."],
    e_not_found: ["Questa voce non c'è più.", "Diesen Eintrag gibt es nicht mehr.", "This entry is gone."],
    e_module_off: ["«Spese di casa» è spento.", "«Haushaltskosten» ist ausgeschaltet.", "“Household expenses” is off."]
  };
  var FREQUENCIES = ["weekly", "monthly", "bimonthly", "quarterly", "halfyearly", "yearly", "once", "variable"];
  var METHODS = ["registered", "pec", "email", "online", "hand"];
  var KINDS = ["contract", "bill", "letter", "confirmation", "other"];
  var PART = 1400000;
  var MAX_FILE = 10 * 1024 * 1024;

  var host = null;
  var overlay = null;
  var data = null;     // the last "state" from Home Assistant
  var page = null;     // { draw, back, dirty, title }
  var closedTab = false;
  var links = [];      // object URLs to give back
  var turn = 0;        // an answer that arrives after the page changed is not drawn

  function lang() { return ORDER.indexOf(host.lang()) === -1 ? "en" : host.lang(); }
  function w(key, values) {
    var text = (WORDS[key] || [key, key, key])[ORDER.indexOf(lang())];
    Object.keys(values || {}).forEach(function (k) { text = text.replace("{" + k + "}", values[k]); });
    return text;
  }
  function el(tag, attrs, text) { return host.el(tag, attrs, text); }
  function btn(text, action, primary) { return host.button(text, "btn" + (primary ? " btn-primary" : ""), action); }
  function byId(id) { return document.getElementById(id); }
  function call(what, payload) { return host.request({ op: "expenses", "do": what, data: payload || {} }); }
  function guest() { return host.invited(); }
  function mayEdit() { return !guest() || host.level() === "edit"; }

  function errorText(err) {
    var code = err && err.code;
    if (code && WORDS["e_" + code]) return w("e_" + code);
    if (code === "no_ai") return w(guest() ? "noAiGuest" : "noAi");
    return host.errorText(err);
  }

  // ----- numbers and dates -----------------------------------------------------------------------

  // The language of the page with the country of the family: 1.234,50 € in Italy, 1'234.50 in
  // Switzerland.
  function money(value) {
    var currency = (data && data.settings.currency) || "EUR";
    var country = data && data.country;
    var locales = country ? [lang() + "-" + country, lang()] : [lang()];
    try {
      return new Intl.NumberFormat(locales, { style: "currency", currency: currency }).format(value);
    } catch (e) { return Number(value).toFixed(2) + " " + currency; }
  }
  // "1.234,50", "1,234.50", "12,5" and "1234": null when it is not a number.
  function parseAmount(text) {
    var clean = String(text || "").replace(/[\s'’€$£]/g, "");
    if (!/^\d[\d.,]*$/.test(clean)) return null;
    var marks = clean.match(/[.,]/g) || [];
    var last = Math.max(clean.lastIndexOf(","), clean.lastIndexOf("."));
    if (last !== -1) {
      var after = clean.length - last - 1;
      var same = marks.every(function (m) { return m === marks[0]; });
      var thousand = marks.length === 1 ? after === 3 && last <= 3 && clean[0] !== "0" : same;
      clean = thousand ? clean.replace(/[.,]/g, "")
        : clean.slice(0, last).replace(/[.,]/g, "") + "." + clean.slice(last + 1);
    }
    var value = Number(clean);
    return isFinite(value) ? Math.round(value * 100) / 100 : null;
  }
  function amountText(value) {
    if (value === null || value === undefined || value === "") return "";
    var text = Number(value).toFixed(2);
    return lang() === "en" ? text : text.replace(".", ",");
  }
  function day(iso) { return iso ? host.showDate(iso) : ""; }
  function today() { return (data && data.today) || new Date().toISOString().slice(0, 10); }

  // ----- the window --------------------------------------------------------------------------------

  function build() {
    overlay = el("div", { class: "overlay", id: "expenses-overlay" });
    overlay.hidden = true;
    var box = el("section", { class: "dialog notify expenses", role: "dialog", "aria-modal": "true", "aria-labelledby": "expenses-title" });
    var title = el("h2", { id: "expenses-title", tabindex: "-1" });
    box.appendChild(title);
    var body = el("div", { class: "dialog-body" });
    body.appendChild(el("p", { id: "expenses-note", class: "status-note", role: "status" }));
    body.appendChild(el("div", { id: "expenses-body" }));
    body.appendChild(el("p", { id: "expenses-error", class: "error", role: "alert" }));
    box.appendChild(body);
    box.appendChild(el("div", { class: "dialog-foot actions", id: "expenses-foot" }));
    overlay.appendChild(box);
    overlay.addEventListener("click", function (e) { if (e.target === overlay) close(); });
    overlay.addEventListener("input", function (e) {
      if (page && page.form && !e.target.closest("[data-free]")) page.dirty = true;
    });
    // Under the questions ("Eliminare…?"), over the rest.
    document.body.insertBefore(overlay, byId("confirm-overlay"));
    root.FHManual.place(title, "expenses");
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape" || overlay.hidden || !byId("confirm-overlay").hidden) return;
      if (byId("ai-overlay") && !byId("ai-overlay").hidden) return;
      e.preventDefault();
      goBack();
    });
  }

  function clearLinks() {
    links.forEach(function (url) { URL.revokeObjectURL(url); });
    links = [];
  }
  function say(text) {
    byId("expenses-note").textContent = text || "";
    if (text) byId("expenses-note").scrollIntoView({ block: "nearest" });
  }
  function fail(err) {
    say("");
    byId("expenses-error").textContent = err ? errorText(err) : "";
    if (err) byId("expenses-error").scrollIntoView({ block: "nearest" });
  }

  // draw(body, foot) fills the page; back: what "Indietro" does (none: "Chiudi" only).
  function show(options, keepNote) {
    turn += 1;
    page = options;
    page.dirty = false;
    if (!overlay) build();
    overlay.hidden = false;
    overlay.setAttribute("data-page", options.id);
    if (!keepNote) { say(""); }
    fail(null);
    byId("expenses-title").textContent = options.title || w("title");
    var body = byId("expenses-body"), foot = byId("expenses-foot");
    body.textContent = "";
    foot.textContent = "";
    options.draw(body, foot);
    var out = btn(options.back ? w("back") : w("close"), options.back ? goBack : close);
    out.id = options.back ? "expenses-back" : "expenses-close";
    foot.insertBefore(out, foot.firstChild);
    overlay.querySelector(".dialog-body").scrollTop = 0;
    root.FHManual.refresh();
    byId("expenses-title").focus();
  }
  function leaving() {
    if (!page || !page.dirty) return Promise.resolve(true);
    return host.confirm(w("leave"), w("leaveYes"));
  }
  function goBack() {
    leaving().then(function (yes) {
      if (!yes) return;
      if (page.back) page.back(); else shut();
    });
  }
  function shut() {
    turn += 1;
    page = null;
    overlay.hidden = true;
    clearLinks();
    if (host.closed) host.closed();
  }
  function close() { leaving().then(function (yes) { if (yes) shut(); }); }

  function load() {
    return call("state").then(function (found) {
      data = found;
      if (!data.persons) data.persons = host.persons();
      return data;
    });
  }
  // Runs a request with the button off, and shows what went wrong.
  function doing(button, promise) {
    if (button) button.disabled = true;
    fail(null);
    var mine = turn;
    return promise.then(function (result) {
      if (button) button.disabled = false;
      return result;
    }, function (err) {
      if (button) button.disabled = false;
      if (mine === turn) fail(err);
      throw err;
    });
  }
  function quiet() { /* the error is on the page already */ }
  function item(id) { return data.items.filter(function (i) { return i.id === id; })[0] || null; }
  function category(id) {
    return data.categories.filter(function (c) { return c.id === id; })[0] || { id: id, name: "", icon: "📌", color: "#64748B" };
  }
  function person(id) {
    var found = (data.persons || []).filter(function (p) { return p.id === id; })[0];
    return found ? found.name : "";
  }
  function card(title, extra) {
    var box = el("section", { class: "notify-card" + (extra ? " " + extra : "") });
    if (title) box.appendChild(el("h3", {}, title));
    return box;
  }
  function hint(text) { return el("p", { class: "hint" }, text); }

  // ----- the list ------------------------------------------------------------------------------------

  function open() {
    show({ id: "loading", draw: function (body) { body.appendChild(hint(w("loading"))); } });
    var mine = turn;
    return load().then(function () { if (mine === turn) list(); }, function (err) { if (mine === turn) fail(err); });
  }

  function badges(entry) {
    var found = [];
    function put(key, kind, values) { found.push([w(key, values), kind]); }
    if (entry.queued) { put(entry.failed ? "bFailed" : "bQueued", entry.failed ? "bad" : "soft"); return found; }
    if (entry.state === "closed") { put("bClosed", "soft"); return found; }
    if (entry.state === "ended") { put("bEnded", "bad"); return found; }
    if (entry.state === "cancelling") {
      put("bCancelling", "warn");
      if (chaseNow(entry)) put("bAskOffer", "bad");
      if (entry.ends_days !== null && entry.ends_days >= 0) put(entry.ends_days ? "bEnds" : "bEndsToday", "soft", { n: entry.ends_days });
      return found;
    }
    if ((entry.missing || []).length) put("bIncomplete", "warn");
    var contract = entry.contract;
    var choice = contract.renews || contract.notice;
    if (entry.kept) put("bKept", "soft");
    else if (choice && entry.cancel_days !== null && entry.cancel_days <= 90) {
      put(entry.cancel_days ? "bCancel" : "bCancelToday", entry.cancel_days <= 30 ? "bad" : "warn", { n: entry.cancel_days });
    }
    if (!contract.renews && entry.ends_days !== null && entry.ends_days <= 60) {
      put(entry.ends_days ? "bEnds" : "bEndsToday", entry.ends_days <= 7 ? "bad" : "warn", { n: entry.ends_days });
    }
    if (contract.renews) put("bRenews", "soft");
    return found;
  }
  function badgeRow(entry) {
    var row = el("div", { class: "exp-badges" });
    badges(entry).forEach(function (b) { row.appendChild(el("span", { class: "exp-badge " + b[1] }, b[0])); });
    return row;
  }
  function priceText(entry) {
    if (entry.frequency === "variable") return entry.last ? money(entry.last.amount) : w("f_variable");
    if (entry.amount === null) return w("f_" + entry.frequency);
    return money(entry.amount) + " · " + w("f_" + entry.frequency);
  }

  // Something to do soon, or missing.
  function urgent(entry) {
    if (entry.failed || entry.state === "ended" || (entry.missing || []).length) return true;
    if (entry.state === "cancelling") return chaseNow(entry);
    if (entry.queued || entry.state !== "active") return false;
    var contract = entry.contract;
    if ((contract.renews || contract.notice) && !entry.kept && entry.cancel_days !== null && entry.cancel_days <= 30) return true;
    return !contract.renews && entry.ends_days !== null && entry.ends_days <= 30;
  }
  function chaseNow(entry) {
    var info = entry.cancellation || {}, since = info.chased || info.sent;
    return !!since && !info.confirmed && (new Date(today()) - new Date(since)) / 86400000 >= 14;
  }
  function tile(box, label, value) {
    var one = el("div", { class: "exp-tile" });
    one.appendChild(el("span", { class: "hint" }, label));
    one.appendChild(el("strong", {}, value));
    box.appendChild(one);
  }

  function list(keepNote) {
    show({ id: "list", draw: function (body, foot) {
      if (data.totals && !closedTab && data.items.length) {
        var sums = el("div", { class: "exp-tiles", id: "exp-totals" });
        tile(sums, w("tMonth"), money(data.totals.month));
        tile(sums, w("tYear"), money(data.totals.year));
        tile(sums, w("tYearly"), money(data.totals.yearly));
        body.appendChild(sums);
      }
      var tools = el("div", { class: "exp-tools" });
      if (mayEdit()) {
        tools.appendChild(btn(w("add"), function () { form(null); }, true));
        tools.appendChild(btn(w("fromFile"), loadPage, true));
        tools.lastChild.id = "exp-load";
      }
      tools.appendChild(btn(w("summary"), function () { summary(null); }));
      tools.appendChild(btn(w("csv"), csvPage));
      if (guest()) tools.appendChild(btn(w("onPhone"), phonePage));
      else tools.appendChild(btn("⚙ " + w("settings"), function () { settings(list); }));
      body.appendChild(tools);
      body.appendChild(host.segmented([["", w("active")], ["1", w("closed")]], closedTab ? "1" : "", function (v) {
        closedTab = v === "1";
        list();
      }));
      var waiting = loadRows(true);
      if (waiting) body.appendChild(waiting);
      function far(entry) {
        var days = [entry.kept ? null : entry.cancel_days, entry.ends_days].filter(function (d) { return d !== null; });
        return days.length ? Math.min.apply(null, days) : 100000;
      }
      var rows = data.items.filter(function (i) { return (i.state === "closed") === closedTab; });
      rows.sort(function (a, b) { return far(a) - far(b) || a.name.localeCompare(b.name); });
      if (!rows.length) body.appendChild(hint(w(closedTab ? "emptyClosed" : "empty")));
      var first = closedTab ? [] : rows.filter(urgent), rest = rows.filter(function (r) { return first.indexOf(r) === -1; });
      if (first.length) {
        body.appendChild(el("h3", { class: "exp-group", id: "exp-attention" }, "⚠ " + w("attention")));
        body.appendChild(cards(first));
        if (rest.length) body.appendChild(el("h3", { class: "exp-group" }, w("others")));
      }
      body.appendChild(cards(rest));
      var done = loadRows(false);
      if (done) body.appendChild(done);
      foot.textContent = "";
    } }, keepNote);
  }
  function cards(rows) {
    var grid = el("div", { class: "exp-grid" });
    rows.forEach(function (entry) {
      var look = category(entry.category);
      var one = el("button", { type: "button", class: "exp-card", "data-item": entry.id });
      one.style.setProperty("--ev", entry.color || look.color);
      var head = el("span", { class: "exp-head" });
      head.appendChild(el("span", { class: "exp-icon", "aria-hidden": "true" }, entry.icon || look.icon));
      var names = el("span", { class: "exp-names" });
      names.appendChild(el("strong", {}, entry.name));
      names.appendChild(el("span", { class: "hint" }, entry.provider || look.name));
      head.appendChild(names);
      one.appendChild(head);
      one.appendChild(el("span", { class: "exp-price" }, priceText(entry)));
      one.appendChild(badgeRow(entry));
      one.addEventListener("click", function () { if (entry.queued) form(entry); else detail(entry.id); });
      grid.appendChild(one);
    });
    return grid;
  }

  // This phone's own choice: what its notices show.
  function phonePage() {
    show({ id: "phone", title: w("onPhone"), back: list, draw: function (body) {
      var box = card("");
      box.appendChild(host.switchRow(w("details"), !!data.details, function (on) {
        doing(null, call("phone", { details: on })).then(function () { data.details = on; say(w("saved")); }).catch(quiet);
      }));
      box.lastChild.querySelector("input").id = "exp-details";
      box.appendChild(hint(w("detailsHint")));
      body.appendChild(box);
    } });
  }

  // ----- files ------------------------------------------------------------------------------------------

  // A button that opens the phone's own choice: camera, photos or files.
  // several: all the pages of one document at once.
  function filePick(label, onFile, several) {
    var wrap = el("span", { class: "exp-file", "data-free": "1" });
    var input = el("input", { type: "file", accept: "image/*,application/pdf", class: "visually-hidden", tabindex: "-1", "aria-label": label });
    if (several) input.multiple = true;
    input.addEventListener("change", function () {
      var chosen = Array.prototype.slice.call(input.files || []);
      input.value = "";
      if (chosen.length) onFile(several ? chosen : chosen[0]);
    });
    wrap.appendChild(btn(label, function () { input.click(); }));
    wrap.appendChild(input);
    return wrap;
  }

  function base64(blob) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () { var text = String(reader.result); resolve(text.slice(text.indexOf(",") + 1)); };
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });
  }
  function isPdf(file) { return file.type === "application/pdf" || /\.pdf$/i.test(file.name || ""); }

  // Photos are drawn again before they leave (turned right, smaller, without the camera's data).
  // Sent in parts; resolves the id of the file, which Home Assistant keeps in memory until saved.
  function upload(file) {
    var ready = isPdf(file) ? Promise.resolve(file) : root.FHPhoto.prepare(file, MAX_FILE);
    return ready.then(function (blob) {
      if (blob.size > MAX_FILE) { var err = new Error("too_large"); err.code = "too_large"; throw err; }
      if (host.docs) return host.docs.upload(blob, file.name || "");
      function part(from, id) {
        var last = from + PART >= blob.size;
        return base64(blob.slice(from, from + PART)).then(function (text) {
          return call("upload", { id: id, data: text, last: last, name: file.name || "" });
        }).then(function (answer) { return last ? answer.id : part(from + PART, answer.id); });
      }
      return part(0, "");
    });
  }

  // The pages as they leave this device (photos drawn again), one after the other.
  function prepareAll(chosen) {
    var ready = [];
    return chosen.reduce(function (before, file) {
      return before.then(function () { return isPdf(file) ? file : root.FHPhoto.prepare(file, MAX_FILE); }).then(function (blob) {
        if (blob.size > MAX_FILE) { var err = new Error("too_large"); err.code = "too_large"; throw err; }
        ready.push({ blob: blob, name: file.name || "" });
      });
    }, Promise.resolve()).then(function () { return ready; });
  }

  function toBlob(text, mime) {
    var raw = root.atob(text), bytes = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
    return new Blob([bytes], { type: mime });
  }
  function link(blob) { var url = URL.createObjectURL(blob); links.push(url); return url; }
  // The file for the system's own "share", when this device has it.
  function shareable(blob, name) {
    var nav = root.navigator;
    if (!nav.canShare || !nav.share || !root.File) return null;
    var file = new File([blob], name, { type: blob.type });
    return nav.canShare({ files: [file] }) ? file : null;
  }
  function share(blob, name) {
    var file = shareable(blob, name);
    if (!file) { save(blob, name); return Promise.resolve(); }
    return root.navigator.share({ files: [file] }).catch(function (err) { if (!err || err.name !== "AbortError") save(blob, name); });
  }
  // A download; on an iPhone, where an installed page cannot download, "share" keeps the file.
  function give(blob, name) {
    if (root.FHPhoto.platform() === "ios") return share(blob, name);
    save(blob, name);
    return Promise.resolve();
  }
  function save(blob, name) {
    var a = el("a", { href: link(blob), download: name });
    document.body.appendChild(a);
    a.click();
    a.remove();
  }
  function fetchFile(itemId, file) {
    var parts = [];
    function next(n) {
      return call("file_get", { item: itemId, file: file.id, part: n }).then(function (got) {
        parts.push(toBlob(got.data, got.mime));
        return got.last ? new Blob(parts, { type: got.mime }) : next(n + 1);
      });
    }
    return next(0);
  }

  // The AI takes its time: asked again until it answers.
  function job(started) {
    var until = Date.now() + 200000;
    function ask() {
      return new Promise(function (go) { root.setTimeout(go, 1200); }).then(function () {
        return call("job", { id: started.job });
      }).then(function (found) {
        if (found.status === "done") return found.result;
        var err = new Error("read_failed");
        err.code = found.error || "read_failed";
        if (found.status === "failed" || Date.now() > until) throw err;
        return ask();
      });
    }
    return ask();
  }

  function noAi(body) {
    var box = card("", "exp-noai");
    box.appendChild(el("p", {}, w(guest() ? "noAiGuest" : "noAi")));
    if (!guest()) box.appendChild(btn(w("aiGuide"), host.aiGuide));
    body.appendChild(box);
  }

  // ----- contracts and bills that are loaded -------------------------------------------------------

  function uploadAll(chosen) {
    var keys = [];
    return chosen.reduce(function (before, file) {
      return before.then(function () { return upload(file); }).then(function (key) { keys.push(key); });
    }, Promise.resolve()).then(function () { return keys; });
  }

  // "Carica contratto": photos taken one after the other, pictures and PDFs, then all sent together.
  function loadPage() {
    var pages = [];
    show({ id: "load-new", form: true, title: w("fromFile"), back: list, draw: function (body, foot) {
      body.appendChild(el("p", {}, w("loadIntro")));
      var ways = el("div", { class: "exp-tools" }), rows = el("div", { id: "exp-pages" });
      function input(accept, more) {
        var field = el("input", Object.assign({ type: "file", accept: accept, class: "visually-hidden", tabindex: "-1", "data-free": "1" }, more || {}));
        field.addEventListener("change", function () {
          var chosen = Array.prototype.slice.call(field.files || []);
          field.value = "";
          add(chosen);
        });
        body.appendChild(field);
        return field;
      }
      function add(files) { fail(null); pages = pages.concat(files).slice(0, 10); paint(); }
      function way(label, id, act) { var b = btn(label, act); b.id = id; ways.appendChild(b); return b; }
      var camera = input("image/*", { capture: "environment", "aria-label": w("take"), id: "exp-camera" });
      var photos = input("image/*", { multiple: "", "aria-label": w("gallery"), id: "exp-photos" });
      var files = input("application/pdf,.pdf,image/*", { multiple: "", "aria-label": w("pickFile"), id: "exp-files" });
      var take = way(w("take"), "exp-take", function () {
        if (root.FHPhoto.isMobile()) camera.click();
        else root.FHPhoto.webcam(host.photoText, function (blob) { add([new File([blob], "foto.jpg", { type: "image/jpeg" })]); });
      });
      take.hidden = true;
      root.FHPhoto.canTake().then(function (yes) { take.hidden = !yes; });
      way(w("gallery"), "exp-gallery", function () { photos.click(); });
      way(w("pickFile"), "exp-pick", function () { files.click(); });
      body.appendChild(ways);
      body.appendChild(rows);
      body.appendChild(hint(w("pagesHint")));
      if (data.ai) body.appendChild(hint(w("aiPrivacy"))); else noAi(body);
      var go = btn(w("sendPages"), function () { page.dirty = false; readFiles(pages); }, true);
      go.id = "exp-send";
      foot.appendChild(go);
      function paint() {
        rows.textContent = "";
        page.dirty = pages.length > 0;
        go.disabled = !pages.length;
        if (!pages.length) rows.appendChild(hint(w("noPages")));
        pages.forEach(function (file, n) {
          var row = el("div", { class: "exp-row", "data-page-file": String(n) });
          if (isPdf(file)) row.appendChild(el("span", { class: "exp-thumb", "aria-hidden": "true" }, "📄"));
          else {
            // As data: the web app's page shows no picture of any other kind.
            var small = el("img", { class: "exp-thumb", alt: "" });
            base64(file).then(function (text) { small.src = "data:" + (file.type || "image/jpeg") + ";base64," + text; }).catch(quiet);
            row.appendChild(small);
          }
          var text = el("span", { class: "exp-row-text" });
          text.appendChild(el("strong", {}, w("pageN", { n: n + 1 })));
          text.appendChild(el("span", { class: "hint" }, file.name || ""));
          row.appendChild(text);
          row.appendChild(btn(w("remove"), function () { pages = pages.filter(function (p) { return p !== file; }); paint(); }));
          rows.appendChild(row);
        });
      }
      paint();
    } });
  }

  // The pages go to Home Assistant, which has them read. The window may be closed.
  function readFiles(chosen) {
    waitPage(w("sending"));
    var mine = turn;
    if (!data.ai) {
      uploadAll(chosen).then(function (keys) { if (mine === turn) form(null, { noAi: true, attach: keys }); })
        .catch(function (err) { if (mine === turn) { form(null, { noAi: true }); fail(err); } });
      return;
    }
    // From a phone's web app: all in one form, or kept there until the internet is back.
    (host.docs ? prepareAll(chosen).then(host.docs.send)
      : uploadAll(chosen).then(function (keys) { return call("load", { uploads: keys }); })).then(function (started) {
      if (mine !== turn) return;
      if (started.status === "queued") { load().then(function () { if (mine === turn) list(); }).catch(quiet); return; }
      follow(started);
    }).catch(function (err) {
      if (mine !== turn) return;
      list();
      fail(err);
    });
  }
  function waitPage(text) {
    show({ id: "reading", back: list, draw: function (body) {
      body.appendChild(el("p", { class: "exp-wait", role: "status" }, text));
      body.appendChild(hint(w("mayClose")));
      body.appendChild(hint(w("aiPrivacy")));
    } });
  }

  function follow(started) {
    waitPage(w("reading"));
    var mine = turn;
    function look() {
      root.setTimeout(function () {
        if (mine !== turn) return;
        call("load_get", { id: started.id }).then(function (found) {
          if (mine !== turn) return;
          if (found && found.status === "reading") { look(); return; }
          return load().then(function () {
            if (mine !== turn) return;
            if (found.status === "retry") list(); else openLoad(found);
          });
        }).catch(function (err) {
          if (mine !== turn) return;
          list();
          // Recognised as the shift table: it is with the shifts now, and no longer here.
          if (err.code === "not_found") say(w("wasShifts")); else fail(err);
        });
      }, 1500);
    }
    look();
  }

  var LOAD_WORDS = { reading: "lReading", retry: "lRetry", failed: "lFailed", check: "lCheck", ask: "lAsk", saved: "lSaved",
    updated: "lUpdated", bill: "lBill", undone: "lUndone", queued: "lQueued", which: "lWhich" };
  function moment(iso) {
    return new Intl.DateTimeFormat(lang(), { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", hour12: !!host.h12() })
      .format(new Date(iso));
  }
  function loadText(row) {
    var time = row.retry_at ? new Intl.DateTimeFormat(lang(), { hour: "2-digit", minute: "2-digit", hour12: !!host.h12() }).format(new Date(row.retry_at)) : "";
    var text = w(LOAD_WORDS[row.status] || "document", { time: time });
    var more = row.name;
    return text + (more ? ": " + more : "") + (row.paid ? ", " + money(row.paid.amount) : "");
  }
  function reasonText(code) {
    if (WORDS["r_" + code]) return w("r_" + code);
    if (code === "no_ai") return w(guest() ? "noAiGuest" : "noAi");
    return WORDS["e_" + code] ? w("e_" + code) : w("e_read_failed");
  }

  // "Ultimi caricamenti": what waits for somebody above the entries, the rest under them.
  function loadRows(waiting) {
    var rows = (data.loads || []).filter(function (r) { return /^(saved|updated|bill|undone)$/.test(r.status) !== waiting; });
    if (!rows.length) return null;
    var box = card(w("loads"), "exp-loads");
    rows.slice(0, waiting ? 30 : 5).forEach(function (row) {
      var line = el("div", { class: "exp-row", "data-load": row.id, "data-status": row.status });
      var text = el("span", { class: "exp-row-text" });
      text.appendChild(el("strong", {}, loadText(row)));
      text.appendChild(el("span", { class: "hint" }, [moment(row.at), row.who,
        row.status === "failed" ? reasonText(row.reason) : ""].filter(Boolean).join(" · ")));
      line.appendChild(text);
      if (row.item && row.status !== "undone") line.appendChild(btn(w("open"), function () { detail(row.item); }));
      else if (mayEdit() && /^(failed|check|ask|which)$/.test(row.status)) line.appendChild(btn(w("open"), function () { byLoad(row.id); }, true));
      if (row.can_undo && mayEdit()) line.appendChild(btn(w("undo"), function () { undoLoad(row); }));
      if (mayEdit() && /^(reading|retry|queued)$/.test(row.status)) line.appendChild(btn(w("remove"), function (e) { dropLoad(row, e.currentTarget); }));
      box.appendChild(line);
    });
    return box;
  }
  function undoLoad(row) {
    host.confirm(w("askUndo", { name: row.name || w("document") }), w("undo")).then(function (yes) {
      if (!yes) return;
      doing(null, call("load_undo", { id: row.id })).then(function () {
        host.changed();
        return load().then(function () { list(true); say(w("undone")); });
      }).catch(quiet);
    });
  }
  function dropLoad(row, button) {
    doing(button, call("load_drop", { id: row.id })).then(load).then(function () { list(); }).catch(quiet);
  }
  function byLoad(id) {
    doing(null, call("load_get", { id: id })).then(openLoad).catch(quiet);
  }

  // What to do with a load: see what it made, check what was read, answer, or try again.
  function openLoad(found) {
    if (/^(saved|updated|bill)$/.test(found.status) && item(found.item)) {
      detail(found.item, true);
      var made = item(found.item);
      // "Contratto salvato: Internet Telefoni Esempio, 39,95 € · Ogni mese, disdetta entro il 28/02/2027".
      say(loadText(found) + (found.status === "bill" ? "" : ", " + priceText(made)
        + (made.cancel_by && !(made.missing || []).length ? ", " + w("cancelTill", { date: day(made.cancel_by) }) : "")));
      if (found.can_undo) byId("expenses-note").appendChild(btn(w("undo"), function () { undoLoad(found); }));
      return;
    }
    if (found.status === "check" && found.kind !== "bill") {
      form(found.match ? item(found.match) : null, { read: found.proposal, unsure: found.unsure, load: found.id });
      return;
    }
    if (found.status === "check" && found.match) { payment(item(found.match), null, found); return; }
    if (!/^(check|ask|failed|which)$/.test(found.status)) { list(); return; }
    show({ id: "load", title: found.name || w("document"), back: list, draw: function (body, foot) {
      var box = card("");
      body.appendChild(box);
      if (found.status === "failed") {
        box.appendChild(el("p", {}, reasonText(found.reason)));
        box.appendChild(hint(w("fileStays")));
        var row = el("div", { class: "exp-tools" });
        row.appendChild(btn(w("tryAgain"), function (e) {
          doing(e.currentTarget, call("load_retry", { id: found.id })).then(follow).catch(quiet);
        }, true));
        // Still on this phone (never received): it is sent again, or removed.
        if (!found.local) row.appendChild(btn(w("byHand"), function () { form(null, { load: found.id }); }));
        box.appendChild(row);
      } else if (found.status === "which") {
        box.appendChild(el("p", { class: "exp-ask" }, w("lWhich")));
        var kinds = el("div", { class: "exp-tools" });
        [["document", "isDocument"], ["shifts", "isShifts"]].forEach(function (k) {
          kinds.appendChild(btn(w(k[1]), function (e) {
            doing(e.currentTarget, call("load_which", { id: found.id, what: k[0] })).then(function (answer) {
              if (answer.status !== "shifts") { follow(answer); return; }
              return load().then(function () { list(); say(w("wasShifts")); });
            }).catch(quiet);
          }, true));
          kinds.lastChild.setAttribute("data-which", k[0]);
        });
        box.appendChild(kinds);
      } else {
        var bill = found.proposal || {};
        box.appendChild(el("p", {}, w("whichOne", { name: found.name || "?" })));
        if (bill.amount) box.appendChild(el("p", { class: "exp-price" }, money(bill.amount) + (bill.bill_date ? " · " + day(bill.bill_date) : "")));
        var likely = (found.maybe_of || []), picks = el("div", { class: "exp-tools" });
        likely.forEach(function (one) { picks.appendChild(btn(one.name, function (e) { give_(one.id, e.currentTarget); }, true)); });
        var fresh = btn(w("newExpense"), function (e) { give_("new", e.currentTarget); });
        fresh.id = "exp-load-new";
        picks.appendChild(fresh);
        box.appendChild(picks);
        var others = data.items.filter(function (i) {
          return i.state !== "closed" && !likely.some(function (one) { return one.id === i.id; });
        });
        if (others.length) {
          box.appendChild(host.selectInput([["", w("otherOne")]].concat(others.map(function (i) { return [i.id, i.name + (i.provider ? " · " + i.provider : "")]; })),
            "", function (id) { if (id) give_(id, null); }, { id: "exp-load-other", "aria-label": w("otherOne") }));
        }
      }
      function give_(id, button) {
        if (found.status === "ask") {
          doing(button, call("load_assign", { id: found.id, item: id })).then(function (answer) {
            return again(answer.item.id, w("lBill"));
          }).catch(quiet);
        } else if (id === "new") {
          // The entry first, then its first bill, both to be checked.
          form(null, { read: Object.assign({}, found.proposal, { frequency: "variable", amount: null }), then: function (entry) { payment(entry, null, found); } });
        } else payment(item(id), null, found);
      }
      foot.appendChild(btn(w("remove"), function (e) { dropLoad(found, e.currentTarget); }));
    } });
  }

  // ----- the form --------------------------------------------------------------------------------------

  function dateField(label, value, set, id) {
    var input = el("input", { type: "date" });
    if (id) input.id = id;
    input.value = value || "";
    input.addEventListener("input", function () { set(input.value); });
    return host.fieldRow(label, input);
  }
  function textField(label, value, set, attrs) { return host.fieldRow(label, host.textInput(value, set, attrs)); }
  function area(label, value, set, attrs) {
    var input = el("textarea", Object.assign({ rows: "3" }, attrs || {}));
    input.value = value || "";
    input.addEventListener("input", function () { set(input.value); });
    return host.fieldRow(label, input);
  }
  function choice(label, options, value, set, attrs) { return host.fieldRow(label, host.selectInput(options, value, set, attrs)); }
  function lengthField(label, value, set, units, id) {
    var now = value ? { n: value.n, unit: value.unit } : { n: "", unit: units[0] };
    var box = el("div", { class: "exp-length" });
    function tell() {
      var n = Number(now.n);
      set(n > 0 && Math.floor(n) === n ? { n: n, unit: now.unit } : null);
    }
    var number = host.textInput(now.n, function (v) { now.n = v; tell(); }, { inputmode: "numeric", maxlength: "4", "aria-label": label });
    if (id) number.id = id;
    box.appendChild(number);
    box.appendChild(host.selectInput(units.map(function (u) { return [u, w("u_" + u)]; }), now.unit,
      function (v) { now.unit = v; tell(); }, { "aria-label": label }));
    var row = el("div", { class: "exp-field" });
    row.appendChild(el("span", { class: "exp-label" }, label));
    row.appendChild(box);
    return row;
  }
  function peopleField(label, chosen, set, adults) {
    var rows = (data.persons || []).filter(function (p) { return !adults || (p.role || "adult") === "adult"; });
    if (!rows.length) return null;
    var box = el("div", { class: "exp-field" });
    box.appendChild(el("span", { class: "exp-label" }, label));
    var checks = el("div", { class: "share-checks" });
    rows.forEach(function (p) {
      checks.appendChild(host.checkRow(p.name, chosen.indexOf(p.id) !== -1, function (on) {
        chosen = on ? chosen.concat([p.id]) : chosen.filter(function (x) { return x !== p.id; });
        set(chosen);
      }));
    });
    box.appendChild(checks);
    return box;
  }

  function blank() {
    return { name: "", category: "other", provider: "", contract_number: "", customer_number: "", notes: "", color: "", icon: "",
      amount: null, frequency: "monthly", charge_from: "", charge_notice: null, alexa: true, payment_method: "", payers: [], beneficiaries: [],
      notify: [], cancel_address: "", cancel_email: "", cancel_url: "", holder: "", holder_name: "", holder_address: "",
      contract: { start: "", minimum: null, end: "", renews: false, renew_every: null, notice: null } };
  }
  function merge(draft, more) {
    Object.keys(more || {}).forEach(function (key) {
      if (key === "contract") Object.assign(draft.contract, more.contract);
      else if (key in draft) draft[key] = Array.isArray(more[key]) ? more[key].slice() : more[key];
    });
    return draft;
  }

  // entry: what is changed (null: a new one). start: what a new one begins with.
  function form(entry, start, kept) {
    start = start || {};
    var draft = kept || merge(merge(blank(), entry), start.read);
    if (entry) draft.id = entry.id;
    draft.text = draft.text === undefined ? amountText(draft.amount) : draft.text;
    var attach = (start.attach || []).map(function (id) { return { id: id, kind: "contract" }; });
    // A loaded contract whose frequency or renewal is not known: "Scegli…", never a guess.
    var gaps = (entry && entry.missing) || start.unsure || [];
    var open_ = draft.open || (draft.open = { frequency: gaps.indexOf("frequency") !== -1 && !(start.read && draft.frequency),
      renews: gaps.indexOf("renews") !== -1 });
    function redraw() { form(entry, start, draft); page.dirty = true; }
    show({ id: "form", form: true, title: entry ? entry.name : w("newTitle"),
      back: function () { if (entry && !entry.queued) detail(entry.id); else list(); },
      draw: function (body, foot) {
        if (start.noAi) noAi(body);
        if (start.read) body.appendChild(el("p", { class: "exp-check", role: "status" }, w("fromAi")));
        if (!entry && !start.read) {
          var presets = (data.presets || []);
          body.appendChild(choice(w("preset"), [["", w("presetNone")]].concat(presets.map(function (p) {
            return [p.id, p.icon + " " + p.name];
          })), draft.preset || "", function (v) {
            var found = presets.filter(function (p) { return p.id === v; })[0];
            var fresh = merge(blank(), found ? { name: found.name, category: found.category, icon: found.icon,
              frequency: found.frequency, contract: found.contract || {} } : {});
            fresh.preset = v;
            form(entry, start, fresh);
            page.dirty = !!v;
          }, { id: "exp-preset" }));
        }
        var first = card("");
        first.appendChild(textField(w("name"), draft.name, function (v) { draft.name = v; }, { id: "exp-name", maxlength: "80" }));
        first.appendChild(choice(w("category"), data.categories.map(function (c) { return [c.id, c.icon + " " + c.name]; }),
          draft.category, function (v) { draft.category = v; }, { id: "exp-category" }));
        first.appendChild(textField(w("provider"), draft.provider, function (v) { draft.provider = v; }, { id: "exp-provider", maxlength: "80" }));
        first.appendChild(textField(w("contractNumber"), draft.contract_number, function (v) { draft.contract_number = v; }, { id: "exp-contract-number", maxlength: "60" }));
        first.appendChild(textField(w("customerNumber"), draft.customer_number, function (v) { draft.customer_number = v; }, { maxlength: "60" }));
        body.appendChild(first);

        var pay = card(w("hPay"));
        pay.appendChild(choice(w("frequency"), (open_.frequency ? [["", w("choose")]] : []).concat(FREQUENCIES.map(function (f) { return [f, w("f_" + f)]; })),
          open_.frequency ? "" : draft.frequency, function (v) {
            if (!v) return;
            open_.frequency = false;
            draft.frequency = v;
            redraw();
          }, { id: "exp-frequency" }));
        var variable = draft.frequency === "variable";
        if (variable) pay.appendChild(hint(w("variableHint")));
        else pay.appendChild(textField(w("amount") + " (" + data.settings.currency + ")", draft.text, function (v) { draft.text = v; },
          { id: "exp-amount", inputmode: "decimal", maxlength: "16" }));
        pay.appendChild(dateField(variable || draft.frequency === "once" ? w("chargeDue") : w("chargeFrom"), draft.charge_from, function (v) {
          draft.charge_from = v;
          past.hidden = !mayBackfill();
        }, "exp-charge"));
        function mayBackfill() {
          return !entry && !variable && draft.frequency !== "once" && draft.charge_from && draft.charge_from < today();
        }
        var past = host.switchRow(w("backfill"), !!draft.backfill, function (on) { draft.backfill = on; });
        past.hidden = !mayBackfill();
        pay.appendChild(past);
        pay.appendChild(textField(w("method"), draft.payment_method, function (v) { draft.payment_method = v; }, { id: "exp-method", maxlength: "60" }));
        pay.appendChild(hint(w("methodHint")));
        pay.appendChild(choice(w("chargeNotice"), [["", w("cnDefault")], ["0", w("cn0")], ["1", w("cn1")], ["2", w("cnN", { n: 2 })], ["3", w("cnN", { n: 3 })]],
          draft.charge_notice === null ? "" : String(draft.charge_notice), function (v) { draft.charge_notice = v === "" ? null : Number(v); }));
        body.appendChild(pay);

        var contract = draft.contract, terms = card(w("hContract"));
        terms.appendChild(dateField(w("start"), contract.start, function (v) { contract.start = v; }, "exp-start"));
        terms.appendChild(lengthField(w("minimum"), contract.minimum, function (v) { contract.minimum = v; }, ["months", "years", "days"], "exp-minimum"));
        terms.appendChild(dateField(w("end"), contract.end, function (v) { contract.end = v; }, "exp-end"));
        terms.appendChild(hint(w("endHint")));
        if (open_.renews) {
          terms.appendChild(choice(w("renews"), [["", w("choose")], ["1", w("yes")], ["0", w("no")]], "", function (v) {
            open_.renews = v === "";
            contract.renews = v === "1";
            every.hidden = !contract.renews;
          }, { id: "exp-renews" }));
        } else terms.appendChild(host.switchRow(w("renews"), contract.renews, function (on) { contract.renews = on; every.hidden = !on; }));
        var every = lengthField(w("renewEvery"), contract.renew_every, function (v) { contract.renew_every = v; }, ["months", "years", "days"]);
        every.hidden = !contract.renews;
        terms.appendChild(every);
        terms.appendChild(lengthField(w("notice"), contract.notice, function (v) { contract.notice = v; }, ["months", "days", "weeks"], "exp-notice"));
        body.appendChild(terms);

        var people = card(w("hPeople"));
        [["payers", false], ["beneficiaries", false], ["notify", true]].forEach(function (p) {
          if (p[1] && guest()) return;
          var row = peopleField(w(p[0]), draft[p[0]], function (v) { draft[p[0]] = v; }, p[1]);
          if (row) people.appendChild(row);
        });
        people.appendChild(host.switchRow(w("alexaItem"), draft.alexa !== false, function (on) { draft.alexa = on; }));
        people.lastChild.querySelector("input").id = "exp-alexa";
        body.appendChild(people);

        var stop = card(w("hCancel"));
        stop.appendChild(area(w("cancelAddress"), draft.cancel_address, function (v) { draft.cancel_address = v; }, { id: "exp-cancel-address", maxlength: "300" }));
        stop.appendChild(textField(w("cancelEmail"), draft.cancel_email, function (v) { draft.cancel_email = v; }, { id: "exp-cancel-email", inputmode: "email", maxlength: "200" }));
        stop.appendChild(textField(w("cancelUrl"), draft.cancel_url, function (v) { draft.cancel_url = v; }, { inputmode: "url", maxlength: "500", placeholder: "https://" }));
        stop.appendChild(choice(w("holder"), [["", w("holderAuto")]].concat((data.persons || []).map(function (p) { return [p.id, p.name]; })),
          draft.holder, function (v) { draft.holder = v; }));
        stop.appendChild(textField(w("holderName"), draft.holder_name, function (v) { draft.holder_name = v; }, { maxlength: "80" }));
        stop.appendChild(area(w("holderAddress"), draft.holder_address, function (v) { draft.holder_address = v; }, { maxlength: "300" }));
        body.appendChild(stop);

        var more = card("");
        more.appendChild(area(w("notes"), draft.notes, function (v) { draft.notes = v; }, { id: "exp-notes", maxlength: "2000" }));
        more.appendChild(textField(w("icon"), draft.icon, function (v) { draft.icon = v; }, { maxlength: "8" }));
        var color = el("input", { type: "color" });
        color.value = draft.color || category(draft.category).color;
        color.addEventListener("input", function () { draft.color = color.value; });
        more.appendChild(host.fieldRow(w("color"), color));
        body.appendChild(more);

        (start.unsure || []).forEach(function (key) {
          var field = byId("exp-" + key), row = field && field.closest(".exp-field, label");
          if (row) { row.classList.add("exp-unsure"); row.appendChild(el("span", { class: "exp-unsure-note" }, w("unsure"))); }
        });
        foot.appendChild(btn(w("save"), function (e) {
          var amount = variable || !draft.text.trim() ? null : parseAmount(draft.text);
          if (!variable && draft.text.trim() && amount === null) { fail({ code: "amount" }); byId("exp-amount").focus(); return; }
          if (open_.frequency && amount !== null) { fail({ code: "frequency" }); byId("exp-frequency").focus(); return; }
          var raw = Object.assign({}, draft, { amount: amount, attach: attach });
          raw.unanswered = ["frequency", "renews"].filter(function (k) { return open_[k]; });
          if (start.load) raw.load = start.load;
          ["text", "preset", "open"].forEach(function (k) { delete raw[k]; });
          if (entry && entry.queued) { delete raw.id; raw.queued = entry.queued; }
          doing(e.currentTarget, call("item_save", raw)).then(function (answer) {
            page.dirty = false;
            host.changed();
            return load().then(function () {
              if (start.then && answer && answer.item) { start.then(item(answer.item.id)); return; }
              if (answer && answer.item) detail(answer.item.id, true); else list(true);
              say(answer && answer.rise ? riseText(answer.rise) : w("saved"));
            });
          }).catch(quiet);
        }, true));
        foot.lastChild.id = "exp-save";
        if (entry && entry.queued) {
          foot.insertBefore(btn(w("remove"), function () {
            unqueue(entry.queued, function () { return load().then(function () { page.dirty = false; list(); }); });
          }), foot.lastChild);
        }
      } });
  }
  function riseText(rise) {
    return "📈 " + w("rise", { old: money(rise.old), "new": money(rise["new"]), yearly: money(rise.yearly) });
  }

  // ----- an entry -----------------------------------------------------------------------------------------

  function facts(rows) {
    var box = el("dl", { class: "exp-facts" });
    rows.forEach(function (row) {
      if (!row[1]) return;
      box.appendChild(el("dt", {}, row[0]));
      box.appendChild(el("dd", {}, row[1]));
    });
    return box;
  }
  function lengthText(value) { return value ? value.n + " " + w((value.n === 1 ? "one_" : "u_") + value.unit) : ""; }

  // After something was done: read again and draw the entry.
  function again(id, text) {
    host.changed();
    return load().then(function () {
      if (item(id)) detail(id, true); else list(true);
      say(text || "");
    });
  }

  function detail(id, keepNote) {
    var entry = item(id);
    if (!entry) { list(); return; }
    show({ id: "detail", title: (entry.icon || category(entry.category).icon) + " " + entry.name, back: list, draw: function (body, foot) {
      body.appendChild(badgeRow(entry));
      if (entry.question) body.appendChild(questionCard(entry));
      var contract = entry.contract, names = function (ids) { return (ids || []).map(person).filter(Boolean).join(", "); };
      body.appendChild(facts([
        [w("amount"), priceText(entry)],
        [w("yearly"), entry.yearly ? money(entry.yearly) : ""],
        [w("cancelBy"), day(entry.cancel_by)],
        [entry.state === "active" && contract.renews ? w("ends") : w("end"), day(entry.ends)],
        [w("nextCharge"), day(entry.next_charge)],
        [w("lastPaid"), entry.last ? money(entry.last.amount) + " · " + day(entry.last.date) : ""],
        [w("provider"), entry.provider],
        [w("contractNumber"), entry.contract_number],
        [w("customerNumber"), entry.customer_number],
        [w("notice"), lengthText(contract.notice)],
        [w("renewEvery"), contract.renews ? lengthText(contract.renew_every) : ""],
        [w("method"), entry.payment_method],
        [w("payers"), names(entry.payers)],
        [w("beneficiaries"), names(entry.beneficiaries)],
        [w("notes"), entry.notes]
      ]));
      var main = el("div", { class: "exp-tools" });
      if (mayEdit() && entry.state !== "closed") main.appendChild(btn(w("addPayment"), function () { payment(entry, null); }));
      if (mayEdit()) {
        var hasContract = contract.start || contract.end || contract.notice || contract.renews;
        if (entry.state === "active" && (hasContract || entry.provider)) {
          main.appendChild(btn(w("letter"), function () { letter(entry); }, true));
          main.appendChild(btn(w("cancelled"), function () { sent(entry, null, "ordinary"); }));
          if (contract.renews && entry.cancel_by && !entry.kept) {
            main.appendChild(btn(w("renew"), function (e) {
              doing(e.currentTarget, call("renew", { id: id })).then(function () { return again(id, w("saved")); }).catch(quiet);
            }));
          }
        }
        if (data.ai) {
          main.appendChild(btn(w("advice"), function (e) {
            say(w("loading"));
            var mine = turn;
            doing(e.currentTarget, call("advice", { id: id }).then(job)).then(function (found) {
              if (mine !== turn) return;
              say("");
              showAdvice(more, found);
            }).catch(quiet);
          }));
        }
      }
      main.appendChild(btn(w("alternatives"), function (e) {
        doing(e.currentTarget, call("alternatives", { id: id })).then(function (found) { showSites(more, found.sites); }).catch(quiet);
      }));
      body.appendChild(main);
      var more = el("div", {});
      body.appendChild(more);
      if (entry.cancellation) body.appendChild(cancelling(entry));
      body.appendChild(files(entry));
      var past = card(w("history"));
      past.appendChild(hint(w("loading")));
      body.appendChild(past);
      var mine = turn;
      call("history", { item: id }).then(function (found) {
        if (mine !== turn) return;
        past.removeChild(past.lastChild);
        historyRows(past, entry, found.rows);
        if (entry.can_go_back && mayEdit()) {
          past.appendChild(btn(w("goBack"), function (e) {
            doing(e.currentTarget, call("history_back", { id: id })).then(function (r) { return again(id, w("goneBack", { n: r.added })); }).catch(quiet);
          }));
          past.lastChild.id = "exp-go-back";
        }
      }).catch(function (err) { if (mine === turn) past.lastChild.textContent = errorText(err); });
      if (mayEdit()) foot.appendChild(btn(w("edit"), function () { form(entry); }, true));
      if (mayEdit()) foot.appendChild(btn(w("remove"), function () { removeEntry(entry); }));
    } }, keepNote);
  }

  // "Da completare": the exact question, with the likely answers to tap.
  var TO_CANCEL = { start: "start", minimum: "minimum", renews: "renews", notice: "notice" };
  function questionCard(entry) {
    var box = card(w("bIncomplete"), "exp-question");
    var gaps = entry.missing.filter(function (k) { return TO_CANCEL[k]; }).map(function (k) { return "«" + w(k) + "»"; });
    if (gaps.length) box.appendChild(el("p", { class: "exp-no-cancel" }, w("noCancelYet", { what: gaps.join(", ") })));
    box.appendChild(el("p", { class: "exp-ask" }, entry.question.text));
    if (!mayEdit()) return box;
    var row = el("div", { class: "exp-tools" });
    entry.question.options.forEach(function (one) {
      var b = btn(one.label, function (e) {
        doing(e.currentTarget, call("answer", { id: entry.id, field: entry.question.field, value: one.value }))
          .then(function () { return again(entry.id, w("saved")); }).catch(quiet);
      }, true);
      b.setAttribute("data-answer", one.value);
      row.appendChild(b);
    });
    row.appendChild(btn(w("otherAnswer"), function () { form(entry); }));
    box.appendChild(row);
    return box;
  }

  function removeEntry(entry) {
    show({ id: "delete", title: w("remove"), back: function () { detail(entry.id); }, draw: function (body, foot) {
      var also = false;
      body.appendChild(el("p", {}, w("askDelete", { name: entry.name })));
      body.appendChild(host.switchRow(w("alsoPayments"), false, function (on) { also = on; }));
      foot.appendChild(btn(w("remove"), function (e) {
        doing(e.currentTarget, call("item_delete", { id: entry.id, payments: also })).then(function () {
          host.changed();
          return load().then(function () { list(); });
        }).catch(quiet);
      }, true));
    } });
  }

  function showSites(box, sites) {
    box.textContent = "";
    var found = card(w("alternatives"), "exp-sites");
    var row = el("div", { class: "exp-tools" });
    sites.forEach(function (site) {
      row.appendChild(el("a", { class: "btn", href: site.url, target: "_blank", rel: "noopener noreferrer" }, site.name + " ↗"));
    });
    found.appendChild(row);
    found.appendChild(hint(w("altHint")));
    found.appendChild(hint(w("disclaimer")));
    box.appendChild(found);
    found.scrollIntoView({ block: "nearest" });
  }
  function showAdvice(box, found) {
    box.textContent = "";
    var tips = card(w("advice"), "exp-advice");
    if (found.yearly) tips.appendChild(el("p", {}, w("adviceSpend", { amount: money(found.yearly) })));
    var points = el("ul", {});
    found.points.forEach(function (text) { points.appendChild(el("li", {}, text)); });
    tips.appendChild(points);
    tips.appendChild(hint(w("disclaimer")));
    box.appendChild(tips);
    tips.scrollIntoView({ block: "nearest" });
  }

  function cancelling(entry) {
    var info = entry.cancellation, box = card(w("bCancelling"), "exp-cancelling");
    var how = info.method ? " · " + w("m_" + info.method) : "";
    box.appendChild(el("p", {}, w("sentOn", { date: day(info.sent) }) + how + (info.tracking ? " · " + info.tracking : "")));
    if (info.chased) box.appendChild(el("p", {}, w("chasedOn", { date: day(info.chased) })));
    if (info.confirmed) box.appendChild(el("p", {}, "✓ " + w("confirmedOn") + " · " + day(info.confirmed)));
    else if (entry.state === "cancelling") box.appendChild(hint(w("waiting")));
    if (!mayEdit()) return box;
    if (entry.state !== "cancelling") { box.appendChild(btn(w("reopen"), reopen)); return box; }
    function reopen(e) {
      doing(e.currentTarget, call("reopen", { id: entry.id })).then(function () { return again(entry.id, w("saved")); }).catch(quiet);
    }
    var row = el("div", { class: "exp-tools" });
    if (!info.confirmed) {
      row.appendChild(btn(w("gotConfirm"), function () { confirmed(entry); }, true));
      row.appendChild(btn(w("chase"), function () { letter(entry, "chase"); }));
    }
    row.appendChild(btn(w("reopen"), reopen));
    box.appendChild(row);
    return box;
  }

  // A file waiting to go with what is being saved: its button, its name, and the file itself.
  function withFile(label) {
    var box = el("div", { class: "exp-field" }), chosen = { file: null };
    box.appendChild(el("span", { class: "exp-label" }, label));
    var name = el("span", { class: "file-name" });
    box.appendChild(filePick(w("addFile"), function (file) {
      chosen.file = file;
      name.textContent = file.name;
      if (chosen.on) chosen.on();
    }));
    box.appendChild(name);
    chosen.box = box;
    return chosen;
  }

  function confirmed(entry) {
    show({ id: "confirm", form: true, title: w("gotConfirm"), back: function () { detail(entry.id); }, draw: function (body, foot) {
      var end = entry.cancellation.end || "";
      body.appendChild(dateField(w("confirmEnd"), end, function (v) { end = v; }));
      var chosen = withFile(w("confirmFile"));
      body.appendChild(chosen.box);
      foot.appendChild(btn(w("save"), function (e) {
        var ready = chosen.file ? upload(chosen.file) : Promise.resolve("");
        doing(e.currentTarget, ready.then(function (key) {
          return call("confirm", { id: entry.id, end: end, upload: key });
        })).then(function () { return again(entry.id, w("saved")); }).catch(quiet);
      }, true));
    } });
  }

  function files(entry) {
    var box = card(w("files"));
    if (!entry.files.length) box.appendChild(hint(w("noFiles")));
    entry.files.forEach(function (file) {
      var row = el("div", { class: "exp-row" });
      var text = el("span", { class: "exp-row-text" });
      text.appendChild(el("strong", {}, file.name));
      text.appendChild(el("span", { class: "hint" }, w("k_" + file.kind) + " · " + day(file.added)));
      row.appendChild(text);
      row.appendChild(btn(w("open"), function (e) {
        doing(e.currentTarget, fetchFile(entry.id, file)).then(function (blob) { return give(blob, file.name); }).catch(quiet);
      }));
      if (mayEdit()) row.appendChild(btn(w("remove"), function () {
        host.confirm(w("askDeleteFile"), w("remove")).then(function (yes) {
          if (!yes) return;
          doing(null, call("file_delete", { item: entry.id, file: file.id })).then(function () { return again(entry.id); }).catch(quiet);
        });
      }));
      box.appendChild(row);
    });
    if (!mayEdit()) return box;
    var kind = "contract";
    var tools = el("div", { class: "exp-tools" });
    tools.appendChild(host.selectInput(KINDS.map(function (k) { return [k, w("k_" + k)]; }), kind, function (v) { kind = v; }, { "aria-label": w("files") }));
    tools.appendChild(filePick(w("addFile"), function (file) {
      say(w("loading"));
      doing(null, upload(file).then(function (key) { return call("file_add", { item: entry.id, upload: key, kind: kind }); }))
        .then(function () { return again(entry.id, w("saved")); }).catch(quiet);
    }));
    box.appendChild(tools);
    return box;
  }

  function historyRows(box, entry, rows) {
    if (!rows.length) box.appendChild(hint(w("noHistory")));
    rows.slice(0, 60).forEach(function (row) {
      var line = el("div", { class: "exp-row" });
      var text = el("span", { class: "exp-row-text" });
      text.appendChild(el("strong", {}, money(row.amount)));
      text.appendChild(el("span", { class: "hint" }, [day(row.date), row.auto ? w("auto") : "", row.note].filter(Boolean).join(" · ")));
      line.appendChild(text);
      if (mayEdit() && !row.queued) line.appendChild(btn(w("edit"), function () { payment(entry, row); }));
      if (row.queued) {
        line.appendChild(el("span", { class: "exp-badge " + (row.failed ? "bad" : "soft") }, w(row.failed ? "bFailed" : "bQueued")));
        line.appendChild(btn(w("remove"), function () { unqueue(row.queued, function () { again(entry.id); }); }));
      }
      box.appendChild(line);
    });
  }

  // Takes away what is still on this phone and was not sent.
  function unqueue(id, then) { doing(null, call("queue_drop", { id: id })).then(then).catch(quiet); }

  // loaded: a bill that was read and waits to be checked.
  function payment(entry, row, loaded) {
    var bill = loaded && loaded.proposal;
    var draft = bill ? { text: amountText(bill.amount), date: bill.bill_date || today(), note: "" } : { text: row ? amountText(row.amount) : (entry.frequency === "variable" ? "" : amountText(entry.amount)),
      date: row ? row.date : today(), note: row ? row.note : "" };
    show({ id: "payment", form: true, title: entry.name + " · " + w("payTitle"), back: function () { detail(entry.id); }, draw: function (body, foot) {
      var amount = textField(w("amount") + " (" + data.settings.currency + ")", draft.text, function (v) { draft.text = v; }, { id: "exp-pay-amount", inputmode: "decimal", maxlength: "16" });
      var when = dateField(w("date"), draft.date, function (v) { draft.date = v; }, "exp-pay-date");
      body.appendChild(amount);
      body.appendChild(when);
      body.appendChild(textField(w("note"), draft.note, function (v) { draft.note = v; }, { maxlength: "200" }));
      if (bill) body.insertBefore(el("p", { class: "exp-check", role: "status" }, w("fromAi")), amount);
      var chosen = null, key = "";
      function sendFile() {
        if (!chosen || !chosen.file || key) return Promise.resolve(key);
        return upload(chosen.file).then(function (id) { key = id; return id; });
      }
      if (!row && !loaded) {
        chosen = withFile(w("billFile"));
        body.appendChild(chosen.box);
        var read = btn(w("readBill"), function (e) {
          say(w("reading"));
          doing(e.currentTarget, sendFile().then(function (id) { return call("read", { upload: id }); }).then(job)).then(function (found) {
            var got = found.proposal;
            if (got.amount) { draft.text = amountText(got.amount); amount.querySelector("input").value = draft.text; }
            if (got.bill_date) { draft.date = got.bill_date; when.querySelector("input").value = draft.date; }
            say(w("fromAi"));
          }).catch(quiet);
        });
        read.id = "exp-pay-read";
        read.hidden = true;
        chosen.on = function () { key = ""; read.hidden = !data.ai; };
        body.appendChild(read);
      }
      if (row) {
        foot.appendChild(btn(w("remove"), function () {
          host.confirm(w("askDeletePay"), w("remove")).then(function (yes) {
            if (!yes) return;
            doing(null, call("payment_delete", { id: row.id })).then(function () { return again(entry.id); }).catch(quiet);
          });
        }));
      }
      foot.appendChild(btn(w("save"), function (e) {
        var value = parseAmount(draft.text);
        if (value === null) { fail({ code: draft.text.trim() ? "amount" : "amount_missing" }); return; }
        doing(e.currentTarget, sendFile().then(function (id) {
          var raw = { item: entry.id, amount: value, date: draft.date, note: draft.note };
          if (row) raw.id = row.id;
          if (id) raw.upload = id;
          if (loaded) raw.load = loaded.id;
          return call("payment_save", raw);
        })).then(function (answer) {
          return again(entry.id, answer && answer.rise ? riseText(answer.rise) : w("saved"));
        }).catch(quiet);
      }, true));
      foot.lastChild.id = "exp-pay-save";
    } });
  }

  // ----- the letter ------------------------------------------------------------------------------------------

  var LETTER_FIELDS = { price: ["increase_date"], move: ["move_date", "new_address"], death: ["deceased", "death_date"] };

  function letter(entry, chase) {
    var wanted = { id: entry.id, variant: chase ? "chase" : "ordinary", debit: false };
    show({ id: "letter", form: true, title: chase ? w("chaseTitle") : w("letterTitle"), back: function () { detail(entry.id); }, draw: function (body) {
      var options = card("");
      var extra = el("div", {});
      function fields() {
        extra.textContent = "";
        (LETTER_FIELDS[wanted.variant] || []).forEach(function (key) {
          var set = function (v) { wanted[key] = v; };
          var row = /_date$/.test(key) ? dateField(w(key), wanted[key], set, "exp-l-" + key)
            : key === "new_address" ? area(w(key), wanted[key], set, { id: "exp-l-" + key, maxlength: "300" })
              : textField(w(key), wanted[key], set, { id: "exp-l-" + key, maxlength: "80" });
          row.addEventListener("change", compose);
          extra.appendChild(row);
        });
      }
      if (!chase) {
        options.appendChild(choice(w("variant"), ["ordinary", "price", "move", "death"].map(function (v) { return [v, w("v_" + v)]; }), "ordinary",
          function (v) { wanted.variant = v; fields(); compose(); }, { id: "exp-variant" }));
        options.appendChild(extra);
        options.appendChild(host.switchRow(w("debit"), false, function (on) { wanted.debit = on; compose(); }));
      }
      var tongue = host.selectInput([["it", "Italiano"], ["de", "Deutsch"], ["en", "English"]], "", function (v) { wanted.language = v; compose(); }, { id: "exp-l-language" });
      options.appendChild(host.fieldRow(w("language"), tongue));
      body.appendChild(options);
      var sheet = el("div", { class: "exp-sheet", id: "exp-sheet" });
      body.appendChild(sheet);
      var count = 0;
      // The letter is written again by Home Assistant after every choice.
      function compose() {
        var mine = turn, now = ++count;
        call("letter", wanted).then(function (made) {
          if (mine !== turn || now !== count) return;
          fail(null);
          tongue.value = made.language;
          drawLetter(sheet, entry, made, wanted, compose);
          page.dirty = false;
        }).catch(function (err) { if (mine === turn && now === count) fail(err); });
      }
      compose();
    } });
  }

  function drawLetter(box, entry, made, wanted, rewrite) {
    box.textContent = "";
    if (made.missing.length) {
      var gaps = card(w("missing"), "exp-missing");
      var names = el("ul", {});
      made.missing.forEach(function (key) { names.appendChild(el("li", { "data-missing": key }, w("x_" + key) !== "x_" + key ? w("x_" + key) : w(key))); });
      gaps.appendChild(names);
      var fix = el("div", { class: "exp-tools" });
      fix.appendChild(btn(w("fillIn"), function () { form(entry); }));
      if (made.missing.indexOf("address") !== -1 && !guest()) fix.appendChild(btn(w("settings"), function () { settings(function () { letter(entry); }); }));
      gaps.appendChild(fix);
      box.appendChild(gaps);
    }
    var paper = card("", "exp-paper");
    var text = { language: made.language, variant: made.variant };
    function put(key, label, rows) {
      text[key] = made[key];
      var set = function (v) { text[key] = v; };
      var row = rows ? area(label, made[key], set, { id: "exp-l-" + key, rows: String(rows) }) : textField(label, made[key], set, { id: "exp-l-" + key });
      row.addEventListener("change", links);
      paper.appendChild(row);
    }
    put("sender", w("sender"), 3);
    put("recipient", w("recipient"), 3);
    put("place_date", w("placeDate"));
    put("subject", w("subject"));
    put("body", w("body"), 12);
    put("signature", w("signature"));
    paper.appendChild(btn(w("rewrite"), rewrite));
    box.appendChild(paper);

    var ways = card(w("hSend"));
    if (made.sending) ways.appendChild(el("p", { class: "exp-sending" }, made.sending));
    var row = el("div", { class: "exp-tools" });
    var accept = false;
    function pdf(button, use) {
      doing(button, call("letter_pdf", { id: entry.id, variant: made.variant, letter: text, accept: accept })).then(function (file) {
        use(toBlob(file.data, "application/pdf"), file.name);
      }).catch(function (err) {
        if (err.code !== "letter_missing" || byId("exp-anyway")) return;
        var go = btn(w("anyway"), function () { accept = true; go.remove(); fail(null); pdf(button, use); });
        go.id = "exp-anyway";
        row.appendChild(go);
      });
    }
    var get = btn(w("pdf"), function (e) { pdf(e.currentTarget, give); }, true);
    get.id = "exp-pdf";
    row.appendChild(get);
    if (root.FHPhoto.isMobile() && shareable(new Blob(["%PDF-"], { type: "application/pdf" }), "x.pdf")) {
      row.appendChild(btn(w("share"), function (e) { pdf(e.currentTarget, share); }));
    }
    if (!root.FHPhoto.isMobile()) {
      row.appendChild(btn(w("print"), function (e) {
        // The window is opened by the click itself: later the browser would stop it.
        var sheet = root.open("", "_blank");
        pdf(e.currentTarget, function (blob, name) {
          if (sheet && !sheet.closed) sheet.location.href = link(blob); else save(blob, name);
        });
      }));
    }
    var mail = null;
    if (made.email) {
      mail = el("a", { class: "btn", id: "exp-mail", target: "_top" }, w("mail"));
      row.appendChild(mail);
    }
    function links() {
      if (!mail) return;
      call("letter_mail", { id: entry.id, letter: text }).then(function (found) { mail.href = found.url; }).catch(function () { mail.removeAttribute("href"); });
    }
    links();
    if (made.url) row.appendChild(el("a", { class: "btn", id: "exp-online", href: made.url, target: "_blank", rel: "noopener noreferrer" }, w("online") + " ↗"));
    ways.appendChild(row);
    ways.appendChild(hint(w("receipt")));
    ways.appendChild(btn("✓ " + w("markSent"), function () { sent(entry, text, made.variant, made.end); }));
    ways.lastChild.id = "exp-mark";
    ways.appendChild(hint(w("legal")));
    box.appendChild(ways);
  }

  function sent(entry, text, variant, end) {
    var draft = { date: today(), method: entry.cancel_email && !entry.cancel_address ? "email" : "registered", tracking: "", end: end || "" };
    show({ id: "sent", form: true, title: w("markSent"), back: function () { detail(entry.id); }, draw: function (body, foot) {
      if (variant !== "chase") {
        body.appendChild(dateField(w("date"), draft.date, function (v) { draft.date = v; }));
        body.appendChild(choice(w("sentMethod"), METHODS.map(function (m) { return [m, w("m_" + m)]; }), draft.method, function (v) { draft.method = v; }, { id: "exp-sent-method" }));
        body.appendChild(textField(w("tracking"), "", function (v) { draft.tracking = v; }, { id: "exp-tracking", maxlength: "60" }));
        body.appendChild(dateField(w("end"), draft.end, function (v) { draft.end = v; }, "exp-sent-end"));
      } else body.appendChild(el("p", {}, w("chasedOn", { date: day(today()) })));
      body.appendChild(hint(w("receipt")));
      foot.appendChild(btn(w("save"), function (e) {
        var raw = Object.assign({ id: entry.id, variant: variant }, draft);
        if (text) raw.letter = text;
        doing(e.currentTarget, call("sent", raw)).then(function () { return again(entry.id, w("saved")); }).catch(quiet);
      }, true));
      foot.lastChild.id = "exp-sent-save";
    } });
  }

  // ----- the summary -------------------------------------------------------------------------------------------

  function monthName(n, how) { return new Date(2026, n, 15).toLocaleDateString(lang(), { month: how }); }

  function summary(year) {
    show({ id: "summary", title: w("summary"), back: list, draw: function (body) { body.appendChild(hint(w("loading"))); } });
    var mine = turn;
    call("summary", year ? { year: year } : {}).then(function (sums) {
      if (mine !== turn) return;
      var body = byId("expenses-body");
      body.textContent = "";
      body.appendChild(choice(w("year"), sums.years.map(function (y) { return [String(y), String(y)]; }), String(sums.year),
        function (v) { summary(Number(v)); }, { id: "exp-year" }));
      var tiles = el("div", { class: "exp-tiles" });
      if (sums.year === Number(today().slice(0, 4))) tile(tiles, w("month"), money(sums.month));
      tile(tiles, w("total"), money(sums.total));
      tile(tiles, w("average"), money(sums.average));
      var gap = sums.so_far - sums.previous;
      tile(tiles, w("previous"), money(sums.previous) + (sums.previous ? " (" + (gap > 0 ? "+" : "−") + Math.abs(Math.round(gap / sums.previous * 100)) + "%)" : ""));
      tile(tiles, w("subs"), money(sums.subscriptions));
      tile(tiles, w("allYear"), money(sums.all_yearly));
      body.appendChild(tiles);
      if (!sums.total && !sums.previous_total) { body.appendChild(hint(w("nothingYet"))); return; }
      body.appendChild(monthChart(sums));
      if (sums.categories.length) body.appendChild(bars(w("byCategory"), sums.categories.map(function (c) {
        return [c.icon + " " + c.name, c.amount];
      })));
      if (sums.top.length) body.appendChild(bars(w("top"), sums.top.map(function (t) { return [t.name, t.amount]; })));
    }).catch(function (err) { if (mine === turn) { byId("expenses-body").textContent = ""; fail(err); } });
  }

  // One colour: the length says how much, the words beside it say what.
  function bars(title, rows) {
    var box = card(title, "exp-chart");
    var most = Math.max.apply(null, rows.map(function (r) { return r[1]; })) || 1;
    var chart = el("ul", { class: "exp-bars" });
    rows.forEach(function (r) {
      var row = el("li", {});
      row.appendChild(el("span", { class: "exp-bar-name" }, r[0]));
      row.appendChild(el("span", { class: "exp-bar-value" }, money(r[1])));
      var track = el("span", { class: "exp-track", "aria-hidden": "true" });
      var fill = el("span", { class: "exp-fill" });
      fill.style.width = Math.max(1, r[1] / most * 100) + "%";
      track.appendChild(fill);
      row.appendChild(track);
      chart.appendChild(row);
    });
    box.appendChild(chart);
    return box;
  }

  function monthChart(sums) {
    var box = card(w("byMonth"), "exp-chart");
    var legend = el("p", { class: "exp-legend" });
    [["now", sums.year], ["then", sums.year - 1]].forEach(function (l) {
      legend.appendChild(el("span", { class: "exp-key " + l[0], "aria-hidden": "true" }));
      legend.appendChild(el("span", {}, String(l[1])));
    });
    box.appendChild(legend);
    var most = Math.max.apply(null, sums.months.concat(sums.previous_months)) || 1;
    var plot = el("div", { class: "exp-months" });
    var said = el("p", { class: "exp-tip", role: "status" });
    function text(n) {
      return monthName(n, "long") + ": " + money(sums.months[n]) + " · " + (sums.year - 1) + ": " + money(sums.previous_months[n]);
    }
    sums.months.forEach(function (value, n) {
      // A button as wide as the month: pointed at, touched or reached with the keyboard.
      var column = el("button", { type: "button", class: "exp-month", "aria-label": text(n) });
      var pair = el("span", { class: "exp-pair" });
      [["then", sums.previous_months[n]], ["now", value]].forEach(function (bar) {
        var b = el("span", { class: "exp-col " + bar[0] });
        b.style.height = bar[1] ? Math.max(2, bar[1] / most * 100) + "%" : "0";
        pair.appendChild(b);
      });
      column.appendChild(pair);
      column.appendChild(el("span", { class: "exp-month-name", "aria-hidden": "true" }, monthName(n, "narrow")));
      ["pointerenter", "focus", "click"].forEach(function (type) { column.addEventListener(type, function () { said.textContent = text(n); }); });
      plot.appendChild(column);
    });
    box.appendChild(plot);
    said.textContent = text(sums.year === Number(today().slice(0, 4)) ? Number(today().slice(5, 7)) - 1 : 11);
    box.appendChild(said);
    var details = el("details", {});
    details.appendChild(el("summary", {}, w("table")));
    var table = el("table", { class: "exp-table" }), head = el("tr", {});
    ["", String(sums.year), String(sums.year - 1)].forEach(function (h) { head.appendChild(el("th", { scope: "col" }, h)); });
    table.appendChild(head);
    sums.months.forEach(function (value, n) {
      var row = el("tr", {});
      row.appendChild(el("th", { scope: "row" }, monthName(n, "short")));
      row.appendChild(el("td", {}, money(value)));
      row.appendChild(el("td", {}, money(sums.previous_months[n])));
      table.appendChild(row);
    });
    details.appendChild(table);
    box.appendChild(details);
    return box;
  }

  // ----- CSV -------------------------------------------------------------------------------------------------------

  // A bank's file is often in the old Windows encoding.
  function readText(file) {
    return file.arrayBuffer().then(function (buffer) {
      try { return new TextDecoder("utf-8", { fatal: true }).decode(buffer); } catch (e) { return new TextDecoder("windows-1252").decode(buffer); }
    });
  }

  function csvPage() {
    show({ id: "csv", title: w("csvTitle"), back: list, draw: function (body) {
      var out = card(w("csvOut")), row = el("div", { class: "exp-tools" }), now = Number(today().slice(0, 4));
      function add(label, year) {
        row.appendChild(btn(label, function (e) {
          doing(e.currentTarget, call("csv_export", year ? { year: year } : {})).then(function (found) {
            give(new Blob([found.text], { type: "text/csv;charset=utf-8" }), "family-hub-" + (year || today()) + ".csv");
          }).catch(quiet);
        }));
      }
      [now, now - 1].forEach(function (y) { add(String(y), y); });
      add(w("csvAll"), 0);
      out.appendChild(row);
      body.appendChild(out);
      if (!mayEdit()) return;
      var into = card(w("csvIn"));
      into.appendChild(hint(w("csvInHint")));
      var input = el("input", { type: "file", id: "exp-csv-file", accept: ".csv,text/csv,text/plain", class: "visually-hidden", tabindex: "-1", "aria-label": w("csvPick") });
      var shown = el("div", {});
      input.addEventListener("change", function () {
        var file = input.files[0];
        input.value = "";
        if (!file) return;
        if (file.size > 3000000) { fail({ code: "too_large" }); return; }
        doing(null, readText(file).then(function (text) {
          return call("csv_preview", { text: text }).then(function (found) { preview(shown, text, found); });
        })).catch(quiet);
      });
      into.appendChild(btn(w("csvPick"), function () { input.click(); }));
      into.appendChild(input);
      into.appendChild(shown);
      body.appendChild(into);
    } });
  }

  function preview(box, text, found) {
    box.textContent = "";
    box.appendChild(el("p", {}, w("csvRows", { n: found.count })));
    var scroll = el("div", { class: "exp-scroll", tabindex: "0", role: "region", "aria-label": w("table") });
    var table = el("table", { class: "exp-table" }), head = el("tr", {});
    found.columns.forEach(function (c) { head.appendChild(el("th", { scope: "col" }, c)); });
    table.appendChild(head);
    found.rows.slice(0, 6).forEach(function (cells) {
      var row = el("tr", {});
      cells.forEach(function (c) { row.appendChild(el("td", {}, c)); });
      table.appendChild(row);
    });
    scroll.appendChild(table);
    box.appendChild(scroll);
    var mapping = Object.assign({}, found.guess);
    var columns = [["", w("colNone")]].concat(found.columns.map(function (c, n) { return [String(n), c || String(n + 1)]; }));
    [["date", "date"], ["name", "name"], ["amount", "amount"], ["category", "category"], ["note", "note"]].forEach(function (m) {
      box.appendChild(choice(w(m[1]), columns, mapping[m[0]] === undefined ? "" : String(mapping[m[0]]), function (v) {
        if (v === "") delete mapping[m[0]]; else mapping[m[0]] = Number(v);
      }, { id: "exp-csv-" + m[0] }));
    });
    box.appendChild(host.switchRow(w("onlyOut"), !!mapping.only_out, function (on) { mapping.only_out = on; }));
    box.appendChild(host.switchRow(w("monthFirst"), !!mapping.month_first, function (on) { mapping.month_first = on; }));
    var go = btn(w("csvIn"), function (e) {
      doing(e.currentTarget, call("csv_import", { text: text, mapping: mapping })).then(function (done) {
        box.textContent = "";
        box.appendChild(el("p", { class: "exp-check", id: "exp-csv-done" }, w("csvDone", { added: done.added, "double": done["double"], skipped: done.skipped })));
        return load();
      }).catch(quiet);
    }, true);
    go.id = "exp-csv-go";
    box.appendChild(go);
  }

  // ----- settings ---------------------------------------------------------------------------------------------------

  function days(text) {
    return String(text).split(/[^\d]+/).filter(Boolean).map(Number);
  }

  // back: the page to go back to (none: opened from the menu).
  function settings(back) {
    show({ id: "loading", title: w("settings"), draw: function (body) { body.appendChild(hint(w("loading"))); } });
    var mine = turn;
    return load().then(function () { if (mine === turn) settingsPage(back, null); }, function (err) { if (mine === turn) fail(err); });
  }

  function settingsPage(back, kept) {
    var draft = kept || JSON.parse(JSON.stringify(data.settings));
    if (!draft.categories && data.categories) draft.categories = JSON.parse(JSON.stringify(data.categories));
    show({ id: "settings", form: true, title: w("settings"), back: back || null, draw: function (body, foot) {
      var family = card(w("sFamily"));
      family.appendChild(area(w("sAddress"), draft.address, function (v) { draft.address = v; }, { id: "exp-address", maxlength: "300" }));
      family.appendChild(hint(w("sAddressHint")));
      body.appendChild(family);
      var module = card(w("title"));
      var onRow = host.switchRow(w("sOn"), draft.enabled, function (on) { draft.enabled = on; settingsPage(back, draft); page.dirty = true; });
      onRow.querySelector("input").id = "exp-enabled";
      module.appendChild(onRow);
      module.appendChild(hint(w("sOnHint")));
      body.appendChild(module);
      if (draft.enabled) {
        module.appendChild(textField(w("sCurrency"), draft.currency, function (v) { draft.currency = v; }, { id: "exp-currency", maxlength: "3" }));
        module.appendChild(host.switchRow(w("sCharges"), draft.show_charges, function (on) { draft.show_charges = on; }));
        module.appendChild(host.switchRow(w("sSensors"), draft.sensors, function (on) { draft.sensors = on; }));
        module.appendChild(hint(w("sSensorsHint")));
        (data.bad_files || []).forEach(function (name) { module.appendChild(el("p", { class: "error" }, w("sBadFiles") + " family_hub/" + name)); });
        var docs = card(w("fromFile"));
        var autoRow = host.switchRow(w("sAuto"), draft.auto_save !== false, function (on) { draft.auto_save = on; });
        autoRow.querySelector("input").id = "exp-auto-save";
        docs.appendChild(autoRow);
        docs.appendChild(hint(w("sAutoHint")));
        docs.appendChild(secretBox());
        body.appendChild(docs);
        var notices = card(w("sNotices"));
        notices.appendChild(textField(w("sCancel"), draft.cancel_days.join(", "), function (v) { draft.cancel_days = days(v); }, { inputmode: "numeric" }));
        notices.appendChild(textField(w("sEnd"), draft.end_days.join(", "), function (v) { draft.end_days = days(v); }, { inputmode: "numeric" }));
        notices.appendChild(textField(w("sReview"), draft.review_days, function (v) { draft.review_days = days(v)[0] || 0; }, { inputmode: "numeric", maxlength: "3" }));
        notices.appendChild(choice(w("sCharge"), [["0", w("cn0")], ["1", w("cn1")], ["2", w("cnN", { n: 2 })], ["3", w("cnN", { n: 3 })]],
          String(draft.charge_days), function (v) { draft.charge_days = Number(v); }));
        notices.appendChild(el("span", { class: "exp-label" }, w("sChannels")));
        ["phone", "tablet", "alexa"].forEach(function (c) {
          notices.appendChild(host.switchRow(w("ch_" + c), draft.channels.indexOf(c) !== -1, function (on) {
            draft.channels = draft.channels.filter(function (x) { return x !== c; }).concat(on ? [c] : []);
          }));
        });
        notices.appendChild(hint(w("sShared")));
        body.appendChild(notices);
        if (draft.categories) body.appendChild(categoryRows(draft));
      }
      foot.appendChild(btn(w("save"), function (e) {
        var raw = Object.assign({}, draft);
        if (raw.categories) raw.categories = raw.categories.filter(function (c) { return c.name.trim(); });
        doing(e.currentTarget, call("settings", raw)).then(function () {
          page.dirty = false;
          host.moduleChanged(draft.enabled);
          return load().then(function () {
            if (back) { back(); return; }
            settingsPage(null, null);
            say(w("saved"));
          });
        }).catch(quiet);
      }, true));
      foot.lastChild.id = "exp-settings-save";
    } });
  }

  // The address automations send documents to: shown once, never kept in clear.
  function secretBox() {
    var box = el("div", { class: "exp-field" });
    box.appendChild(el("span", { class: "exp-label" }, w("sSecret")));
    box.appendChild(hint(w("sSecretHint")));
    var shown = el("div", {}), row = el("div", { class: "exp-tools" });
    box.appendChild(shown);
    row.appendChild(btn(w(data.secret_address ? "sSecretAgain" : "sSecretNew"), function (e) {
      doing(e.currentTarget, call("token")).then(function (made) {
        data.secret_address = true;
        var full = root.location.origin + made.path;
        shown.textContent = "";
        shown.appendChild(hint(w("sSecretOnce")));
        shown.appendChild(el("div", { class: "photo-secret", id: "exp-secret" }, full));
        shown.appendChild(btn(w("copy"), function () {
          if (root.navigator.clipboard) root.navigator.clipboard.writeText(full).then(function () { say(w("copied")); });
        }));
      }).catch(quiet);
    }));
    row.lastChild.id = "exp-secret-new";
    if (data.secret_address) {
      row.appendChild(btn(w("sSecretRemove"), function (e) {
        var button = e.currentTarget;
        doing(button, call("token", { remove: true })).then(function () { data.secret_address = false; shown.textContent = ""; button.remove(); }).catch(quiet);
      }));
    }
    box.appendChild(row);
    return box;
  }

  function categoryRows(draft) {
    var box = card(w("sCategories"));
    var rows = el("div", {});
    function put(c) {
      var row = el("div", { class: "exp-category" });
      row.appendChild(host.textInput(c.icon, function (v) { c.icon = v; }, { maxlength: "8", class: "exp-emoji", "aria-label": w("icon") }));
      row.appendChild(host.textInput(c.name, function (v) { c.name = v; }, { maxlength: "40", "aria-label": w("name") }));
      var color = el("input", { type: "color", "aria-label": w("color") });
      color.value = c.color;
      color.addEventListener("input", function () { c.color = color.value; });
      row.appendChild(color);
      if (c.id !== "other") {
        var away = btn("×", function () {
          draft.categories = draft.categories.filter(function (x) { return x !== c; });
          row.remove();
          page.dirty = true;
        });
        away.setAttribute("aria-label", w("remove") + " " + c.name);
        row.appendChild(away);
      }
      rows.appendChild(row);
    }
    draft.categories.forEach(put);
    box.appendChild(rows);
    box.appendChild(btn(w("sAddCategory"), function () {
      var c = { name: "", icon: "📌", color: "#64748B" };
      draft.categories.push(c);
      put(c);
      rows.lastChild.children[1].focus();
    }));
    return box;
  }

  // From a notification or the calendar: the entry, or its letter.
  function openAt(id, what) {
    return open().then(function () {
      if (what === "load") { if (mayEdit()) byLoad(id); return; }
      var entry = item(id);
      if (!entry) return;
      if (what === "letter" && mayEdit()) letter(entry, entry.state === "cancelling" ? "chase" : "");
      else detail(id);
    });
  }

  root.FHExpenses = {
    setup: function (given) { host = given; },
    word: w,
    words: function () { return WORDS; },
    open: open,
    openAt: openAt,
    settings: function () { return settings(null); },
    // Something was sent or read again elsewhere: a list on screen is drawn again.
    refresh: function () {
      if (!overlay || overlay.hidden || !page || page.id !== "list") return;
      var mine = turn;
      load().then(function () { if (mine === turn) list(true); }).catch(quiet);
    },
    // A document that was shared to the app: what became of it.
    followLoad: function (id) {
      return open().then(function () { if (data) follow({ id: id }); });
    },
    // The permission is gone: nothing of it stays on the screen.
    drop: function () { data = null; if (overlay && !overlay.hidden) shut(); },
    parseAmount: parseAmount
  };
})(window);

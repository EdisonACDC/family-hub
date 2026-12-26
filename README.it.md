<p align="center">
  <img src="addon/icon.png" width="96" alt="Icona di Family Hub">
</p>

<h1 align="center">Family Hub</h1>

<p align="center">
  <a href="https://github.com/EdisonACDC/family-hub/releases"><img alt="Download" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Ffamily-hub%2Fbadges%2Fdownloads.json&cacheSeconds=3600&label=Download"></a>
  <a href="https://analytics.home-assistant.io/custom_integrations.json"><img alt="Installazioni attive" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Ffamily-hub%2Fbadges%2Finstalls.json&cacheSeconds=3600&label=Installazioni%20attive"></a>
  <br>
  <sub>I download includono anche gli aggiornamenti; le installazioni attive vengono da Home Assistant Analytics (solo chi ha attivato le statistiche).</sub>
</p>

<p align="center">
  <a href="README.md">English</a> · <b>Italiano</b> · <a href="README.de.md">Deutsch</a>
</p>

<p align="center">
  Il calendario di famiglia che Home Assistant non aveva: un colore per ogni persona, promemoria sul
  telefono, su Alexa e sul tablet da parete, giorni dei rifiuti e vacanze scolastiche – configurato in
  pochi minuti, senza YAML.
</p>

<p align="center">
  <a href="https://github.com/EdisonACDC/family-hub/releases/latest"><img src="https://img.shields.io/github/v/release/EdisonACDC/family-hub" alt="Versione"></a>
  <a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS custom"></a>
  <a href="https://ko-fi.com/edisonacdc"><img src="https://img.shields.io/badge/Ko--fi-Support%20on%20Ko--fi-FF5E5B?logo=kofi&logoColor=white" alt="Supporta su Ko-fi"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=EdisonACDC&repository=family-hub&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Apri Home Assistant e l'integrazione Family Hub in HACS"></a>
  &nbsp;
  <a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FEdisonACDC%2Ffamily-hub"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="Apri Home Assistant e aggiungi il repository dell'add-on Family Hub"></a>
</p>

<p align="center">
  <img src="docs/images/demo.gif" width="720" alt="Family Hub sul tablet da parete">
</p>

<p align="center">
  <img src="docs/images/screenshots.png" alt="Schermate di Family Hub: vista settimana, promemoria, ritiri e ripetizioni">
</p>

## Funzioni

- **Vista settimana** sul tablet da parete e sul PC, e **agenda** sul telefono (oggi e domani).
- **Un colore per persona**, eventi di tutto il giorno e a orario, filtri per calendario, e il pulsante **+** per un nuovo evento.
- **Appuntamenti che si ripetono**: ogni giorno, ogni settimana nei giorni scelti, ogni 2 settimane, ogni mese, ogni anno. Finiscono mai, a una data o dopo un numero di volte. Modifica ed eliminazione chiedono: *solo questo*, *questo e i successivi*, oppure *tutti*.
- **Promemoria**: avvisi sul tablet (*Fatto*, *Posticipa*, *Ferma*), notifiche sul telefono con pulsanti, altoparlanti Alexa o sintesi vocale, e riepiloghi del mattino e della sera.
- **Ritiri dei rifiuti**: un promemoria per ogni ritiro, la sera prima e la mattina. I tipi sono riconosciuti dal titolo (Restmüll, Bio, Papier, Gelber Sack, Glas) e i colori si possono cambiare. I ritiri si possono anche inserire a mano: ogni settimana, ogni 2 o 4 settimane, o ogni mese, con date extra e date saltate.
- **Meteo** dall'entità che scegli: in alto, sotto ogni giorno e nei riepiloghi.
- **Turni** per persona, inseriti su più giorni.
- **Liste** della spesa dai to-do di Home Assistant.
- **Ruoli**: l'adulto vede tutto, il bambino vede i propri eventi e avvisi, l'ospite può solo leggere.
- **Spese di casa** (facoltativo): abbonamenti, contratti e assicurazioni, con l'ultimo giorno per disdire
  calcolato da Family Hub, la lettera di disdetta pronta da stampare, lo storico e il riepilogo dell'anno. Solo adulti.
- **Calendari esterni** (ICS): vacanze scolastiche, festività, rifiuti del comune. Sola lettura.

## Installazione

<p align="center">
  <img src="docs/images/setup.gif" width="720" alt="Installazione di Family Hub e guida iniziale">
  <br>
  <sub>Tutta l'installazione e la configurazione, passo per passo: <a href="docs/videos/install-and-setup.mp4"><b>guarda il video (2:30)</b></a>.</sub>
</p>

1. **Installa l'integrazione.** In HACS cerca **Family Hub** e installala, poi riavvia Home Assistant. Se non la trovi ancora, apri **⋮ → Repository personalizzati**, aggiungi `https://github.com/EdisonACDC/family-hub` come **Integrazione** e installa **Family Hub** da lì. Aggiungila poi da **Impostazioni → Dispositivi e servizi → Aggiungi integrazione**.
2. **Installa l'add-on.** Usa il pulsante qui sopra, oppure vai su **Impostazioni → Add-on → Add-on Store → ⋮ → Repository** e incolla `https://github.com/EdisonACDC/family-hub`. Apri **Family Hub UI**, premi **Installa**, poi **Avvia**.
3. **Apri Family Hub** dal menu laterale. La procedura guidata si apre da sola la prima volta: dai un nome alla famiglia, aggiungi le persone, scegli i calendari, e hai finito.

L'add-on richiede che l'integrazione sia già configurata.

> **Attenzione al nome nel Marketplace.** Cercando «Family Hub» compare anche **Family Hub Card**, di un altro autore: non è questo progetto. Scegli **Family Hub** di tipo **Integrazione**, autore **EdisonACDC**.

## Configurazione

Dalla procedura guidata, o più tardi da **Impostazioni → Dispositivi e servizi → Family Hub → Configura**:

- **Famiglia**: nome, lingua, primo giorno della settimana, orario 24 h o 12 h.
- **Persone**: nome, colore, ruolo (adulto, bambino, ospite), utente Home Assistant collegato, telefono e altoparlante per gli avvisi, orari di silenzio.
- **Calendari**: categorie come Famiglia, Scuola, Dottore, Compleanni, o altre.
- **Promemoria**: anticipi, canali, silenzio della famiglia, orari del riepilogo.
- **Fonti**: liste della spesa (to-do), calendari già presenti in Home Assistant, un'entità meteo (`weather.*`).
- **Calendari esterni** (solo adulti): un file ICS da link o da file. Sola lettura, aggiornamento ogni 12 ore.
- **Avvisi**: per ogni persona, telefono ed Echo scelti tra quelli che Home Assistant conosce, canali, volume dell'annuncio, silenzio, prova.

## Inviti per i nonni

Da Family Hub 0.9 chi **non ha un account Home Assistant** (per esempio i nonni) può avere Family Hub sul telefono come app, vedere solo gli impegni che scegli tu, aggiungerne e ricevere le notifiche.

1. Da adulto apri **☰ → Condivisione → Inviti** e crea un invito: nome («Nonna»), persone e calendari visibili (per esempio Sofia: Scuola, Asilo, Dottore), permessi («Solo vedere», «Vedere e aggiungere», «Vedere, aggiungere e modificare i propri»), dove finiscono gli appuntamenti aggiunti («Da approvare», predefinito, oppure «Subito nel calendario»), notifiche sì o no, scadenza dell'invito non usato (7 giorni).
2. Manda il link con **Copia**, **Condividi** o fai inquadrare il **codice QR**. Il link si vede solo in quel momento ed è **personale e monouso**: vale per un solo telefono.
3. Il telefono apre il link: Android/Chrome propone **Installa app**; su iPhone (iOS 16.4+) con **Safari** o **Chrome**: **Condividi** (in Safari nella barra in basso, in Chrome nella barra dell'indirizzo) **→ Aggiungi alla schermata Home**; l'invito si attiva aprendo l'icona sulla schermata Home (nel browser l'invito non viene usato). Se l'icona si apre su «Serve un invito», tocca **Incolla il link dell'invito**.
4. Il telefono resta **in attesa** finché un adulto non lo conferma: arriva una notifica in Home Assistant e sul telefono degli adulti con **Conferma / Rifiuta**, e il telefono compare in **Condivisione → Dispositivi**.
5. In **Dispositivi** puoi rinominare, cambiare i permessi o **Disattivare** un telefono: l'accesso finisce subito. Se cambia telefono, **Nuovo telefono** crea un invito che sostituisce il vecchio, con le stesse scelte. Il **Registro attività** mostra gli ultimi 200 eventi.

Gli appuntamenti aggiunti «da approvare» compaiono in Family Hub con l'avviso **«1 appuntamento da approvare»** (Approva / Modifica / Rifiuta); quelli approvati portano la firma «aggiunto da Nonna».

**Serve un indirizzo esterno.** La web app è servita dall'integrazione (non dall'add-on, perché Ingress richiede il login) all'indirizzo `/api/family_hub/guest/`. Perché funzioni fuori casa, Home Assistant deve avere un **URL esterno**: Home Assistant Cloud (Nabu Casa) oppure il vostro dominio con HTTPS, impostato in **Impostazioni → Sistema → Rete**. Senza, il link funziona solo nella rete di casa e la pagina Condivisione lo dice.

**Sicurezza.** I token degli inviti e dei telefoni sono casuali (256 bit), salvati solo come impronta (SHA-256) e mai scritti nei log; il token dell'invito sta dopo il `#` del link, quindi non arriva nei log del server. Il filtro su persone e calendari è fatto sempre da Home Assistant: un ospite non riceve mai altri appuntamenti, altre persone, entità o configurazione. Limiti di richieste per telefono e per indirizzo, blocco dopo 10 attivazioni sbagliate, token del telefono rinnovato ogni 30 giorni. Chi non crea inviti non ha nessun indirizzo nuovo raggiungibile.

**Notifiche sul telefono dei nonni.** Si attivano con il pulsante **🔔 Attiva le notifiche** nell'app (mai da sole). Arrivano i promemoria degli appuntamenti visibili (stessi minuti prima e stessi orari di silenzio della famiglia), le modifiche e gli annullamenti, e l'esito delle richieste. Su iPhone servono **iOS 16.4 o più recente** e l'app aperta dall'icona sulla schermata Home (aggiunta da Safari o da Chrome).

**Nella web app.** Settimana e prossimi giorni con i colori della famiglia, **+ Aggiungi** (se il permesso lo consente) e, per ogni telefono, i suoi promemoria e i suoi orari di silenzio (vuoti: quelli di famiglia). Gli impegni restano consultabili anche senza rete (copia sul telefono, cancellata quando l'accesso finisce).

**Cosa può usare ogni invitato (da Family Hub 0.10).** In **Condivisione**, nel nuovo invito e in **Modifica permessi**, scegli per ogni invitato un modello (**Nonni**, **Babysitter**, **Familiare**, **Personalizzato**), la modalità (**Semplice**: caratteri grandi e poche voci; **Completa**: lo stesso pannello di Family Hub, con Settimana, Mese, Elenco, filtri per persona, rifiuti e meteo) e ogni funzione, una per una: calendario, aggiungere e modificare appuntamenti, turni, liste (quali, e se può aggiungere e spuntare), promemoria, notifiche, giorni dei rifiuti, meteo, e i **calendari esterni** (scuola, Google, ICS) in sola lettura. Di default è acceso solo il calendario in lettura. Ogni permesso è controllato da Home Assistant: una funzione spenta non risponde, e gli invitati non hanno mai Condivisione, procedura guidata, calendari esterni da configurare o impostazioni. Gli inviti e i telefoni della 0.9 continuano a funzionare e diventano «Nonni (Semplice)» con i permessi che avevano.

**Turni dei nonni.** Se l'invito è per una persona con **«Ha i suoi turni di lavoro»**, nella web app compare **I miei turni**: una plancia del mese come quella di Family Hub (scegli il turno, tocca i giorni, **Salva**) e una rotazione da ripetere. Nel calendario di famiglia i turni si leggono «Nonna · Mattina».

**Funziona anche senza internet.** La web app (Semplice e Completa) si apre anche senza connessione: il telefono mostra l'ultima copia degli appuntamenti (30 giorni indietro, 90 avanti) con l'avviso «Non aggiornato – senza connessione» e l'ora dell'ultimo aggiornamento. **+ Aggiungi** funziona ancora: l'appuntamento resta sul telefono, segnato «In attesa di invio», e parte da solo, una volta sola, appena il telefono torna online (gli adulti ricevono la notifica quando Family Hub lo riceve davvero). Se nel frattempo la famiglia non lo permette più, resta sul telefono come «Non inviato», da correggere, riprovare o cancellare. Modificare o cancellare gli appuntamenti già in Family Hub richiede la connessione. La copia contiene solo ciò che Family Hub ha dato a quel telefono, viene sostituita a ogni aggiornamento e cancellata (insieme alla coda) quando l'accesso termina.

**Privacy.** Un ospite vede solo le persone scelte nel suo invito; gli impegni degli altri non gli arrivano mai, né nell'app né nelle notifiche né nella copia sul telefono. Un appuntamento segnato **Privato** non va mai agli ospiti, anche se riguarda una persona che vedono.

## Turni da foto

*Dalla versione 0.13.0.* Una persona scrive **una sola volta** come compare nella tabella dei turni; da quel momento ogni foto della tabella che arriva a Family Hub viene letta dalla **tua AI** e i suoi turni entrano nel calendario da soli, senza schermata di conferma. Funziona con qualsiasi tabella: mensile o settimanale, persone in righe o in colonne, in qualsiasi lingua.

1. **Aggiungi un'AI a Home Assistant** (una volta): la guida passo passo è in [Turni da foto: aggiungere l'AI](#turni-da-foto-ai). Family Hub usa la sua entità **AI Task**; sono proposte solo quelle che sanno leggere le immagini.
2. In **☰ → Turni → Foto turni** (o, sul telefono di un ospite con i turni, **I miei turni → Foto turni**) scegli l'AI, scrivi **il nome come compare nella tabella** (e le altre grafie) e dai a ogni tipo di turno il suo **codice nella tabella** (F, S, N, «Früh», «6-14»…). Un tipo senza codice vale con il suo **nome**. Maiuscole, spazi, punti, trattini e barre non contano: «M.P», «MP» e «m-p» sono lo stesso codice. **Inserisci in automatico** è attivo di default.
3. **Manda una foto**, nel modo più comodo:
   - **«Condividi» di Android**: con la web app installata, condividi l'immagine da WhatsApp, dalla galleria o dalla fotocamera con **Family Hub**. Senza internet resta sul telefono e parte appena torna la rete.
   - il pulsante **📷 Foto turni** (web app Semplice e Completa, e pannello), con due scelte (vedi la tabella qui sotto).
   - l'**indirizzo segreto** della persona (`/api/family_hub/shifts_photo/<segreto>`, mostrato una volta, rigenerabile o rimovibile): lo può usare qualsiasi app capace di fare un POST di un'immagine. Limite 10 MB, solo immagini.
   - l'azione **`family_hub.import_shifts_from_image`** (persona, file o media source, mese e anno facoltativi), che risponde con i giorni inseriti e i dubbi.

   | Dispositivo | 📸 Scatta foto | 🖼️ Dalla galleria / file | Condividi da WhatsApp |
   |---|---|---|---|
   | Telefono o tablet **Android** | apre la fotocamera posteriore | apre le tue foto | **Condividi → Family Hub**, con la web app installata |
   | **iPhone / iPad** | apre la fotocamera posteriore | apre le tue foto (anche HEIC) | non possibile: iOS non permette «Condividi» verso le web app. **Usa i due pulsanti**: salva l'immagine da WhatsApp, poi **Dalla galleria / file** |
   | **PC / Mac** | apre la webcam (solo in `https` e se c'è una fotocamera; altrimenti il pulsante non compare) | scegli un file, trascinalo sulla finestra o incollalo con Ctrl+V (⌘V) | – |

   Prima di partire dal dispositivo la foto viene ridotta (al massimo 2500 px), raddrizzata e ripulita dei metadati, posizione GPS compresa. Se la fotocamera è bloccata, Family Hub dice come consentirla sul tuo dispositivo.

4. Family Hub inserisce **solo i turni certi, solo nei giorni della foto**, sostituendo quelli che c'erano in quei giorni, e avvisa la persona e gli adulti: «Turni di gennaio inseriti: 22 giorni (2 da controllare)» con **Annulla** (valido 7 giorni, ripristina esattamente i turni di prima). Un giorno incerto, o un codice sconosciuto, **non viene inserito**: una notifica chiede («Il 14/01 c'è "SP": che turno è?») e la risposta insegna il codice. La stessa foto due volte non fa nulla. Una foto che non è una tabella di turni, o senza quella persona, viene ignorata in silenzio. Il pannello conserva lo storico delle importazioni.

   **Se l'AI è occupata** (per esempio «alta richiesta»), Family Hub riprova da solo dopo 1, 5 e 15 minuti; nel frattempo la foto resta solo in memoria. Se non riesce comunque a leggerla, o se l'AI scelta non si può usare (modello non disponibile, chiave non valida, permesso negato), avvisa la persona e gli adulti. Se intanto Home Assistant si riavvia, la foto non c'è più e ti viene chiesto di rimandarla.

**Privacy.** La foto contiene i nomi dei colleghi: va **solo all'AI che hai scelto**, non viene mai salvata su disco né in archivio (nemmeno in caso di errore) e si conserva solo la riga della persona. Nei log non compaiono né nomi né contenuto della foto. Il telefono di un ospite può mandare foto solo per la propria persona e solo con la funzione turni attiva.

### Foto di WhatsApp in automatico (Android, con Automate)

WhatsApp non ha un'interfaccia ufficiale, quindi Family Hub non si collega mai. Su Android l'app gratuita **Automate** (LlamaLab) può mandare ogni nuova immagine all'indirizzo segreto:

1. In Family Hub crea l'**indirizzo segreto** della persona (Turni → Foto turni → Crea indirizzo) e copialo.
2. Installa **Automate** da Google Play e crea un flusso con: **File monitor** (o *Content observe*) sulla cartella delle immagini di WhatsApp (`Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Images`), evento *creato*, poi **HTTP request** con metodo `POST`, il tuo indirizzo e il nuovo file come corpo (tipo `image/jpeg`). I nomi dei blocchi possono cambiare tra le versioni di Automate; l'idea è «nuovo file nella cartella → invialo all'indirizzo». Consenti ad Automate di leggere la cartella quando lo chiede.
3. Avvia il flusso e lascialo libero di funzionare in background.

⚠️ **Ogni** immagine ricevuta su WhatsApp in quella cartella (foto di famiglia, meme, documenti…) viene poi mandata alla tua AI, non solo la tabella dei turni. Family Hub ignora ciò che non è una tabella, ma l'AI la vede comunque. Se non lo vuoi, condividi solo la tabella con **Condividi → Family Hub**.

<a id="turni-da-foto-ai"></a>

## Turni da foto: aggiungere l'AI

Per leggere le foto dei turni serve un'AI in Home Assistant. Si aggiunge **una volta sola**, e con Google la chiave è gratuita. Gli stessi passi, con un pulsante per ognuno e la prova dell'AI, sono nel pannello: **☰ › Turni › Foto turni › Come attivo l'AI in Home Assistant?**

1. **Crea la chiave**: apri <https://aistudio.google.com/apikey> con il tuo account Google, crea una chiave gratuita e copiala.
2. **Aggiungila a Home Assistant**: Impostazioni › Dispositivi e servizi › Aggiungi integrazione › **Google Gemini**, incolla la chiave e premi Invia. Nasce l'entità **Google AI Task** (`ai_task.…`).
3. **Sceglila in Family Hub**: nel pannello, **☰ › Turni › Foto turni**, alla voce **AI che legge le foto**. Se non scegli niente, Family Hub usa quella predefinita di Home Assistant (Impostazioni › Sistema › AI, generazione di dati), se sa leggere le immagini; in quel caso puoi saltare questo passo. Con **Nessuna** le foto non vengono lette.
4. **Sul telefono di chi riceve i turni**: **I miei turni › Foto turni**, scrivi come compari nella tabella e premi **Salva**.

**Da sapere**

- **Va bene anche un'altra AI** che supporta AI Task con allegati: OpenAI, Anthropic, oppure Ollama con un modello che legge le immagini. Family Hub propone solo quelle adatte.
- **Privacy della chiave gratuita**: con il piano gratuito Google può usare i dati, quindi anche la foto con i nomi dei colleghi, per migliorare i suoi servizi. Attivando la fatturazione su AI Studio non li usa per questo, e una foto costa di solito meno di 1 centesimo.
- **«Occupato»**: a volte la chiave gratuita risponde che c'è troppa richiesta. Family Hub riprova da solo.
- **«Il modello non è più disponibile»**: in Google Gemini › **Google AI Task** › Riconfigura, togli **Impostazioni consigliate** e scegli un modello disponibile (per esempio `gemini-3.5-flash-lite`).

## Spese di casa

*Dalla 0.14.0.* Abbonamenti, contratti, assicurazioni e bollette in un posto solo. È **spento** finché un adulto non lo accende in **☰ → Impostazioni** (o nella procedura guidata, in *Famiglia*); chi non lo usa non vede niente.

**Che cosa scrivi.** Nome, categoria (l'elenco si può cambiare), fornitore, importo e frequenza, giorno di addebito, contratto (inizio, durata minima, fine, se si rinnova e di quanto, preavviso), chi paga, chi riceve gli avvisi e gli allegati (foto o PDF). Ci sono modelli pronti per le voci più comuni. Il metodo di pagamento si scrive a parole («conto comune»): **numeri di carta e IBAN sono rifiutati**.

**L'ultimo giorno per disdire** è calcolato dalla fine, dai rinnovi e dal preavviso. Ogni voce mette i suoi giorni nel calendario «Spese» del pannello (ultimo giorno per disdire, scadenza e, se vuoi, addebiti), e questi si spostano o spariscono con la voce. I promemoria arrivano **30 giorni prima, 7 giorni prima e il giorno stesso alle 9:00**, sul telefono di chi riceve gli avvisi della voce e sul suo Echo, rispettando gli orari di silenzio. Alexa e il tablet non dicono mai importi né numeri. Alexa si spegne per una voce o per tutte.

**Carica un contratto.** Con un'AI in Home Assistant ([la stessa delle foto turni](#shift-photos-ai)) premi **📸 Carica contratto** e scegli foto o PDF, anche più pagine insieme: l'AI legge e la voce viene **salvata da sola**. Una notifica lo dice, con **Annulla** (7 giorni). Ciò che non è certo **non viene mai inventato**: la voce dice «Da completare» e ricevi una domanda con le risposte più probabili; finché mancano il preavviso o la fine, nessuna data di disdetta viene mostrata. Lo stesso fornitore con lo stesso numero di contratto aggiorna la voce che c'è; una bolletta entra nello storico della sua voce. Se l'AI è occupata si riprova dopo 1, 5 e 15 minuti, e il file resta. Se preferisci controllare prima, spegni **Salva in automatico i contratti caricati**. Con l'AI su **Nessuna** non viene mai inviato niente.

**Prepara la disdetta.** Una lettera A4 con mittente, fornitore, numero di contratto e data di fine, nella lingua del tuo Paese (Italia: *disdetta / recesso*; Germania: *ordentliche Kündigung*; altrove un testo generico), per disdetta ordinaria, aumento di prezzo, trasloco o decesso. Puoi cambiare il testo, poi scaricare o stampare il PDF, aprirlo come email o aprire la pagina di disdetta online del fornitore. Con **Segna come spedita** la voce passa in «Disdetta in corso»: dopo 14 giorni senza conferma ricevi l'avviso di sollecitare, e alla data di fine la voce si chiude e non conta più. *Modello generico, non è una consulenza legale.*

**Storico e riepilogo.** Gli importi fissi entrano da soli nello storico il giorno dell'addebito. Il riepilogo mostra mese, anno, media mensile, anno prima, grafici per mese e per categoria e le 5 voci più care. Il CSV si esporta, e si importa con un'anteprima (per esempio un estratto conto). Un prezzo che aumenta viene segnalato con la differenza in un anno. Quattro sensori facoltativi (spesa del mese, dell'anno, prossima scadenza, prossima disdetta) sono visibili a **tutti** gli utenti di Home Assistant.

**Cerca alternative** apre i siti di confronto del tuo Paese; Family Hub non consiglia nessuno.

**Sul telefono (web app).** In **Condivisione** ogni telefono ha «Spese di casa»: **Nessuno** (predefinito), **Vedere**, **Vedere e modificare**. Il modello **Familiare adulto** mette l'ultimo. Nonni, babysitter e telefoni dei bambini non possono mai averlo, e Home Assistant lo controlla ogni volta. Le spese si leggono senza internet; nuove voci, pagamenti e documenti aspettano sul telefono e partono da soli, poi il PDF viene cancellato dal telefono. Su Android **Condividi → Family Hub** accetta anche PDF e più file. Le notifiche sulla schermata bloccata non mostrano nomi né importi, se non lo permetti tu. Se il permesso viene tolto, la copia sul telefono viene cancellata.

**Automazioni.** L'indirizzo segreto nelle impostazioni delle spese (`/api/family_hub/expenses_files/<segreto>`) riceve un documento con POST: fino a 10 file, 10 MB l'uno. Chi lo conosce può mandare documenti ma non leggere niente.

**Privacy.** Voci, lettere e allegati restano in Home Assistant (storage dell'integrazione e una cartella privata, tutti e due nel backup). Bambini e invitati non vedono né il menu né i giorni. Nei log non ci sono importi, nomi, indirizzi o numeri. Un documento esce di casa solo verso l'AI che hai scelto.

**Siti e lettere tuoi.** Metti nella cartella di configurazione di Home Assistant un file `family_hub/compare_sites.json` o `family_hub/letters.json` con le sole parti da cambiare; gli originali sono in [`custom_components/family_hub/expenses/data`](custom_components/family_hub/expenses/data).

## Manuale e video

Ogni finestra di Family Hub ha il pulsante **▶ Guarda come si fa**: un breve video delle schermate vere e, sotto, gli stessi passi scritti. Nel menu ☰ la voce **Manuale e video** ha l'elenco completo. I video sono senza voce, uno per lingua: schermate e sottotitoli in italiano, tedesco o inglese, con una famiglia inventata. Il testo è dentro l'app e si legge anche senza internet; i video sono sulle GitHub Pages di questo progetto e si caricano solo quando premi play. Niente cookie, niente tracciamento: GitHub vede solo l'indirizzo IP di chi guarda, non da dove è aperto Family Hub.

1. [Procedura guidata](https://edisonacdc.github.io/family-hub/tutorials/?v=setup&l=it)
2. [Persone, colori e ruoli](https://edisonacdc.github.io/family-hub/tutorials/?v=people&l=it)
3. [Calendari e categorie](https://edisonacdc.github.io/family-hub/tutorials/?v=calendars&l=it)
4. [Nuovo evento, modificare e spostare](https://edisonacdc.github.io/family-hub/tutorials/?v=events&l=it)
5. [Ripetizioni e date scelte](https://edisonacdc.github.io/family-hub/tutorials/?v=repeats&l=it)
6. [Promemoria, notifiche e Alexa](https://edisonacdc.github.io/family-hub/tutorials/?v=reminders&l=it)
7. [Raccolta rifiuti](https://edisonacdc.github.io/family-hub/tutorials/?v=waste&l=it)
8. [Liste: spesa e attività](https://edisonacdc.github.io/family-hub/tutorials/?v=lists&l=it)
9. [Turni: tipi e inserimento](https://edisonacdc.github.io/family-hub/tutorials/?v=shifts&l=it)
10. [Foto turni e AI in Home Assistant](https://edisonacdc.github.io/family-hub/tutorials/?v=shift-photo&l=it)
11. [Spese di casa, contratti e disdette](https://edisonacdc.github.io/family-hub/tutorials/?v=expenses&l=it)
12. [Web app per il telefono](https://edisonacdc.github.io/family-hub/tutorials/?v=phone&l=it)
13. [Uso senza internet](https://edisonacdc.github.io/family-hub/tutorials/?v=offline&l=it)
14. [Calendario esterno e link ICS](https://edisonacdc.github.io/family-hub/tutorials/?v=external&l=it)
15. [Schermo, tema e lingua](https://edisonacdc.github.io/family-hub/tutorials/?v=screen&l=it)

## Domande frequenti

**Mi serve Alexa?** No. Gli altoparlanti sono facoltativi; senza di essi funzionano gli altri canali.

**Mi serve l'app Home Assistant sul telefono?** No. Per le notifiche sul telefono sì; senza, quelle opzioni non compaiono.

**Mi serve lo YAML?** No. Tutto si configura dall'interfaccia.

**Mi serve l'add-on?** Calendari e promemoria funzionano con la sola integrazione. Lo schermo del tablet è l'add-on.

**Dove sono salvati i dati?** Non c'è un database. La configurazione è nelle opzioni dell'integrazione, il contenuto dei calendari esterni nello storage di Home Assistant.

**In quali lingue è disponibile?** Italiano, tedesco e inglese, secondo la lingua di Home Assistant.

## Stato e limiti

- Testato con Home Assistant 2026.10.4 su un'installazione di prova (test automatici) e su un tablet nel browser. Da verificare ancora in una casa reale: scaricare un calendario esterno da un link, i pulsanti delle notifiche sul telefono (evento `mobile_app_notification_action` dell'app Companion) e gli annunci Alexa.
- Le icone del meteo e dei rifiuti sono disegnate per il progetto.
- Le persone e i calendari nei test sono inventati.

## Supporto

Se Family Hub aiuta la tua famiglia, puoi offrirmi un caffè ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

Se ti aiuta in famiglia, metti una ⭐ al repository: aiuta altre famiglie a trovarlo.

## Sviluppo

Integrazione (dalla cartella principale, con un Home Assistant di prova):

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements_test.txt
pytest
ruff check . && ruff format --check .
mypy
```

Add-on (con un Home Assistant finto e il browser Microsoft Edge):

```bash
cd addon
pip install -r requirements.txt pytest playwright
pytest
```

## Licenza

MIT, vedi [LICENSE](LICENSE). Changelog dell'add-on: [addon/CHANGELOG.md](addon/CHANGELOG.md).

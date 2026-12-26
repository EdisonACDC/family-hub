<p align="center">
  <img src="addon/icon.png" width="96" alt="Family Hub icon">
</p>

<h1 align="center">Family Hub</h1>

<p align="center">
  <a href="https://github.com/EdisonACDC/family-hub/releases"><img alt="Downloads" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Ffamily-hub%2Fbadges%2Fdownloads.json&cacheSeconds=3600&label=Downloads"></a>
  <a href="https://analytics.home-assistant.io/custom_integrations.json"><img alt="Active installations" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Ffamily-hub%2Fbadges%2Finstalls.json&cacheSeconds=3600&label=Active%20installations"></a>
  <br>
  <sub>Downloads also include updates; active installations come from Home Assistant Analytics (only people who turned on analytics).</sub>
</p>

<p align="center">
  <b>English</b> · <a href="README.it.md">Italiano</a> · <a href="README.de.md">Deutsch</a>
</p>

<p align="center">
  The family calendar Home Assistant was missing: one colour per person, reminders on phone, Alexa
  and wall tablet, bin days and school holidays – set up in minutes, no YAML.
</p>

<p align="center">
  <a href="https://github.com/EdisonACDC/family-hub/releases/latest"><img src="https://img.shields.io/github/v/release/EdisonACDC/family-hub" alt="Release"></a>
  <a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS custom"></a>
  <a href="https://ko-fi.com/edisonacdc"><img src="https://img.shields.io/badge/Ko--fi-Support%20on%20Ko--fi-FF5E5B?logo=kofi&logoColor=white" alt="Support on Ko-fi"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=EdisonACDC&repository=family-hub&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open your Home Assistant and open the Family Hub integration in HACS"></a>
  &nbsp;
  <a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FEdisonACDC%2Ffamily-hub"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="Open your Home Assistant and add the Family Hub add-on repository"></a>
</p>

<p align="center">
  <img src="docs/images/demo.gif" width="720" alt="Family Hub on a wall tablet">
</p>

<p align="center">
  <img src="docs/images/screenshots.png" alt="Family Hub screenshots: week view, reminders, pickups and repeating events">
</p>

## Features

- **Week view** on the wall tablet and the PC, and an **agenda** on the phone (today and tomorrow).
- **One colour per person**, all-day and timed events, filters per calendar, and a **+** button for new events.
- **Repeating events**: every day, weekly on the days you choose, every 2 weeks, monthly, yearly. They
  end never, on a date, or after a number of times. Editing or deleting asks: *only this*, *this and
  the following*, or *all*.
- **Reminders**: pop-ups on the tablet (*Done*, *Snooze*, *Stop*), phone notifications with buttons,
  Alexa or text-to-speech, and morning and evening summaries.
- **Bin days**: one reminder per pickup, the evening before and in the morning. Types are recognised
  from the event title (Restmüll, Bio, Papier, Gelber Sack, Glas), colours can be changed. Pickups can
  also be made by hand: weekly, every 2 or 4 weeks, or monthly, with extra and skipped dates.
- **Weather** from the entity you choose: at the top, under each day, and in the summaries.
- **Shifts** per person, entered across several days, or **read from a photo of the shift table** by your own AI.
- **Shopping lists** from Home Assistant's to-do lists.
- **Roles**: adults see everything, children see their own events and reminders, guests can only read.
- **Household expenses** (optional): subscriptions, contracts and insurance, with the last day to cancel worked out for you,
  the cancellation letter ready to print, a history and a yearly summary. Adults only.
- **External calendars** (ICS): school holidays, public holidays, bins from your municipality. Read-only.

## Installation

<p align="center">
  <img src="docs/images/setup.gif" width="720" alt="Installing Family Hub and going through the setup guide">
  <br>
  <sub>The whole install and setup, step by step: <a href="docs/videos/install-and-setup.mp4"><b>watch the video (2:30)</b></a>.</sub>
</p>

1. **Install the integration.** In HACS, search for **Family Hub** and install it, then restart Home
   Assistant. If you can't find it yet, open **⋮ → Custom repositories**, add
   `https://github.com/EdisonACDC/family-hub` as an **Integration**, and install **Family Hub** from
   there. Then add it under **Settings → Devices & services → Add integration**.
2. **Install the add-on.** Use the button above, or go to **Settings → Add-ons → Add-on Store → ⋮ →
   Repositories** and paste `https://github.com/EdisonACDC/family-hub`. Open **Family Hub UI**, press
   **Install**, then **Start**.
3. **Open Family Hub** from the side menu. The setup guide opens by itself the first time: name the
   family, add the people, choose the calendars, and you are done.

The add-on needs the integration to be set up first.

> **Mind the name in the Marketplace.** Searching for “Family Hub” also shows **Family Hub Card**, by another author: it is not this project. Choose **Family Hub** of type **Integration**, by **EdisonACDC**.

## Configuration

Everything is set from the guide, or later from **Settings → Devices & services → Family Hub → Configure**:

- **Family**: name, language, first day of the week, 24 h or 12 h clock.
- **People**: name, colour, role (adult, child, guest), linked Home Assistant user, phone and speaker for
  alerts, quiet hours.
- **Calendars**: categories such as Family, School, Doctor, Birthdays, or your own.
- **Reminders**: how early, which channels, family quiet time, summary times.
- **Sources**: to-do lists, calendars already in Home Assistant, one weather entity (`weather.*`).
- **External calendars** (adults only): an ICS file from a link or a file. Refreshed every 12 hours.
- **Alerts**: per person, the phone and Echo speaker chosen from those Home Assistant knows, channels,
  announcement volume, quiet time, and a test.

## Invites for the grandparents

From Family Hub 0.9, people **without a Home Assistant account** (the grandparents, for example) can have Family Hub on their phone as an app, see only the appointments you choose, add their own and get notifications.

1. As an adult, open **☰ → Sharing → Invites** and create an invite: a name (“Grandma”), the persons and calendars it shows (for example Sofia: School, Nursery, Doctor), permissions (“View only”, “View and add”, “View, add and change their own”), where added appointments go (“Need approval”, the default, or “Straight into the calendar”), notifications on or off, and when an unused invite expires (7 days).
2. Send the link with **Copy**, **Share** or let them scan the **QR code**. The link is shown only then and is **personal and single-use**: it works for one phone.
3. The phone opens the link: Android/Chrome offers **Install app**; on iPhone (iOS 16.4+) with **Safari** or **Chrome**: **Share** (in Safari in the bottom bar, in Chrome in the address bar) **→ Add to Home Screen**; the invite is used by opening the icon on the Home Screen (the browser never uses it). If the icon opens on “An invite is needed”, tap **Paste the invite link**.
4. The phone **waits** until an adult confirms it: Home Assistant and the adults' phones get a notification with **Confirm / Reject**, and the phone appears under **Sharing → Devices**.
5. Under **Devices** you can rename a phone, change its permissions or **Turn off** its access, at once. If they change phone, **New phone** makes an invite that replaces the old one, with the same choices. The **Activity log** keeps the last 200 events.

Appointments that need approval show in Family Hub as **“1 appointment to approve”** (Approve / Change / Reject); approved ones are signed “added by Grandma”.

**An external address is needed.** The web app is served by the integration (not by the add-on, because Ingress needs a login) at `/api/family_hub/guest/`. To work away from home, Home Assistant needs an **external URL**: Home Assistant Cloud (Nabu Casa) or your own domain with HTTPS, set under **Settings → System → Network**. Without one the link works only on the home network, and the Sharing page says so.

**Security.** Invite and phone tokens are random (256 bits), kept only as a hash (SHA-256) and never logged; the invite token sits after the `#` of the link, so it never reaches the server's logs. The filter on persons and calendars always runs in Home Assistant: a guest never receives other appointments, other persons, entities or configuration. Requests are limited per phone and per address, an address is blocked after 10 wrong activations, and the phone token is renewed every 30 days. A family that makes no invite has no new reachable address.

**Notifications on the grandparents' phone.** They are turned on with the **🔔 Turn on notifications** button in the app (never by themselves): reminders of the appointments they see (same minutes before and same quiet hours as the family), changes and cancellations, and the outcome of their requests. iPhone needs **iOS 16.4 or later**, with the app opened from its Home Screen icon (added from Safari or Chrome).

**In the web app.** The week and the next days in the family's colours, **+ Add** (when the permission allows it) and, for each phone, its own reminders and quiet hours (empty: the family's). Appointments stay readable without a network (a copy on the phone, wiped when access ends).

**What each guest may use (from Family Hub 0.10).** In **Sharing**, in the new invite and in **Change permissions**, choose for each guest a template (**Grandparents**, **Babysitter**, **Relative**, **Custom**), the mode (**Simple**: big letters and few items; **Full**: the same Family Hub panel, with Week, Month, List, person filters, rubbish and weather) and each function, one by one: calendar, adding and changing appointments, shifts, lists (which ones, and whether they may add and tick), reminders, notifications, rubbish days, weather, and the **external calendars** (school, Google, ICS), read only. By default only the calendar is on, read only. Home Assistant checks every permission: a function that is off does not answer, and guests never get Sharing, the guide, the external calendars' page or settings. Invites and phones of 0.9 keep working and become “Grandparents (Simple)” with the permissions they had.

**The grandparents' shifts.** When the invite is for a person with **“Has their own work shifts”**, the web app shows **My shifts**: a month board like Family Hub's (choose the shift, tap the days, **Save**) and a rotation to repeat. In the family calendar the shifts read “Grandma · Morning”.

**Works without internet.** The web app (Simple and Full) opens even with no connection: the phone shows its last copy of the appointments (30 days back, 90 ahead) with the note “Not up to date – no connection” and the time of the last update. **+ Add** still works: the appointment is kept on the phone, marked “Waiting to send”, and is sent by itself, once only, as soon as the phone is online again (the adults are notified when Family Hub really receives it). If the family no longer allows it, it stays on the phone as “Not sent”, to correct, retry or delete. Changing or deleting appointments already in Family Hub needs a connection. The copy only holds what Family Hub gave that phone, is replaced at every update, and is wiped (with the queue) when access ends.

**Privacy.** A guest sees only the persons chosen in their invite; other people's appointments never reach them, not in the app, not in notifications, not in the copy on the phone. An appointment marked **Private** never goes to guests, even when it involves a person they see.

## Shifts from a photo

*Since 0.13.0.* A person writes **once** how she appears in the shift table; from then on every photo of the table that reaches Family Hub is read by **your own AI** and her shifts go into the calendar by themselves, with no confirmation screen. It works for any table: monthly or weekly, persons in rows or in columns, in any language.

1. **Add an AI to Home Assistant** (once): the step-by-step guide is in [Shifts from a photo: add the AI](#shift-photos-ai). Family Hub uses its **AI Task** entity; only entities that can read pictures are offered.
2. In **☰ → Shifts → Shift photo** (or, on the phone of a guest with shifts, **My shifts → Shift photo**) choose the AI, write **the name as it appears in the table** (and other spellings), and give each shift type its **code in the table** (F, S, N, “Früh”, “6-14”…). A type without a code goes by its **name**. Capital letters, spaces, dots, dashes and slashes do not matter: “M.P”, “MP” and “m-p” are the same code. **Add them automatically** is on by default.
3. **Send a photo**, whichever way is easiest:
   - **Android “Share”**: with the web app installed, share the picture from WhatsApp, the gallery or the camera to **Family Hub**. Without internet it waits on the phone and is sent when it is back.
   - the **📷 Shift photo** button (web app, Simple and Full, and the panel), with two choices (see the table below).
   - the **secret address** of the person (`/api/family_hub/shifts_photo/<secret>`, shown once, renewable or removable): any app that can POST a picture can use it. Limit 10 MB, images only.
   - the action **`family_hub.import_shifts_from_image`** (person, file or media source, optional month and year), which answers with the days inserted and the doubts.

   | Device | 📸 Take a photo | 🖼️ From gallery / file | Share from WhatsApp |
   |---|---|---|---|
   | **Android** phone or tablet | opens the back camera | opens your photos | **Share → Family Hub**, with the web app installed |
   | **iPhone / iPad** | opens the back camera | opens your photos (HEIC too) | not possible: iOS does not let web apps receive “Share”. **Use the two buttons**: save the picture from WhatsApp, then **From gallery / file** |
   | **PC / Mac** | opens the webcam (only over `https` and with a camera; otherwise the button is not shown) | choose a file, drop it on the window, or paste it with Ctrl+V (⌘V) | – |

   Before it leaves the device the photo is made smaller (2500 px at most), turned the right way and cleaned of its metadata, GPS position included. If the camera is blocked, Family Hub says how to allow it on your device.

4. Family Hub puts **only the certain shifts, only on the days in the photo**, replacing what was there for those days, and notifies the person and the adults: “Shifts for January added: 22 days (2 to check)” with **Undo** (valid for 7 days, it restores exactly the previous shifts). A day that is unclear, or a code it does not know, is **not inserted**: a notification asks (“On 14/01 it says SP: which shift is that?”) and the answer teaches the code. The same photo twice does nothing. A photo that is not a shift table, or without that person, is silently ignored. The panel keeps the history of the imports.

   **If the AI is busy** (for example “high demand”), Family Hub tries again by itself after 1, 5 and 15 minutes; meanwhile the photo stays only in memory. If it still cannot read it, or the chosen AI cannot be used (model not available, key not valid, access denied), the person and the adults are told. If Home Assistant restarts meanwhile, the photo is gone and you are asked to send it again.

**Privacy.** The photo shows colleagues' names: it goes **only to the AI you chose**, is never saved on disk or in storage (not even on an error), and only the person's own row is kept. Names and photo contents never appear in the logs. A guest's phone can send photos only for its own person and only with the shifts function on.

### Send WhatsApp photos automatically (Android, with Automate)

WhatsApp has no official interface, so Family Hub never connects to it. On Android the free **Automate** app (LlamaLab) can send each new picture to the secret address:

1. In Family Hub create the person's **secret address** (Shifts → Shift photo → Create address) and copy it.
2. Install **Automate** from Google Play and create a flow with: **File monitor** (or *Content observe*) on the WhatsApp images folder (`Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Images`), event *created*, then **HTTP request** with method `POST`, your address, and the new file as the request body (content type `image/jpeg`). Block names can change between versions of Automate; the idea is “new file in the folder → send it to the address”. Allow Automate to read the folder when it asks.
3. Start the flow and keep it allowed to run in the background.

⚠️ **Every** picture received on WhatsApp in that folder (family photos, memes, documents…) is then sent to your AI, not only the shift table. Family Hub ignores what is not a table, but the AI still sees it. If you don't want that, share only the shift table with **Share → Family Hub** instead.

<a id="shift-photos-ai"></a>

## Shifts from a photo: add the AI

Reading the photos of the shifts needs an AI in Home Assistant. You add it **only once**, and with Google the key is free. The same steps, with a button for each and a trial of the AI, are in the panel: **☰ › Shifts › Shift photo › How do I turn on the AI in Home Assistant?**

1. **Create the key**: open <https://aistudio.google.com/apikey> with your Google account, create a free key and copy it.
2. **Add it to Home Assistant**: Settings › Devices & services › Add integration › **Google Gemini**, paste the key and press Submit. This creates the **Google AI Task** entity (`ai_task.…`).
3. **Choose it in Family Hub**: in the panel, **☰ › Shifts › Shift photo**, under **AI that reads the photos**. If you choose nothing, Family Hub uses Home Assistant's default one (Settings › System › AI, **Data generation tasks**), if it can read pictures; in that case you can skip this step. With **None** the photos are not read.
4. **On the phone of the person who gets the shifts**: **My shifts › Shift photo**, write how you appear in the table and press **Save**.

**Good to know**

- **Another AI works too** if it supports AI Task with attachments: OpenAI, Anthropic, or Ollama with a model that reads pictures. Family Hub offers only the suitable ones.
- **Privacy of the free key**: on the free plan Google may use the data, so also the photo with your colleagues' names, to improve its services. With billing turned on in AI Studio it does not use them for this, and a photo usually costs less than 1 cent.
- **"Busy"**: at times the free key answers that demand is too high. Family Hub tries again by itself.
- **"The model is no longer available"**: in Google Gemini › **Google AI Task** › Reconfigure, turn off **Recommended model settings** and choose an available model (for example `gemini-3.5-flash-lite`).

## Household expenses

*Since 0.14.0.* Subscriptions, contracts, insurance and bills in one place. It is **off** until an adult turns it on in **☰ → Settings** (or in the guide, under *Family*); whoever does not use it sees nothing.

**What you write.** Name, category (you can change the list), provider, amount and how often, the payment day, the contract (start, minimum length, end, whether it renews and for how long, the notice), who pays, who gets the notices, and files (photos or PDF). There are ready-made entries for the most common ones. The payment method is in words (“joint account”): **card numbers and IBANs are refused**.

**The last day to cancel** is worked out from the end, the renewals and the notice. Every entry puts its days in the calendar *Expenses* of the panel (last day to cancel, end of the contract, payments if you want), and they move or go away with the entry. Reminders arrive **30 days before, 7 days before and on the day at 9:00**, on the phone of whoever gets the entry's notices and on their Echo, within the quiet hours. Alexa and the tablet never say amounts or numbers. Alexa can be turned off for one entry or for all.

**Load a contract.** With an AI in Home Assistant ([the same as for the shift photos](#shift-photos-ai)) press **📸 Upload contract** and choose photos or a PDF, several pages together: the AI reads it and the entry is **saved by itself**. A notification says so, with **Undo** (7 days). What is not certain is **never made up**: the entry says “To be completed” and you get a question with the likely answers; until the notice or the end is known, no date to cancel is shown. The same provider and contract number updates the entry you have; a bill goes into the history of its entry. If the AI is busy it is tried again after 1, 5 and 15 minutes, and the file is kept. If you prefer to check first, turn off **Save uploaded contracts automatically**. With the AI on **None** nothing is ever sent.

**Prepare the cancellation.** An A4 letter with the sender, the provider, the contract number and the end date, in the language of your country (Germany: *ordentliche Kündigung*; Italy: *disdetta / recesso*; elsewhere a general text), for an ordinary cancellation, a price increase, a move or a death. You can change the text, then download or print the PDF, open it as an e-mail, or open the provider's online cancellation page. After **Mark as sent** the entry is “being cancelled”: after 14 days without a confirmation you are reminded to chase it, and on the end date it is closed and no longer counted. *General template, not legal advice.*

**History and summary.** Fixed amounts enter the history by themselves on the payment day. The summary shows the month, the year, the monthly average, the year before, charts by month and category and the 5 dearest entries. CSV can be exported, and imported with a preview (a bank statement, for example). A price that goes up is notified with the difference in a year. Four optional sensors (spent this month, this year, next end, next cancellation) are visible to **every** user of Home Assistant.

**Find alternatives** opens the comparison sites of your country, with no recommendation by Family Hub.

**On the phone (web app).** In **Sharing** each phone has “Household expenses”: **Nothing** (default), **See**, **See and change**. The template **Adult of the family** sets the last one. Grandparents, babysitters and the phones of children can never have it, and Home Assistant checks it every time. The expenses can be read without internet; new entries, payments and documents wait on the phone and are sent by themselves, and the PDF is then deleted from the phone. On Android, **Share → Family Hub** also takes PDFs and several files. Notifications on the locked screen show no names or amounts unless you allow it. If the permission is taken away, the copy on the phone is deleted.

**Automations.** The secret address in the expenses' settings (`/api/family_hub/expenses_files/<secret>`) takes a document with POST: up to 10 files, 10 MB each. Whoever knows it can send documents but not read anything.

**Privacy.** Entries, letters and files stay in Home Assistant (integration storage and a private folder, both in the backup). Children and invited people see neither the menu nor the days. Logs hold no amounts, names, addresses or numbers. A document leaves the house only for the AI you chose.

**Your own sites and letters.** Put a file `family_hub/compare_sites.json` or `family_hub/letters.json` in the configuration folder of Home Assistant with only what you want to change; the originals are in [`custom_components/family_hub/expenses/data`](custom_components/family_hub/expenses/data).

## Manual and videos

Every window of Family Hub has a button **▶ See how it works**: a short video of the real screens and, below it, the same steps in writing. The menu ☰ has the whole list under **Manual and videos**. The videos have no voice, and there is one for each language: screens and subtitles in English, German or Italian, with an invented family. The text is part of the app and works without internet; the videos are on this project's GitHub Pages and load only when you press play. No cookies, no tracking: GitHub only sees the viewer's IP address, not where Family Hub is opened from.

1. [Guided setup](https://edisonacdc.github.io/family-hub/tutorials/?v=setup&l=en)
2. [People, colours and roles](https://edisonacdc.github.io/family-hub/tutorials/?v=people&l=en)
3. [Calendars and categories](https://edisonacdc.github.io/family-hub/tutorials/?v=calendars&l=en)
4. [New event, changing and moving](https://edisonacdc.github.io/family-hub/tutorials/?v=events&l=en)
5. [Repeats and chosen dates](https://edisonacdc.github.io/family-hub/tutorials/?v=repeats&l=en)
6. [Reminders, notifications and Alexa](https://edisonacdc.github.io/family-hub/tutorials/?v=reminders&l=en)
7. [Rubbish collection](https://edisonacdc.github.io/family-hub/tutorials/?v=waste&l=en)
8. [Lists: shopping and to-dos](https://edisonacdc.github.io/family-hub/tutorials/?v=lists&l=en)
9. [Shifts: types and entering them](https://edisonacdc.github.io/family-hub/tutorials/?v=shifts&l=en)
10. [Shift photo and AI in Home Assistant](https://edisonacdc.github.io/family-hub/tutorials/?v=shift-photo&l=en)
11. [Household expenses, contracts and cancelling](https://edisonacdc.github.io/family-hub/tutorials/?v=expenses&l=en)
12. [Web app for the phone](https://edisonacdc.github.io/family-hub/tutorials/?v=phone&l=en)
13. [Using it without internet](https://edisonacdc.github.io/family-hub/tutorials/?v=offline&l=en)
14. [External calendar and ICS link](https://edisonacdc.github.io/family-hub/tutorials/?v=external&l=en)
15. [Screen, theme and language](https://edisonacdc.github.io/family-hub/tutorials/?v=screen&l=en)

## FAQ

**Do I need Alexa?** No. Speakers are optional; without them the other channels still work.

**Do I need the Home Assistant mobile app?** No. Phone notifications need it; without it those options
are simply hidden.

**Do I need YAML?** No. Everything is set up in the interface.

**Do I need the add-on?** The calendars and reminders work with the integration alone. The wall-tablet
screen is the add-on.

**Where is my data kept?** There is no database. The settings are in the integration's options, and the
content of external calendars is in Home Assistant's storage.

**Does it work in other languages?** Italian, German and English, from the Home Assistant language.

## Status and limits

- Tested with Home Assistant 2026.10.4 on a test installation (automated tests) and on a tablet in the
  browser. Still to check on a real home: downloading an external calendar from a link, the notification
  buttons on the phone (the Companion app's `mobile_app_notification_action` event), and Alexa announcements.
- The weather and bin icons were drawn for this project.
- The people and calendars in the tests are invented.

## Support

If Family Hub helps your family, you can buy me a coffee ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

If it helps your family, please ⭐ the repo – it helps other families find it.

## Development

Integration (from the main folder, with a test Home Assistant):

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements_test.txt
pytest
ruff check . && ruff format --check .
mypy
```

Add-on (with a fake Home Assistant and the Microsoft Edge browser):

```bash
cd addon
pip install -r requirements.txt pytest playwright
pytest
```

## License

MIT, see [LICENSE](LICENSE). Add-on changelog: [addon/CHANGELOG.md](addon/CHANGELOG.md).

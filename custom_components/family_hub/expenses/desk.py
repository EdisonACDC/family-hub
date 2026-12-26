"""The requests of the pages ("Spese di casa"), one method for each.

``ExpenseDesk`` knows the rules; where the data and the files are kept, who the family is and how
the AI is asked is left to its subclass (Home Assistant's in ``expenses_manager.py``, a small one
in the tests' and tutorials' demo home).
"""

from __future__ import annotations

import base64
import binascii
import time
import uuid
from collections.abc import Coroutine
from datetime import date
from typing import Any

from . import csvio, dates, intake, letter, reading, sites, texts
from .book import DEFAULT_CATEGORIES, FILE_KINDS, ExpenseBook, ExpenseError

MAX_FILE_BYTES = 10 * 1024 * 1024
# One message carries a part of a file: Home Assistant's websocket takes 4 MB at most.
PART_BYTES = 1_500_000
# As many as the pages of one document.
MAX_UPLOADS = 12
KEEP_SECONDS = 1800
EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/heic": "heic",
    "application/pdf": "pdf",
}
# What a phone outside Home Assistant may ask with the permission, and what needs "modifica".
# What a phone with the permission may ask: "vedere" the first, "modificare" also the rest. Never
# the settings, nor the secret address.
OUTSIDE_READ = ("state", "summary", "history", "csv_export", "file_get", "alternatives")
# These change nothing: they count as reading for the limits of the web app.
OUTSIDE_LOOK = ("letter", "letter_pdf", "letter_mail", "job", "csv_preview", "load_get")
OUTSIDE_WRITE = (
    *OUTSIDE_LOOK,
    "item_save",
    "item_delete",
    "renew",
    "later",
    "reopen",
    "confirm",
    "sent",
    "payment_save",
    "payment_delete",
    "history_back",
    "csv_import",
    "file_add",
    "file_delete",
    "read",
    "advice",
    "answer",
    "load_undo",
    "load_retry",
    "load_drop",
    "load_assign",
    "load_which",
)
SETTINGS_OUTSIDE = ("enabled", "currency", "auto_save")


def sniff(data: bytes) -> str | None:
    """The type of a file from its first bytes: a picture or a PDF, else None."""
    if data[:5] == b"%PDF-":
        return "application/pdf"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[4:8] == b"ftyp" and data[8:12] in (b"heic", b"heix", b"hevc", b"mif1", b"msf1"):
        return "image/heic"
    return None


class ExpenseDesk:
    def __init__(self) -> None:
        self.book = ExpenseBook()
        # Files on their way in: kept in memory until an entry is saved with them, or forgotten.
        self._uploads: dict[str, dict[str, Any]] = {}
        self._jobs: dict[str, dict[str, Any]] = {}

    # ----- what the home gives (the subclass) ------------------------------------------------

    def today(self) -> date:
        raise NotImplementedError

    def language(self) -> str:
        raise NotImplementedError

    def persons(self) -> dict[str, dict[str, Any]]:
        """The family: id -> {"name", "role"}."""
        raise NotImplementedError

    def country(self) -> str:
        raise NotImplementedError

    def compare_sites(self) -> dict[str, Any]:
        return sites.load("compare_sites")[0]

    def letter_templates(self) -> dict[str, Any]:
        return sites.load("letters")[0]

    def own_files_bad(self) -> list[str]:
        """The files of the family that could not be read."""
        return []

    def has_ai(self) -> bool:
        return False

    async def ask(
        self,
        instructions: str,
        structure: dict[str, Any],
        files: list[tuple[bytes, str]],
        task: str,
    ) -> Any:
        raise ExpenseError("no_ai", 409)

    async def write_file(self, name: str, data: bytes) -> None:
        raise NotImplementedError

    async def read_file(self, name: str) -> bytes:
        raise NotImplementedError

    async def drop_file(self, name: str) -> None:
        raise NotImplementedError

    async def changed(self) -> None:
        """Something was changed: keep it."""

    async def settings_changed(self) -> None:
        """The settings were changed (after ``changed``)."""

    async def noticed(self, item: dict[str, Any], kind: str = "") -> None:
        """A notice was answered: it goes from the phones."""

    async def price_rose(self) -> None:
        """A higher price was written down: tell it now."""

    def spawn(self, job: Coroutine[Any, Any, None]) -> None:
        raise NotImplementedError

    # ----- requests --------------------------------------------------------------------------

    async def run(self, op: str, data: Any = None) -> Any:
        """One request of an adult."""
        method = getattr(self, f"_op_{op}", None) if op.isidentifier() else None
        if method is None:
            raise ExpenseError("invalid")
        data = {} if data is None else data
        if not isinstance(data, dict):
            raise ExpenseError("invalid")
        if not self.book.enabled and op not in ("state", "settings"):
            raise ExpenseError("module_off", 409)
        try:
            return await method(data)
        except letter.LetterError as err:
            raise ExpenseError(err.code) from None
        except csvio.CsvError as err:
            raise ExpenseError(err.code) from None

    async def run_outside(
        self, op: str, data: Any, edit: bool, known: set[str], device: str = ""
    ) -> Any:
        """One request of a phone that has the permission (the server checked it). ``known``: the
        persons that phone sees; it never learns of another one."""
        if op not in OUTSIDE_READ and not (edit and op in OUTSIDE_WRITE):
            raise ExpenseError("forbidden", 403)
        if not self.book.enabled or not isinstance(data, dict):
            raise ExpenseError("forbidden", 403)
        if op == "item_save":
            data = self._from_outside(data, known)
        result = await self.run(op, data)
        if op == "state":
            result = {
                **result,
                "settings": {k: result["settings"][k] for k in SETTINGS_OUTSIDE},
                "items": [self._to_outside(i, known) for i in result["items"]],
            }
            for key in ("bad_files", "secret_address"):
                result.pop(key, None)
        elif isinstance(result, dict) and isinstance(result.get("item"), dict):
            result = {**result, "item": self._to_outside(result["item"], known)}
        return result

    def _from_outside(self, data: dict[str, Any], known: set[str]) -> dict[str, Any]:
        """What the phone was not shown stays as it was."""
        old: dict[str, Any] = self.book.item(data["id"]) if data.get("id") else {}
        data = {**data, "notify": list(old.get("notify", []))}
        for key in ("payers", "beneficiaries"):
            given = data.get(key)
            given = given if isinstance(given, list) else []
            data[key] = [p for p in old.get(key, []) if p not in known] + [
                p for p in given if p in known
            ]
        if data.get("holder") not in known:
            data["holder"] = old.get("holder", "") if old.get("holder") not in known else ""
        return data

    @staticmethod
    def _to_outside(item: dict[str, Any], known: set[str]) -> dict[str, Any]:
        found = {k: v for k, v in item.items() if k != "notify"}
        for key in ("payers", "beneficiaries"):
            found[key] = [p for p in item[key] if p in known]
        if item["holder"] not in known:
            found["holder"] = ""
        return found

    async def _saved(self, rise: dict[str, Any] | None) -> None:
        await self.changed()
        if rise:
            await self.price_rose()

    def _adults(self) -> set[str]:
        return {
            pid for pid, person in self.persons().items() if person.get("role", "adult") == "adult"
        }

    def view(self, item: dict[str, Any]) -> dict[str, Any]:
        """An entry for the page, with the question to answer when something is missing."""
        found = self.book.view(item, self.today())
        if question := self.question(item):
            found["question"] = question
        return found

    def question(self, item: dict[str, Any]) -> dict[str, Any] | None:
        gaps = item.get("missing") or []
        if not gaps:
            return None
        language, currency = self.language(), self.book.settings["currency"]
        return {
            "field": gaps[0],
            "text": texts.question(gaps[0], item, currency, language),
            "options": [
                {"value": v, "label": texts.option(gaps[0], v, currency, language)}
                for v in intake.options(item, gaps[0])
            ],
        }

    def _answer(self, item: dict[str, Any]) -> dict[str, Any]:
        return {"item": self.view(item)}

    # ----- entries ---------------------------------------------------------------------------

    async def _op_state(self, data: dict[str, Any]) -> dict[str, Any]:
        today, language = self.today(), self.language()
        if not self.book.enabled:
            return {"settings": self.book.settings, "items": [], "today": today.isoformat()}
        if self.book.tick(today):
            await self.changed()
        return {
            "settings": self.book.settings,
            "categories": self.book.categories(language),
            "items": [self.view(item) for item in self.book.items.values()],
            "presets": sites.presets(language),
            "today": today.isoformat(),
            "ai": self.has_ai(),
            "totals": {
                "month": self.book.total(today, True),
                "year": self.book.total(today, False),
                "yearly": round(
                    sum(
                        self.book.yearly(i, today)
                        for i in self.book.items.values()
                        if i["status"] != "closed"
                    ),
                    2,
                ),
            },
            "country": self.country(),
            "bad_files": self.own_files_bad(),
        }

    async def _op_settings(self, data: dict[str, Any]) -> dict[str, Any]:
        self.book.save_settings(data, self.language())
        await self.changed()
        await self.settings_changed()
        return {"settings": self.book.settings}

    async def _op_item_save(self, data: dict[str, Any]) -> dict[str, Any]:
        item, rise = self.book.save_item(
            data, self.today(), self._adults(), set(self.persons()) or set()
        )
        try:
            for upload in data.get("attach") or []:
                if isinstance(upload, dict):
                    await self._attach(item["id"], upload)
        finally:
            await self._saved(rise)
        return {**self._answer(item), "rise": rise}

    async def _op_item_delete(self, data: dict[str, Any]) -> dict[str, Any]:
        item = self.book.delete_item(data.get("id"), data.get("payments") is not True)
        await self.changed()
        for file in item["files"]:
            await self.drop_file(file["file"])
        return {"deleted": True}

    async def _op_renew(self, data: dict[str, Any]) -> dict[str, Any]:
        item = self.book.renew(data.get("id"), self.today())
        await self.changed()
        await self.noticed(item)
        return self._answer(item)

    async def _op_later(self, data: dict[str, Any]) -> dict[str, Any]:
        kind = str(data.get("kind") or "cancel")
        self.book.later(data.get("id"), kind, self.today())
        await self.changed()
        item = self.book.item(data.get("id"))
        await self.noticed(item, kind)
        return self._answer(item)

    async def _op_reopen(self, data: dict[str, Any]) -> dict[str, Any]:
        item = self.book.reopen(data.get("id"), self.today())
        await self.changed()
        return self._answer(item)

    async def _op_confirm(self, data: dict[str, Any]) -> dict[str, Any]:
        """ "Conferma ricevuta", with the photo of the letter if there is one."""
        item = self.book.confirm(data.get("id"), data, self.today())
        try:
            if data.get("upload"):
                await self._attach(item["id"], {"id": data["upload"], "kind": "confirmation"})
        finally:
            await self.changed()
        await self.noticed(item)
        return self._answer(item)

    # ----- payments --------------------------------------------------------------------------

    async def _op_payment_save(self, data: dict[str, Any]) -> dict[str, Any]:
        payment, item, rise = self.book.save_payment(data, self.today())
        try:
            if data.get("upload") and item is not None:
                await self._attach(item["id"], {"id": data["upload"], "kind": "bill"})
        finally:
            await self._saved(rise)
        return {"id": payment["id"], "rise": rise}

    async def _op_payment_delete(self, data: dict[str, Any]) -> dict[str, Any]:
        self.book.delete_payment(data.get("id"))
        await self.changed()
        return {"deleted": True}

    @staticmethod
    def _year(data: dict[str, Any]) -> int | None:
        year = data.get("year")
        if year is None:
            return None
        if isinstance(year, bool) or not isinstance(year, int) or not 1990 <= year <= 2100:
            raise ExpenseError("invalid")
        return year

    async def _op_history(self, data: dict[str, Any]) -> dict[str, Any]:
        item = str(data["item"]) if data.get("item") else None
        rows = self.book.history(self.language(), item, self._year(data))
        return {"rows": rows[:1000], "count": len(rows)}

    async def _op_summary(self, data: dict[str, Any]) -> dict[str, Any]:
        return self.book.summary(self.today(), self._year(data), self.language())

    async def _op_events(self, data: dict[str, Any]) -> dict[str, Any]:
        """For the calendar of the adults, as all-day events."""
        start, end = dates.parse(data.get("start")), dates.parse(data.get("end"))
        if start is None or end is None or not 0 <= (end - start).days <= 800:
            raise ExpenseError("invalid")
        words = texts.words(self.language())
        settings = self.book.settings
        told = {
            "cancel": texts.reminders(settings["cancel_days"], self.language()),
            "end": texts.reminders(settings["end_days"], self.language()),
        }
        rows = [
            {
                **row,
                "title": words[f"ev_{row['kind']}"].format(name=row["name"]),
                "reminders": told.get(row["kind"], ""),
            }
            for row in self.book.events(start, end, self.today())
        ]
        return {"name": words["calendar"], "events": rows}

    # ----- CSV -------------------------------------------------------------------------------

    async def _op_csv_export(self, data: dict[str, Any]) -> dict[str, Any]:
        return {"text": self.book.export_csv(self.language(), self._year(data))}

    async def _op_csv_preview(self, data: dict[str, Any]) -> dict[str, Any]:
        return csvio.preview(data.get("text") or "")

    async def _op_csv_import(self, data: dict[str, Any]) -> dict[str, int]:
        result = self.book.import_csv(data.get("text") or "", data.get("mapping"), self.today())
        await self.changed()
        return result

    # ----- attachments -----------------------------------------------------------------------

    def _forget_old(self) -> None:
        limit = time.monotonic() - KEEP_SECONDS
        for kept in (self._uploads, self._jobs):
            for key in [k for k, v in kept.items() if v["at"] < limit]:
                del kept[key]

    async def _op_upload(self, data: dict[str, Any]) -> dict[str, Any]:
        """A part of a file. The first one gives it an id, the last one checks what it is."""
        self._forget_old()
        try:
            part = base64.b64decode(str(data.get("data") or ""), validate=True)
        except (binascii.Error, ValueError):
            raise ExpenseError("file_type", 415) from None
        if len(part) > PART_BYTES:
            raise ExpenseError("too_large", 413)
        key = str(data.get("id") or "")
        if not key:
            while len(self._uploads) >= MAX_UPLOADS:
                del self._uploads[min(self._uploads, key=lambda k: self._uploads[k]["at"])]
            key = uuid.uuid4().hex
            self._uploads[key] = {"at": time.monotonic(), "data": bytearray(), "mime": ""}
        upload = self._uploads.get(key)
        if upload is None or upload["mime"]:
            raise ExpenseError("not_found", 404)
        upload["data"] += part
        if len(upload["data"]) > MAX_FILE_BYTES:
            del self._uploads[key]
            raise ExpenseError("too_large", 413)
        if data.get("last"):
            mime = sniff(bytes(upload["data"][:16]))
            if mime is None:
                del self._uploads[key]
                raise ExpenseError("file_type", 415)
            upload.update(mime=mime, name=str(data.get("name") or "")[:120])
        return {"id": key, "size": len(upload["data"])}

    def hold(self, data: bytes, name: str) -> dict[str, Any]:
        """A whole file that came by itself (the web app): as ``upload`` keeps it."""
        self._forget_old()
        mime = sniff(data[:16])
        if mime is None:
            raise ExpenseError("file_type", 415)
        while len(self._uploads) >= MAX_UPLOADS:
            del self._uploads[min(self._uploads, key=lambda k: self._uploads[k]["at"])]
        key = uuid.uuid4().hex
        kept = {"at": time.monotonic(), "data": bytearray(data), "mime": mime, "name": name[:120]}
        self._uploads[key] = kept
        return {"id": key, "size": len(data)}

    def _uploaded(self, key: Any) -> dict[str, Any]:
        upload = self._uploads.get(str(key or ""))
        if upload is None or not upload["mime"]:
            raise ExpenseError("upload_gone", 404)
        return upload

    @staticmethod
    def shown_name(name: str) -> str:
        """Only a readable name: never a path, and never what the file is on the disk."""
        shown = name.replace("\\", "/").rsplit("/", 1)[-1]
        return "".join(c for c in shown if c.isprintable())[:80]

    async def _keep(
        self, item_id: Any, data: bytes, mime: str, name: str, kind: str
    ) -> dict[str, Any]:
        """Write a file in the private folder and add it to an entry."""
        self.book.item(item_id)
        file_id = uuid.uuid4().hex
        stored = f"{file_id}.{EXTENSIONS[mime]}"
        await self.write_file(stored, data)
        shown = self.shown_name(name) or f"{kind}.{EXTENSIONS[mime]}"
        try:
            return self.book.add_file(
                item_id,
                {
                    "id": file_id,
                    "file": stored,
                    "name": shown,
                    "mime": mime,
                    "size": len(data),
                    "kind": kind,
                    "added": self.today().isoformat(),
                },
            )
        except ExpenseError:
            await self.drop_file(stored)
            raise

    async def _attach(self, item_id: Any, upload: dict[str, Any]) -> dict[str, Any]:
        found = self._uploaded(upload.get("id"))
        kind = upload.get("kind") if upload.get("kind") in FILE_KINDS else "other"
        file = await self._keep(
            item_id, bytes(found["data"]), found["mime"], found["name"], str(kind)
        )
        self._uploads.pop(str(upload.get("id")), None)
        return file

    async def _op_file_add(self, data: dict[str, Any]) -> dict[str, Any]:
        item = self.book.item(data.get("item"))
        await self._attach(item["id"], {"id": data.get("upload"), "kind": data.get("kind")})
        await self.changed()
        return self._answer(item)

    async def _op_file_get(self, data: dict[str, Any]) -> dict[str, Any]:
        """A part of an attachment."""
        item = self.book.item(data.get("item"))
        file = next((f for f in item["files"] if f["id"] == data.get("file")), None)
        part = data.get("part", 0)
        if file is None or not isinstance(part, int) or isinstance(part, bool) or part < 0:
            raise ExpenseError("not_found", 404)
        try:
            whole = await self.read_file(file["file"])
        except OSError:
            raise ExpenseError("file_gone", 404) from None
        piece = whole[part * PART_BYTES : (part + 1) * PART_BYTES]
        return {
            "name": file["name"],
            "mime": file["mime"],
            "data": base64.b64encode(piece).decode("ascii"),
            "last": (part + 1) * PART_BYTES >= len(whole),
        }

    async def _op_file_delete(self, data: dict[str, Any]) -> dict[str, Any]:
        file = self.book.remove_file(data.get("item"), data.get("file"))
        await self.changed()
        await self.drop_file(file["file"])
        return self._answer(self.book.item(data.get("item")))

    # ----- the AI ----------------------------------------------------------------------------

    def _start(self, work: Coroutine[Any, Any, Any]) -> dict[str, Any]:
        """The AI takes its time: the page asks again with ``job``."""
        self._forget_old()
        key = uuid.uuid4().hex
        job: dict[str, Any] = {"at": time.monotonic(), "status": "working"}
        self._jobs[key] = job

        async def _work() -> None:
            try:
                job.update(status="done", result=await work)
            except ExpenseError as err:
                job.update(status="failed", error=err.code)
            except Exception:
                job.update(status="failed", error="read_failed")
                raise

        self.spawn(_work())
        return {"job": key}

    async def _op_job(self, data: dict[str, Any]) -> dict[str, Any]:
        job = self._jobs.get(str(data.get("id") or ""))
        if job is None:
            raise ExpenseError("not_found", 404)
        return {k: v for k, v in job.items() if k != "at"}

    async def _op_read(self, data: dict[str, Any]) -> dict[str, Any]:
        """Read an uploaded contract, policy or bill. Only a proposal comes back."""
        upload = self._uploaded(data.get("upload"))
        if not self.has_ai():
            raise ExpenseError("no_ai", 409)
        categories = [c["id"] for c in self.book.categories()]

        async def work() -> dict[str, Any]:
            answer = await self.ask(
                reading.instructions(self.language()),
                reading.structure(categories),
                [(bytes(upload["data"]), upload["mime"])],
                reading.READ_TASK,
            )
            return {"proposal": reading.propose(answer, set(categories))}

        return self._start(work())

    async def _op_advice(self, data: dict[str, Any]) -> dict[str, Any]:
        """ "Chiedi all'AI cosa controllare": general points, with what the entry costs now."""
        item = self.book.item(data.get("id"))
        if not self.has_ai():
            raise ExpenseError("no_ai", 409)
        # The kind in plain English, whatever the family calls its category.
        kind = next((c[5] for c in DEFAULT_CATEGORIES if c[0] == item["category"]), "Other")

        async def work() -> dict[str, Any]:
            answer = await self.ask(
                reading.advice_instructions(self.language(), kind, item),
                reading.advice_structure(),
                [],
                reading.ADVICE_TASK,
            )
            return {
                "points": reading.advice(answer),
                "yearly": self.book.yearly(item, self.today()),
            }

        return self._start(work())

    async def _op_alternatives(self, data: dict[str, Any]) -> dict[str, Any]:
        item = self.book.item(data.get("id"))
        return {"country": self.country(), "sites": self.alternatives(item)}

    def alternatives(self, item: dict[str, Any]) -> list[dict[str, str]]:
        return sites.alternatives(
            self.compare_sites(),
            self.country(),
            item["category"],
            item["provider"] or item["name"],
            self.language(),
        )

    # ----- the cancellation letter -----------------------------------------------------------

    def _holder(self, item: dict[str, Any]) -> str:
        """Whose contract it is: the person chosen, else who pays, else the first adult."""
        persons = self.persons()
        for person_id in (item["holder"], *item["payers"], *persons):
            person = persons.get(person_id)
            if person and (person_id == item["holder"] or person.get("role", "adult") == "adult"):
                return str(person["name"])
        return ""

    async def _op_letter(self, data: dict[str, Any]) -> dict[str, Any]:
        """The letter to read and change, what is missing in it, and the ways to send it."""
        item = self.book.item(data.get("id"))
        made = letter.compose(
            self.letter_templates(),
            self.book.for_letter(item),
            data,
            country=self.country(),
            language=self.language(),
            holder=self._holder(item),
            address=self.book.settings["address"],
            today=self.today(),
        )
        made["email"] = item["cancel_email"]
        made["url"] = item["cancel_url"]
        return made

    @staticmethod
    def _complete(raw: Any, accept: Any) -> None:
        """Before the file: a letter with a blank, or without the provider's address, goes on only
        when the person said so."""
        checked = letter.checked(raw)
        blank = any(letter.BLANK in checked[key] for key in ("subject", "body", "sender"))
        if accept is not True and (blank or "\n" not in checked["recipient"]):
            raise ExpenseError("letter_missing")

    async def _op_letter_pdf(self, data: dict[str, Any]) -> dict[str, Any]:
        self.book.item(data.get("id"))
        self._complete(data.get("letter"), data.get("accept"))
        file = letter.render(data.get("letter"))
        return {"data": base64.b64encode(file).decode("ascii"), "name": self._letter_name(data)}

    def _letter_name(self, data: dict[str, Any]) -> str:
        raw = data.get("letter") or {}
        language = raw.get("language") if isinstance(raw, dict) else ""
        words = texts.words(str(language or self.language()))
        key = "chase_file" if data.get("variant") == "chase" else "letter_file"
        return words[key].format(date=self.today().isoformat())

    async def _op_letter_mail(self, data: dict[str, Any]) -> dict[str, Any]:
        item = self.book.item(data.get("id"))
        if not item["cancel_email"]:
            raise ExpenseError("email_missing")
        return {"url": letter.mailto(data.get("letter"), item["cancel_email"])}

    async def _op_sent(self, data: dict[str, Any]) -> dict[str, Any]:
        """ "Segna come spedita": the entry is being cancelled, and the letter is kept with it.
        For a reminder (variant "chase") the fourteen days start again."""
        item = self.book.item(data.get("id"))
        file = letter.render(data["letter"]) if data.get("letter") else None
        if data.get("variant") == "chase":
            self.book.mark_chased(item["id"], self.today())
        else:
            self.book.mark_sent(item["id"], data, self.today())
        try:
            if file is not None:
                kept = await self._keep(
                    item["id"], file, "application/pdf", self._letter_name(data), "letter"
                )
                item["cancellation"]["letter"] = kept["id"]
        finally:
            await self.changed()
        await self.noticed(item)
        return self._answer(item)

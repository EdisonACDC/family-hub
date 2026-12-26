"""Contracts and bills loaded as a photo or a PDF ("Ultimi caricamenti").

With "Salva in automatico i contratti caricati" (on by default) a document becomes an entry, an
update of one, or a payment, without a page to confirm: only what was read for certain, the rest
is asked. Every load can be undone for seven days. With the setting off the document is read and
waits to be checked. The files are written before the AI is asked, and stay until the load is
done or thrown away: an AI that does not answer never loses them.
"""

from __future__ import annotations

import asyncio
import copy
import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from . import dates, intake, reading, texts
from .book import ExpenseError
from .desk import EXTENSIONS, MAX_FILE_BYTES, ExpenseDesk, sniff

RETRY_DELAYS = (60, 300, 900)
UNDO_DAYS = 7
KEEP_LOADS, KEEP_DAYS = 50, 90
MAX_FILES = 10
MAX_TOTAL_BYTES = 40 * 1024 * 1024
MAX_WAITING = 30
SOURCES = ("app", "share", "url")
# Done: the files are with the entry. Everything else keeps them.
DONE = ("saved", "updated", "bill", "undone")
UNDOABLE = ("saved", "updated", "bill")
# What an update of the same contract may change; the name, the notes and the people never.
_UPDATED = ("customer_number", "cancel_address", "cancel_email", "cancel_url")


def _now() -> datetime:
    return datetime.now(UTC)


class LoadDesk(ExpenseDesk):
    def __init__(self) -> None:
        super().__init__()
        self._busy: set[str] = set()

    async def tell(self) -> None:
        """There are new messages in ``book.messages``: send them (the subclass)."""

    async def pause(self, seconds: float) -> None:
        await asyncio.sleep(seconds)

    def now(self) -> datetime:
        return _now()

    # ----- a document arrives ----------------------------------------------------------------

    @property
    def loads(self) -> list[dict[str, Any]]:
        return self.book.data["loads"]  # type: ignore[no-any-return]

    def _load(self, load_id: Any) -> dict[str, Any]:
        for load in self.loads:
            if load["id"] == load_id:
                return load
        raise ExpenseError("not_found", 404)

    async def submit(
        self,
        files: list[tuple[bytes, str]],
        *,
        source: str = "app",
        who: str = "",
        device: str = "",
        client_id: str = "",
        sort: bool = False,
    ) -> dict[str, Any]:
        """The pages of one document (or a contract with its terms). They are read in the
        background. The same ``client_id`` again is the same load. ``sort``: a shared picture that
        may be a shift table as well, to be recognised first."""
        if not self.book.enabled:
            raise ExpenseError("module_off", 409)
        load: dict[str, Any] | None = None
        if client_id:
            load = next((x for x in self.loads if x["id"] == client_id), None)
        if load is not None:
            return load
        if not files:
            raise ExpenseError("file_type", 415)
        if len(files) > MAX_FILES:
            raise ExpenseError("too_many")
        if (
            any(len(data) > MAX_FILE_BYTES for data, _ in files)
            or sum(len(data) for data, _ in files) > MAX_TOTAL_BYTES
        ):
            raise ExpenseError("too_large", 413)
        types = [sniff(data[:16]) for data, _ in files]
        if None in types:
            raise ExpenseError("file_type", 415)
        if not self.has_ai():
            raise ExpenseError("no_ai", 409)
        if sum(1 for load in self.loads if load["status"] not in DONE) >= MAX_WAITING:
            raise ExpenseError("too_many")
        load = {
            "id": client_id or uuid.uuid4().hex,
            "at": self.now().isoformat(timespec="seconds"),
            "source": source if source in SOURCES else "app",
            "who": who[:60],
            "device": device,
            "status": "reading",
            "tries": 0,
            "files": [],
        }
        if sort and all(mime != "application/pdf" for mime in types):
            load["sort"] = True
        # Known at once: a second sending while the files are being written is the same load.
        self.loads.append(load)
        try:
            for (data, name), mime in zip(files, types, strict=True):
                assert mime is not None
                file = self._describe(data, mime, name, "contract")
                await self.write_file(file["file"], data)
                load["files"].append(file)
        except OSError:
            self.loads.remove(load)
            for file in load["files"]:
                await self.drop_file(file["file"])
            raise ExpenseError("read_failed", 500) from None
        self._prune_loads()
        await self.changed()
        self._begin(load)
        return load

    def _begin(self, load: dict[str, Any], wait: float = 0) -> None:
        if load["id"] not in self._busy:
            self._busy.add(load["id"])
            self.spawn(self._work(load, wait))

    def resume(self) -> None:
        """After a restart: what was being read, or waited for its next try, goes on."""
        for load in self.loads:
            if load["status"] in ("reading", "retry"):
                again = load.get("retry_at")
                wait = (datetime.fromisoformat(again) - self.now()).total_seconds() if again else 0
                self._begin(load, max(0.0, min(wait, RETRY_DELAYS[-1])))

    async def _work(self, load: dict[str, Any], wait: float) -> None:
        try:
            while True:
                if wait:
                    await self.pause(wait)
                if load not in self.loads or load["status"] not in ("reading", "retry"):
                    return  # thrown away, or filled in by hand, in the meantime
                load["status"] = "reading"
                load.pop("retry_at", None)
                try:
                    if load.get("sort") and await self._sorted(load):
                        return
                    found = await self._read(load)
                    break
                except ExpenseError as err:
                    tries = load["tries"]
                    final = err.final or err.code in ("no_ai", "not_document")
                    if final or tries >= len(RETRY_DELAYS) or not load["files"]:
                        await self._fail(load, err.final or err.code)
                        return
                    wait = RETRY_DELAYS[tries]
                    load.update(
                        status="retry",
                        tries=tries + 1,
                        retry_at=(self.now() + timedelta(seconds=wait)).isoformat(
                            timespec="seconds"
                        ),
                    )
                    await self.changed()
            if load not in self.loads or load["status"] != "reading":
                return
            try:
                rise = self._decide(load, found)
            except ExpenseError as err:
                await self._fail(load, err.code)
                return
            await self._saved(rise)
            await self.tell()
        except Exception:
            # Never in silence, and never the file: it waits with "Riprova".
            if load in self.loads and load["status"] in ("reading", "retry"):
                await self._fail(load, "read_failed")
            raise
        finally:
            self._busy.discard(load["id"])

    async def _sorted(self, load: dict[str, Any]) -> bool:
        """A shared picture: a shift table goes to the shifts, a contract or a bill goes on
        here. When it is not certain, the person who shared it is asked. True: nothing to read."""
        files = [(await self.read_file(f["file"]), f["mime"]) for f in load["files"]]
        what = reading.sorted_as(
            await self.ask(
                reading.sort_instructions(), reading.sort_structure(), files, reading.READ_TASK
            )
        )
        if load not in self.loads:
            return True
        if what == "document":
            load.pop("sort")
            return False
        if what == "shifts" and await self.to_shifts(load, files):
            await self._forget(load)
            return True
        load.update(status="which")
        self._say("which", load)
        await self.changed()
        await self.tell()
        return True

    async def to_shifts(self, load: dict[str, Any], files: list[tuple[bytes, str]]) -> bool:
        """Hand a shift table to "Foto turni" (the subclass). False: that phone has none."""
        return False

    async def _forget(self, load: dict[str, Any]) -> None:
        """Not a document of the expenses: it goes, with its files."""
        self.loads.remove(load)
        self.book.data["messages"] = [m for m in self.book.messages if m["load"] != load["id"]]
        await self.silence(load)
        await self.changed()
        for file in load["files"]:
            await self.drop_file(file["file"])

    async def _op_load_which(self, data: dict[str, Any]) -> dict[str, Any]:
        """ "È un contratto o i turni?": the answer."""
        load = self._load(data.get("id"))
        if load["status"] != "which" or data.get("what") not in ("document", "shifts"):
            raise ExpenseError("not_found", 404)
        if data["what"] == "document":
            load.pop("sort", None)
            load.update(status="reading", tries=0)
            self.book.data["messages"] = [m for m in self.book.messages if m["load"] != load["id"]]
            await self.changed()
            await self.silence(load)
            self._begin(load)
            return self._load_view(load)
        files = [(await self.read_file(f["file"]), f["mime"]) for f in load["files"]]
        if not await self.to_shifts(load, files):
            raise ExpenseError("forbidden", 403)
        await self._forget(load)
        return {"id": load["id"], "status": "shifts"}

    async def _read(self, load: dict[str, Any]) -> intake.Document:
        categories = [c["id"] for c in self.book.categories()]
        try:
            files = [(await self.read_file(f["file"]), f["mime"]) for f in load["files"]]
        except OSError:
            raise ExpenseError("file_gone", 404) from None
        answer = await self.ask(
            reading.instructions(self.language()),
            reading.structure(categories),
            files,
            reading.READ_TASK,
        )
        return intake.document(answer, set(categories))

    async def _fail(self, load: dict[str, Any], reason: str) -> None:
        load.update(status="failed", reason=reason)
        load.pop("retry_at", None)
        self._say("failed", load)
        await self.changed()
        await self.tell()

    # ----- what becomes of it ------------------------------------------------------------------

    def _decide(self, load: dict[str, Any], doc: intake.Document) -> dict[str, Any] | None:
        """No waiting in here: two documents at the same time cannot make the same entry twice."""
        load["kind"] = doc.kind
        load["name"] = intake.label(doc.all)
        if doc.kind == intake.BILL:
            for file in load["files"]:
                file["kind"] = "bill"
        if not self.book.settings["auto_save"]:
            self._to_check(load, doc)
            return None
        if doc.kind == intake.BILL:
            return self._bill(load, doc)
        same = intake.same_contract(self.book, doc.sure)
        if same is not None:
            return self._update(load, doc, same)
        self._create(load, doc)
        return None

    def _to_check(self, load: dict[str, Any], doc: intake.Document) -> None:
        match = (
            intake.entry_of_bill(self.book, doc.sure, doc.all)[0]
            if doc.kind == intake.BILL
            else intake.same_contract(self.book, doc.sure)
        )
        load.update(
            status="check",
            proposal=doc.all,
            unsure=doc.unsure,
            match=match["id"] if match else "",
        )
        self._say("check", load)

    def _finish(
        self, load: dict[str, Any], status: str, item: dict[str, Any], undo: dict[str, Any]
    ) -> None:
        """The files go to the entry, and what is needed to undo is kept."""
        for file in load["files"]:
            # An entry full of attachments still gets the ones of a new document.
            item["files"].append(file)
        undo["files"] = [f["id"] for f in load["files"]]
        load.update(status=status, item=item["id"], name=intake.label(item), files=[], undo=undo)
        for key in ("proposal", "unsure", "match", "maybe_of", "reason", "retry_at"):
            load.pop(key, None)
        self.book.data["messages"] = [m for m in self.book.messages if m["load"] != load["id"]]

    def _create(self, load: dict[str, Any], doc: intake.Document) -> dict[str, Any]:
        today, sure = self.today(), copy.deepcopy(doc.sure)
        words = texts.words(self.language())
        gaps = intake.missing(doc)
        contract = sure.get("contract", {})
        raw = {
            **sure,
            "name": sure.get("name") or sure.get("provider") or words["contract"],
            "charge_from": sure.get("charge_from") or contract.get("start") or "",
        }
        if "frequency" in gaps:
            # An amount without its frequency says nothing yet about what it costs.
            raw["amount"] = None
        item, _ = self.book.save_item(
            raw, today, set(), set(), since=today.replace(day=1), by_hand=False
        )
        item["missing"] = gaps
        item["maybe"] = {
            key: value for key in gaps if (value := doc.value(key, everything=True)) is not None
        }
        if "frequency" in gaps and sure.get("amount") is not None:
            item["held"] = sure["amount"]
        self._finish(load, "saved", item, {"type": "new"})
        self._say("saved", load)
        self._ask_next(load["id"], item)
        return item

    def _update(
        self, load: dict[str, Any], doc: intake.Document, item: dict[str, Any]
    ) -> dict[str, Any] | None:
        """The same contract again: the entry gets what is new in it."""
        sure = doc.sure
        before = copy.deepcopy({k: v for k, v in item.items() if k != "files"})
        contract = {**item["contract"]}
        new = sure.get("contract", {})
        if new.get("start") and new["start"] != contract["start"] and not new.get("end"):
            contract["end"] = ""  # the last day was that of the contract before
        contract.update(new)
        raw = {**item, "contract": contract}
        raw.update({k: sure[k] for k in _UPDATED if sure.get(k)})
        if sure.get("charge_from"):
            raw["charge_from"] = sure["charge_from"]
        amount, frequency = sure.get("amount"), sure.get("frequency")
        if frequency:
            raw["frequency"] = frequency
        unclear = amount is not None and not frequency and amount != item["amount"]
        if amount is not None and not unclear:
            raw["amount"] = amount
        everyone = {*item["notify"], *item["payers"], *item["beneficiaries"], item["holder"]}
        _, rise = self.book.save_item(raw, self.today(), everyone, everyone, by_hand=False)
        gaps = [
            k
            for k in item.get("missing", [])
            if not (k == "frequency" and frequency) and not (k == "renews" and doc.renews_known)
        ]
        if unclear and "frequency" not in gaps:
            # 480 instead of 40: a higher price, or a whole year? It is asked.
            gaps.append("frequency")
        if gaps or "missing" in item:
            item["missing"] = [k for k in intake.ASKED if k in gaps]
        if unclear:
            item["held"] = amount
        self.book.restart_history(item, self.today())
        after = {k: copy.deepcopy(v) for k, v in item.items() if k != "files"}
        changed = {k for k in {*before, *after} if before.get(k) != after.get(k)}
        changed -= {"auto_until"}
        self._finish(
            load,
            "updated",
            item,
            {
                "type": "update",
                "before": {k: before.get(k) for k in changed},
                "after": {k: after.get(k) for k in changed},
            },
        )
        self._say("updated", load)
        self._ask_next(load["id"], item)
        return rise

    def _bill(self, load: dict[str, Any], doc: intake.Document) -> dict[str, Any] | None:
        if doc.sure.get("amount") is None or not doc.sure.get("bill_date"):
            # An amount or a day that is not certain never enters the history by itself.
            self._to_check(load, doc)
            return None
        item, candidates = intake.entry_of_bill(self.book, doc.sure, doc.all)
        if item is not None:
            return self._add_bill(load, item, doc.sure)
        load.update(status="ask", proposal=doc.sure, maybe_of=candidates)
        self._say("ask", load)
        return None

    def _add_bill(
        self,
        load: dict[str, Any],
        item: dict[str, Any],
        sure: dict[str, Any],
        created: bool = False,
    ) -> dict[str, Any] | None:
        payment, old, rise = self.book.save_bill(
            item, sure["amount"], sure["bill_date"], self.today()
        )
        learned = {}
        for key in ("customer_number", "contract_number"):
            if sure.get(key) and not item[key]:
                item[key] = learned[key] = sure[key]
        undo = {
            "type": "new" if created else "bill",
            "payment": payment["id"],
            "old": old,
            "before": dict.fromkeys(learned, ""),
            "after": learned,
        }
        self._finish(load, "bill", item, undo)
        load["paid"] = {"amount": payment["amount"], "date": payment["date"]}
        self._say("bill", load)
        return rise

    # ----- the messages ------------------------------------------------------------------------

    def _say(self, what: str, load: dict[str, Any]) -> None:
        self.book.say(what, load["id"], load.get("item", ""), "", self.now())

    def _ask_next(self, load_id: str, item: dict[str, Any]) -> None:
        """One question at a time: the next one comes with the answer."""
        gaps = item.get("missing", [])
        if gaps:
            self.book.say("question", load_id, item["id"], gaps[0], self.now())

    # ----- requests ------------------------------------------------------------------------------

    def _load_view(self, load: dict[str, Any]) -> dict[str, Any]:
        item = self.book.items.get(load.get("item", ""))
        found = {
            key: load.get(key, "")
            for key in ("id", "at", "source", "who", "status", "kind", "reason", "retry_at")
        }
        found["item"] = item["id"] if item else ""
        found["name"] = intake.label(item) if item else load.get("name", "")
        found["pages"] = len(load["files"])
        found["can_undo"] = self._can_undo(load)
        if load.get("paid"):
            found["paid"] = load["paid"]
        if load["status"] == "ask":
            found["maybe_of"] = [
                {"id": key, "name": intake.label(self.book.items[key])}
                for key in load["maybe_of"]
                if key in self.book.items
            ]
        return found

    def _can_undo(self, load: dict[str, Any]) -> bool:
        age = self.now() - datetime.fromisoformat(load["at"])
        return load["status"] in UNDOABLE and age <= timedelta(days=UNDO_DAYS)

    def load_views(self) -> list[dict[str, Any]]:
        return [self._load_view(load) for load in reversed(self.loads)]

    async def _op_state(self, data: dict[str, Any]) -> dict[str, Any]:
        state = await super()._op_state(data)
        if self.book.enabled:
            state["loads"] = self.load_views()
            state["secret_address"] = bool(self.book.data.get("token"))
        return state

    async def _op_load(self, data: dict[str, Any]) -> dict[str, Any]:
        """The uploaded pages of one document, to be read."""
        keys = data.get("uploads")
        if not isinstance(keys, list) or not keys or len(set(map(str, keys))) != len(keys):
            raise ExpenseError("invalid")
        found = [self._uploaded(key) for key in keys]
        load = await self.submit([(bytes(f["data"]), f["name"]) for f in found])
        for key in keys:
            self._uploads.pop(str(key), None)
        return self._load_view(load)

    async def _op_load_get(self, data: dict[str, Any]) -> dict[str, Any]:
        """One load, with what was read when it waits to be checked."""
        load = self._load(data.get("id"))
        view = self._load_view(load)
        for key in ("proposal", "unsure", "match"):
            if key in load:
                view[key] = load[key]
        return view

    async def _op_load_retry(self, data: dict[str, Any]) -> dict[str, Any]:
        load = self._load(data.get("id"))
        if load["status"] != "failed":
            raise ExpenseError("not_found", 404)
        if not self.has_ai():
            raise ExpenseError("no_ai", 409)
        load.update(status="reading", tries=0)
        load.pop("reason", None)
        await self.changed()
        await self.silence(load)
        self._begin(load)
        return self._load_view(load)

    async def _op_load_drop(self, data: dict[str, Any]) -> dict[str, Any]:
        """A document that is not wanted: it goes with its files. What was saved stays."""
        await self._forget(self._load(data.get("id")))
        return {"deleted": True}

    async def _op_load_undo(self, data: dict[str, Any]) -> dict[str, Any]:
        load = self._load(data.get("id"))
        if not self._can_undo(load):
            raise ExpenseError("undo_over", 409)
        await self._undo(load)
        return self._load_view(load)

    async def _op_load_assign(self, data: dict[str, Any]) -> dict[str, Any]:
        """ "Nuova spesa o è di …?": the entry, or "new"."""
        load = self._load(data.get("id"))
        if load["status"] != "ask":
            raise ExpenseError("not_found", 404)
        sure = load["proposal"]
        created = data.get("item") == "new"
        if created:
            words = texts.words(self.language())
            fields = {k: v for k, v in sure.items() if k not in ("amount", "contract")}
            item, _ = self.book.save_item(
                {
                    **fields,
                    "name": sure.get("name") or sure.get("provider") or words["k_bill"],
                    "frequency": dates.VARIABLE,
                    "charge_from": "",
                },
                self.today(),
                set(),
                set(),
            )
        else:
            item = self.book.item(data.get("item"))
        await self.silence(load)
        rise = self._add_bill(load, item, sure, created)
        await self._saved(rise)
        await self.tell()
        return {**self._answer(item), "load": self._load_view(load)}

    async def _op_answer(self, data: dict[str, Any]) -> dict[str, Any]:
        """The answer to the question about an entry ("Da completare")."""
        item = self.book.item(data.get("id"))
        intake.answer(self.book, item, data.get("field"), data.get("value"), self.today())
        await self.silence(None, item["id"])
        self.book.data["messages"] = [
            m
            for m in self.book.messages
            if not (m["what"] == "question" and m["item"] == item["id"])
        ]
        self._ask_next("", item)
        await self.changed()
        await self.tell()
        return self._answer(item)

    async def _op_history_back(self, data: dict[str, Any]) -> dict[str, Any]:
        """ "Aggiungi anche i mesi passati": the payments since the contract began."""
        item = self.book.item(data.get("id"))
        added = self.book.history_back(item, self.today())
        await self.changed()
        return {**self._answer(item), "added": added}

    async def silence(self, load: dict[str, Any] | None, item_id: str = "") -> None:
        """Answered: the messages of a load, or the question of an entry, go from the phones."""

    async def _undo(self, load: dict[str, Any]) -> None:
        undo = load["undo"]
        item = self.book.items.get(load["item"])
        gone: list[dict[str, Any]] = []
        if item is not None:
            mine = set(undo["files"])
            gone = [f for f in item["files"] if f["id"] in mine]
            item["files"] = [f for f in item["files"] if f["id"] not in mine]
            self.book.undo_bill(undo)
            if undo["type"] == "new":
                self.book.drop_automatic(item["id"])
                gone += item["files"]
                self.book.delete_item(item["id"])
            else:
                # Only what is still as this document left it: a later change by hand stays.
                for key, value in undo["after"].items():
                    if item.get(key) == value:
                        old = undo["before"].get(key)
                        if old is None and key not in ("amount", "charge_notice"):
                            item.pop(key, None)
                        else:
                            item[key] = old
        self.book.data["messages"] = [m for m in self.book.messages if m["load"] != load["id"]]
        await self.silence(load, load["item"])
        load.update(status="undone")
        load.pop("undo", None)
        await self.changed()
        for file in gone:
            await self.drop_file(file["file"])

    # ----- checked by a person: the form was filled in from a load -------------------------------

    def _checked(self, data: dict[str, Any]) -> dict[str, Any] | None:
        """The load a form was opened from. Only one that waits."""
        if not data.get("load"):
            return None
        load = self._load(data["load"])
        if load["status"] not in ("check", "ask", "failed"):
            raise ExpenseError("not_found", 404)
        return load

    async def _op_item_save(self, data: dict[str, Any]) -> dict[str, Any]:
        load = self._checked(data)
        new = not data.get("id")
        result = await super()._op_item_save(data)
        if load is not None:
            await self.silence(load)
            item = self.book.item(result["item"]["id"])
            undo = {"type": "new"} if new else {"type": "update", "before": {}, "after": {}}
            self._finish(load, "saved" if new else "updated", item, undo)
            await self.changed()
            result.update(self._answer(item))
        return result

    async def _op_payment_save(self, data: dict[str, Any]) -> dict[str, Any]:
        load = self._checked(data)
        result = await super()._op_payment_save(data)
        if load is not None:
            await self.silence(load)
            payment = self.book.payments[result["id"]]
            undo = {"type": "bill", "payment": result["id"], "old": None, "before": {}, "after": {}}
            self._finish(load, "bill", self.book.item(payment["item"]), undo)
            load["paid"] = {"amount": payment["amount"], "date": payment["date"]}
            await self.changed()
        return result

    # ----- the secret address --------------------------------------------------------------------

    async def _op_token(self, data: dict[str, Any]) -> dict[str, Any]:
        """A new secret for the address automations send documents to. Only its hash is kept."""
        if data.get("remove"):
            self.book.data.pop("token", None)
            await self.changed()
            return {"removed": True}
        token = secrets.token_urlsafe(32)
        self.book.data["token"] = hashlib.sha256(token.encode()).hexdigest()
        await self.changed()
        return {"path": self.secret_path(token)}

    def secret_path(self, token: str) -> str:
        return f"/api/family_hub/expenses_files/{token}"

    def is_token(self, token: str) -> bool:
        stored = str(self.book.data.get("token") or "")
        digest = hashlib.sha256(token.encode()).hexdigest()
        return hmac.compare_digest(stored, digest) and self.book.enabled

    # ----- phones with the permission ------------------------------------------------------------

    async def run_outside(
        self, op: str, data: Any, edit: bool, known: set[str], device: str = ""
    ) -> Any:
        result = await super().run_outside(op, data, edit, known, device)
        if op == "state":
            mine = {x["id"] for x in self.loads if device and x["device"] == device}
            # Which phone sent a document is for the adults at home.
            result["loads"] = [
                {**view, "who": view["who"] if view["id"] in mine else ""}
                for view in (result["loads"] if edit else [])
            ]
        return result

    # ----- keeping house -------------------------------------------------------------------------

    def _prune_loads(self) -> None:
        """Only the lines of what is done go; a document that waits stays with its files."""
        limit = (self.now() - timedelta(days=KEEP_DAYS)).isoformat()
        done = [x for x in self.loads if x["status"] in DONE]
        old = {x["id"] for x in done if x["at"] < limit}
        old |= {x["id"] for x in done[: max(0, len(done) - KEEP_LOADS)]}
        self.book.data["loads"] = [x for x in self.loads if x["id"] not in old]

    def _describe(self, data: bytes, mime: str, name: str, kind: str) -> dict[str, Any]:
        file_id = uuid.uuid4().hex
        extension = EXTENSIONS[mime]
        return {
            "id": file_id,
            "file": f"{file_id}.{extension}",
            "name": self.shown_name(name) or f"{kind}.{extension}",
            "mime": mime,
            "size": len(data),
            "kind": kind,
            "added": self.today().isoformat(),
        }

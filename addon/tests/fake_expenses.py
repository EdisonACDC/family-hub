""" "Spese di casa" for the fake Home Assistant: the integration's own code (no Home
Assistant needed), with the files kept in memory and an AI that answers what a test gives it."""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from collections.abc import Callable, Coroutine
from datetime import date, datetime
from pathlib import Path
from typing import Any

PACKAGE = Path(__file__).resolve().parents[2] / "custom_components" / "family_hub" / "expenses"


def _package() -> Any:
    name = "fh_expenses"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, PACKAGE / "__init__.py", submodule_search_locations=[str(PACKAGE)]
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return importlib.import_module(f"{name}.loads")


loads = _package()
ExpenseError = loads.ExpenseError


class FakeExpenses(loads.LoadDesk):  # type: ignore[misc,name-defined]
    def __init__(self, people: Callable[[], list[dict[str, Any]]]) -> None:
        super().__init__()
        self._people = people
        self.files: dict[str, bytes] = {}
        self.day: date | None = None
        self.lang = "it"
        self.land = "IT"
        # What the AI answers, or a list of answers and errors, one for each question.
        self.ai: Any = None
        self.asked: list[tuple[str, int]] = []
        self.jobs: set[asyncio.Task[None]] = set()

    def today(self) -> date:
        return self.day or datetime.now().date()

    def language(self) -> str:
        return self.lang

    def persons(self) -> dict[str, dict[str, Any]]:
        return {p["id"]: p for p in self._people()}

    def country(self) -> str:
        return self.land

    def has_ai(self) -> bool:
        return self.ai is not None

    async def ask(
        self, instructions: str, structure: dict[str, Any], files: list[Any], task: str
    ) -> Any:
        self.asked.append((task, len(files)))
        answer = self.ai.pop(0) if isinstance(self.ai, list) else self.ai
        if isinstance(answer, Exception):
            raise answer
        return answer

    async def write_file(self, name: str, data: bytes) -> None:
        self.files[name] = data

    async def read_file(self, name: str) -> bytes:
        return self.files[name]

    async def drop_file(self, name: str) -> None:
        self.files.pop(name, None)

    async def pause(self, seconds: float) -> None:
        await asyncio.sleep(0.05)

    def spawn(self, job: Coroutine[Any, Any, None]) -> None:
        task = asyncio.get_running_loop().create_task(job)
        self.jobs.add(task)
        task.add_done_callback(self.jobs.discard)

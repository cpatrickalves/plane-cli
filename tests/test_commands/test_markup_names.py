"""Names containing square brackets must survive Rich markup in status messages."""

from __future__ import annotations

import io
from unittest.mock import AsyncMock, patch

import pytest
from rich.console import Console

NAME = "[planecli test] attachments"
CLOSING = "[/red] broken"


def _capture(monkeypatch: pytest.MonkeyPatch) -> io.StringIO:
    import planecli.formatters as fmt

    buf = io.StringIO()
    monkeypatch.setattr(
        fmt,
        "console",
        Console(file=buf, force_terminal=False, color_system=None, width=200),
    )
    return buf


@pytest.mark.parametrize("name", [NAME, CLOSING])
async def test_project_delete_keeps_brackets_in_name(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    from planecli.commands.projects import delete

    buf = _capture(monkeypatch)
    with (
        patch("planecli.commands.projects.get_client"),
        patch("planecli.commands.projects.get_workspace", return_value="ws"),
        patch(
            "planecli.commands.projects.resolve_project_async",
            new_callable=AsyncMock,
            return_value={"id": "p1", "name": name},
        ),
        patch("planecli.commands.projects.run_sdk", new_callable=AsyncMock),
        patch("planecli.cache.invalidate_resource", new_callable=AsyncMock),
    ):
        await delete("p1")

    assert buf.getvalue().strip() == f"Project '{name}' deleted."


@pytest.mark.parametrize("name", [NAME, CLOSING])
async def test_work_item_delete_keeps_brackets_in_name(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    from planecli.commands.work_items import delete

    buf = _capture(monkeypatch)
    with (
        patch("planecli.commands.work_items.get_client"),
        patch("planecli.commands.work_items.get_workspace", return_value="ws"),
        patch(
            "planecli.commands.work_items.resolve_work_item_across_projects_async",
            new_callable=AsyncMock,
            return_value=({"id": "i1", "name": name}, "p1"),
        ),
        patch("planecli.commands.work_items.run_sdk", new_callable=AsyncMock),
        patch("planecli.cache.invalidate_resource", new_callable=AsyncMock),
    ):
        await delete("ABC-13")

    assert buf.getvalue().strip() == f"Work item '{name}' deleted."


@pytest.mark.parametrize(
    ("module", "resolver"),
    [
        ("labels", "resolve_label_async"),
        ("states", "resolve_state_async"),
        ("modules", "resolve_module_async"),
        ("cycles", "resolve_cycle_async"),
    ],
)
async def test_resource_delete_keeps_brackets_in_name(
    monkeypatch: pytest.MonkeyPatch, module: str, resolver: str
) -> None:
    import importlib

    mod = importlib.import_module(f"planecli.commands.{module}")
    buf = _capture(monkeypatch)
    with (
        patch(f"planecli.commands.{module}.get_client"),
        patch(f"planecli.commands.{module}.get_workspace", return_value="ws"),
        patch(
            f"planecli.commands.{module}.resolve_project_async",
            new_callable=AsyncMock,
            return_value={"id": "p1"},
        ),
        patch(
            f"planecli.commands.{module}.{resolver}",
            new_callable=AsyncMock,
            return_value={"id": "r1", "name": NAME},
        ),
        patch(f"planecli.commands.{module}.run_sdk", new_callable=AsyncMock),
        patch("planecli.cache.invalidate_resource", new_callable=AsyncMock),
    ):
        await mod.delete("r1", project="ABC")

    label = module[:-1].capitalize()
    assert buf.getvalue().strip() == f"{label} '{NAME}' deleted."

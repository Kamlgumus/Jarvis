"""Arac katalogu ve onay (guvenlik) mantigi."""
from __future__ import annotations

from jarvis import tools


def test_all_schemas_have_parameters():
    for schema in tools.TOOL_SCHEMAS:
        assert schema["name"]
        assert schema["description"]
        assert schema["parameters"]["type"] == "object"
        assert isinstance(schema["parameters"]["properties"], dict)


def test_tool_names_are_unique():
    names = [t["name"] for t in tools.TOOL_SCHEMAS]
    assert len(names) == len(set(names))


def test_dangerous_tools_require_confirmation():
    for name in ("delete_file", "run_shell", "power"):
        assert name in tools.CONFIRM_REQUIRED
        res = tools.run_tool(name, {"path": "/tmp/x"}, approved=False)
        assert res["requires_confirm"] is True
        assert res["ok"] is False


def test_safe_tool_runs_without_confirmation():
    res = tools.run_tool("system_info", {}, approved=False)
    assert res["ok"] is True
    assert "OS:" in res["result"]


def test_unknown_tool_is_reported():
    res = tools.run_tool("yok_boyle_bir_arac", {})
    assert res["ok"] is False


def test_notes_tool_roundtrip():
    tools.run_tool("notes", {"action": "remember", "text": "sifre testi abc"}, approved=True)
    res = tools.run_tool("notes", {"action": "recall", "query": "sifre"}, approved=True)
    assert "sifre testi abc" in res["result"]

import pytest

from tools.base_tool import BaseTool, ToolResult, ToolStatus
from tools.tool_registry import ToolRegistry


class _Tool(BaseTool):
    name = "fake"
    capability = "image_generation"
    capabilities = ["text_to_image"]

    def execute(self, inputs):
        return ToolResult(success=True)


class _OwnStatus(_Tool):
    def get_status(self):
        return ToolStatus.AVAILABLE


class _Stock(_Tool):
    capabilities = ["search_image", "stock_image"]


class _Render(_Tool):
    capability = "video_post"


@pytest.mark.parametrize("tool", [_Tool, _OwnStatus])
def test_generators_are_refused_when_off(monkeypatch, tool):
    monkeypatch.setenv("OPENMONTAGE_AI_MEDIA", "off")
    assert tool().get_status() == ToolStatus.UNAVAILABLE
    result = tool().execute({})
    assert not result.success and "turned off" in result.error


@pytest.mark.parametrize("tool", [_Stock, _Render])
def test_other_tools_still_run_when_off(monkeypatch, tool):
    monkeypatch.setenv("OPENMONTAGE_AI_MEDIA", "off")
    assert tool().get_status() == ToolStatus.AVAILABLE
    assert tool().execute({}).success


def test_generators_run_when_on(monkeypatch):
    monkeypatch.setenv("OPENMONTAGE_AI_MEDIA", "on")
    assert _Tool().execute({}).success


def test_shipped_config_is_off(monkeypatch):
    monkeypatch.delenv("OPENMONTAGE_AI_MEDIA")
    assert _Tool().get_status() == ToolStatus.UNAVAILABLE


def test_every_real_generator_is_refused(monkeypatch):
    monkeypatch.setenv("OPENMONTAGE_AI_MEDIA", "off")
    registry = ToolRegistry()
    registry.discover()
    makes = {"text_to_image", "text_to_video", "image_to_video", "generate_image", "text_to_3d", "avatar_video", "lip_sync"}
    tools = [t for t in registry._tools.values() if makes & set(t.capabilities) and t.provider != "selector"]
    assert len(tools) > 60
    assert [t.name for t in tools if t.execute({}).success or t.get_status() == ToolStatus.AVAILABLE] == []
    assert all("turned off" in t.execute({}).error for t in tools)

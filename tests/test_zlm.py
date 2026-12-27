import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from zephyr import zlm

REGISTRY_URL = "https://raw.githubusercontent.com/DeyanM1/ZephyrLibraries/refs/heads/main/zephyrLibraryRegistry.json"


@pytest.fixture
def setup_zlm(tmp_path, monkeypatch):
    zephyr_path = tmp_path / "Zephyr"
    zephyr_path.mkdir()
    project_path = tmp_path / "project"
    project_path.mkdir()
    monkeypatch.setattr(zlm, "getZephyrPath", lambda: zephyr_path)
    zlm.initStructure()
    runner = CliRunner()
    registry_data = {
        "name": "test-registry",
        "url": REGISTRY_URL,
        "version": "1.0.0",
        "registry": [
            {"name": "demo", "version": "1.0.0", "url": "https://example.test/demo.py"},
            {"name": "other", "version": "1.0.0", "url": "https://example.test/other.py"},
        ],
    }

    def fake_get(url, **kwargs):
        if url == REGISTRY_URL:
            return SimpleNamespace(
                text=json.dumps(registry_data),
                json=lambda: registry_data,
                raise_for_status=lambda: None,
            )
        return SimpleNamespace(
            text=f"# content from {url}\n",
            raise_for_status=lambda: None,
        )

    monkeypatch.setattr(zlm.requests, "get", fake_get)
    return SimpleNamespace(
        root=tmp_path,
        zephyr_path=zephyr_path,
        project_path=project_path,
        registry_data=registry_data,
        runner=runner,
    )


def test_real_registry_url_and_registry_schema():
    registry = zlm.fetchNewRegistry(REGISTRY_URL)
    assert registry["name"] == "official"
    assert registry["url"] == REGISTRY_URL
    assert isinstance(registry["registry"], list)
    for library in registry["registry"]:
        zlm.validateLibrary(library)


def test_registry_install_list_upgrade_rename_and_remove(setup_zlm):
    ctx = setup_zlm
    result = ctx.runner.invoke(zlm.app, ["registry", "install", REGISTRY_URL])
    assert result.exit_code == 0, result.output
    index = ctx.zephyr_path / "registry.json"
    entries = json.loads(index.read_text())
    assert entries == [{"name": "test-registry", "url": REGISTRY_URL}]

    result = ctx.runner.invoke(zlm.app, ["registry", "list"])
    assert result.exit_code == 0, result.output
    assert "test-registry" in result.output
    assert "Registries listed: 1/1" in result.output

    result = ctx.runner.invoke(zlm.app, ["registry", "install", "--upgrade"])
    assert result.exit_code == 0, result.output
    assert "Successfully installed 1/1" in result.output

    ctx.registry_data["name"] = "renamed-registry"
    result = ctx.runner.invoke(zlm.app, ["registry", "install", "--upgrade"])
    assert result.exit_code == 0, result.output
    assert json.loads(index.read_text()) == [{"name": "renamed-registry", "url": REGISTRY_URL}]
    assert not (ctx.zephyr_path / "registries" / "test-registry.json").exists()
    assert (ctx.zephyr_path / "registries" / "renamed-registry.json").exists()

    result = ctx.runner.invoke(zlm.app, ["registry", "remove", "renamed-registry"])
    assert result.exit_code == 0, result.output
    assert "Successfully removed 1/1" in result.output
    assert json.loads(index.read_text()) == []


def test_registry_upgrade_requires_installed_registry_and_install_requires_input(setup_zlm):
    ctx = setup_zlm
    result = ctx.runner.invoke(zlm.app, ["registry", "install", "--upgrade"])
    assert result.exit_code == 0, result.output  # empty installed set is a no-op
    assert "Successfully installed 0/0" in result.output

    result = ctx.runner.invoke(zlm.app, ["registry", "install"])
    assert result.exit_code != 0
    assert "provide registry URLs or use --upgrade" in result.output


def test_library_local_install_duplicate_upgrade_current_newer_remove(setup_zlm):
    ctx = setup_zlm
    assert zlm.installRegistry(REGISTRY_URL)
    result = ctx.runner.invoke(zlm.app, ["install", "demo", "--path", str(ctx.project_path)])
    assert result.exit_code == 0, result.output
    index = ctx.project_path / ".zephyr" / "libraries.json"
    library_file = ctx.project_path / ".zephyr" / "libraries" / "demo.py"
    assert json.loads(index.read_text()) == [
        {"name": "demo", "version": "1.0.0", "registry": "test-registry"}
    ]
    assert library_file.exists()
    assert "Libraries installed: 1/1" in result.output

    result = ctx.runner.invoke(zlm.app, ["install", "demo", "--path", str(ctx.project_path)])
    assert result.exit_code == 1
    assert "already installed" in result.output

    result = ctx.runner.invoke(zlm.app, ["install", "--upgrade", "--path", str(ctx.project_path)])
    assert result.exit_code == 0, result.output
    assert "Libraries upgraded: 0/1" in result.output

    ctx.registry_data["registry"][0]["version"] = "2.0.0"
    # Refresh the locally installed registry like an actual registry upgrade.
    assert zlm.installRegistry(REGISTRY_URL, upgrade=True)
    result = ctx.runner.invoke(zlm.app, ["install", "--upgrade", "--path", str(ctx.project_path)])
    assert result.exit_code == 0, result.output
    assert "Libraries upgraded: 1/1" in result.output
    assert json.loads(index.read_text())[0]["version"] == "2.0.0"

    result = ctx.runner.invoke(zlm.app, ["list", "--path", str(ctx.project_path)])
    assert result.exit_code == 0, result.output
    assert "demo" in result.output and "Libraries listed: 1/1" in result.output

    result = ctx.runner.invoke(zlm.app, ["remove", "demo", "--path", str(ctx.project_path)])
    assert result.exit_code == 0, result.output
    assert "Libraries removed: 1/1" in result.output
    assert json.loads(index.read_text()) == []
    assert not library_file.exists()


def test_global_install_upgrade_remove_uses_zephyr_root(setup_zlm):
    ctx = setup_zlm
    assert zlm.installRegistry(REGISTRY_URL)
    result = ctx.runner.invoke(zlm.app, ["install", "--global", "demo"])
    assert result.exit_code == 0, result.output
    index = ctx.zephyr_path / "libraries.json"
    library_file = ctx.zephyr_path / "libraries" / "demo.py"
    assert json.loads(index.read_text())[0]["name"] == "demo"
    assert library_file.exists()

    result = ctx.runner.invoke(zlm.app, ["install", "--global", "--upgrade"])
    assert result.exit_code == 0, result.output
    assert "Libraries upgraded: 0/1" in result.output

    result = ctx.runner.invoke(zlm.app, ["list", "--global"])
    assert result.exit_code == 0, result.output
    assert "demo" in result.output

    result = ctx.runner.invoke(zlm.app, ["remove", "--global", "demo"])
    assert result.exit_code == 0, result.output
    assert json.loads(index.read_text()) == []
    assert not library_file.exists()


def test_install_upgrade_without_names_and_remove_failures(setup_zlm):
    ctx = setup_zlm
    result = ctx.runner.invoke(zlm.app, ["install", "--upgrade", "--path", str(ctx.project_path)])
    assert result.exit_code == 0, result.output
    assert "Libraries upgraded: 0/0" in result.output

    result = ctx.runner.invoke(zlm.app, ["install"])
    assert result.exit_code != 0
    assert "provide library names or use --upgrade" in result.output

    result = ctx.runner.invoke(zlm.app, ["remove", "absent", "--path", str(ctx.project_path)])
    assert result.exit_code == 1
    assert "Libraries removed: 0/1" in result.output


def test_validation_rejects_unsafe_and_invalid_registry_libraries():
    with pytest.raises(zlm.RegistryError, match="Unsafe library name"):
        zlm.validateLibrary({"name": "../bad", "url": "https://example.test/bad", "version": "1.0.0"})
    with pytest.raises(zlm.RegistryError, match="Invalid version"):
        zlm.validateLibrary({"name": "bad", "url": "https://example.test/bad", "version": "not-a-version"})
    with pytest.raises(zlm.RegistryError, match="Unsafe registry name"):
        zlm.validateRegistry({"name": "../bad", "url": "https://example.test/registry"})


def test_all_command_help_is_available(setup_zlm):
    runner = setup_zlm.runner
    commands = [
        [], ["install", "--help"], ["remove", "--help"], ["list", "--help"],
        ["registry", "--help"], ["registry", "install", "--help"],
        ["registry", "remove", "--help"], ["registry", "list", "--help"],
    ]
    for command in commands:
        result = runner.invoke(zlm.app, command or ["--help"])
        assert result.exit_code == 0, (command, result.output)

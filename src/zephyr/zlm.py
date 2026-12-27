# Zephyr Library Manager


import json
import os
import platform
import re
import subprocess
from pathlib import Path
from typing import Annotated, Literal

import requests
import typer
from colorama import Fore, just_fix_windows_console
from packaging.version import InvalidVersion, Version
from rich.console import Console
from rich.markup import escape
from rich.table import Table

ENV_VAR = "ZEPHYR_LIB_PATH"
DEFAULT_REGISTRY_URL = "https://raw.githubusercontent.com/DeyanM1/ZephyrLibraries/refs/heads/main/zephyrLibraryRegistry.json"
DEFAULT_LIBRARY = "base"
NAME_PATTERN = r"[A-Za-z0-9][A-Za-z0-9._-]*"

app = typer.Typer(help="Install or remove libraries.", no_args_is_help=True, context_settings={"help_option_names": ["-h", "--help"]})
registry = typer.Typer(help="Manage library registries.", no_args_is_help=True)
app.add_typer(registry, name="registry")

# Only used by the package commands
PathOpt = Annotated[str | None, typer.Option("--path", help="Specify a custom path.")]
GlobalOpt = Annotated[bool, typer.Option("--global", help="Perform the operation globally.")]
UpgradeOpt = Annotated[bool, typer.Option("--upgrade", help="Reinstall an installed package; libraries upgrade only when a newer version is available.")]
LibraryInstallResult = Literal[False, True, "current", "upgraded"]


class RegistryError(Exception):
    pass


# ---------- Output ----------

def printStatus(color: str, tag: str, message: str) -> None:
    print(f"{color}[{tag}] {message}{Fore.RESET}")


def printInfo(message: str) -> None:
    printStatus(Fore.YELLOW, "INFO", message)


def printComplete(message: str) -> None:
    printStatus(Fore.GREEN, "COMPLETE", message)


def printFailed(message: str) -> None:
    printStatus(Fore.RED, "FAILED", message)


def describeError(e: Exception) -> str:
    if isinstance(e, RegistryError):
        return str(e)
    if isinstance(e, OSError):
        return f"File system error: {e}"
    return f"Unexpected error: {type(e).__name__}: {e}"


# ---------- Package commands ----------

@app.command()
def install(libraries: Annotated[list[str], typer.Argument()] = [], path: PathOpt = None, global_flag: GlobalOpt = False, upgrade: UpgradeOpt = False):
    """Install libraries."""
    if not libraries and not upgrade:
        raise typer.BadParameter("provide library names or use --upgrade")
    if upgrade and not libraries:
        zephyrPath = getZephyrPath()
        indexPath = zephyrPath / "libraries.json" if global_flag else (Path(path) if path else Path.cwd()) / ".zephyr" / "libraries.json"
        try:
            libraries = [entry["name"] for entry in loadLocalLibraries(indexPath)]
        except Exception as e:
            printFailed(f"Could not load libraries: {describeError(e)}")
            raise typer.Exit(1) from e
    results = [installLibrary(library, global_flag, upgrade=upgrade, path=path) for library in libraries]
    count = sum(result is True for result in results)
    if upgrade:
        count = sum(result == "upgraded" for result in results)
    print()
    label = "Libraries upgraded" if upgrade else "Libraries installed"
    printComplete(f"{label}: {count}/{len(libraries)}")
    if any(not result for result in results):
        raise typer.Exit(1)


@app.command()
def remove(libraries: Annotated[list[str], typer.Argument(...)], path: PathOpt = None, global_flag: GlobalOpt = False):
    """Remove libraries."""
    count = sum(removeLibrary(library, global_flag, path) for library in libraries)
    print()
    printComplete(f"Libraries removed: {count}/{len(libraries)}")
    if count != len(libraries):
        raise typer.Exit(1)


@app.command("list")
def listLibs(path: PathOpt = None, global_flag: GlobalOpt = False):
    """List libraries"""
    listLibraries(global_flag, path)


# ---------- Registry commands ----------

@registry.command("install")
def registry_install(urls: Annotated[list[str], typer.Argument(help="URLs of the registries")] = [], upgrade: UpgradeOpt = False):
    """Install registries."""
    if not urls and not upgrade:
        raise typer.BadParameter("provide registry URLs or use --upgrade")
    if upgrade and not urls:
        try:
            urls = [entry["url"] for entry in loadLocalRegistry(getZephyrPath() / "registry.json")]
        except Exception as e:
            printFailed(f"Could not load registries: {describeError(e)}")
            raise typer.Exit(1) from e
    count = sum(installRegistry(url, upgrade=upgrade) for url in urls)

    print()
    printComplete(f"Successfully installed {count}/{len(urls)}")
    if count != len(urls):
        raise typer.Exit(1)


@registry.command("remove")
def registry_remove(names: Annotated[list[str], typer.Argument(..., help="Names of the registries to remove")]):
    """Remove registries."""
    count = sum(removeRegistry(name) for name in names)

    print()
    printComplete(f"Successfully removed {count}/{len(names)}")
    if count != len(names):
        raise typer.Exit(1)


@registry.command("list")
def registry_list():
    """List installed registries."""
    if not listRegistries():
        raise typer.Exit(1)


# ---------- Library actions ---------

def validateLibrary(data) -> None:
    if not isinstance(data, dict):
        raise RegistryError("Library must be a JSON object")

    for key in ("name", "url", "version"):
        if not isinstance(data.get(key), str):
            raise RegistryError(f"Field '{key}' is missing or not a string")

    # the name is used as a file name
    if not re.fullmatch(NAME_PATTERN, data["name"]):
        raise RegistryError(f"Unsafe library name: {data['name']!r}")

    try:
        Version(data["version"])
    except InvalidVersion as e:
        raise RegistryError(f"Invalid version: {data['version']!r}") from e


def validateInstalledLibrary(data) -> None:
    if not isinstance(data, dict):
        raise RegistryError("Library must be a JSON object")

    for key in ("name", "version", "registry"):
        if not isinstance(data.get(key), str):
            raise RegistryError(f"Field '{key}' is missing or not a string")

    # the name is used as a file name
    if not re.fullmatch(NAME_PATTERN, data["name"]):
        raise RegistryError(f"Unsafe library name: {data['name']!r}")

    try:
        Version(data["version"])
    except InvalidVersion as e:
        raise RegistryError(f"Invalid version: {data['version']!r}") from e


def loadLocalLibraries(path: Path) -> list:
    if not path.exists():
        return []  # first run

    try:
        with path.open("r", encoding="utf-8") as f:
            index = json.load(f)
    except ValueError as e:  # broken JSON or encoding
        raise RegistryError(f"{path} is corrupted: {e}") from e

    if not isinstance(index, list):
        raise RegistryError(f"{path} must contain a list")

    for entry in index:
        validateInstalledLibrary(entry)

    return index


def fetchNewLibrary(name: str) -> dict:
    zephyrPath = getZephyrPath()
    registryPath = zephyrPath / "registries"
    localRegistry = loadLocalRegistry(zephyrPath / "registry.json")

    for entry in localRegistry:
        registryFile = registryPath / f"{entry['name']}.json"

        try:
            with registryFile.open("r", encoding="utf-8") as f:
                registryData = json.load(f)
        except (OSError, ValueError) as e:
            raise RegistryError(f"Could not read registry '{entry['name']}': {e}") from e

        validateRegistry(registryData)

        libraries = registryData.get("registry")
        if not isinstance(libraries, list):
            raise RegistryError(f"Registry '{entry['name']}' has an invalid library list")

        for library in libraries:
            validateLibrary(library)
            if library["name"] == name:
                return {**library, "registry": entry["name"]}

    raise RegistryError(f"Library '{name}' was not found in any installed registry")


def installLibrary(
    name: str,
    global_flag: bool,
    upgrade: bool = False,
    path: Path | str | None = None ) -> LibraryInstallResult:
    """Install a library, optionally upgrading an installed copy when newer."""
    try:
        printStatus(Fore.MAGENTA, "INSTALLING", f"Installing library: {name}")

        zephyrPath = getZephyrPath()
        if global_flag:
            folderPath = zephyrPath / "libraries"
            indexPath = zephyrPath / "libraries.json"
        else:
            basePath = (Path(path) if path else Path.cwd()) / ".zephyr"
            folderPath = basePath / "libraries"
            indexPath = basePath / "libraries.json"

        localLibraries = loadLocalLibraries(indexPath)
        new = fetchNewLibrary(name)
        libName, version = new["name"], new["version"]
        old = next((e for e in localLibraries if e["name"] == libName), None)

        if old and not upgrade:
            raise RegistryError(f"A library named '{libName}' is already installed")
        if old and upgrade and Version(version) <= Version(old["version"]):
            printInfo(f"{libName} is already up to date")
            return "current"

        try:
            response = requests.get(new["url"], timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            raise RegistryError(f"Request failed: {e}") from e

        localLibraries = [e for e in localLibraries if e is not old]
        localLibraries.append({"name": libName, "version": version, "registry": new["registry"]})

        # local install creates .zephyr/libraries automatically
        if not global_flag:
            folderPath.mkdir(parents=True, exist_ok=True)

        # library file first, so the index never points to a missing file
        (folderPath / f"{libName}.py").write_text(response.text, encoding="utf-8")
        writeJson(indexPath, localLibraries)

        action = "upgraded" if old else "installed"
        printComplete(f"Successfully {action} {libName} {version}")
        return "upgraded" if old else True

    except Exception as e:  # noqa: BLE001
        printFailed(f"{name}: {describeError(e)}")
        return False


def removeLibrary(name: str, global_flag: bool, path: Path | str | None = None) -> bool:
    try:
        printStatus(Fore.MAGENTA, "REMOVING", f"Removing library: {name}")
        zephyrPath = getZephyrPath()
        if global_flag:
            folderPath = zephyrPath / "libraries"
            indexPath = zephyrPath / "libraries.json"
        else:
            basePath = (Path(path) if path else Path.cwd()) / ".zephyr"
            folderPath = basePath / "libraries"
            indexPath = basePath / "libraries.json"

        localLibraries = loadLocalLibraries(indexPath)
        entry = next((e for e in localLibraries if e["name"] == name), None)
        if entry is None:
            raise RegistryError("Library is not installed")

        # index first, then the file (reverse order of installing)
        writeJson(indexPath, [e for e in localLibraries if e is not entry])
        (folderPath / f"{entry['name']}.py").unlink(missing_ok=True)

        printComplete(f"Successfully removed {entry['name']}")
        return True

    except Exception as e:  # noqa: BLE001
        printFailed(f"{name}: {describeError(e)}")
        return False


def listLibraries(global_flag: bool, path: Path | str | None = None) -> bool:
    try:
        zephyrPath = getZephyrPath()
        if global_flag:
            indexPath = zephyrPath / "libraries.json"
        else:
            basePath = (Path(path) if path else Path.cwd()) / ".zephyr"
            indexPath = basePath / "libraries.json"

        localLibraries = loadLocalLibraries(indexPath)

        if not localLibraries:
            printInfo("No libraries installed")
            printComplete("Libraries listed: 0/0")
            return True

        table = Table(title="Installed Libraries")
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("Version", style="green", justify="right")
        table.add_column("Registry", style="blue", overflow="fold")

        for entry in sorted(localLibraries, key=lambda e: e["name"].casefold()):
            table.add_row(escape(entry["name"]), escape(entry["version"]), escape(entry["registry"]))

        Console().print(table)
        printComplete(f"Libraries listed: {len(localLibraries)}/{len(localLibraries)}")
        return True

    except Exception as e:  # noqa: BLE001
        printFailed(describeError(e))
        return False


# ---------- Registry files ----------

def validateRegistry(data) -> None:
    if not isinstance(data, dict):
        raise RegistryError("Registry must be a JSON object")

    for key in ("name", "url"):
        if not isinstance(data.get(key), str):
            raise RegistryError(f"Field '{key}' is missing or not a string")

    # the name is used as a file name
    if not re.fullmatch(NAME_PATTERN, data["name"]):
        raise RegistryError(f"Unsafe registry name: {data['name']!r}")


def fetchNewRegistry(url: str) -> dict:
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
    # must come first: it is a subclass of RequestException
    except requests.exceptions.JSONDecodeError as e:
        raise RegistryError(f"Response is not valid JSON: {e}") from e
    except requests.RequestException as e:
        raise RegistryError(f"Request failed: {e}") from e

    validateRegistry(data)
    return data


def loadLocalRegistry(path: Path) -> list:
    if not path.exists():
        return []  # first run

    try:
        with path.open("r", encoding="utf-8") as f:
            index = json.load(f)
    except ValueError as e:  # broken JSON or encoding
        raise RegistryError(f"{path} is corrupted: {e}") from e

    if not isinstance(index, list):
        raise RegistryError(f"{path} must contain a list")

    for entry in index:
        validateRegistry(entry)

    return index


def writeJson(path: Path, data) -> None:
    # write to a temp file first, so a crash can't leave a half-written file
    tmpPath = path.with_name(path.name + ".tmp")
    try:
        with tmpPath.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmpPath, path)
    finally:
        tmpPath.unlink(missing_ok=True)


def findEntry(index: list, name: str) -> dict | None:
    return next((e for e in index if e["name"].casefold() == name.casefold()), None)


# ---------- Registry actions ----------

def installRegistry(url: str, upgrade: bool = False) -> bool:
    """Install a registry, replacing an installed registry when upgrade is enabled."""
    try:
        printStatus(Fore.MAGENTA, "INSTALLING", f"Installing registry: {url}")

        zephyrPath = getZephyrPath()
        indexPath = zephyrPath / "registry.json"
        folderPath = zephyrPath / "registries"
        folderPath.mkdir(parents=True, exist_ok=True)

        localRegistry = loadLocalRegistry(indexPath)
        new = fetchNewRegistry(url)
        name = new["name"]
        old = findEntry(localRegistry, name)
        # A registry may have changed its name. Match the old installation by
        # the URL the user supplied so --upgrade can replace it cleanly.
        if old is None and upgrade:
            old = next((entry for entry in localRegistry if entry["url"] == url), None)
        if old and not upgrade:
            raise RegistryError(f"A registry named '{name}' is already installed")
        if old is None and upgrade:
            raise RegistryError(f"No installed registry matches '{url}'")

        localRegistry = [e for e in localRegistry if e is not old]
        localRegistry.append({"name": name, "url": new["url"]})

        # registry file first, so the index never points to a missing file
        writeJson(folderPath / f"{name}.json", new)
        writeJson(indexPath, localRegistry)
        if old and old["name"] != name:
            (folderPath / f"{old['name']}.json").unlink(missing_ok=True)

        action = "upgraded" if old else "installed"
        printComplete(f"Successfully {action} {name}")
        return True

    except Exception as e:  # noqa: BLE001
        printFailed(f"{url}: {describeError(e)}")
        return False


def removeRegistry(name: str) -> bool:
    try:
        printStatus(Fore.MAGENTA, "REMOVING", f"Removing registry: {name}")
        zephyrPath = getZephyrPath()
        indexPath = zephyrPath / "registry.json"

        localRegistry = loadLocalRegistry(indexPath)
        entry = findEntry(localRegistry, name)
        if entry is None:
            raise RegistryError("Registry is not installed")

        # index first, then the file (reverse order of installing)
        writeJson(indexPath, [e for e in localRegistry if e is not entry])
        (zephyrPath / "registries" / f"{entry['name']}.json").unlink(missing_ok=True)

        printComplete(f"Successfully removed {entry['name']}")
        return True

    except Exception as e:  # noqa: BLE001
        printFailed(f"{name}: {describeError(e)}")
        return False


def listRegistries() -> bool:
    try:
        localRegistry = loadLocalRegistry(getZephyrPath() / "registry.json")

        if not localRegistry:
            printInfo("No registries installed")
            printComplete("Registries listed: 0/0")
            return True

        table = Table(title="Installed Registries")
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("URL", style="blue", overflow="fold")

        for entry in sorted(localRegistry, key=lambda e: e["name"].casefold()):
            table.add_row(escape(entry["name"]), escape(entry["url"]))

        Console().print(table)
        printComplete(f"Registries listed: {len(localRegistry)}/{len(localRegistry)}")
        return True

    except Exception as e:  # noqa: BLE001
        printFailed(describeError(e))
        return False


# ---------- Setup ----------

def getShellConfig() -> Path:
    fileName = ".zshrc" if os.environ.get("SHELL", "").endswith("zsh") else ".bashrc"
    return Path.home() / fileName


def readEnvVar() -> str | None:
    """Read ZEPHYR_LIB_PATH from the Windows user environment or the shell config."""
    if platform.system() == "Windows":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:  # type: ignore
                value, _ = winreg.QueryValueEx(key, ENV_VAR)  # type: ignore
                return value
        except FileNotFoundError:
            return None

    shellConfig = getShellConfig()
    if not shellConfig.exists():
        return None

    with shellConfig.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if line.startswith(f"export {ENV_VAR}="):
                return line.split("=", 1)[1].strip().strip('"')

    return None


def setZephyrPath() -> None:
    if readEnvVar():
        return

    printInfo("Zephyr ENV VAR missing. Installing...")

    if platform.system() == "Windows":
        libPath = Path.home() / "AppData" / "Local" / "Zephyr"
        libPath.mkdir(parents=True, exist_ok=True)
        subprocess.run(["setx", ENV_VAR, str(libPath)], check=True, capture_output=True)
    else:
        libPath = Path.home() / ".config" / "Zephyr"
        libPath.mkdir(parents=True, exist_ok=True)
        with getShellConfig().open("a", encoding="utf-8") as f:
            f.write(f'\nexport {ENV_VAR}="{libPath}"\n')

    printComplete("Zephyr Path set successfully")


def getZephyrPath() -> Path:
    value = readEnvVar()
    if not value:
        raise RegistryError(f"Environment variable {ENV_VAR} not found")
    return Path(value)


def initStructure() -> None:
    zephyrPath = getZephyrPath()
    regPath: Path = zephyrPath / "registries"
    localRegPath = zephyrPath / "registry.json"
    libPath: Path = zephyrPath / "libraries"
    localLibPath: Path = zephyrPath / "libraries.json"

    regPath.mkdir(parents=True, exist_ok=True)
    libPath.mkdir(parents=True, exist_ok=True)

    if not localRegPath.exists():
        printInfo("Uninitialized Registry Structure")
        writeJson(localRegPath, [])
        printComplete("Successfully set up Registry Structure")

    if not localLibPath.exists():
        printInfo("Uninitialized Library Structure")
        writeJson(localLibPath, [])
        printComplete("Successfully set up Library Structure")


def installDefaults() -> None:
    """Ensure the official registry and base library are installed globally."""
    zephyrPath = getZephyrPath()
    registryIndex = loadLocalRegistry(zephyrPath / "registry.json")
    installedRegistry = next(
        (entry for entry in registryIndex if entry["url"] == DEFAULT_REGISTRY_URL),
        None,
    )
    if installedRegistry is None and not installRegistry(DEFAULT_REGISTRY_URL):
        raise RegistryError("Could not install the default registry")

    libraries = loadLocalLibraries(zephyrPath / "libraries.json")
    installedBase = any(entry["name"] == DEFAULT_LIBRARY for entry in libraries)
    if not installedBase and not installLibrary(DEFAULT_LIBRARY, global_flag=True):
        raise RegistryError("Could not install the default base library")


def main() -> None:
    just_fix_windows_console()

    try:
        setZephyrPath()
        initStructure()
        installDefaults()
        app()
    except Exception as e:  # noqa: BLE001
        printFailed(describeError(e))
        raise SystemExit(1)


def start() -> None:
    main()


if __name__ == "__main__":
    main()

# Zephyr Library Manager


import json
import os
import platform
import re
import subprocess
from pathlib import Path
from typing import Annotated

import requests
import typer
from colorama import Fore, just_fix_windows_console
from packaging.version import InvalidVersion, Version
from rich.console import Console
from rich.markup import escape
from rich.table import Table
import zephyr

ENV_VAR = "ZEPHYR_LIB_PATH"
NAME_PATTERN = r"[A-Za-z0-9][A-Za-z0-9._-]*"

app = typer.Typer(help="Install, remove or update libraries.", no_args_is_help=True, context_settings={"help_option_names": ["-h", "--help"]})
registry = typer.Typer(help="Manage library registries.", no_args_is_help=True)
app.add_typer(registry, name="registry")

# Only used by the package commands
PathOpt = Annotated[str | None, typer.Option("--path", help="Specify a custom path.")]
GlobalOpt = Annotated[bool, typer.Option("--global", help="Perform the operation globally.")]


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
def install(libraries: list[str] | None = typer.Argument(None), path: PathOpt = None, global_flag: GlobalOpt = False):
    """Install libraries."""
    printInfo("Installing libraries is not implemented yet")


@app.command()
def remove(libraries: list[str] = typer.Argument(...), path: PathOpt = None, global_flag: GlobalOpt = False):
    """Remove libraries."""
    printInfo("Removing libraries is not implemented yet")


@app.command()
def update(libraries: list[str] | None = typer.Argument(None), path: PathOpt = None, global_flag: GlobalOpt = False):
    """Update libraries."""
    printInfo("Updating libraries is not implemented yet")


# ---------- Registry commands ----------

@registry.command("install")
def registry_install(urls: list[str] = typer.Argument(..., help="URLs of the registries")):
    """Install registries."""
    count = sum(installRegistry(url) for url in urls)
    
    print()
    printComplete(f"Successfully installed {count}/{len(urls)}")
    if count != len(urls):
        raise typer.Exit(1)


@registry.command("remove")
def registry_remove(names: list[str] = typer.Argument(..., help="Names of the registries to remove")):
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


@registry.command("update")
def registry_update():
    """Update all registries."""
    if not updateRegistries():
        raise typer.Exit(1)


# ---------- Registry files ----------

def validateRegistry(data) -> None:
    if not isinstance(data, dict):
        raise RegistryError("Registry must be a JSON object")

    for key in ("name", "url", "version"):
        if not isinstance(data.get(key), str):
            raise RegistryError(f"Field '{key}' is missing or not a string")

    # the name is used as a file name
    if not re.fullmatch(NAME_PATTERN, data["name"]):
        raise RegistryError(f"Unsafe registry name: {data['name']!r}")

    try:
        Version(data["version"])
    except InvalidVersion as e:
        raise RegistryError(f"Invalid version: {data['version']!r}") from e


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

def installRegistry(url: str, updateName: str | None = None) -> bool:
    """Install a registry from url. If updateName is set, update that registry."""
    try:
        if updateName is None:
            printStatus(Fore.MAGENTA, "INSTALLING", f"Installing registry: {url}")
        else:
            printStatus(Fore.MAGENTA, "UPDATING", f"Updating registry: {updateName}")

        zephyrPath = getZephyrPath()
        indexPath = zephyrPath / "registry.json"
        folderPath = zephyrPath / "registries"
        folderPath.mkdir(parents=True, exist_ok=True)

        localRegistry = loadLocalRegistry(indexPath)
        new = fetchNewRegistry(url)
        name, version = new["name"], new["version"]
        old = findEntry(localRegistry, name)

        if updateName is None:  # normal install
            if old:
                raise RegistryError(f"A registry named '{name}' is already installed")
        else:  # update
            if old is None or name != updateName:
                raise RegistryError(f"Expected installed registry '{updateName}', got '{name}'")
            if Version(version) <= Version(old["version"]):
                raise RegistryError(f"Version {version} is not newer than {old['version']}")

        localRegistry = [e for e in localRegistry if e is not old]
        localRegistry.append({"name": name, "url": new["url"], "version": version})

        # registry file first, so the index never points to a missing file
        writeJson(folderPath / f"{name}.json", new)
        writeJson(indexPath, localRegistry)

        action = "installed" if updateName is None else "updated"
        printComplete(f"Successfully {action} {name} {version}")
        return True

    except Exception as e:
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

    except Exception as e:
        printFailed(f"{name}: {describeError(e)}")
        return False


def listRegistries() -> bool:
    try:
        localRegistry = loadLocalRegistry(getZephyrPath() / "registry.json")

        if not localRegistry:
            printInfo("No registries installed")
            return True

        table = Table(title="Installed Registries")
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("Version", style="green", justify="right")
        table.add_column("URL", style="blue", overflow="fold")

        for entry in sorted(localRegistry, key=lambda e: e["name"].casefold()):
            table.add_row(escape(entry["name"]), escape(entry["version"]), escape(entry["url"]))

        Console().print(table)
        return True

    except Exception as e:
        printFailed(describeError(e))
        return False


def updateRegistries() -> bool:
    try:
        localRegistry = loadLocalRegistry(getZephyrPath() / "registry.json")
    except Exception as e:
        printFailed(f"Could not load registries: {describeError(e)}")
        return False

    updated = current = failed = 0

    for entry in localRegistry:
        name = entry["name"]
        try:
            remote = fetchNewRegistry(entry["url"])

            if Version(remote["version"]) <= Version(entry["version"]):
                printInfo(f"{name} is up to date")
                current += 1
            elif installRegistry(entry["url"], updateName=name):
                updated += 1
            else:
                failed += 1

        except Exception as e:  # one broken registry must not stop the others
            printFailed(f"{name}: {describeError(e)}")
            failed += 1

    print()
    printComplete(f"Updated: {updated}, up to date: {current}, failed: {failed}")
    return failed == 0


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

   
    


def main() -> None:
    just_fix_windows_console()

    try:
        setZephyrPath()
        initStructure()
        app()
    except Exception as e:
        printFailed(describeError(e))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
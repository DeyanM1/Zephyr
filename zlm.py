# Zephyr Library Manager


import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path
from typing import Annotated

import requests
from rich.color import name
import typer
from colorama import Fore, just_fix_windows_console
from packaging.version import InvalidVersion, Version
from rich.console import Console
from rich.markup import escape
from rich.table import Table

ENV_VAR = "ZEPHYR_LIB_PATH"
NAME_PATTERN = r"[A-Za-z0-9][A-Za-z0-9._-]*"

app = typer.Typer(help="Install, remove or update libraries.", no_args_is_help=True, context_settings={"help_option_names": ["-h", "--help"]})
registry = typer.Typer(help="Manage library registries.", no_args_is_help=True)
app.add_typer(registry, name="registry")

# Only used by the package commands
PathOpt = Annotated[str | None, typer.Option("--path", help="Specify a custom path.")]
GlobalOpt = Annotated[bool, typer.Option("--global", help="Perform the operation globally.")]
UpgradeOpt = Annotated[bool, typer.Option("--upgrade", help="Upgrade if newer version is available")]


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


# ---------- Library commands ----------

@app.command()
def install(libraries: Annotated[list[str], typer.Argument(None)], path: PathOpt = None, global_flag: GlobalOpt = False):
    """Install libraries."""
    for library in libraries:
        installLibrary(library, global_flag, path)


@app.command()
def remove(libraries: Annotated[list[str], typer.Argument(None)], path: PathOpt = None, global_flag: GlobalOpt = False):
    """Remove libraries."""
    for library in libraries:
        removeLibrary(library, global_flag, path)


@app.command("list")
def listLibs(global_flag: GlobalOpt = False):
    """List libraries"""
    listLibraries(global_flag)

# ---------- Registry commands ----------

@registry.command("install")
def registry_install(urls: Annotated[list[str], typer.Argument(..., help="URLs of the registries")]):
    """Install registries."""
    count = sum(installRegistry(url) for url in urls)
    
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



def writeJson(path: Path, data) -> None:
    # write to a temp file first, so a crash can't leave a half-written file
    tmpPath = path.with_name(path.name + ".tmp")
    try:
        with tmpPath.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmpPath, path)
    finally:
        tmpPath.unlink(missing_ok=True)


# ---------- Registry -------

def load_local_registry():
    ZephyrPath = getZephyrPath()
    registryPath = ZephyrPath / "registry.json"

    try:
        with open(registryPath, "r") as f:
            localRegistry: list[dict[str, str]] = json.load(f)
    except json.JSONDecodeError as e:
        printFailed(f"Invalid JSON in Registry at: {registryPath}, line {e.lineno}, column {e.colno}: {e.msg}")
        sys.exit()

    for entry in localRegistry:
        if not "name" in entry or not "url" in entry:
            printFailed("Registry couldnt be loaded missing fields: name or url")

    return localRegistry

def append_local_registry(newRegistry: list[dict[str, str]]):
    ZephyrPath: Path = getZephyrPath()
    registryPath = ZephyrPath / "registry.json"

    try:
        data = json.dumps(newRegistry, indent=2, ensure_ascii=False, allow_nan=False)
        tmp = registryPath / ".tmp"
    
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(data)
        os.replace(tmp, registryPath)
        
    except (TypeError, ValueError) as e:
        printFailed(f"Error in new Registry")
    except OSError as e:
        printFailed(f"Couldnt write to registry.json! {e}")

def create_new_registry(url):
    response d
    
    
    
def fetch_registry(url):
    

def fetch_registry_entry(url):
    response = requests.get(url)
    if response.status_code != 200:
        printFailed(f"Couldnt fetch registry: {url}")

    newRegistry: dict[str, str] = response.json()

    for key in ("name", "url"):
        if key not in newRegistry:
            printFailed(f"Registry is missing requiered field: {key} ({url})")
        if not isinstance(newRegistry.get(key), str):
            printFailed(f"{key} in registry isnt a string! {url}")

    if not re.fullmatch(NAME_PATTERN, newRegistry["name"]):
        printFailed(f"Registry name doesnt match requirements! {url}")

    return newRegistry


    

def installRegistry(url: str, update_flag: bool):
    
    localRegistry = load_local_registry()

    # fetch new registry
    newRegistry = fetch_registry_entry(url)

    if not update_flag:
        for registry in localRegistry:
            if registry["name"] == newRegistry["name"]: 
                if registry["url"] == newRegistry["url"]:
                    printFailed(f"Registry already installed")
                else:
                    printFailed(f"A registry with the same name is already installed! {registry["url"]}")

        localRegistry.append(newRegistry)
        append_local_registry(localRegistry)
        
    else:
        registryFound = False
        for registry in localRegistry:
            if registry["name"] == newRegistry["name"]:
                registryFound = True

        if not registryFound:
            printFailed(f"Registry not installed! {newRegistry["url"]}")

    create_new_registry(newRegistry["url"])
    
    


    
    with open()

    
            
            
        
    if newRegistry["name"] in localRegistry
    
    
    
    
    


# ---------- Setup ----------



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


    fileName = ".zshrc" if os.environ.get("SHELL", "").endswith("zsh") else ".bashrc"
    shellConfig = Path.home() / fileName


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
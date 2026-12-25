# Zephyr Library Manager

import argparse
import os
import platform
import subprocess
from pathlib import Path
from typing import Annotated, Optional

import requests
import typer
from colorama import Fore


def installLib(libs: list[str], path: Path):  
    url = "https://raw.githubusercontent.com/DeyanM1/ZephyrLibraries/refs/heads/main/lib/"

    if not (path / "base.py").exists():
        libs.insert(0, "base.py")

    libsToInstallCount = len(libs)
    successInstalledLibsCount = 0
    for library in libs:
        library = library.replace("\n", "")
        library = library.lstrip().rstrip()
        
        print(f"{Fore.MAGENTA}[INSTALL] Installing {library}{Fore.RESET}")
        newPath = path / library

        response = requests.get(url + library)
        
        if response.status_code == 200:
            # Get the content of the file
            file_content = response.text
            with newPath.open("w") as w:
                w.writelines(file_content)

            with (path / "libs.txt").open("r") as f:
                contentLibs = f.readlines()

            if f"{library}\n" not in contentLibs:
                contentLibs.append(f"{library}\n")

            with (path / "libs.txt").open("w") as f:
                f.writelines(contentLibs)

            print(f"{Fore.GREEN}[COMPLETE] Installed {library}{Fore.RESET}")
            successInstalledLibsCount += 1
                
        else:
            print(f"{Fore.RED}[ERROR] Failed to install {library}. Status code: {response.status_code}{Fore.RESET}")

    print(f"\n{Fore.GREEN}[COMPLETE] Successfully installed {successInstalledLibsCount}/{libsToInstallCount}{Fore.RESET}")

def removeLib(libs: list[str], path: Path):

    with (path / "libs.txt").open("r") as f:
        libFileLibs = f.readlines()


    libsToRemoveCount = len(libs)
    libsRemoved = 0

    for library in libs:
        fileToRemove = path / library


        if fileToRemove.exists():
            fileToRemove.unlink()

            libFileLibs.remove(f"{library}\n")
            print(f"{Fore.GREEN}[COMPLETE] Removed {library}{Fore.RESET}")
            libsRemoved += 1
        else:
            print(f"{Fore.RED}[ERROR] Failed to remove {library}. library not found{Fore.RESET}")

    with (path / "libs.txt").open("w") as f:
        f.writelines(libFileLibs)

    
    print(f"\n{Fore.GREEN}[COMPLETE] Successfully removed {libsRemoved}/{libsToRemoveCount}{Fore.RESET}")


def updateAll(libs, path: Path):
    libFilePath = path / "libs.txt"

    with libFilePath.open("r") as f:
        libsFromFile = f.readlines()

    libsFromFile.pop(0)


    if libs == []:
        install(libsFromFile, path)
    else:
        libsToInstall = []
        for lib in libs:
            if f"{lib}\n" in libsFromFile:
                libsToInstall.append(lib)
            else:   
                print(f"{Fore.RED}[ERROR] Library not installed: {lib}.{Fore.RESET}")

        install(libsToInstall, path)
        

def installRegistry(regs: list[str]):
    createRegistryFile()
    
    

def createRegistryFile():
    setPath()
    
    filename = "registry.json"
    path: Path = getZephyrPath() / filename
    registryFolderPath = getZephyrPath() / "registries"
    urlBlank = "https://raw.githubusercontent.com/DeyanM1/ZephyrLibraries/refs/heads/main/blankRegistry.json"

    if not registryFolderPath.exists():
        registryFolderPath.parent.mkdir(exist_ok=True)
        registryFolderPath.mkdir()
    
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        path.touch()

        response = requests.get(urlBlank)
        if response.status_code == 200:
            # Get the content of the file
            file_content = response.text
            with path.open("w") as w:
                w.writelines(file_content)

        print(f"{Fore.GREEN}[COMPLETE] Successfully installed Registry File. {Fore.RESET}")

    

        
    

def createLibFile(libsPath: Path):
    filename = "libs.txt"
    path = libsPath / filename

    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    
        with path.open("w") as f:
            lines = ["# Installed Zephyr Libraries\n"]
            f.writelines(lines)

def setPath():
    # Detect OS
    system_os = platform.system()

    # Windows: check if global/user environment variable already exists
    if system_os == "Windows":
        import winreg

        def env_var_exists(name: str):
            try:
                # Check user environment variables
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key: # type: ignore
                    winreg.QueryValueEx(key, name) # type: ignore
                    return True
            except FileNotFoundError:
                return False

    else:
        # Linux/macOS: check if variable already set in shell config
        shell_config = Path.home() / ".bashrc"
        if os.environ.get("SHELL", "").endswith("zsh"):
            shell_config = Path.home() / ".zshrc"

        def env_var_exists(name: str):
            if not shell_config.exists():
                return False
            with shell_config.open("r") as f:
                for line in f:
                    if line.strip().startswith(f"export {name}="):
                        return True
            return False

    # Only set the variable if it does not exist globally
    if not env_var_exists("ZEPHYR_LIB_PATH"):
        print(f"{Fore.YELLOW}[INFO] Zephyr ENV VAR missing. Installing...")

        # Determine Zephyr library path
        if system_os == "Windows":
            username = os.getlogin()
            zephyr_lib_path = Path(f"C:/Users/{username}/AppData/local/Zephyr")
        else:
            zephyr_lib_path = Path.home() / ".config" / "Zephyr"

        # Create the directory if missing
        if not zephyr_lib_path.exists():
            zephyr_lib_path.mkdir(parents=True, exist_ok=True)

        # Set environment variable globally
        if system_os == "Windows":
            subprocess.run(
                ["setx", "ZEPHYR_LIB_PATH", str(zephyr_lib_path)],
                shell=True,
                check=True
            )
            print(f"{Fore.GREEN}[COMPLETE] Zephyr Path set successfully {Fore.RESET}")
        else:
            line = f'export ZEPHYR_LIB_PATH="{zephyr_lib_path}"\n'
            with shell_config.open("a") as fa: # type: ignore
                fa.write(line)
            print(f"Added ZEPHYR_LIB_PATH to {shell_config}") # type: ignore

    else:
        pass

def getZephyrPath() -> Path:
    system_os = platform.system()

    # Windows: read from registry (user-level environment variable)
    if system_os == "Windows":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key: # type: ignore
                path_str, _ = winreg.QueryValueEx(key, "ZEPHYR_LIB_PATH") # type: ignore
        except FileNotFoundError:
            pass
            #raise RuntimeError("Global environment variable ZEPHYR_LIB_PATH not found.")
    else:
        # Linux/macOS: read from shell config (~/.bashrc or ~/.zshrc)
        shell_config = Path.home() / ".bashrc"
        if os.environ.get("SHELL", "").endswith("zsh"):
            shell_config = Path.home() / ".zshrc"

        if not shell_config.exists():
            raise RuntimeError(f"Shell config {shell_config} does not exist.")

        path_str = None
        with shell_config.open("r") as f:
            for line in f:
                line = line.strip()
                if line.startswith("export ZEPHYR_LIB_PATH="):
                    path_str = line.split("=", 1)[1].strip().strip('"')
                    break

        if path_str is None:
            pass
            #raise RuntimeError("Global environment variable ZEPHYR_LIB_PATH not found in shell config.")

    return Path(path_str) # type: ignore





app = typer.Typer(help="Install or remove or upgrade libraries.", no_args_is_help=True)
registry = typer.Typer(help="Manage library registries.", no_args_is_help=True)

app.add_typer(registry, name="registry") 

PathOpt = Annotated[Optional[str], typer.Option("--path", help="Specify a custom path.")]
GlobalOpt = Annotated[bool, typer.Option("--global", help="Perform the operation globally.")]


@registry.command("install")
def registryInstall(url: str):
    installRegistry([])






def preparePath(customPath: Optional[str], global_flag: bool) -> Path:
    setPath()

    if global_flag:
        path = getZephyrPath()
    elif customPath:
        path = Path(customPath)
        if not path.is_absolute():
            path = path.resolve()
            if not path.exists():
                print(f"{Fore.RED}[ERROR] Path doesn't exist{Fore.RESET}")
                raise typer.Exit(code=1)
    else:
        path = Path.cwd() / "lib"

    createLibFile(path)
    return path


@app.command()
def install(
    libraries: Optional[list[str]] = typer.Argument(None, help="Libraries to install."),
    path: PathOpt = None,
    global_flag: GlobalOpt = False):
    """Install libraries."""
    installLib(libraries or [], preparePath(path, global_flag))


@app.command()
def remove(
    libraries: list[str] = typer.Argument(..., help="Libraries to remove."),
    path: PathOpt = None,
    global_flag: GlobalOpt = False ):
    """Remove libraries."""
    removeLib(libraries, preparePath(path, global_flag))


@app.command()
def update(
    libraries: Optional[list[str]] = typer.Argument(None, help="Libraries to update. Empty means all."),
    path: PathOpt = None,
    global_flag: GlobalOpt = False ):
    """Update libraries."""
    updateAll(libraries or [], preparePath(path, global_flag))


def start():
    app()


if __name__ == "__main__":
    start()
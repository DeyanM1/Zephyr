# Zephyr Library Manager (ZLM)
 
`zlm` installs, updates and removes Zephyr libraries. It is installed automatically with Zephyr:
 
```bash
pip install zephyr-lang
```
 
See [Running Scripts](../overview.md) for the requirements.
 
## Understanding Libraries
 
- Libraries add new variable types to Zephyr.
- You must import a library into your program before you can use it.
- Libraries are Python files that run on your computer, so only import ones you trust.
 
## Usage
 
```
zlm [-h] [--path PATH] [--global] {install,remove,update} [libraries ...]
```
 
| Argument        | Meaning                                                        |
| --------------- | -------------------------------------------------------------- |
| `install`       | Downloads and installs libraries.                              |
| `remove`        | Removes installed libraries.                                   |
| `update`        | Downloads installed libraries again.                           |
| `libraries`     | One or more file names, including `.py`, such as `GPIO.py`.    |
| `--path PATH`   | Uses an existing folder instead of `./lib`.                    |
| `--global`      | Uses the global library folder. This overrides `--path`.       |
| `-h`, `--help`  | Shows the help message and exits.                              |
 
`install` and `update` need an internet connection.
 
## Installing Libraries
 
### Local Installation
 
Open a terminal in the folder of your `.zph` file and run:
 
```bash
zlm install GPIO.py
```
 
This installs the library into `./lib/` and records it in `./lib/libs.txt`. The folder is created if needed.
 
`zlm` also installs `base.py` if it is missing. Libraries depend on it, so keep it in the same folder.
 
You can install several libraries at once:
 
```bash
zlm install GPIO.py python.py system.py
```
 
### Custom Folder
 
```bash
zlm install --path src/lib/ GPIO.py
```
 
The folder given with `--path` must already exist if it is a relative path.
 
### Global Installation
 
Global libraries are available to all your Zephyr projects:
 
```bash
zlm install --global GPIO.py
```
 
| System          | Global library folder                |
| --------------- | ------------------------------------ |
| Windows         | `%USERPROFILE%\AppData\Local\Zephyr\libraries` |
| Linux and macOS | `~/.config/Zephyr/libraries/`        |
 
!!! note "Environment variable"
    The first time you install, remove or update a library, `zlm` sets `ZEPHYR_LIB_PATH` to the global folder, even for a local installation. On Linux and macOS it adds a line to `~/.bashrc`, or to `~/.zshrc` if you use zsh.
 
## Updating Libraries
 
```bash
zlm update            # all libraries listed in libs.txt
zlm update GPIO.py    # only this library
```
 
`update` only works for libraries listed in `libs.txt`. Add `--global` or `--path` to update libraries in those locations.
 
## Removing Libraries
 
```bash
zlm remove GPIO.py
zlm remove --global GPIO.py
```
 
This deletes the file and removes it from `libs.txt`. Use the same `--global` or `--path` option as when you installed it.
 
## Using Libraries
 
Import a library with the built-in `LIB` command:
 
```zephyr
__ ? LIB:GPIO.py;
```
 
Zephyr finds the file in one of three ways.
 
### Bare Name
 
A file name without any folders. Zephyr searches:
 
1. the global library folder
2. the `lib/` folder next to the current `.zph` file
 
The first match wins. This is the recommended way to use official libraries.
 
```zephyr
__ ? LIB:GPIO.py;
```
 
### Relative Path
 
A path with a folder in it. It is resolved from the folder of the current `.zph` file, not from the folder your terminal is in.
 
```zephyr
__ ? LIB:./myLibs/GPIO.py;
__ ? LIB:../shared/GPIO.py;
```
 
### Absolute Path
 
A full path, used exactly as written:
 
```zephyr
__ ? LIB:/home/user/libs/GPIO.py;
```
 
If the file cannot be found, Zephyr raises error 116 (see [Errors](../Errors.md)).
 
## Project Layout
 
```
my_project/
├── main.zph
└── lib/
    ├── libs.txt
    ├── base.py
    ├── GPIO.py
    └── system.py
```
 
## Creating Custom Libraries
 
You can write your own libraries in Python. See [Developing Libraries](99-DevelopeLibraries.md).
 
## Summary
 
| Task               | Command                             |
| ------------------ | ----------------------------------- |
| Install locally    | `zlm install LIB.py`                |
| Install to folder  | `zlm install --path src/lib/ LIB.py` |
| Install globally   | `zlm install --global LIB.py`       |
| Update all         | `zlm update`                        |
| Remove             | `zlm remove LIB.py`                 |
| Use in a program   | `__ ? LIB:LIB.py;`                  |

# Zephyr Library Manager (ZLM)

The Zephyr Library Manager (`zlm`) installs, upgrades, lists, and removes Zephyr libraries and registries. Install Zephyr with pip, then run the `zlm` command:

```bash
pip install zephyr-lang
zlm --help
```

On setup, ZLM adds the official registry and globally installs its `base` library if either is missing. The official registry is [ZephyrLibraries](https://raw.githubusercontent.com/DeyanM1/ZephyrLibraries/refs/heads/main/zephyrLibraryRegistry.json).

## Libraries

A library adds variable types and commands to Zephyr. Libraries are Python files that run on your computer, so only install libraries you trust. To use one in a program, import it with `LIB`:

```zephyr
__ ? LIB:GPIO;
```

ZLM records installed libraries in `libraries.json`. Project libraries are stored in `.zephyr/libraries/` beside your project. Global libraries are stored in `$ZEPHYR_LIB_PATH/libraries/`; the global index is `$ZEPHYR_LIB_PATH/libraries.json`.

The `base` library is installed globally by default during setup. It provides shared functionality used by other libraries.

### Install

Install one or more libraries from an installed registry:

```bash
zlm install GPIO
zlm install GPIO python system
```

By default, libraries are installed for the current project. Use `--path` to select the project directory, or `--global` to install for all projects:

```bash
zlm install --path /path/to/project GPIO
zlm install --global GPIO
```

A library that is already installed is an error unless `--upgrade` is supplied.

### Upgrade

`--upgrade` checks registry versions and installs a library only when the registry has a newer version:

```bash
zlm install --upgrade GPIO
zlm install --global --upgrade
zlm install --path /path/to/project --upgrade
```

When no library names are provided with `--upgrade`, ZLM checks every library in the selected install location. Up-to-date libraries are successful no-ops and do not count as upgraded in the completion total. For example, `Libraries upgraded: 0/1` means one library was checked and none needed an upgrade.

### List and remove

List installed libraries in the current project or a selected project, or list global libraries:

```bash
zlm list
zlm list --path /path/to/project
zlm list --global
```

Remove libraries by name:

```bash
zlm remove GPIO
zlm remove --path /path/to/project GPIO
zlm remove --global GPIO
```

## Registries

A registry is a JSON catalog of libraries. Install a registry by URL, then install its libraries by name:

```bash
zlm registry install https://example.com/registry.json
zlm install GPIO
```

The official registry from ZephyrLibraries is configured during setup. Registry data and its index are stored in `$ZEPHYR_LIB_PATH/registries/` and `$ZEPHYR_LIB_PATH/registry.json`.

List or remove registries by their installed name:

```bash
zlm registry list
zlm registry remove official
```

Install a registry that is already installed with `--upgrade`. Upgrading replaces its registry data and can update its installed name:

```bash
zlm registry install --upgrade https://example.com/registry.json
```

If no URL is provided with `--upgrade`, ZLM upgrades every installed registry:

```bash
zlm registry install --upgrade
```

## Environment setup

ZLM reads the global data directory from `ZEPHYR_LIB_PATH`. On first startup, it creates the default directory and configures the environment variable when it is missing. The default directory is `%USERPROFILE%\AppData\Local\Zephyr` on Windows and `~/.config/Zephyr` on Linux and macOS.

## Command tree

```text
zlm
├── install [LIBRARY...]
│   ├── --path PATH
│   ├── --global
│   └── --upgrade
├── remove LIBRARY... [--path PATH] [--global]
├── list [--path PATH] [--global]
└── registry
    ├── install [URL...] [--upgrade]
    ├── remove NAME...
    └── list
```

Run `zlm COMMAND --help` for details about a command. Run `zlm registry COMMAND --help` for registry command details. The top-level `zlm --help` lists the main commands.

## Creating custom libraries

You can write libraries in Python. See [Developing Libraries](99-DevelopeLibraries.md).

![Zephyr](https://github.com/DeyanM1/Zephyr/blob/main/docs/assets/img/Github-Title.png?raw=true)

[![PyPI](https://img.shields.io/pypi/v/zephyr-lang?logo=pypi&logoColor=white&color=8B5CF6)](https://pypi.org/project/zephyr-lang/)
[![License: MIT](https://img.shields.io/badge/License-MIT-64748B)](https://github.com/DeyanM1/Zephyr/blob/main/LICENCE)


Zephyr is a **variable-based programming language** designed for simplicity and efficiency. Its minimalistic syntax lets you define and manipulate variables, perform calculations, and structure programs with loops, functions and conditional logic.

!!! note "In active development"
    Zephyr is still evolving, so features and syntax may change.

## Why Zephyr?

Programming languages often hide the low-level details of how they handle code. By focusing on variables as a central concept, Zephyr gives a clear, hands-on view of how code is parsed, compiled and executed.

## Key features

- **Variable-centric design:** variables are the primary building blocks of code.
- **Educational focus:** learn or teach parsing and compiling in a practical way.
- **Libraries:** extend the language and manage them with the Zephyr Library Manager.

## Who is it for?

- Intermediate developers who want to understand programming language design
- Experienced professionals who want to teach or experiment with compilation
- Curious learners interested in how languages work behind the scenes

## Installation

Zephyr requires Python 3.14 or newer and supports Windows, Linux and macOS.

```bash
pip install zephyr-lang
```

This installs the dependencies and two command-line tools:

| Command | Description |
| ------- | ----------- |
| `zcli`  | Command-line interface and program execution |
| `zlm`   | Zephyr Library Manager |

## Your first program

Save this as `main.zph`:

```zephyr
message # PT:Hello World!;
message ? push:;
```

Then run it:

```bash
zcli main.zph
```

Run `zcli` without a file to open the interactive environment.

## File extensions

| Extension | Purpose |
| --------- | ------- |
| `.zph`    | Zephyr code files |
| `.zsrc`   | Zephyr source files |
| `.zpkg`   | Zephyr package files |

## Project

Zephyr is maintained by its creator, Deyan Markov, and external pull requests are not accepted at this time. It is released under the [MIT License](https://github.com/DeyanM1/Zephyr/blob/main/LICENCE).

[GitHub](https://github.com/DeyanM1/Zephyr) · [PyPI](https://pypi.org/project/zephyr-lang/)

[Continue with the syntax overview](overview.md){ .md-button .md-button--primary }
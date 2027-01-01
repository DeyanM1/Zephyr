![www](https://github.com/DeyanM1/Zephyr/blob/main/docs/assets/img/Github-Title.png?raw=true)


[![PyPI](https://img.shields.io/pypi/v/zephyr-lang?style=for-the-badge&logo=pypi&logoColor=white&color=8B5CF6)](https://pypi.org/project/zephyr-lang/)
[![Last Commit](https://img.shields.io/github/last-commit/DeyanM1/Zephyr?style=for-the-badge&logo=github&color=64748B)](https://github.com/DeyanM1/Zephyr/commits/main/)
[![Documentation](https://img.shields.io/badge/Documentation-Online-D946EF?style=for-the-badge&logo=readthedocs&logoColor=white)](https://deyan.is-a.dev/Zephyr/)
[![Stars](https://img.shields.io/github/stars/DeyanM1/Zephyr?style=for-the-badge&logo=github&color=64748B)](https://github.com/DeyanM1/Zephyr/stargazers)


## Introduction

Zephyr is a variable-based programming language designed for simplicity and efficiency. In Zephyr, all variables are lowercase, and the syntax is minimalistic, allowing you to define and manipulate variables, perform calculations, and structure your programs using loops, functions, and conditional logic.


### Vision and Purpose
Welcome to the Zephyr project! My goal is to create the world's first variable-based programming language, designed to provide an innovative and intuitive approach to understanding the inner workings of programming languages. This language is tailored for intermediate to professional developers who want to deepen their knowledge of how programming languages parse, compile, and execute code.

### Why This Language?
Programming languages often abstract away the low-level details of how they handle code, making it challenging for developers to fully grasp the mechanics of compilation and execution. With Zephyr, I aim to bridge this gap. By focusing on variables as a central concept, this language provides developers with a clear, hands-on perspective on how code is processed under the hood.

### Key Features
- Variable-Centric Design: A unique syntax and structure that revolve around variables as the primary building blocks of code.
- Educational Focus: Ideal for developers who want to learn or teach the concepts of parsing and compiling in a practical way.
- Comprehensive Documentation: The language comes with detailed, beginner-friendly, and well-organized documentation to help users understand its syntax, features, and concepts thoroughly.

### Who Is It For?
This language is intended for:

- Intermediate developers who want to expand their understanding of programming language design.
- Experienced professionals exploring innovative ways to teach or experiment with compilation processes.
- Curious learners interested in diving deeper into how programming languages work behind the scenes.


---

## Installation

Zephyr requires Python 3.14 or newer and supports Windows, Linux, and
macOS.

### Install via pip

The recommended installation method is through PyPI:

``` bash
pip install zephyr-lang
```

The installation automatically installs the required dependencies and
provides access to the Zephyr command-line tools.

### Available Commands

Zephyr provides two command-line tools:

  Command   Description
  --------- -----------------------------------------------------
  `zcli`    Zephyr command-line interface and program execution
  `zlm`     Zephyr Library Manager

To launch the interactive environment, run:

``` bash
zcli
```

For additional installation and configuration information, refer to the
[official documentation](https://deyan.is-a.dev/Zephyr/).

## Getting Started

Getting started with Zephyr requires only a source file. No project
initialization command or predefined directory structure is required.

### Create Your First Program

Create a file named `main.zph` and add the following code:

``` zephyr
message # PT:Hello World!;
message ? push:;
```

This program defines a text variable named `message` and uses the `push`
operation to output its contents.

### Run Your Program

Zephyr programs are executed through `zcli`.

To execute an individual source file, provide its path:

``` bash
zcli ./main.zph
```

Zephyr uses the project directory to execute the program and work with
its associated files and libraries.

### Interactive Environment

Zephyr includes an interactive command-line environment.

Start it by running `zcli` without any arguments:

``` bash
zcli
```

This opens the interactive environment, allowing you to work with Zephyr
directly without specifying a source file.

### File Extensions

Zephyr uses three dedicated file extensions:

  Extension   Purpose
  ----------- ----------------------
  `.zph`      Zephyr code files
  `.zsrc`     Zephyr source files
  `.zpkg`     Zephyr package files

For a deeper introduction to the language syntax, variables, operations,
and program structures, visit the [official
documentation](https://deyan.is-a.dev/Zephyr/).

## Documentation

The official Zephyr documentation provides a comprehensive reference for
the language, its syntax, features, and tooling.

[**Read the Zephyr Documentation**](https://deyan.is-a.dev/Zephyr/)

The documentation covers:

-   **Language Syntax:** Syntax rules, variable definitions, and
    operations.
-   **Data Types:** Variables, lists, functions, loops, conditional
    objects, and other supported types.
-   **Control Flow:** Conditional execution and iteration.
-   **Built-in Functionality:** Mathematical operations, random number
    generation, file management, and other built-ins.
-   **Library System:** Library installation, management, and
    integration.
-   **ZLM:** Documentation for the Zephyr Library Manager.
-   **Library Development:** Instructions for developing custom Zephyr
    libraries.
-   **Error Reference:** Explanations of language errors and
    troubleshooting.

The documentation also includes practical examples to help you
understand and apply the language's features.

## Development

Zephyr is developed in Python and uses [uv](https://docs.astral.sh/uv/)
for dependency management and project workflows.

### Clone the Repository

Clone the repository and navigate into the project directory:

``` bash
git clone https://github.com/DeyanM1/Zephyr.git
cd Zephyr
```

### Set Up the Development Environment

Install the project dependencies using uv:

``` bash
uv sync
uv sync --group tests
```

### Run from Source

You can execute Zephyr directly from the source code without installing
the published package:

``` bash
uv run src/zephyr/zcli.py
```

### Run Tests

Zephyr uses pytest for its test suite. Execute the tests with:

``` bash
uv run pytest
```


### Contributions

Zephyr is currently maintained exclusively by its creator. External
contributions and pull requests are not accepted at this time.

You are welcome to explore the source code and use the repository to
understand the language's implementation.

## License

Zephyr is distributed under the **MIT License**.

You are permitted to use, copy, modify, merge, publish, distribute,
sublicense, and sell copies of the software, subject to the conditions
specified in the license.

The full license text is available in the repository:

[View the MIT
License](https://github.com/DeyanM1/Zephyr/blob/main/LICENCE)

Copyright © 2026 Deyan Markov.

### Project Links

-   [GitHub Repository](https://github.com/DeyanM1/Zephyr)
-   [Official Documentation](https://deyan.is-a.dev/Zephyr/)
-   [PyPI Package](https://pypi.org/project/zephyr-lang/)

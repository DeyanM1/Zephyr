import json
import os
import re
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace
from pathlib import Path

import pytest
from zephyr import zlm

PROGRAMS = Path(__file__).parent / "programs"
PROGRAM_INPUTS = {"user_input": "Ada\n42\n3.5\n"}


def run_zephyr(tmp_path, source, input_text=None):
    program = tmp_path / "case.zph"
    program.write_text(source, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "zephyr.zcli", program],
        stdin=subprocess.DEVNULL if input_text is None else None,
        input=input_text,
        capture_output=True,
        encoding="utf-8",
        timeout=10,
        check=False,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        cwd=tmp_path,
    )


@pytest.mark.parametrize("program", sorted(PROGRAMS.glob("*.zph")), ids=lambda p: p.stem)
def test_program(tmp_path, program):
    file = shutil.copy(program, tmp_path)  # keeps .zsrc files out of the repo
    if program.stem == "builtins_custom_paths":
        (tmp_path / "exports").mkdir()
        (tmp_path / "exports" / "saved.zph").touch()
    data_file = program.with_suffix(".txt")
    if data_file.is_file():
        shutil.copy(data_file, tmp_path)

    program_input = PROGRAM_INPUTS.get(program.stem)

    result = subprocess.run(
        [sys.executable, "-m", "zephyr.zcli", file],
        stdin=subprocess.DEVNULL if program_input is None else None,
        input=program_input,
        capture_output=True,
        encoding="utf-8",
        timeout=10,
        check=False,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr

    output = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout)  # remove colors
    output = output.split("\nCode finished successfully")[0]
    expected = program.with_suffix(".out").read_text(encoding="utf-8")

    assert output.rstrip().splitlines() == expected.rstrip().splitlines()


@pytest.mark.parametrize(
    ("source", "error_text"),
    [
        (
            "value # INT 1;\n",
            "InvalidStructure",
        ),
        (
            "missing ? push:;\n",
            "UndefinedVariable",
        ),
        (
            "value # INT:1;\nvalue ? notAFunction:;\n",
            "UnknownFunction",
        ),
        (
            "value # INT:not-an-integer;\n",
            "ValueError",
        ),
        (
            "value # INT:1;\nvalue ? CT:BOOL;\n",
            "TypeError",
        ),
        (
            "value # INT:10|~1;\nvalue ? w:12;\n",
            "WriteProtection",
        ),
        (
            "value # PT:not-a-number;\nvalue ? CT:INT;\n",
            "ValueError",
        ),
        (
            "items # LIST:INT|1|2;\nitems ? SET:0;\n",
            "ListIndexError",
        ),
        (
            "items # LIST:INT|1|2;\nvalue # INT:0;\nvalue ? w:'items<3>';\n",
            "ListOutOfBounds",
        ),
        (
            "items # LIST:PT|one|two;\nitems ? CVT:INT;\n",
            "ListTypeError",
        ),
        (
            "items # LIST:INT|1|2;\ntarget # INT:0;\nitems ? copy:target;\n",
            "ParamUnsupportedTypeError",
        ),
        (
            "calculation # MO:(1 / 0);\n",
            "ConditionError",
        ),
        (
            "loop # LOOP:missingCondition;\n",
            "ParamUndefinedVariable",
        ),
        (
            "__ ? load:missing.zph;\n",
            "MissingFile",
        ),
        (
            "__ ? LIB:missing.py;\n",
            "MissingFile",
        ),
    ],
)
def test_documented_failure_cases(tmp_path, source, error_text):
    result = run_zephyr(tmp_path, source)
    assert result.returncode != 0
    assert error_text in result.stderr


@pytest.mark.parametrize(
    ("source", "input_text", "expected"),
    [
        ("value # INT:;\nvalue ? INPUT:;\n", "not-an-int\n", "ValueError"),
        ("value # FLOAT:;\nvalue ? INPUT:;\n", "not-a-float\n", "ValueError"),
    ],
)
def test_input_edge_cases(tmp_path, source, input_text, expected):
    result = run_zephyr(tmp_path, source, input_text)
    assert result.returncode != 0
    assert expected in result.stderr


def test_input_eof_is_reported(tmp_path):
    result = run_zephyr(tmp_path, "value # INT:;\nvalue ? INPUT:;\n", "")
    assert result.returncode != 0
    assert "EOFError" in result.stderr


def test_boolean_input(tmp_path):
    result = run_zephyr(
        tmp_path,
        "flag # BOOL:;\nflag ? INPUT:;\n"
        "message # PT:;\nmessage ? w:'flag';\nmessage ? push:;\n",
        "~1\n",
    )
    assert result.returncode == 0
    assert result.stdout.startswith("1\n")


def test_random_integer_and_float_values_stay_in_bounds(tmp_path):
    source_lines = []
    for index in range(20):
        source_lines.extend(
            [
                f"integer{index} # RNG:3|9|INT;",
                f"intValue{index} # INT:;",
                f"intValue{index} ? w:'integer{index}';",
                f"intText{index} # PT:;",
                f"intText{index} ? w:'intValue{index}';",
                f"intText{index} ? push:;",
                f"float{index} # RNG:-2.5|4.5|FLOAT;",
                f"floatValue{index} # FLOAT:;",
                f"floatValue{index} ? w:'float{index}';",
                f"floatText{index} # PT:;",
                f"floatText{index} ? w:'floatValue{index}';",
                f"floatText{index} ? push:;",
            ]
        )
    result = run_zephyr(tmp_path, "\n".join(source_lines) + "\n")
    assert result.returncode == 0, result.stderr
    values = result.stdout.split("\n\n")[0].splitlines()
    integers = [int(value) for value in values[::2]]
    floats = [float(value) for value in values[1::2]]
    assert len(integers) == len(floats) == 20
    assert all(3 <= value <= 9 for value in integers)
    assert all(-2.5 <= value <= 4.5 for value in floats)


def test_random_invalid_ranges_fail(tmp_path):
    result = run_zephyr(tmp_path, "rng # RNG:9|3|INT;\n")
    assert result.returncode != 0
    assert "ValueError" in result.stderr

    source = (
        "rng # RNG:4.5|-2.5|FLOAT;\n"
        "value # FLOAT:;\n"
        "value ? w:'rng';\n"
        "text # PT:;\n"
        "text ? w:'value';\n"
        "text ? push:;\n"
    )
    result = run_zephyr(tmp_path, source)
    assert result.returncode == 0, result.stderr
    value = float(result.stdout.splitlines()[0])
    assert -2.5 <= value <= 4.5


def test_nonzero_builtin_wait(tmp_path):
    started = time.monotonic()
    result = run_zephyr(tmp_path, "__ ? wait:0.08;\n")
    elapsed = time.monotonic() - started
    assert result.returncode == 0
    assert elapsed >= 0.08


def test_successful_library_import_and_use(tmp_path):
    library_dir = tmp_path / "lib"
    library_dir.mkdir()
    shutil.copy(Path(__file__).parents[1] / "src/zephyr/lib/base.py", library_dir)
    (library_dir / "demo.py").write_text(
        "import importlib.util\n"
        "import sys\n"
        "from pathlib import Path\n"
        "base_path = Path(__file__).resolve().parent / 'base.py'\n"
        "spec = importlib.util.spec_from_file_location('base', base_path)\n"
        "base = importlib.util.module_from_spec(spec)\n"
        "sys.modules['base'] = base\n"
        "spec.loader.exec_module(base)\n"
        "ActiveVars, Base, ZCommand = base.ActiveVars, base.Base, base.ZCommand\n"
        "\n"
        "class Demo(Base):\n"
        "    def __init__(self, cmd: ZCommand, activeVars: ActiveVars) -> None:\n"
        "        super().__init__(cmd, activeVars)\n"
        "        self.registerFunc({self.show: ''})\n"
        "\n"
        "    def show(self, cmd: ZCommand, activeVars: ActiveVars) -> None:\n"
        "        print('custom library works')\n"
        "\n"
        "def load() -> dict[str, type]:\n"
        "    return {'DEMO': Demo}\n",
        encoding="utf-8",
    )
    result = run_zephyr(
        tmp_path,
        "__ ? LIB:./lib/demo.py;\n"
        "tool # DEMO:;\n"
        "tool ? show:;\n",
    )
    assert result.returncode == 0, result.stderr
    assert "custom library works" in result.stdout


def test_zlm_http_failure_does_not_install(tmp_path, monkeypatch, capsys):
    zlm.createLibFile(tmp_path)
    (tmp_path / "base.py").write_text("base", encoding="utf-8")
    monkeypatch.setattr(
        zlm.requests,
        "get",
        lambda _: SimpleNamespace(status_code=503, text="unavailable"),
    )
    zlm.install(["unavailable.py"], tmp_path)
    assert not (tmp_path / "unavailable.py").exists()
    assert "[ERROR]" in capsys.readouterr().out


@pytest.mark.parametrize("global_option", [False, True])
def test_zlm_cli_path_options(tmp_path, monkeypatch, global_option):
    custom_path = tmp_path / "custom"
    global_path = tmp_path / "global"
    custom_path.mkdir()
    global_path.mkdir()
    (custom_path / "base.py").write_text("base", encoding="utf-8")
    (global_path / "base.py").write_text("base", encoding="utf-8")
    monkeypatch.setattr(zlm, "setPath", lambda: None)
    monkeypatch.setattr(zlm, "getZephyrPath", lambda: global_path)
    monkeypatch.setattr(
        zlm.requests,
        "get",
        lambda _: SimpleNamespace(status_code=200, text="installed"),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "zlm",
            "install",
            "--path",
            str(custom_path),
            *(["--global"] if global_option else []),
            "cli-demo.py",
        ],
    )
    zlm.start()
    expected_path = global_path if global_option else custom_path
    assert (expected_path / "cli-demo.py").read_text(encoding="utf-8") == "installed"
    other_path = custom_path if global_option else global_path
    assert not (other_path / "cli-demo.py").exists()


def test_delete_failure_is_reported(tmp_path):
    source = "file # FILE:gone.txt;\nfile ? gDEL:;\nfile ? gDEL:;\n"
    result = run_zephyr(tmp_path, source)
    assert result.returncode != 0


def test_rename_collision_overwrites_existing_file(tmp_path):
    (tmp_path / "collision.txt").write_text("occupied", encoding="utf-8")
    source = (
        "file # FILE:source.txt;\n"
        "file ? cSET:content;\n"
        "file ? gRENAME:collision.txt;\n"
    )
    result = run_zephyr(tmp_path, source)
    assert result.returncode == 0
    assert (tmp_path / "collision.txt").read_text(encoding="utf-8") == "content"


def test_file_absolute_path_and_clean_line_variants(tmp_path):
    data = tmp_path / "data.txt"
    data.write_text("  alpha  \n beta \n", encoding="utf-8")
    clean_source = (
        f'file # FILE:{data.as_posix()};\n'
        "text # PT:;\n"
        "file ? cREAD:text|~1;\n"
        "text ? push:;\n"
    )
    clean = run_zephyr(tmp_path, clean_source)
    assert clean.returncode == 0
    assert "alphabeta" in clean.stdout

    raw_source = (
        f'file # FILE:{data.as_posix()};\n'
        "text # PT:;\n"
        "file ? cREAD:text|~0;\n"
        "text ? push:;\n"
    )
    raw = run_zephyr(tmp_path, raw_source)
    assert raw.returncode == 0
    assert "  alpha  \n beta \n" in raw.stdout


def test_animation_clear_screen_and_out_of_range_index(tmp_path):
    clear_source = (
        "animation # AO:One|0|~1;\n"
        "animation ? w:Two;\n"
        "animation ? start:;\n"
    )
    clear = run_zephyr(tmp_path, clear_source)
    assert clear.returncode == 0
    assert "\033[2J\033[H" in clear.stdout

    bad_index = "animation # AO:One;\nanimation ? setIndex:99;\nanimation ? display:;\n"
    result = run_zephyr(tmp_path, bad_index)
    assert result.returncode != 0


def test_animation_playback_timing(tmp_path):
    source = (
        "animation # AO:One|0.05|~0;\n"
        "animation ? w:Two;\n"
        "animation ? w:Three;\n"
        "started # FLOAT:0;\n"
        "animation ? start:;\n"
    )
    started = time.monotonic()
    result = run_zephyr(tmp_path, source)
    elapsed = time.monotonic() - started
    assert result.returncode == 0
    assert elapsed >= 0.12


def test_zlm_install_update_remove(tmp_path, monkeypatch, capsys):
    zlm.createLibFile(tmp_path)
    (tmp_path / "base.py").write_text("base", encoding="utf-8")
    response_text = "installed"
    monkeypatch.setattr(
        zlm.requests,
        "get",
        lambda _: SimpleNamespace(status_code=200, text=response_text),
    )

    zlm.install(["demo.py"], tmp_path)
    assert (tmp_path / "demo.py").read_text(encoding="utf-8") == "installed"
    assert "demo.py\n" in (tmp_path / "libs.txt").read_text(encoding="utf-8")

    response_text = "updated"
    zlm.updateAll(["demo.py"], tmp_path)
    assert (tmp_path / "demo.py").read_text(encoding="utf-8") == "updated"

    zlm.remove(["demo.py"], tmp_path)
    assert not (tmp_path / "demo.py").exists()
    assert "demo.py\n" not in (tmp_path / "libs.txt").read_text(encoding="utf-8")
    capsys.readouterr()


def test_lexer_handles_blank_lines_comments_and_commands_without_final_semicolon(tmp_path):
    result = run_zephyr(
        tmp_path,
        "§ leading comment\n\n"
        "first # PT:one;\n"
        "second # PT:two\n"
        "first ? push:;\n"
        "second ? push:;\n"
    )
    assert result.returncode == 0
    assert "one\ntwo" in result.stdout
    commands = json.loads((tmp_path / "case.zsrc").read_text(encoding="utf-8"))
    assert len(commands) == 4


def test_lexer_preserves_command_before_inline_comment(tmp_path):
    result = run_zephyr(tmp_path, "message # PT:kept; § inline comment\nmessage ? push:;\n")
    assert result.returncode == 0
    assert "kept" in result.stdout


def test_zsrc_and_zpkg_artifacts_are_written(tmp_path):
    result = run_zephyr(
        tmp_path,
        "value # INT:42;\n__ ? export:;\n",
    )
    assert result.returncode == 0
    assert json.loads((tmp_path / "case.zsrc").read_text(encoding="utf-8"))["1"]["func"] == "INT"
    assert (tmp_path / "case.zpkg").is_file()
    assert (tmp_path / "case.zpkg").stat().st_size > 0


def test_interactive_zcli_runs_commands_and_cleans_up(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "zephyr.zcli"],
        input="message # PT:interactive;\nmessage ? push:;\nexit\n",
        capture_output=True,
        encoding="utf-8",
        timeout=10,
        check=False,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        cwd=tmp_path,
    )
    assert result.returncode == 0
    assert "interactive" in result.stdout
    assert "Exiting..." in result.stdout
    assert not (tmp_path / ".temp.zph").exists()
    assert not (tmp_path / ".temp.zsrc").exists()


@pytest.mark.parametrize(
    ("module", "args", "returncode", "output"),
    [
        ("zephyr.zcli", ["--help"], 0, "Run .zph files"),
        ("zephyr.zcli", ["missing.zph"], 0, "does not exist"),
        ("zephyr.zcli", ["notes.txt"], 0, "not a zph file"),
        ("zephyr.zlm", ["--help"], 0, "install"),
        ("zephyr.zlm", ["unknown-action"], 2, "invalid choice"),
    ],
)
def test_cli_argument_validation(tmp_path, module, args, returncode, output):
    if module == "zephyr.zcli" and args == ["notes.txt"]:
        (tmp_path / "notes.txt").touch()
    result = subprocess.run(
        [sys.executable, "-m", module, *args],
        capture_output=True,
        encoding="utf-8",
        timeout=10,
        check=False,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        cwd=tmp_path,
    )
    assert result.returncode == returncode
    assert output in result.stdout + result.stderr


def test_nested_list_index_access(tmp_path):
    result = run_zephyr(
        tmp_path,
        "values # LIST:INT|3|1|2;\n"
        "result # INT:;\n"
        "result ? w:'values<'values<1>'>';\n"
        "result ? CT:PT;\n"
        "result ? push:;\n",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("2\n")


def test_zlm_path_setup_and_readback(tmp_path, monkeypatch):
    monkeypatch.setattr(zlm.platform, "system", lambda: "Linux")
    monkeypatch.setattr(zlm.Path, "home", lambda: tmp_path)
    monkeypatch.setenv("SHELL", "/bin/bash")

    zlm.setPath()

    expected = tmp_path / ".config" / "Zephyr" / "libraries"
    assert expected.is_dir()
    assert f'export ZEPHYR_LIB_PATH="{expected}"' in (tmp_path / ".bashrc").read_text()
    assert zlm.getZephyrPath() == expected
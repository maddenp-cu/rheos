import sys
from argparse import Namespace
from datetime import datetime, timedelta
from unittest.mock import patch

from pytest import fixture, mark, raises

from rheos import cli

# Fixtures


@fixture
def version():
    with patch.object(cli, "_version", return_value="version 1.2.3 build 4"):
        yield


# Tests


@mark.parametrize(
    ("action", "extra", "expected"),
    [
        ("cat", {"key_path": "x/y/b.yaml"}, "c: 2\n"),
        (
            "compose",
            {
                "configs": ["a.yaml", "x/y/b.yaml"],
                "cycle": None,
                "leadtime": None,
                "realize": False,
            },
            "a: 1\nb: '{{ a }}'\nc: 2\n",
        ),
        ("ls", {}, "a.yaml\nx/y/b.yaml\n"),
    ],
)
@mark.usefixtures("config_root")
def test_main(action, capsys, expected, extra):
    argv = ["rheos", "config", action, "-d"]
    namespace = Namespace(action=action, debug=True, mode="config", **extra)
    with (
        patch.object(cli, "_parse_args", return_value=namespace) as parse_args,
        patch.object(cli, "use_uwtools_logger") as use_logger,
        patch.object(sys, "argv", argv),
    ):
        cli.main()
    parse_args.assert_called_once_with(argv)
    use_logger.assert_called_once_with(verbose=True)
    assert expected in capsys.readouterr().out


@mark.parametrize(
    ("args", "expected"),
    [
        (["cat", "a.yaml"], "a: 1\nb: '{{ a }}'\n"),
        (["cat", "x/y/b.yaml"], "c: 2\n"),
        (["ls"], "a.yaml\nx/y/b.yaml\n"),
    ],
)
@mark.usefixtures("config_root")
def test_main_config(args, capsys, expected):
    with (
        patch.object(cli, "use_uwtools_logger"),
        patch.object(sys, "argv", ["rheos", "config", *args]),
    ):
        cli.main()
    assert capsys.readouterr().out == expected


@mark.parametrize(
    ("action", "argv", "expected"),
    [
        ("cat", ["a/b.yaml"], {"key_path": "a/b.yaml"}),
        (
            "compose",
            ["a.yaml"],
            {"configs": ["a.yaml"], "cycle": None, "leadtime": None, "realize": False},
        ),
        ("compose", ["a.yaml", "b.yaml"], {"configs": ["a.yaml", "b.yaml"], "realize": False}),
        ("compose", ["--realize", "a.yaml"], {"configs": ["a.yaml"], "realize": True}),
        (
            "compose",
            ["--cycle", "2026-12-11T06", "a.yaml"],
            {"cycle": datetime.fromisoformat("2026-12-11T06")},
        ),
        ("compose", ["--leadtime", "3", "a.yaml"], {"leadtime": timedelta(hours=3)}),
        ("compose", ["--leadtime", "3:15", "a.yaml"], {"leadtime": timedelta(hours=3, minutes=15)}),
        (
            "compose",
            ["--leadtime", "3:15:30", "a.yaml"],
            {"leadtime": timedelta(hours=3, minutes=15, seconds=30)},
        ),
        ("ls", [], {}),
    ],
)
@mark.parametrize("debug", [[], ["-d"], ["--debug"]])
@mark.usefixtures("version")
def test__parse_args(action, argv, debug, expected):
    args = cli._parse_args(["rheos", "config", action, *argv, *debug])
    assert args.mode == "config"
    assert args.action == action
    assert args.debug is bool(debug)
    for k, v in expected.items():
        assert getattr(args, k) == v


@mark.parametrize("argv", [["--cycle", "foo"], ["--leadtime", "foo"]])
@mark.usefixtures("version")
def test__parse_args_compose_bad_value(argv):
    with raises(SystemExit) as e:
        cli._parse_args(["rheos", "config", "compose", *argv, "a.yaml"])
    assert e.value.code


@mark.usefixtures("config_root")
def test_main_config_compose_cycle_leadtime(capsys, tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("c: '{{ cycle }}'\nl: '{{ leadtime }}'\n")
    argv = ["rheos", "config", "compose", "--realize", "--cycle", "2026-12-11T06"]
    argv.extend(["--leadtime", "3", str(path)])
    with patch.object(cli, "use_uwtools_logger"), patch.object(sys, "argv", argv):
        cli.main()
    assert capsys.readouterr().out == "c: '2026-12-11 06:00:00'\nl: '3:00:00'\n"


@mark.parametrize(("action", "metavar"), [("cat", "KEY_PATH"), ("compose", "CONFIG")])
@mark.parametrize("code", [2])
@mark.usefixtures("version")
def test__parse_args_missing_positional(action, capsys, code, metavar):
    with raises(SystemExit) as e:
        cli._parse_args(["rheos", "config", action])
    assert e.value.code == code
    assert metavar in capsys.readouterr().err


@mark.parametrize(
    ("argv", "code", "expected"),
    [
        ([], 0, "Available modes:"),
        (["-h"], 0, "Available modes:"),
        (["--help"], 0, "Available modes:"),
        (["foo"], 2, "Available modes:"),
        (["config"], 0, "Available actions:"),
        (["config", "-h"], 0, "Available actions:"),
        (["config", "--help"], 0, "Available actions:"),
        (["config", "foo"], 2, "Available actions:"),
    ],
)
@mark.usefixtures("version")
def test__parse_args_help(argv, capsys, code, expected):
    with raises(SystemExit) as e:
        cli._parse_args(["rheos", *argv])
    assert e.value.code == code
    captured = capsys.readouterr()
    output = captured.out + captured.err
    assert expected in output
    assert output.index("usage:") < output.index(expected)
    choices = cli.MODES["config"] if expected == "Available actions:" else list(cli.MODES)
    for choice in choices:
        assert f"  {choice}\n" in output


@mark.parametrize(
    "argv",
    [
        ["-v"],
        ["--version"],
        ["config", "-v"],
        ["config", "ls", "-h"],
        ["config", "ls", "--version"],
    ],
)
@mark.usefixtures("version")
def test__parse_args_exit(argv):
    with raises(SystemExit) as e:
        cli._parse_args(["rheos", *argv])
    assert e.value.code == 0


def test__version():
    with patch.object(cli, "resource", return_value='{"version": "1.2.3", "buildnum": "4"}'):
        assert cli._version() == "version 1.2.3"

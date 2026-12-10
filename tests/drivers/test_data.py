from datetime import UTC, datetime
from pathlib import Path

from pytest import fixture, mark

from rheos.drivers.data import Data

# Fixtures


@fixture
def config(tmp_path):
    rundir = tmp_path / "run"
    src = tmp_path / "src"
    src.mkdir()
    for name in ("a", "b", "c"):
        (src / name).write_text(name)
    return {
        "data": {
            "files_to_copy": {
                "c1": str(src / "a"),
                "{{ cycle.strftime('%H') }}/c2": str(src / "b"),
            },
            "files_to_hardlink": {"h": str(src / "b")},
            "files_to_link": {"l": str(src / "c")},
            "rundir": str(rundir),
        }
    }


@fixture
def cycle():
    return datetime(2026, 12, 10, 6, tzinfo=UTC)


@fixture
def driverobj(config, cycle):
    return Data(cycle=cycle, config=config)


# Tests


@mark.parametrize("key_path", [None, ["x"]])
def test_data___init__(config, cycle, key_path):
    obj = Data(cycle=cycle, config={"x": config} if key_path else config, key_path=key_path)
    assert obj.cycle == cycle
    assert obj.config["rundir"] == config["data"]["rundir"]


def test_data_driver_name():
    assert Data.driver_name() == "data"


def test_data_output(driverobj):
    assert driverobj.output == [Path(x) for x in ("06/c2", "c1", "h", "l")]


def test_data_run(driverobj):
    rundir = Path(driverobj.config["rundir"])
    driverobj.run()
    assert (rundir / "c1").read_text() == "a"
    assert (rundir / "06" / "c2").read_text() == "b"
    assert (rundir / "h").read_text() == "b"
    assert (rundir / "l").is_symlink()
    assert (rundir / "l").read_text() == "c"

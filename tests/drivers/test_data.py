from datetime import UTC, datetime
from pathlib import Path

from pytest import fixture, mark

from rheos.drivers import data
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


# Schema tests


def test_data_schema(config, logcap, tmp_path, validator, with_set):
    ok = validator(data, tmp_path)
    # Valid config passes:
    assert ok(config)
    # Top-level data key is required:
    assert not ok({})
    assert "'data' is a required property" in logcap.text
    logcap.clear()
    # Expecting an object:
    assert not ok(with_set(config, [], "data"))
    assert "is not of type 'object'" in logcap.text
    logcap.clear()
    # Additional top-level properties are allowed:
    assert ok(with_set(config, "bar", "foo"))


def test_data_schema_content(config, logcap, tmp_path, validator, with_del, with_set):
    ok = validator(data, tmp_path, "properties", "data")
    cfg = config["data"]
    # Required:
    assert not ok(with_del(cfg, "rundir"))
    assert "'rundir' is a required property" in logcap.text
    logcap.clear()
    # Optional, but at least one files_to_* key is required alongside rundir:
    for key in ("files_to_copy", "files_to_hardlink", "files_to_link"):
        assert ok({"rundir": cfg["rundir"], key: cfg[key]})
    assert not ok({"rundir": cfg["rundir"]})
    assert "does not have enough properties" in logcap.text
    logcap.clear()
    # No additional properties:
    assert not ok(with_set(cfg, "bar", "foo"))
    assert "Additional properties are not allowed" in logcap.text
    logcap.clear()
    # Expecting a string:
    assert not ok(with_set(cfg, 42, "rundir"))
    assert "is not of type 'string'" in logcap.text
    logcap.clear()
    # Expecting a files-to-stage object:
    for key in ("files_to_copy", "files_to_hardlink", "files_to_link"):
        assert not ok(with_set(cfg, "bad", key))
        assert "is not of type 'object'" in logcap.text
        logcap.clear()
        assert not ok(with_set(cfg, {"a": 42}, key))
        assert "42 is not of type 'fs_src'" in logcap.text
        logcap.clear()

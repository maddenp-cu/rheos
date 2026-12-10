from datetime import UTC, datetime

from pytest import fixture, mark

from rheos.drivers import ungrib
from rheos.drivers.ungrib import Ungrib
from rheos.util import resource_path

# Fixtures


@fixture
def config(tmp_path):
    return {
        "ungrib": {
            "execution": {"executable": "ungrib.exe"},
            "gribfiles": [str(tmp_path / "gfs.f000")],
            "rundir": str(tmp_path / "run"),
            "start": "2026-12-10T06:00:00",
            "step": 6,
            "stop": "2026-12-10T12:00:00",
            "vtable": "Vtable.GFS",
        }
    }


@fixture
def cycle():
    return datetime(2026, 12, 10, 6, tzinfo=UTC)


@fixture
def driverobj(config, cycle):
    return Ungrib(cycle=cycle, config=config, batch=True)


# Tests


@mark.parametrize("batch", [False, True])
@mark.parametrize("key_path", [None, ["x"]])
def test_ungrib___init__(batch, config, cycle, key_path):
    obj = Ungrib(
        cycle=cycle, config={"x": config} if key_path else config, key_path=key_path, batch=batch
    )
    assert obj.cycle == cycle
    assert obj._batch is batch
    assert obj.config["vtable"] == "Vtable.GFS"


def test_ungrib_vtable(driverobj):
    dst = driverobj.rundir / "Vtable"
    assert not dst.exists()
    driverobj.vtable()
    assert dst.is_file()
    assert dst.read_text() == resource_path("vtable/Vtable.GFS").read_text()


# Schema tests


def test_ungrib_schema(config, logcap, tmp_path, validator, with_set):
    ok = validator(ungrib, tmp_path)
    # Valid config passes:
    assert ok(config)
    # Top-level ungrib key is required:
    assert not ok({})
    assert "'ungrib' is a required property" in logcap.text
    logcap.clear()
    # Expecting an object:
    assert not ok(with_set(config, [], "ungrib"))
    assert "is not of type 'object'" in logcap.text
    logcap.clear()


def test_ungrib_schema_content(config, logcap, tmp_path, validator, with_del, with_set):
    ok = validator(ungrib, tmp_path, "properties", "ungrib")
    cfg = config["ungrib"]
    # Required:
    for key in ("execution", "gribfiles", "rundir", "start", "step", "stop", "vtable"):
        assert not ok(with_del(cfg, key))
        assert f"'{key}' is a required property" in logcap.text
        logcap.clear()
    # No additional properties:
    assert not ok(with_set(cfg, "bar", "foo"))
    assert "Additional properties are not allowed" in logcap.text
    logcap.clear()
    # Expecting a string:
    for key in ("rundir", "vtable"):
        assert not ok(with_set(cfg, 42, key))
        assert "is not of type 'string'" in logcap.text
        logcap.clear()
    # Expecting an ISO8601 datetime:
    for key in ("start", "stop"):
        assert not ok(with_set(cfg, "bad", key))
        logcap.clear()
    # Expecting a non-empty array of strings:
    assert not ok(with_set(cfg, "bad", "gribfiles"))
    assert "is not of type 'array'" in logcap.text
    logcap.clear()
    assert not ok(with_set(cfg, [], "gribfiles"))
    assert "should be non-empty" in logcap.text
    logcap.clear()
    assert not ok(with_set(cfg, [42], "gribfiles"))
    assert "42 is not of type 'string'" in logcap.text
    logcap.clear()
    # Expecting a valid execution block:
    assert not ok(with_del(cfg, "execution", "executable"))
    assert "'executable' is a required property" in logcap.text
    logcap.clear()


@mark.parametrize("step", [1, 6, "6", "6:30", "6:30:15"])
def test_ungrib_schema_step_ok(config, step, tmp_path, validator, with_set):
    ok = validator(ungrib, tmp_path, "properties", "ungrib")
    assert ok(with_set(config["ungrib"], step, "step"))


@mark.parametrize(
    ("step", "msg"),
    [
        (0, "is less than the minimum of 1"),
        (1.5, "is not of type 'integer', 'string', 'timedelta'"),
        ("6:", "does not match"),
        ("6:30:15:00", "does not match"),
        ("a", "does not match"),
    ],
)
def test_ungrib_schema_step_bad(config, logcap, msg, step, tmp_path, validator, with_set):
    ok = validator(ungrib, tmp_path, "properties", "ungrib")
    assert not ok(with_set(config["ungrib"], step, "step"))
    assert msg in logcap.text

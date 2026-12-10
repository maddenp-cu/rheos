from datetime import UTC, datetime

from pytest import fixture, mark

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

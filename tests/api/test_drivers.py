from pytest import mark

from rheos.api import drivers
from rheos.drivers.data import Data
from rheos.drivers.ungrib import Ungrib

# Tests


def test_all():
    assert drivers.__all__ == ["Data", "Ungrib"]


@mark.parametrize(("name", "cls"), [("Data", Data), ("Ungrib", Ungrib)])
def test_driver(cls, name):
    assert getattr(drivers, name) is cls

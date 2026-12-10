from collections.abc import Iterator
from shutil import copy2

from iotaa import Asset, task
from uwtools.api.driver import DriverCycleBased
from uwtools.api.ungrib import Ungrib as _Ungrib
from uwtools.utils.tasks import file

from rheos.util import resource_path


class Ungrib(_Ungrib, DriverCycleBased):
    @task
    def vtable(self) -> Iterator:
        """
        The the Vtable file.
        """
        dst = self.rundir / "Vtable"
        yield self.taskname(str(dst))
        yield Asset(dst, dst.is_file)
        src = resource_path("vtable/%s" % self.config["vtable"])
        yield file(path=src)
        dst.parent.mkdir(parents=True, exist_ok=True)
        copy2(src, dst)

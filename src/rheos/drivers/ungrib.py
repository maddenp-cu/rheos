from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from shutil import copy2

from iotaa import Asset, task
from uwtools.api.config import YAMLConfig
from uwtools.api.driver import Driver, DriverCycleBased
from uwtools.api.ungrib import Ungrib as _Ungrib
from uwtools.utils.tasks import file

from rheos.util import resource_path


class Ungrib(_Ungrib, DriverCycleBased):
    def __init__(
        self,
        cycle: datetime,
        config: dict | str | YAMLConfig | Path | None = None,
        key_path: list | None = None,
        batch: bool = False,
        schema_file: Path | None = None,
        controller: list | None = None,
    ) -> None:
        """
        The ungrib driver.

        :param cycle: The cycle.
        """
        # Bypass DriverTimeInvariant.__init__ (via _Ungrib), which does not accept 'cycle'.
        Driver.__init__(
            self,
            cycle=cycle,
            config=config,
            key_path=key_path,
            batch=batch,
            schema_file=schema_file,
            controller=controller,
        )
        self._cycle = cycle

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

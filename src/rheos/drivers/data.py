# import logging
# import re
# from collections.abc import Iterator
# from functools import cached_property
# from pathlib import Path

# import xarray as xr
# from iotaa import Asset, collection, external, task
# from uwtools.api.config import get_yaml_config
# from uwtools.api.driver import DriverCycleBased, FileStager
from uwtools.api.driver import AssetsCycleBased

# from uwtools.api.utils import atomic, run_shell_cmd

# from aigfs.drivers.utils.hooks import run_post_write_hook
# from aigfs.strings import STR


class Data(AssetsCycleBased):
    # Public tasks

    @collection
    def ics(self) -> Iterator:
        yield self.taskname("raw initial conditions")
        yield None

    # Private tasks

    # Public helper methods

    @classmethod
    def driver_name(cls) -> str:
        return "data"

    @property
    def output(self) -> dict[str, Path]:
        return {}  # "ics": self.rundir / f"aigfs.t{self.cycle.strftime('%H')}z.ic.nc"}

    # Private helper methods

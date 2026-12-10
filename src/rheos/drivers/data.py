from collections.abc import Iterator
from functools import reduce
from pathlib import Path

from iotaa import collection
from uwtools.api.driver import AssetsCycleBased, FileStager


class Data(AssetsCycleBased, FileStager):
    @collection
    def run(self) -> Iterator:
        """
        Files staged via copying, hardlinking, symlinking.
        """
        yield "%s %sZ data files staged" % (
            self.cycle.strftime("%Y%m%d"),
            self.cycle.strftime("%H"),
        )
        yield [self.files_copied(), self.files_hardlinked(), self.files_linked()]

    @classmethod
    def driver_name(cls) -> str:
        return "data"

    @property
    def output(self) -> dict[str, list[Path]]:
        """
        Expected output created by this driver.
        """
        sections = [self.config.get(f"files_to_{x}", {}) for x in ("copy", "hardlink", "link")]
        files: set[Path] = reduce(lambda m, e: m | set(map(Path, e.keys())), sections, set())
        return {"files": sorted(files)}

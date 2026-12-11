from collections.abc import Iterator
from datetime import datetime
from functools import reduce
from pathlib import Path

from iotaa import collection
from uwtools.api.config import YAMLConfig
from uwtools.api.driver import AssetsCycleBased, FileStager


class Data(AssetsCycleBased, FileStager):
    """
    The data driver.
    """

    def __init__(
        self,
        cycle: datetime,
        config: dict | str | YAMLConfig | Path | None = None,
        key_path: list | None = None,
    ) -> None:
        """
        The data driver.

        :param cycle: The cycle, in ISO8601 format (e.g. yyyy-mm-ddThh).
        :param config: Path to config file (read stdin if missing or None).
        :param key_path: Keys of keys to driver config block.
        """
        super().__init__(cycle=cycle, config=config, key_path=key_path)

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
    def output(self) -> list[Path]:
        """
        Expected output created by this driver.
        """
        sections = [self.config.get(f"files_to_{x}", {}) for x in ("copy", "hardlink", "link")]
        files: set[Path] = reduce(lambda m, e: m | set(map(Path, e.keys())), sections, set())
        return sorted(files)

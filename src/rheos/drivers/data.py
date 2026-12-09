from functools import reduce
from pathlib import Path

from uwtools.api.driver import AssetsCycleBased, FileStager


class Data(AssetsCycleBased, FileStager):
    @classmethod
    def driver_name(cls) -> str:
        return "data"

    @property
    def output(self) -> dict[str, list[Path]]:
        sections = [self.config.get(f"files_{x}", {}) for x in ("copied", "hardlinked", "linked")]
        files: set[Path] = reduce(lambda m, e: m | set(map(Path, e.keys())), sections, set())
        return {"files": sorted(files)}

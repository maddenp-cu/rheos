import json
import logging
from collections.abc import Callable
from copy import deepcopy
from pathlib import Path
from types import ModuleType
from typing import Any, cast
from unittest.mock import patch

from pytest import fixture
from uwtools.api.config import validate

from rheos.api import config

# Fixtures


@fixture
def config_root(tmp_path):
    """
    Provide a temporary config-resources tree in place of the real one.
    """
    files = {
        "__init__.py": "",
        "a.yaml": "a: 1\nb: '{{ a }}'\n",
        "x/__init__.py": "",
        "x/y/b.yaml": "c: 2\n",
    }
    for relpath, text in files.items():
        path = tmp_path / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    with patch.object(config, "_root", return_value=tmp_path):
        yield tmp_path


@fixture
def logcap(caplog):
    """
    Capture log messages, formatted as bare messages, at all levels.
    """
    caplog.handler.setFormatter(logging.Formatter("%(message)s"))
    caplog.set_level(logging.DEBUG)
    return caplog


@fixture
def validator():
    """
    Return a function that builds a config validator from a driver module's schema.

    The schema is the module's sibling .jsonschema file, optionally narrowed to the sub-schema at
    the given key path.
    """

    def validator(module: ModuleType, outdir: Path, *args: Any) -> Callable:
        modpath = Path(cast("str", module.__file__))
        schema = json.loads(modpath.with_suffix(".jsonschema").read_text())
        defs = schema.get("$defs", {})
        for arg in args:
            schema = schema[arg]
        if args and args[0] != "$defs":
            schema.update({"$defs": deepcopy(defs)})
        path = outdir / "test.jsonschema"
        path.write_text(json.dumps(schema))
        return lambda c: validate(schema_file=path, config_data=c)

    return validator


@fixture
def with_del():
    """
    Return a function that deep-copies a dict and deletes the value at the given key path.
    """

    def with_del(d: dict, *args: Any) -> dict:
        new = deepcopy(d)
        p = new
        for key in args[:-1]:
            p = p[key]
        del p[args[-1]]
        return new

    return with_del


@fixture
def with_set():
    """
    Return a function that deep-copies a dict and sets a value at the given key path.
    """

    def with_set(d: dict, val: Any, *args: Any) -> dict:
        new = deepcopy(d)
        p = new
        for key in args[:-1]:
            p = p[key]
        p[args[-1]] = val
        return new

    return with_set

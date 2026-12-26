# SPDX-FileCopyrightText: 2026 Kipila Ltd
# SPDX-License-Identifier: Apache-2.0

import platform
import sys
import time
from pathlib import Path
from typing import Annotated, get_args, get_origin

import typer
from rich import box
from rich.table import Table

from based import __version__
from based.cli.ui import console, error, success
from based.cli.utils import format_elapsed
from based.core.compiler import compile_source, standard_pipeline
from based.core.environment import Environment
from based.core.errors import BasedError
from based.core.io import FileSystemSink
from based.core.plugin import load_plugins
from based.core.source import BUILD_FILE_NAME, FileSystemBuildSource

app = typer.Typer(
    name="based",
    no_args_is_help=True,
    add_completion=False,
)

_project_dir_arg = typer.Argument(
    help="Project directory. Defaults to current directory.",
)


def _find_build_source(path: Path | None = None) -> FileSystemBuildSource | None:
    path = (path or Path.cwd()).resolve()
    directories = [path, *path.parents]
    for directory in directories:
        candidate = directory / BUILD_FILE_NAME
        if candidate.is_file():
            return FileSystemBuildSource(directory)
    return None


def _version_callback(*, value: bool) -> None:
    if value:
        console.print(f"based {__version__}")
        raise typer.Exit


@app.callback()
def main(
    _: Annotated[
        bool | None,
        typer.Option(
            "--version",
            callback=_version_callback,
            is_eager=True,
            help="Show version and exit.",
        ),
    ] = None,
) -> None:
    """Build design system resources from Starlark definitions."""


@app.command()
def build(
    path: Annotated[Path | None, _project_dir_arg] = None,
    targets: Annotated[
        list[str] | None,
        typer.Option(
            "--target",
            help=(
                "Target to build."
                " Can be specified multiple times to build multiple targets."
                " Defaults to all targets."
            ),
        ),
    ] = None,
) -> None:
    """Build design system resources."""
    build_source = _find_build_source(path)

    if build_source is None:
        error(f"{BUILD_FILE_NAME} not found.")
        raise typer.Exit(code=1)

    try:
        start = time.perf_counter()

        env = Environment(*load_plugins())
        pipeline = standard_pipeline(env, targets)
        sink = FileSystemSink()

        result = compile_source(env, build_source, pipeline)
        for _, _, file_path, file_bytes in result.walk():
            sink.write(build_source.root / file_path, file_bytes)

        elapsed = time.perf_counter() - start
        success(f"Build succeeded in {format_elapsed(elapsed)}")

    except* BasedError as eg:
        for e in eg.exceptions:
            notes = " ".join(getattr(e, "__notes__", []))
            error(f"{e} {notes}".strip())
        raise typer.Exit(code=1) from eg


def _type_name(tp: object) -> str:
    origin = get_origin(tp)
    if origin is None:
        return getattr(tp, "__name__", None) or str(tp)
    inner = ", ".join(_type_name(a) for a in get_args(tp))
    return f"{getattr(origin, '__name__', origin)}[{inner}]"


@app.command()
def env(path: Annotated[Path | None, _project_dir_arg] = None) -> None:
    """Diagnose the environment and installed plugins."""
    try:
        env = Environment(*load_plugins())
    except BasedError as e:
        error(f"Failed to load plugins: {e}")
        raise typer.Exit(code=1) from e

    table = Table(box=box.SIMPLE, show_header=False, pad_edge=False)
    table.add_column(style="dim")
    table.add_column(style="bold")

    table.add_row("Based", __version__)
    table.add_row("Python", sys.version.split()[0])
    table.add_row("Platform", platform.platform())

    table.add_row()
    table.add_row("DSL modules", ", ".join(m.name for m in env.modules if m.name))
    table.add_row("Backends", ", ".join(env.backends))
    table.add_row("Passes", ", ".join(type(p).__name__ for p in env.passes))
    table.add_row("Types", ", ".join(_type_name(t) for t in env.types.values()))

    table.add_row()
    build_source = _find_build_source(path)
    if build_source is None:
        filename = "not found"
    else:
        filename = build_source.root / BUILD_FILE_NAME
    table.add_row("Build file", str(filename))

    console.print(table)


if __name__ == "__main__":
    app()

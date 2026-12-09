"""Shared run creation and persistence for the CLI and local web app."""
import hashlib
import json
import subprocess
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from quantlab_engine.data import load_bars
from quantlab_engine.engine import simulate
from quantlab_engine import __version__


def read_snapshot(data):
    with TemporaryDirectory() as directory:
        path = Path(directory) / 'prices.csv'
        path.write_bytes(data)
        return load_bars(path)


def create_run(data, settings, source_name='prices.csv'):
    bars = read_snapshot(data)
    result = simulate(bars, settings)
    repository = Path(__file__).resolve().parents[2]
    try:
        if not (repository / '.git').exists():
            raise FileNotFoundError
        revision = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True, cwd=repository)
        status = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True, cwd=repository)
        git_revision = revision.stdout.strip()
        dirty = bool(status.stdout)
    except FileNotFoundError:
        git_revision, dirty = '', None
    manifest = dict(settings=asdict(settings), data_sha256=hashlib.sha256(data).hexdigest(),
                    git_revision=git_revision, dirty=dirty, source_name=source_name,
                    model='close signal, next open market fill', schema_version=1, engine_version=__version__,
                    start=str(bars[0].date), end=str(bars[-1].date), bars=len(bars))
    return dict(manifest=manifest, results=result)

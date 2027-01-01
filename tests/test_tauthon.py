"""Create Tauthon environments with Virtualenv 20 and 21 and tox.

TAUTHON names the Tauthon interpreter to test with.
"""

import os
import subprocess
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace

import pytest
from virtualenv import cli_run, session_via_cli

from virtualenv_tauthon.create import Tauthon

TAUTHON = os.environ.get("TAUTHON")
pytestmark = pytest.mark.skipif(not TAUTHON, reason="TAUTHON names no Tauthon interpreter")


@pytest.fixture(autouse=True)
def _tauthon_on_path(monkeypatch):
    if TAUTHON:
        monkeypatch.setenv("PATH", os.path.dirname(TAUTHON), prepend=os.pathsep)


def prefix(env):
    exe = os.path.join(env, "Scripts" if os.name == "nt" else "bin", "tauthon")
    return subprocess.check_output([exe, "-c", "import sys; print(sys.prefix)"], text=True).strip()


@pytest.mark.parametrize("copies", [False, True])
@pytest.mark.parametrize("spec", [TAUTHON, "tauthon2.8"])
def test_environment(tmp_path, spec, copies):
    dest = tmp_path / "env"
    session = cli_run(["-p", spec, *(["--copies"] if copies else []), str(dest)])
    assert session.interpreter.implementation == "Tauthon"
    assert session.interpreter.version_info[:2] == (2, 8)
    assert os.path.realpath(prefix(dest)) == os.path.realpath(dest)
    pip = subprocess.check_output([str(session.creator.exe), "-m", "pip", "--version"], text=True)
    assert "(python 2.8)" in pip


@pytest.mark.parametrize("spec", ["2.8", "28", "tauthon28", "python2.8", "py28"])
def test_short_names(spec):
    session = session_via_cli(["-p", spec, "env"])
    assert os.path.realpath(session.interpreter.system_executable) == os.path.realpath(TAUTHON)


@pytest.mark.parametrize("spec", ["2.7", "py27", "python2.7", "python2"])
def test_as_python2(monkeypatch, spec):
    monkeypatch.setenv("PATH", os.path.dirname(TAUTHON))  # without a Python 2.7
    session = session_via_cli(["-p", spec, "env"])
    assert session.interpreter.implementation == "Tauthon"
    assert session.interpreter.version_info[:2] == (2, 8)


def test_cached_pip(tmp_path, monkeypatch):
    # the cache has another pip with the name of the one Tauthon bundles
    monkeypatch.setenv("VIRTUALENV_OVERRIDE_APP_DATA", str(tmp_path / "cache"))
    session = session_via_cli(["-p", TAUTHON, str(tmp_path / "env")])
    wheel = next(Path(session.interpreter.system_stdlib, "ensurepip", "_bundled").glob("pip-*.whl"))
    for installer in ("CopyPipInstall", "SymlinkPipInstall"):
        image = tmp_path / "cache" / "wheel" / "2.8" / "image" / "1" / installer / wheel.stem
        image.mkdir(parents=True)
        (image / "pip.py").write_text("")
    session.run()
    subprocess.check_call([str(session.creator.exe), "-m", "pip", "--version"])


def test_named_plugins(tmp_path):
    dest = tmp_path / "env"
    cli_run(["--discovery", "tauthon", "--seeder", "tauthon", "-p", TAUTHON, str(dest)])
    assert os.path.realpath(prefix(dest)) == os.path.realpath(dest)


def test_from_active_environment(tmp_path, monkeypatch):
    first = cli_run(["-p", TAUTHON, str(tmp_path / "first")])
    monkeypatch.setenv("PATH", str(first.creator.bin_dir), prepend=os.pathsep)
    second = tmp_path / "second"
    session = cli_run(["-p", os.path.basename(TAUTHON), str(second)])
    assert os.path.realpath(session.interpreter.system_executable) == os.path.realpath(TAUTHON)
    assert os.path.realpath(prefix(second)) == os.path.realpath(second)


def test_other_interpreters(tmp_path):
    session = cli_run(["-p", sys.executable, str(tmp_path / "env")])
    assert session.interpreter.implementation != "Tauthon"
    subprocess.check_call([str(session.creator.exe), "-m", "pip", "--version"])


def test_no_venv():
    interpreter = SimpleNamespace(implementation="Tauthon", has_venv=False, system_executable="/opt/tauthon")
    assert Tauthon.can_create(interpreter).error == "/opt/tauthon has no venv module, which virtualenv-tauthon needs"


def test_tox(tmp_path):
    pytest.importorskip("tox")
    if subprocess.call([TAUTHON, "-c", "import venv"]) != 0:
        pytest.skip("tox needs a python program in the environment, which only the venv module makes")
    (tmp_path / "demo").mkdir()
    (tmp_path / "demo" / "__init__.py").write_text("X = 1\n")
    (tmp_path / "setup.py").write_text('from setuptools import setup\nsetup(name="demo", version="1.0", packages=["demo"])\n')
    # the configuration of the README
    (tmp_path / "tox.ini").write_text(
        textwrap.dedent(f"""
            [testenv:tau]
            basepython = {os.path.basename(TAUTHON)}
            virtualenv_spec =
            commands = python -c "import sys, demo; assert sys.implementation.name == 'tauthon'"
        """)
    )
    subprocess.check_call([sys.executable, "-m", "tox", "-e", "tau"], cwd=tmp_path)

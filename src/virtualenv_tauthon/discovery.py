"""Discover Tauthon interpreters for Virtualenv."""

import json
import os
import re
import shutil
import subprocess

from virtualenv.discovery.builtin import Builtin
from virtualenv.discovery.py_info import PythonInfo

from . import collect

_from_dict = getattr(PythonInfo, "from_dict", None) or PythonInfo._from_dict  # public since Virtualenv 21


def _tauthon(python_spec, env):
    if os.path.isfile(python_spec):
        exe = python_spec
    else:
        exe = shutil.which(python_spec, path=env.get("PATH"))
        version = re.match(r"(?:tauthon|python|py)?(\d)\.?(\d+)$", python_spec)  # "2.8", "python2.8", "py28"
        if exe is None and version:
            exe = shutil.which(f"tauthon{version[1]}.{version[2]}", path=env.get("PATH"))
        if exe is None and version:  # on Windows there is only tauthon.exe
            info = _tauthon("tauthon", env)
            return info if info is not None and info.version_info[:2] == (int(version[1]), int(version[2])) else None
        if exe is None:
            return None
    cmd = [exe, "-B", "-E", "-s", collect.__file__]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout)
    except ValueError:
        return None
    if data["system_executable"] is None:  # an environment: use the Tauthon it was created from
        base = _base_executable(data)
        return _tauthon(base, env) if base else None
    # a newer Virtualenv may want fields that this plugin does not know yet
    for field in getattr(PythonInfo, "__annotations__", {}):
        if not hasattr(PythonInfo, field) and field != "pypy_version_info":
            data.setdefault(field, None)
    return _from_dict(data)


def _base_executable(data):
    folder = data["real_prefix"] or data["base_exec_prefix"]
    if os.name != "nt":
        folder = os.path.join(folder, "bin")
    versioned = "tauthon{major}.{minor}".format(**data["version_info"])
    return shutil.which(versioned, path=folder) or shutil.which("tauthon", path=folder)


_builtin_run = Builtin.run


class TauthonDiscovery(Builtin):
    """Find Tauthon interpreters, and other interpreters as the builtin discovery does."""

    def run(self):
        env = getattr(self, "_env", os.environ)
        for python_spec in self.python_spec:
            info = _tauthon(python_spec, env)
            if info is not None:
                return info
        info = _builtin_run(self)
        # Virtualenv 20 can find a Tauthon that is named like CPython 2.7
        if info is not None and info.implementation == "CPython" and info.version_info.major == 2:
            return _tauthon(info.system_executable, env) or info
        # Tauthon replaces Python 2.7: take it for "python2.7", "python2", "2.7", "2" and "py27"
        if info is None and any(re.match(r"(?:python|py)?2(?:\.?7)?$", spec) for spec in self.python_spec):
            return _tauthon("tauthon", env)
        return info


# Virtualenv uses its builtin discovery unless told otherwise. It loads all discovery
# plugins first, so "virtualenv -p tauthon2.8" needs no options this way.
Builtin.run = TauthonDiscovery.run

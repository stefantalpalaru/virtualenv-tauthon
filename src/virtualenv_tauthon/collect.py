"""Describe the Tauthon that runs this script, as JSON with the fields of Virtualenv's PythonInfo.

Virtualenv's own script is written for Python 3 and some versions of it do not even compile on Tauthon.
"""

from __future__ import print_function

import json
import os
import platform
import re
import struct
import sys
import sysconfig


def absolute(path):
    return None if path is None else os.path.abspath(path)


def has_venv():
    try:
        import venv  # noqa: F401
    except ImportError:
        return False
    return True


def distutils_install():
    from distutils.command.install import SCHEME_KEYS
    from distutils.dist import Distribution

    if hasattr(sys, "_framework"):
        sys._framework = None  # no fixed paths for a macOS framework
    command = Distribution({"script_args": "--no-user-cfg"}).get_command_obj("install", create=True)
    command.prefix = os.sep  # the paths are relative to the environment
    command.finalize_options()
    return {key: getattr(command, "install_" + key).lstrip(os.sep) for key in SCHEME_KEYS}


def collect():
    # the name and version of Tauthon are only here: platform and sys.version_info say CPython 2.7
    version = sys.implementation.version
    fields = ("major", "minor", "micro", "releaselevel", "serial")
    paths = {name: sysconfig.get_path(name, expand=False) for name in sysconfig.get_path_names()}
    names = {"PYTHONFRAMEWORK"}.union(re.findall(r"\{(\w+)\}", " ".join(paths.values())))
    variables = {name: sysconfig.get_config_var(name) for name in names}
    real_prefix = absolute(getattr(sys, "real_prefix", None))
    base_prefix = absolute(getattr(sys, "base_prefix", None))
    prefix = absolute(sys.prefix)
    executable = absolute(sys.executable)
    environment = real_prefix or base_prefix not in (None, prefix)
    return {
        "platform": sys.platform,
        "implementation": "Tauthon",
        "version_info": {field: getattr(version, field) for field in fields},
        "architecture": struct.calcsize("P") * 8,
        "sysconfig_platform": sysconfig.get_platform(),
        "version_nodot": sysconfig.get_config_var("py_version_nodot"),
        "version": sys.version,
        "os": os.name,
        "free_threaded": False,
        "debug_build": hasattr(sys, "gettotalrefcount"),
        "marker_environment": {
            "implementation_name": sys.implementation.name,
            "implementation_version": "{0.major}.{0.minor}.{0.micro}".format(version),
            "os_name": os.name,
            "platform_machine": platform.machine(),
            "platform_release": platform.release(),
            "platform_system": platform.system(),
            "platform_version": platform.version(),
            "python_full_version": platform.python_version(),
            "platform_python_implementation": platform.python_implementation(),
            "python_version": ".".join(platform.python_version_tuple()[:2]),
            "sys_platform": sys.platform,
        },
        "prefix": prefix,
        "base_prefix": base_prefix,
        "real_prefix": real_prefix,
        "exec_prefix": absolute(sys.exec_prefix),
        "base_exec_prefix": absolute(getattr(sys, "base_exec_prefix", None)),
        "executable": executable,
        "original_executable": executable,
        "system_executable": None if environment else executable,
        "has_venv": has_venv(),
        "path": sys.path,
        "file_system_encoding": sys.getfilesystemencoding(),
        "stdout_encoding": getattr(sys.stdout, "encoding", None),
        "sysconfig_scheme": None,
        "sysconfig_paths": paths,
        "distutils_install": distutils_install(),
        "sysconfig": {"makefile_filename": sysconfig.get_makefile_filename()},
        "sysconfig_vars": {name: value for name, value in variables.items() if value is not None},
        "tcl_lib": None,
        "tk_lib": None,
        "system_stdlib": sysconfig.get_path("stdlib"),
        "system_stdlib_platform": sysconfig.get_path("platstdlib"),
        "max_size": sys.maxsize,
        "_creators": None,
    }


if __name__ == "__main__":
    if getattr(getattr(sys, "implementation", None), "name", None) != "tauthon":
        sys.exit(1)
    print(json.dumps(collect()))

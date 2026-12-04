"""Create Tauthon environments with the venv module of Tauthon (PEP 405)."""

from virtualenv.create.via_global_ref.api import ViaGlobalRefApi, ViaGlobalRefMeta
from virtualenv.create.via_global_ref.builtin.builtin_way import VirtualenvBuiltin
from virtualenv.util.subprocess import run_cmd

try:
    from virtualenv.util.error import ProcessCallFailedError
except ImportError:  # the name in older Virtualenv versions
    from virtualenv.util.error import ProcessCallFailed as ProcessCallFailedError


class Tauthon(ViaGlobalRefApi, VirtualenvBuiltin):
    """Create an environment by running ``tauthon -m venv``."""

    @classmethod
    def can_describe(cls, interpreter):
        return interpreter.implementation == "Tauthon"

    @classmethod
    def can_create(cls, interpreter):
        if not cls.can_describe(interpreter):
            return None
        meta = ViaGlobalRefMeta()
        if not interpreter.has_venv:
            meta.error = f"{interpreter.system_executable} has no venv module, which virtualenv-tauthon needs"
        return meta

    @classmethod
    def exe_stem(cls):
        return "tauthon"

    def create(self):
        # the venv module writes pyvenv.cfg and the activation scripts; Tauthon reads pyvenv.cfg itself and needs no
        # import hook in the environment
        cmd = [self.interpreter.system_executable, "-E", "-s", "-m", "venv", "--without-pip"]
        cmd.append("--symlinks" if self.symlinks else "--copies")
        if self.enable_system_site_package:
            cmd.append("--system-site-packages")
        cmd.append(str(self.dest))
        code, out, err = run_cmd(cmd)
        if code != 0:
            raise ProcessCallFailedError(code, out, err, cmd)


try:
    # for a Tauthon without the venv module; Virtualenv 20.22 dropped its support for Python 2
    from .python2 import TauthonPosix, TauthonWindows
except ImportError:

    class TauthonPosix:
        """Take the place of the creators that need Virtualenv 20.21 or older."""

        @classmethod
        def can_create(cls, interpreter):
            return None

        can_describe = can_create

    TauthonWindows = TauthonPosix

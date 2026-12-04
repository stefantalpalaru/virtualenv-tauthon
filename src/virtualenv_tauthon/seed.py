"""Seed Tauthon environments with the pip and setuptools that Tauthon bundles."""

import hashlib
from pathlib import Path

from virtualenv.seed.embed.via_app_data.via_app_data import FromAppData
from virtualenv.seed.wheels import Version, embed
from virtualenv.seed.wheels.util import Wheel, discover_wheels

_cannot_seed = getattr(FromAppData, "cannot_seed", None)  # new in Virtualenv 21
_run = FromAppData.run


class TauthonFromAppData(FromAppData):
    """Seed Tauthon environments from the wheels Tauthon bundles, and others as the app-data seeder does."""

    @classmethod
    def cannot_seed(cls, interpreter):
        if interpreter.implementation == "Tauthon" or _cannot_seed is None:
            return None
        return _cannot_seed(interpreter)

    def run(self, creator):
        if creator.interpreter.implementation == "Tauthon":
            self.periodic_update = False
            _add_wheels(self, creator.interpreter)
        _run(self, creator)


def _add_wheels(seeder, interpreter):
    # Virtualenv has no wheels for Tauthon and may take those for Python 3: add the ones of Tauthon's ensurepip, and
    # those Virtualenv has for Python 2.7 (until 20.21) for what Tauthon does not bundle
    python2 = embed.BUNDLE_SUPPORT.get("2.7")
    wheels = dict(python2 or {})
    bundled = Path(interpreter.system_stdlib, "ensurepip", "_bundled")
    version = interpreter.version_release_str
    digest = hashlib.sha256()
    for distribution in seeder.distributions():
        found = discover_wheels(bundled, distribution, None, version) if bundled.is_dir() else []
        if found:
            path = found[0].path
            wheels[distribution] = str(path)  # an absolute path replaces Virtualenv's folder
            content = path.read_bytes()
            digest.update(content)
            if hasattr(embed, "BUNDLE_SHA256"):
                embed.BUNDLE_SHA256[path.name] = hashlib.sha256(content).hexdigest()
    if not hasattr(Wheel, "sha256"):
        # an older Virtualenv caches wheels by their name, but Tauthon's pip is not the one of the same name from PyPI
        installer_class = seeder.installer_class
        suffix = digest.hexdigest()[:16]

        def tauthon_installer_class(pip_version):
            base = installer_class(pip_version)
            return type(f"{base.__name__}-{suffix}", (base,), {})

        seeder.installer_class = tauthon_installer_class
    if wheels:
        embed.BUNDLE_SUPPORT[version] = wheels
        # Debian's Virtualenv 20.17 has Python 2.7 without wheels, and downloads what is missing
        if python2 is None and seeder.wheel_version in (Version.bundle, Version.embed):
            seeder.no_wheel = True


# the default seeder, as in discovery.py
FromAppData.cannot_seed = classmethod(TauthonFromAppData.cannot_seed.__func__)
FromAppData.run = TauthonFromAppData.run

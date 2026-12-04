## About

__virtualenv-tauthon__ is an external [Virtualenv](https://github.com/pypa/virtualenv) plugin that adds
[Tauthon](https://github.com/naftaliharris/tauthon) support,
as described [here](https://virtualenv.pypa.io/en/latest/extend.html#creators).

With this module and Tauthon installed, you can create a Tauthon-based virtual environment like this:

```shell
virtualenv -p tauthon2.8 my_venv
```

You can also use `-p tauthon`, `-p 2.8` or `-p python2.7`.

This works with Virtualenv 20.4.0 or newer, except 21.16.0, which rejects Python2 interpreters before asking
any plugin.

For Tauthon 2.8.5 or older, we rely on Virtualenv's Python2 support, so you need to use [Virtualenv
20.21.1 or older](https://github.com/pypa/virtualenv/pull/2548).

With tox 4.71 or newer, you need an empty "virtualenv_spec" in "tox.ini":

```ini
[testenv]
basepython = tauthon2.8
virtualenv_spec =
```

## Installation

This package is [available on PyPi](https://pypi.org/project/virtualenv-tauthon):

```shell
pip install virtualenv-tauthon
```

## Testing

```shell
TAUTHON=/path/to/tauthon2.8 python -m pytest tests
```

## License

MIT

## Credits

- author: Ștefan Talpalaru <stefantalpalaru@yahoo.com>

- homepage: https://github.com/stefantalpalaru/virtualenv-tauthon

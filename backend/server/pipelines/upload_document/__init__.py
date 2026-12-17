"""Canonical package with lazy public exports."""

from importlib import import_module as _import_module

__all__ = ['run_upload_document']

_EXPORTS = {'run_upload_document': ('.coordinator', 'run_upload_document')}

def __getattr__(name):
    try:
        module_name, attribute = _EXPORTS[name]
    except KeyError:
        raise AttributeError(
            f"module {__name__!r} has no attribute {name!r}"
        ) from None
    value = getattr(
        _import_module(module_name, __name__),
        attribute,
    )
    globals()[name] = value
    return value

def __dir__():
    return sorted(set(globals()) | set(__all__))

"""Exception types shared by every agent.

They deliberately inherit from the builtins the CLIs already catch
(`FileNotFoundError`, `ValueError`, `RuntimeError`) so that a caller written
against the plain builtins keeps working, while code that cares can catch the
specific type.
"""

from __future__ import annotations


class PipelineError(Exception):
    """Base class for every error this pipeline raises on purpose."""


class ConfigError(PipelineError, RuntimeError):
    """Something the operator must fix: missing API key, bad setting."""


class InputError(PipelineError, ValueError):
    """The input artifact is unusable: wrong format, empty, too large."""


class InputNotFoundError(InputError, FileNotFoundError):
    """The input artifact does not exist."""


class ModelOutputError(PipelineError, RuntimeError):
    """The model responded, but the response is not a usable artifact."""


class TruncatedResponseError(ModelOutputError):
    """The model hit `max_tokens`. The output is incomplete, not just wrong.

    This is its own type because the fix is different: raise `max_tokens` or
    split the input, rather than tune the prompt.
    """

"""Shared infrastructure for every agent in the pipeline.

Agents compose these modules; they never talk to the Anthropic SDK, the
filesystem or a schema definition on their own.

| Module        | Owns                                                      |
|---------------|-----------------------------------------------------------|
| `settings`    | Environment-driven config, model defaults, paths, secrets. |
| `client`      | The model call: retries, timeout, truncation, tokens.      |
| `prompts`     | Loading and rendering prompt files.                        |
| `artifacts`   | Validating inputs, building blocks, writing outputs.       |
| `parsing`     | Turning raw model text into a payload.                     |
| `schemas`     | The one definition of every artifact schema.               |
| `errors`      | The exception types agents raise.                          |
| `registry`    | Finding agents by name.                                    |
| `cli`         | The generic command line and shared error handling.        |
| `base`        | The contract an agent module fulfils.                      |
"""

from . import (  # noqa: F401
    artifacts,
    client,
    errors,
    parsing,
    prompts,
    schemas,
    settings,
)

"""Settings read from environment variables (documented in .env.example)."""

import os
import re
from dataclasses import dataclass
from pathlib import Path

_SCHEMA_PATTERN = re.compile(r"gaiadr(\d)")


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings of the pipeline."""

    data_dir: Path
    gaia_schema: str

    @property
    def gaia_data_release(self) -> str:
        """Return the release label the Gaia DataLink service expects, e.g. 'Gaia DR3'."""
        match = _SCHEMA_PATTERN.fullmatch(self.gaia_schema)
        if match is None:  # pragma: no cover - guarded by load_settings
            raise ValueError(f"Invalid Gaia schema: {self.gaia_schema!r}")
        return f"Gaia DR{match.group(1)}"


def load_settings(environment: dict[str, str] | None = None) -> Settings:
    """Build settings from the environment, rejecting invalid values early."""
    env = os.environ if environment is None else environment
    gaia_schema = env.get("DSS_GAIA_SCHEMA", "gaiadr3")
    if _SCHEMA_PATTERN.fullmatch(gaia_schema) is None:
        raise ValueError(f"DSS_GAIA_SCHEMA must look like 'gaiadr3', got {gaia_schema!r}")
    return Settings(data_dir=Path(env.get("DSS_DATA_DIR", "data")), gaia_schema=gaia_schema)

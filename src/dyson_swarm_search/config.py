"""Settings read from environment variables (documented in .env.example)."""

import os
import re
from dataclasses import dataclass
from pathlib import Path

_SCHEMA_PATTERN = re.compile(r"gaiadr(\d)")
# Guard against bulk downloads (DR4 epoch photometry is about 400 TB): a few thousand light
# curves weigh tens of megabytes as Parquet.
DEFAULT_MAX_EPOCH_DOWNLOADS = 2000


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings of the pipeline."""

    data_dir: Path
    gaia_schema: str
    max_epoch_downloads: int = DEFAULT_MAX_EPOCH_DOWNLOADS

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
    max_downloads_text = env.get("DSS_MAX_EPOCH_DOWNLOADS", str(DEFAULT_MAX_EPOCH_DOWNLOADS))
    if not max_downloads_text.isdigit() or int(max_downloads_text) == 0:
        raise ValueError(
            f"DSS_MAX_EPOCH_DOWNLOADS must be a positive integer, got {max_downloads_text!r}"
        )
    return Settings(
        data_dir=Path(env.get("DSS_DATA_DIR", "data")),
        gaia_schema=gaia_schema,
        max_epoch_downloads=int(max_downloads_text),
    )

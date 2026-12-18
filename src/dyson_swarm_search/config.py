"""Settings read from environment variables (documented in .env.example)."""

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

_SCHEMA_PATTERN = re.compile(r"gaiadr(\d)")
# Guard against bulk downloads (DR4 epoch photometry is about 400 TB): a few thousand light
# curves weigh tens of megabytes as Parquet.
DEFAULT_MAX_EPOCH_DOWNLOADS = 2000
# TAP services that serve Gaia DR3 sources and Bailer-Jones distances (ADR 0002).
GAIA_TAP_SERVICES = ("esa", "gavo")


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings of the pipeline."""

    data_dir: Path
    gaia_schema: str
    max_epoch_downloads: int = DEFAULT_MAX_EPOCH_DOWNLOADS
    # Optional Gaia archive account: anonymous users share one job queue, which the archive
    # closes when it is overloaded (HTTP 429 on DR4 release day).
    gaia_user: str | None = None
    gaia_password: str | None = field(default=None, repr=False)
    # Service for the Gaia DR3 queries of the Wow! strand; "gavo" when the ESA archive is down.
    gaia_tap: str = "esa"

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
    gaia_user = env.get("DSS_GAIA_USER") or None
    gaia_password = env.get("DSS_GAIA_PASSWORD") or None
    if (gaia_user is None) != (gaia_password is None):
        raise ValueError("DSS_GAIA_USER and DSS_GAIA_PASSWORD must be set together")
    gaia_tap = env.get("DSS_GAIA_TAP", "esa")
    if gaia_tap not in GAIA_TAP_SERVICES:
        raise ValueError(f"DSS_GAIA_TAP must be one of {GAIA_TAP_SERVICES}, got {gaia_tap!r}")
    return Settings(
        data_dir=Path(env.get("DSS_DATA_DIR", "data")),
        gaia_schema=gaia_schema,
        max_epoch_downloads=int(max_downloads_text),
        gaia_user=gaia_user,
        gaia_password=gaia_password,
        gaia_tap=gaia_tap,
    )

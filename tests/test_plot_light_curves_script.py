import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

from dyson_swarm_search.candidates import HEPHAISTOS_CANDIDATES

_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "plot_light_curves.py"


def _load() -> ModuleType:
    pytest.importorskip("matplotlib")
    spec = importlib.util.spec_from_file_location("plot_light_curves", _SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_blinded_stars_are_refused(tmp_path: Path) -> None:
    script = _load()
    (tmp_path / "ellipsoid-targets-dr4-20261218T000000Z.csv").write_text(
        "source_id,ra\n111,1.0\n222,2.0\n", encoding="utf-8"
    )
    forbidden = script.forbidden_ids(tmp_path)
    assert {111, 222} <= forbidden
    assert HEPHAISTOS_CANDIDATES[0].gaia_dr3_source_id in forbidden
    assert script.checked_ids([5, 6], forbidden) == [5, 6]
    with pytest.raises(ValueError, match="blinded"):
        script.checked_ids([5, 222], forbidden)


def test_missing_target_list_stops_the_script(tmp_path: Path) -> None:
    script = _load()
    with pytest.raises(FileNotFoundError, match="ellipsoid-targets"):
        script.forbidden_ids(tmp_path)

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent
INFORMER = (Path(__file__).parent / "fixtures" / "meteo_informer_33135.js").read_text(
    encoding="utf-8"
)


def load_script() -> ModuleType:
    path = ROOT / ".github" / "scripts" / "build_meteo_site.py"
    spec = importlib.util.spec_from_file_location("build_meteo_site", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


site = load_script()


def test_parses_current_weather_from_saved_informer() -> None:
    assert site.parse_informer(INFORMER) == {
        "observed_time": "16:40",
        "observed_date": "01 Грудня",
        "condition": "Хмарно з проясненнями",
        "temperature": -1,
        "humidity": 52,
        "pressure": 768,
        "wind_direction": "Західний",
        "wind_speed": 2,
    }


def test_forecast_placeholders_do_not_leak_into_current_weather() -> None:
    # The saved response already has {#IPD3#}/{#TTD3#} in the forecast block.
    assert "{#" in INFORMER
    assert all("{#" not in str(v) for v in site.parse_informer(INFORMER).values())


def test_placeholders_in_current_weather_are_dropped() -> None:
    source = re.sub(r'(cw-i title=")[^"]*', r"\1{#CW#}", INFORMER)
    source = re.sub(r"(</meteogovua-informer-cw-p-d-vp>)\d+", r"\1{#VP#}", source)
    weather = site.parse_informer(source)
    assert weather is not None
    assert "condition" not in weather
    assert "humidity" not in weather
    assert weather["temperature"] == -1


def test_informer_without_temperature_gives_no_weather() -> None:
    source = re.sub(r"(<meteogovua-informer-cw-t[^>]*>)-?\d+", r"\1{#TT#}", INFORMER)
    assert site.parse_informer(source) is None
    assert site.parse_informer("") is None


def test_to_number_accepts_unicode_minus_and_comma() -> None:
    assert site.to_number("−3") == -3
    assert site.to_number("+1,5") == 1.5
    assert site.to_number("н/д") is None


def warning_feature(region: int, *items: dict[str, str]) -> dict[str, object]:
    return {
        "properties": {
            "R": region,
            "A": list(items),
            "_meta": {"endpoint": "https://www.meteo.gov.ua/ua/_attns-hydro.json"},
        }
    }


def test_hydro_warnings_keep_chernihiv_basins_and_deduplicate() -> None:
    ice = {"P": "27.11, 12:00 &mdash; 05.12, 23:59", "D": "Льодові явища:\r\n- річки; \r\n- озера"}
    features = [
        warning_feature(38, ice),
        warning_feature(57, ice),  # same warning for another Chernihiv basin
        warning_feature(10, {"P": "01.12", "D": "Інший регіон"}),
        warning_feature(66, {"P": "02.12", "D": "  "}),
        {"properties": {"R": 35, "A": [ice], "_meta": {"endpoint": "x/_attns-meteo.json"}}},
    ]
    assert site.hydro_warnings(features) == [
        {"period": "27.11, 12:00 — 05.12, 23:59", "text": "Льодові явища:\n- річки;\n- озера"}
    ]

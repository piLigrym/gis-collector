import html
import json
import os
import re
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

KINDS = {
    "_hydro-posts.js": "hydro",
    "_meteo-stations.js": "meteo",
    "_radio-posts.js": "radio",
}
HYDRO_WARNINGS_FILE = "_attns-hydro.json"
CHERNIHIV_HYDRO_REGIONS = {35, 38, 57, 66}
INFORMER_URL = "https://www.meteo.gov.ua/ua/informer/{index}.js"
USER_AGENT = "gis-collector-publisher/1.0"
PLACEHOLDER = re.compile(r"\{#\w+#\}")

INFORMER_FIELDS = {
    "observed_time": r"<meteogovua-informer-header-dt title=\"([^\"]*)\"",
    "observed_date": r"<meteogovua-informer-header-dt[^>]*>([^<]*)<",
    "condition": r"<meteogovua-informer-cw-i title=\"([^\"]*)\"",
    "temperature": r"<meteogovua-informer-cw-t[^>]*>([^<&]*)&deg;",
    "humidity": r"<meteogovua-informer-cw-p-d-vp[^>]*></meteogovua-informer-cw-p-d-vp>([^<]*)<",
    "pressure": r"<meteogovua-informer-cw-p-d-at[^>]*></meteogovua-informer-cw-p-d-at>([^<]*)<",
    "wind_direction": r"<meteogovua-informer-cw-p-d-sv title=\"Вітер ?([^\"]*)\"",
    "wind_speed": r"<meteogovua-informer-cw-p-d-sv[^>]*></meteogovua-informer-cw-p-d-sv>([^<]*)<",
}
NUMERIC = {"temperature", "humidity", "pressure", "wind_speed"}


def endpoint_file(feature):
    endpoint = (feature.get("properties", {}).get("_meta") or {}).get("endpoint", "")
    return endpoint.rsplit("/", 1)[-1]


def clean(value):
    value = html.unescape(value).replace("\xa0", " ").strip()
    return None if not value or PLACEHOLDER.search(value) else value


def to_number(value):
    try:
        number = float(value.replace(",", ".").replace("−", "-"))
    except ValueError:
        return None
    return int(number) if number.is_integer() else number


def parse_informer(source):
    weather = {}
    for key, pattern in INFORMER_FIELDS.items():
        match = re.search(pattern, source)
        value = clean(match.group(1)) if match else None
        if value is not None and key in NUMERIC:
            value = to_number(value)
        if value is not None:
            weather[key] = value
    return weather if "temperature" in weather else None


def fetch_informer(index):
    request = urllib.request.Request(
        INFORMER_URL.format(index=index), headers={"User-Agent": USER_AGENT}
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return response.read().decode("utf-8", errors="replace")


def add_weather(stations):
    ok = 0
    for feature in stations:
        properties = feature["properties"]
        if properties.get("kind") != "meteo" or properties.get("i") is None:
            continue
        try:
            weather = parse_informer(fetch_informer(properties["i"]))
        except Exception as error:
            print(f"informer {properties['i']} failed: {error}", file=sys.stderr)
            weather = None
        if weather:
            weather["source"] = INFORMER_URL.format(index=properties["i"])
            properties["weather"] = weather
            ok += 1
        time.sleep(0.5)
    return ok


def hydro_warnings(features):
    warnings = []
    seen = set()
    for feature in features:
        if endpoint_file(feature) != HYDRO_WARNINGS_FILE:
            continue
        properties = feature.get("properties", {})
        if properties.get("R") not in CHERNIHIV_HYDRO_REGIONS:
            continue
        for item in properties.get("A") or []:
            period = clean(item.get("P") or "")
            text = clean(re.sub(r"[ \t]*(\r\n?|\n)", "\n", item.get("D") or ""))
            if not text or (period, text) in seen:
                continue
            seen.add((period, text))
            warnings.append({"period": period, "text": text})
    return warnings


def main(site_dir):
    site = Path(site_dir)
    full = json.loads((site / "meteo.geojson").read_text(encoding="utf-8"))
    if full.get("type") != "FeatureCollection":
        sys.exit("meteo.geojson is not a FeatureCollection")
    features = full.get("features", [])

    stations = []
    counts = {kind: 0 for kind in KINDS.values()}
    for feature in features:
        geometry = feature.get("geometry") or {}
        kind = KINDS.get(endpoint_file(feature))
        if kind and geometry.get("type") == "Point":
            feature["properties"]["kind"] = kind
            stations.append(feature)
            counts[kind] += 1

    empty = [kind for kind, n in counts.items() if n == 0]
    if empty:
        sys.exit(f"no point features for: {', '.join(empty)}")

    weather_ok = add_weather(stations)
    warnings = hydro_warnings(features)

    generated_at = datetime.now(UTC).replace(microsecond=0).isoformat()
    (site / "meteo-stations.geojson").write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "generated_at": generated_at,
                "hydro_warnings": warnings,
                "features": stations,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    meta = {
        "generated_at": generated_at,
        "counts": counts,
        "weather_ok": weather_ok,
        "hydro_warnings": len(warnings),
        "total_features": len(features),
        "collector_commit": os.environ.get("GITHUB_SHA", ""),
    }
    (site / "meteo.meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site")

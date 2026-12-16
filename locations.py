"""Preferências de localização e correspondência com as localidades das vagas."""

from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import re
import unicodedata


def normalize(value):
    value = unicodedata.normalize("NFD", value.casefold())
    return " ".join("".join(char for char in value if not unicodedata.combining(char)).split())


@lru_cache(maxsize=1)
def _catalog():
    path = Path(__file__).with_name("geo") / "locations.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    countries = defaultdict(set)
    cities = defaultdict(set)
    regions = defaultdict(set)
    subdivisions = defaultdict(set)
    for country, aliases in data["countries"].items():
        for alias in aliases:
            countries[normalize(alias)].add(country)
    for name, region, country, code, *extra in data["places"]:
        kind = extra[0] if extra else "city"
        aliases = extra[1] if len(extra) > 1 else []
        if kind == "region":
            regions[normalize(name)].add((country, code))
            subdivisions[country, normalize(name)].add(code)
        else:
            for alias in [name, *aliases]:
                cities[normalize(alias)].add((country, code, normalize(name)))
    return countries, cities, regions, subdivisions, set(data["countries"])


def _places(value):
    try:
        places = json.loads(value)
    except (TypeError, ValueError):
        places = None
    if isinstance(places, list):
        return [
            item for item in places
            if (isinstance(item, str) and item.strip())
            or (isinstance(item, dict) and all(isinstance(item.get(k), str) for k in ("name", "country", "kind"))
                and isinstance(item.get("code", ""), str))
        ]
    return [item.strip() for item in (value or "").split(",") if item.strip()]


def _geography(location):
    country_aliases, cities, regions, subdivisions, iso = _catalog()
    matched_countries, matched_regions, matched_cities = set(), set(), set()
    for group in re.split(r"[;/|\n]+", location):
        raw_parts = [part.strip() for part in re.split(r"[,()–—]|\s+-\s+", group) if part.strip()]
        parts = [normalize(part) for part in raw_parts]
        city_candidates = [(i, cities[part]) for i, part in enumerate(parts) if part in cities]
        qualifiers = set()
        narrowed_cities = set()
        for i, candidates in city_candidates:
            for country, code, name in candidates:
                for j in range(i + 1, len(parts)):
                    if code and (raw_parts[j].upper() == code or code in subdivisions.get((country, parts[j]), ())):
                        narrowed_cities.add((country, code, name))
                        qualifiers.add(j)
        explicit = set()
        for index, (raw, part) in enumerate(zip(raw_parts, parts)):
            if index in qualifiers:
                continue
            if part in country_aliases:
                explicit.update(country_aliases[part])
            if raw in iso:
                explicit.add(raw)
        matched_countries.update(explicit)

        for candidates in ([narrowed_cities] if narrowed_cities else [c for _, c in city_candidates]):
            if explicit:
                candidates = {city for city in candidates if city[0] in explicit}
            if len({(country, code) for country, code, _ in candidates}) != 1:
                continue
            matched_cities.update(candidates)
            for country, code, _ in candidates:
                matched_regions.add((country, code))
                matched_countries.add(country)

        for part in parts:
            candidates = regions.get(part, set())
            if explicit:
                candidates = {region for region in candidates if region[0] in explicit}
            if len(candidates) == 1:
                matched_regions.update(candidates)
                matched_countries.update(country for country, _ in candidates)
    return matched_countries, matched_regions, matched_cities


def match(location, profile):
    """Uma seleção de cidade, região ou país basta para corresponder à vaga."""
    places = _places(profile.get("places", ""))
    countries = {code.strip().upper() for code in (profile.get("countries") or "").split(",") if code.strip()}
    if not places and not countries:
        return True
    text = normalize(location or "")
    if any(normalize(place) in text for place in places if isinstance(place, str)):
        return True
    found_countries, found_regions, found_cities = _geography(location or "")
    if countries & found_countries:
        return True
    for place in places:
        if isinstance(place, str):
            continue
        country, code = place["country"], place.get("code", "")
        if place["kind"] == "region" and (country, code) in found_regions:
            return True
        if place["kind"] == "city" and (country, code, normalize(place["name"])) in found_cities:
            return True
    return False

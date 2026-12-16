import json

from locations import _catalog, match


def preference(name, country, code, kind="city"):
    return {"places": json.dumps([dict(name=name, country=country, code=code, kind=kind)])}


def test_structured_city_and_region():
    goiania = preference("Goiânia", "BR", "GO")
    assert match("Goiania, GO, Brasil", goiania)
    assert not match("Goianira, GO, Brasil", goiania)
    assert not match("Goiânia, Estados Unidos", goiania)
    assert match("Goiânia", preference("Goiás", "BR", "GO", "region"))


def test_country_resolution_and_legacy_places():
    assert match("Toronto, Ontario", {"countries": "CA"})
    assert not match("San Francisco, CA", {"countries": "CA"})
    assert match("San Francisco, CA", {"countries": "US"})
    assert match("São Paulo, SP", {"places": "Sao Paulo, Rio de Janeiro", "countries": "PT"})
    assert match("Lisboa, Portugal", {"places": "Sao Paulo", "countries": "PT"})
    assert not match("Toronto, Ontario", {"places": "Sao Paulo", "countries": "PT"})


def test_iso_catalog_has_local_flags():
    from pathlib import Path

    *_, countries = _catalog()
    flags = Path(__file__).with_name("geo") / "flags"
    assert len(countries) == 249
    assert {flag.stem.upper() for flag in flags.glob("*.svg")} == countries

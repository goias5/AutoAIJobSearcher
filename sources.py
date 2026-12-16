"""Reconhecimento local de anúncios e URLs para pesquisa manual em portais."""
import re
from urllib.parse import parse_qs, urlencode, urlsplit

_HOSTS = {
    "linkedin": {"linkedin.com", "www.linkedin.com", "br.linkedin.com"},
    "indeed": {"br.indeed.com", "www.indeed.com", "indeed.com"},
    "flexjobs": {"flexjobs.com", "www.flexjobs.com"},
    "remotejobs": {"remotejobs.io", "www.remotejobs.io"},
    "weworkremotely": {"weworkremotely.com", "www.weworkremotely.com"},
}
_SEARCH = {
    "linkedin": ("https://www.linkedin.com/jobs/search/", "keywords"),
    "indeed": ("https://br.indeed.com/jobs", "q"),
}
_DISABLED = {
    "flexjobs": "O FlexJobs se destina a pessoas a partir de 18 anos.",
    "remotejobs": "O RemoteJobs.io exige idade mínima de 18 anos.",
    "weworkremotely": "O We Work Remotely exige maioridade no local de residência.",
}
_UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
_SLUG = r"[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)*"
_PATH_IDS = {
    "linkedin": rf"/jobs/view/(?:{_SLUG}-)?([0-9]+)",
    "flexjobs": rf"/publicjobs/(?:{_SLUG}-)?({_UUID})",
    "remotejobs": rf"/jobs/(?:{_SLUG}-)?({_UUID})",
    "weworkremotely": r"/remote-jobs/([a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)+)",
}


def identify(url: str) -> tuple[str, str] | None:
    """Reconhece formatos de URL sem consultar o portal nem inferir o destino."""
    if not isinstance(url, str) or re.search(r"[\s\\\x00-\x1f\x7f]", url):
        return None
    try:
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.username is not None or parts.port not in (None, 443):
            return None
    except ValueError:
        return None

    portal = next((name for name, hosts in _HOSTS.items() if parts.hostname in hosts), None)
    if portal is None:
        return None
    path = parts.path.removesuffix("/")
    if portal == "indeed" and path == "/viewjob":
        ids = parse_qs(parts.query, keep_blank_values=True).get("jk", [])
        if len(ids) == 1 and re.fullmatch(r"[0-9a-f]{16}", ids[0], re.IGNORECASE):
            return portal, ids[0].lower()
    elif portal == "flexjobs" and re.fullmatch(r"/gjw/[\w-]+/[\w-]+/publicjobs", path):
        ids = parse_qs(parts.query, keep_blank_values=True).get("id", [])
        if len(ids) == 1 and re.fullmatch(_UUID, ids[0], re.IGNORECASE):
            return portal, ids[0].lower()
    elif portal in _PATH_IDS:
        match = re.fullmatch(_PATH_IDS[portal], path, re.IGNORECASE)
        if match:
            return portal, match[1].lower()
    return None


def search(portal: str, query: str) -> str:
    """Monta o endereço da busca que a pessoa pode abrir no navegador."""
    if portal in _DISABLED:
        raise ValueError(_DISABLED[portal])
    if portal not in _SEARCH:
        raise ValueError("Portal de vagas desconhecido.")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Informe o cargo ou palavra-chave da busca.")
    base, param = _SEARCH[portal]
    return base + "?" + urlencode({param: query.strip()})


def discover(portal: str, query: str) -> list[dict[str, str]]:
    """Informa a indisponibilidade de coleta antes de qualquer acesso externo."""
    if portal in _DISABLED:
        raise ValueError(_DISABLED[portal])
    if portal not in _SEARCH:
        raise ValueError("Portal de vagas desconhecido.")
    raise ValueError("Coleta automática indisponível neste portal. Use a busca manual.")

"""Identidade de anúncios, descoberta pública e orientação local por etapa."""
import re
from urllib.parse import urlsplit

import httpx


LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"


def _parts(url):
    try:
        u = urlsplit(url)
        if (u.scheme == "https" and u.hostname and u.netloc.lower() == u.hostname
                and not re.search(r"[\\\s\x00-\x1f]", url)):
            return u.hostname, u.path.rstrip("/")
    except (ValueError, TypeError):
        pass
    return "", ""


def _provider(host):
    if host in {"jobs.lever.co", "jobs.eu.lever.co"}:
        return "lever"
    if re.fullmatch(LABEL + r"\.gupy\.io", host):
        return "gupy"
    if re.fullmatch(LABEL + r"\.wd\d+\.myworkdayjobs\.com", host):
        return "workday"


def identify(url):
    host, path = _parts(url)
    slug = _provider(host)
    if slug == "lever":
        match = re.fullmatch(r"/(" + LABEL + ")/(" + UUID + r")(?:/apply)?", path)
        if match:
            return slug, *match.groups()
    if slug == "gupy":
        match = re.fullmatch(r"/jobs/([0-9]+)", path)
        if match:
            return slug, host.split(".")[0], match[1]
    if slug == "workday":
        match = re.fullmatch(r"/(?:[a-z]{2}-[A-Z]{2}/)?[^/]+/job/(?:[^/]+/)?[^/]+_([A-Za-z0-9-]*[0-9][A-Za-z0-9-]*)(?:/apply(?:/[^/]+)?)?", path)
        if match:
            return slug, host.split(".")[0], match[1]


def fetch(board):
    region = "eu." if board.startswith("eu:") else ""
    tenant = board.removeprefix("eu:")
    if not re.fullmatch(LABEL, tenant):
        raise ValueError("Empresa Lever inválida")
    offset = 0
    seen = set()
    while True:
        result = httpx.get(f"https://api.{region}lever.co/v0/postings/{tenant}",
                           params=dict(mode="json", skip=offset, limit=100), timeout=22)
        result.raise_for_status()
        rows = result.json()
        before = len(seen)
        for row in rows:
            url = row.get("hostedUrl", "")
            identity = identify(url)
            if identity != ("lever", tenant, row.get("id")) or not row.get("text") or identity in seen:
                continue
            seen.add(identity)
            yield dict(key=":".join(identity), company=tenant, title=row["text"],
                       location=(row.get("categories") or {}).get("location") or "A confirmar",
                       url=url, description=(row.get("descriptionPlain") or "")[:30000], posted="")
        if len(rows) < 100:
            return
        if len(seen) == before:
            raise ValueError("A página Lever não contém novos anúncios verificáveis.")
        offset += len(rows)


PROBE = """() => {
  const visible = selector => [...document.querySelectorAll(selector)].some(e => e.getClientRects().length);
  const headings = [...document.querySelectorAll('h1,h2,[role=status]')]
    .filter(e => e.getClientRects().length).map(e => e.innerText.trim());
  if (visible('input[type=password],input[autocomplete=one-time-code],iframe[src*=captcha]')) return 'login';
  if (headings.some(t => /^(application submitted|application received|candidatura enviada|inscrição realizada)[.!]?$/i.test(t))) return 'receipt';
  if (visible('input[type=file]')) return 'attachment';
  if (visible('[aria-invalid=true]')) return 'required';
  if (visible('form input:not([type=hidden]),form select,form textarea')) return 'fields';
  return 'review';
}"""

MESSAGES = {
    "login": "Conclua o acesso ou a verificação no navegador assistido. Depois analise a etapa novamente.",
    "receipt": "A página exibe um possível comprovante. Confira a empresa e a requisição antes de registrar o resultado. Evite repetir o envio.",
    "attachment": "Selecione o currículo no site e confira o nome do arquivo e os dados importados antes de avançar.",
    "required": "Revise os campos sinalizados e as perguntas que aparecerem após suas respostas. Analise novamente ao avançar.",
    "fields": "Responda no site com seu perfil e revise as declarações e perguntas condicionais antes de avançar.",
    "review": "Confira a vaga e a etapa no site. Após o envio manual, confira o comprovante da requisição.",
}


def inspect_page(url, evaluate):
    host, _ = _parts(url)
    provider = _provider(host)
    if not provider:
        return None
    try:
        stage = evaluate(PROBE)
    except Exception:
        stage = "review"
    if not isinstance(stage, str) or stage not in MESSAGES:
        stage = "review"
    return dict(provider=provider, stage=stage, allow_fill=False, message=MESSAGES[stage])

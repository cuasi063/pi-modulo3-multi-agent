from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

WIKI_API = "https://es.wikipedia.org/w/api.php"

TOPICS_BY_DOMAIN = {
    "hr": [
        "Recursos humanos",
        "Derecho laboral",
        "Teletrabajo",
        "Vacaciones",
        "Nómina",
        "Cultura organizacional",
        "Rotación de personal",
        "Evaluación del desempeño",
        "Salud laboral",
        "Satisfacción laboral",
        "Productividad laboral",
        "Entrevista de trabajo",
    ],
    "tech": [
        "Soporte técnico",
        "Ciberseguridad",
        "Seguridad informática",
        "Phishing",
        "Autenticación de dos factores",
        "Red privada virtual",
        "Contraseña",
        "Copia de seguridad",
        "Gestión de incidentes",
        "Mesa de ayuda",
        "Control de acceso",
        "Ingeniería social (seguridad informática)",
    ],
    "finance": [
        "Finanzas corporativas",
        "Flujo de caja",
        "Presupuesto",
        "Factura",
        "Contabilidad",
        "Balance general",
        "Estado de resultados",
        "Liquidez",
        "Rentabilidad",
        "Activo",
        "Pasivo",
        "Impuesto sobre el valor añadido",
    ],
}


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9áéíóúñü\s-]", "", text)
    text = re.sub(r"\s+", "-", text)
    return text


def fetch_wikipedia_extract(title: str) -> tuple[str, str] | None:
    params = {
        "action": "query",
        "format": "json",
        "prop": "extracts",
        "explaintext": 1,
        "redirects": 1,
        "titles": title,
    }
    url = f"{WIKI_API}?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": "PI-Modulo3-Henry/1.0"})
    with urlopen(request, timeout=30) as response:  # nosec B310
        payload = json.loads(response.read().decode("utf-8"))

    pages = payload.get("query", {}).get("pages", {})
    if not pages:
        return None

    page = next(iter(pages.values()))
    if "missing" in page:
        return None

    extract = (page.get("extract") or "").strip()
    real_title = (page.get("title") or title).strip()

    if len(extract) < 500:
        return None

    source_url = f"https://es.wikipedia.org/wiki/{real_title.replace(' ', '_')}"
    return extract, source_url


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    source_index: dict[str, list[dict]] = {"hr": [], "tech": [], "finance": []}

    now = datetime.now(timezone.utc).isoformat()

    for domain, topics in TOPICS_BY_DOMAIN.items():
        target_dir = DATA_DIR / f"{domain}_docs"
        target_dir.mkdir(parents=True, exist_ok=True)

        for old in target_dir.glob("*.md"):
            old.unlink()

        saved = 0
        for title in topics:
            try:
                result = fetch_wikipedia_extract(title)
            except Exception as exc:
                print(f"[WARN] Error de red en '{title}': {exc}")
                continue

            if result is None:
                print(f"[WARN] Sin contenido suficiente para '{title}'")
                continue

            extract, source_url = result
            filename = f"{saved + 1:02d}_{slugify(title)}.md"
            path = target_dir / filename

            content = (
                f"# {title}\n\n"
                f"Dominio: {domain}\n"
                f"Fuente: {source_url}\n"
                f"Fecha de consulta: {now}\n\n"
                f"## Contenido\n\n{extract}\n"
            )
            path.write_text(content, encoding="utf-8")

            source_index[domain].append(
                {
                    "title": title,
                    "file": str(path.relative_to(ROOT)).replace("\\", "/"),
                    "source_url": source_url,
                    "fetched_at": now,
                }
            )
            saved += 1
            print(f"[OK] {domain}: {title}")

        print(f"Dominio {domain}: {saved} documentos guardados")

    (ROOT / "outputs").mkdir(parents=True, exist_ok=True)
    (ROOT / "outputs" / "source_index.json").write_text(
        json.dumps(source_index, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\nDescarga completada. Archivo indice: outputs/source_index.json")


if __name__ == "__main__":
    main()

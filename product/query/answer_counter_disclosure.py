"""Sourced counter-authority disclosure appended to the answer (QUERY_MAP_MVP §8).

Why this exists
---------------
``QUERY_MAP_MVP.md`` §8 requires the sourced answer to

* answer the legal question;
* cite decisions actually retrieved from the source;
* separate strong propositions from uncertainty;
* **mention material counter-authorities / exceptions surfaced by the
  adversarial pass**;
* provide links / identifiers so the user can inspect the underlying decision.

Measured on the shipped slice bundles (fixture and degraded extractive paths),
the answer prose never mentioned the counter-authority rows at all: the
adversarial pass wrote ``counter_status`` / ``counter_evidence`` on the map
rows and the counter panel listed them, but a jurist reading only the answer
saw a confident prose block with no reference to a limitation or exception.
The map had the information; the answer did not.

What this module does
---------------------
After the answer and every adversarial/counter stages have run (it is called
at the very end of ``enrich_query_bundle``), it appends ONE deterministic,
clearly-marked section to ``answer["prose"]`` and publishes the structured
record under ``answer["counter_authority_disclosure"]``:

* **evidenced counter rows** (``counter_status.counter_evidenced``: counter
  status AND a non-empty verbatim ``counter_evidence`` AND
  ``counter_evidence_verified is True``) are named with their id, status,
  uncertainty when present, and a verbatim quote of their own evidence;
* **unevidenced counter rows** are named as *unverified candidates kept for
  visibility* with their product-recorded reason code — never quoted as a
  counter-authority and never left out (the UI already lists them);
* when the pass found no counter row it says so **only** when the pass was
  actually measured; a degraded/writer-aborted/vacuous pass yields "not
  measured", never "no contrary authority exists".

It cannot invent a citation or a quote: every quote is sliced from the row's
own ``counter_evidence`` (whitespace-stripped, clipped at a whitespace
boundary and marked truncated when clipped).  It never edits
``cited_decision_ids`` (a counter row is not a citation of the answer), never
touches geometry, ranks, clusters, relations or a frozen input, and is
idempotent (a re-run replaces its own previous section instead of appending a
second copy).

Claim ceiling: answer-composition disclosure of data already in the bundle.
No retrieval, no classification, no legal-usefulness, frozen-bar or serve
claim.
"""
from __future__ import annotations

from typing import Any

from .answer_gap import detect_language
from .counter_status import (
    counter_evidenced,
    is_counter_status,
)

SCHEMA = "product-answer-counter-disclosure/1"

#: Most evidenced rows spelled out in the prose section (the structured record
#: always carries every row, so a truncated list is a display bound only).
MAX_EVIDENCED_MENTIONS = 5

#: Longest verbatim quote printed in the prose section.
MAX_QUOTE_CHARS = 300

#: Rows above this are named without a quote in the prose; the structured record
#: still carries every id.
MAX_QUOTE_ROWS = 5

SECTION_HEADER = {
    "fr": "Contre-autorités et exceptions (passe contradictoire indépendante)",
    "de": "Gegenautoritäten und Ausnahmen (unabhängiger Gegenprüfung)",
    "it": "Contro-autorità ed eccezioni (passaggio contraddittorio indipendente)",
    "en": "Counter-authorities and exceptions (independent adversarial pass)",
}

TEXT = {
    "fr": {
        "evidenced_head": "Contre-autorités étayées retenues par la passe ({n}) :",
        "evidenced_item": "- {id} ({status}{uncertainty}) : « {quote} »",
        "unevidenced_head": "Candidats non étayés, conservés pour visibilité ({n}) — aucune qualification retenue :",
        "unevidenced_item": "- {id} ({status}) : preuve non vérifiée{reason}",
        "reason": " (motif : {code})",
        "truncated": " […]",
        "fetched": "{shown} sur {total} lignes étayées détaillées ci-dessus ; le reste figure dans la carte et le panneau contre-autorités.",
        "none_measured": "La passe contradictoire n'a retenu aucune contre-autorité étayée sur le corpus récupéré.",
        "none_degraded": "Passe contradictoire non mesurée ({code}) : l'absence de contre-autorité affichée ne signifie pas qu'aucune autorité contraire n'existe.",
        "none_not_attempted": "Passe contradictoire non exécutée : aucune conclusion sur l'existence d'une autorité contraire n'est tirée.",
        "uncertainty": ", incertitude {value}",
        "footnote": "Section ajoutée par le produit à partir des lignes du bundle (citations reproduites mot pour mot) ; les qualifications restent des candidats heuristiques, pas un avis juridique.",
        "unverified_reason": "non consigné",
    },
    "de": {
        "evidenced_head": "Belegte Gegenautoritäten aus der Gegenprüfung ({n}):",
        "evidenced_item": "- {id} ({status}{uncertainty}): « {quote} »",
        "unevidenced_head": "Nicht belegte Kandidaten, nur zur Sichtbarkeit behalten ({n}) — keine Qualifikation:",
        "unevidenced_item": "- {id} ({status}): Beleg nicht verifiziert{reason}",
        "reason": " (Grund: {code})",
        "truncated": " […]",
        "fetched": "{shown} von {total} belegten Zeilen oben aufgeführt; die übrigen stehen auf der Karte und im Gegenautoritäten-Panel.",
        "none_measured": "Die Gegenprüfung hat im abgerufenen Bestand keine belegte Gegenautorität gefunden.",
        "none_degraded": "Gegenprüfung nicht gemessen ({code}): eine leere Anzeige bedeutet nicht, dass keine Gegenautorität existiert.",
        "none_not_attempted": "Gegenprüfung nicht ausgeführt: keine Aussage über das Bestehen einer Gegenautorität.",
        "uncertainty": ", Unsicherheit {value}",
        "footnote": "Vom Produkt aus den Bundle-Zeilen ergänzter Abschnitt (Zitate wörtlich); die Qualifikationen bleiben heuristische Kandidaten und sind keine Rechtsberatung.",
        "unverified_reason": "nicht verzeichnet",
    },
    "it": {
        "evidenced_head": "Contro-autorità comprovate dal passaggio ({n}):",
        "evidenced_item": "- {id} ({status}{uncertainty}): « {quote} »",
        "unevidenced_head": "Candidati non comprovati, mantenuti per visibilità ({n}) — nessuna qualificazione:",
        "unevidenced_item": "- {id} ({status}): prova non verificata{reason}",
        "reason": " (motivo: {code})",
        "truncated": " […]",
        "fetched": "{shown} di {total} righe comprovate elencate sopra; le altre restano sulla mappa e nel pannello contro-autorità.",
        "none_measured": "Il passaggio contraddittorio non ha ritenuto alcuna contro-autorità comprovata nel corpus recuperato.",
        "none_degraded": "Passaggio contraddittorio non misurato ({code}): un insieme vuoto non significa che non esista un'autorità contraria.",
        "none_not_attempted": "Passaggio contraddittorio non eseguito: nessuna conclusione sull'esistenza di un'autorità contraria.",
        "uncertainty": ", incertezza {value}",
        "footnote": "Sezione aggiunta dal prodotto dalle righe del bundle (citazioni alla lettera); le qualificazioni restano candidati euristici, non un parere legale.",
        "unverified_reason": "non registrato",
    },
    "en": {
        "evidenced_head": "Evidenced counter-authorities from the adversarial pass ({n}):",
        "evidenced_item": "- {id} ({status}{uncertainty}): “{quote}”",
        "unevidenced_head": "Unevidenced candidates kept for visibility ({n}) — no qualification issued:",
        "unevidenced_item": "- {id} ({status}): evidence not verified{reason}",
        "reason": " (reason: {code})",
        "truncated": " […]",
        "fetched": "{shown} of {total} evidenced rows spelled out above; the rest are on the map and in the counter-authority panel.",
        "none_measured": "The adversarial pass retained no evidenced counter-authority in the retrieved corpus.",
        "none_degraded": "Adversarial pass not measured ({code}): an empty display does not mean no contrary authority exists.",
        "none_not_attempted": "Adversarial pass not run: no conclusion is drawn about contrary authority.",
        "uncertainty": ", uncertainty {value}",
        "footnote": "Section added by the product from the bundle rows (quotes verbatim); the qualifications remain heuristic candidates, not legal advice.",
        "unverified_reason": "not recorded",
    },
}

CLAIM_CEILING = (
    "Answer-composition disclosure of counter rows already present in the bundle; "
    "quotes are verbatim slices of each row's own counter_evidence and no label, "
    "citation, geometry or frozen input is created or edited. No legal-usefulness, "
    "frozen-bar or serve claim."
)


def _uncertainty_text(row: dict, t: dict) -> str:
    value = row.get("counter_uncertainty")
    if value is None or isinstance(value, bool):
        return ""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return ""
    return t["uncertainty"].format(value=f"{num:.2f}")


def _clip_verbatim(text: str) -> tuple[str, bool]:
    """Return (verbatim prefix, truncated). Never alters characters inside the prefix."""
    clean = " ".join(str(text or "").split())
    if len(clean) <= MAX_QUOTE_CHARS:
        return clean, False
    cut = clean.rfind(" ", 0, MAX_QUOTE_CHARS)
    if cut <= 0:
        cut = MAX_QUOTE_CHARS
    return clean[:cut].rstrip(), True


def _reason_code(row: dict) -> str:
    direct = str(row.get("counter_evidence_unevidenced_reason") or "").strip()
    if direct:
        return direct
    span = row.get("counter_evidence_span")
    if isinstance(span, dict) and span.get("selected") is False:
        return str(span.get("reason_code") or "").strip()
    return ""


def _counter_rows(decisions: list[dict]) -> list[dict]:
    rows = [
        d for d in decisions
        if isinstance(d, dict) and is_counter_status(d.get("counter_status"))
    ]
    rows.sort(key=lambda d: (int(d.get("rank") or 10**9), str(d.get("decision_id") or "")))
    return rows


def _adversarial_state(bundle: dict) -> dict[str, Any]:
    prov = bundle.get("provenance") if isinstance(bundle.get("provenance"), dict) else {}
    adv = prov.get("adversarial_retrieval") if isinstance(prov.get("adversarial_retrieval"), dict) else {}
    status = str(adv.get("adversarial_status") or "")
    code = str(adv.get("degradation_code") or "")
    if not code:
        code = str(((bundle.get("answer") or {}).get("degradation") or {}).get("code") or "")
    degraded = bool(adv.get("degraded")) or status in (
        "DEGRADED_WRITER_ABORT", "VACUOUS_WRITER_ABORT"
    )
    measured = bool(status == "MEASURED" and not degraded)
    if not status and adv.get("attempted") is True and not degraded:
        measured = True
    return {
        "adversarial_status": status or ("DEGRADED" if degraded else "UNREPORTED"),
        "degradation_code": code or None,
        "degraded": degraded,
        "measured": measured,
    }


def build_disclosure(bundle: dict) -> dict[str, Any]:
    """Pure function: the structured counter-authority disclosure for a bundle."""
    decisions = [d for d in (bundle.get("decisions") or []) if isinstance(d, dict)]
    lang = detect_language(str(bundle.get("query") or ""), decisions)
    if lang not in TEXT:
        lang = "en"
    t = TEXT[lang]
    adv = _adversarial_state(bundle)

    counter_rows = _counter_rows(decisions)
    evidenced: list[dict[str, Any]] = []
    unevidenced: list[dict[str, Any]] = []
    for d in counter_rows:
        did = str(d.get("decision_id") or "")
        status = str(d.get("counter_status") or "")
        if counter_evidenced(d):
            quote, truncated = _clip_verbatim(d.get("counter_evidence") or "")
            entry: dict[str, Any] = {
                "decision_id": did,
                "counter_status": status,
                "citation": d.get("citation"),
                "quote": quote,
                "quote_truncated": truncated,
                "quote_chars_full": len(" ".join(str(d.get("counter_evidence") or "").split())),
            }
            if d.get("counter_uncertainty") is not None:
                entry["uncertainty"] = d.get("counter_uncertainty")
            evidenced.append(entry)
        else:
            unevidenced.append({
                "decision_id": did,
                "counter_status": status,
                "reason_code": _reason_code(d),
                "rank": d.get("rank"),
            })

    lines: list[str] = [SECTION_HEADER[lang], ""]
    prose_applied = False
    if evidenced:
        lines.append(t["evidenced_head"].format(n=len(evidenced)))
        for entry in evidenced[:MAX_EVIDENCED_MENTIONS]:
            item = t["evidenced_item"].format(
                id=entry["decision_id"],
                status=entry["counter_status"],
                uncertainty=_uncertainty_text(
                    {"counter_uncertainty": entry.get("uncertainty")}, t),
                quote=entry["quote"] + (t["truncated"] if entry["quote_truncated"] else ""),
            )
            lines.append(item)
        if len(evidenced) > MAX_EVIDENCED_MENTIONS:
            lines.append(t["fetched"].format(
                shown=MAX_EVIDENCED_MENTIONS, total=len(evidenced)))
        lines.append("")
        prose_applied = True
    if unevidenced:
        lines.append(t["unevidenced_head"].format(n=len(unevidenced)))
        for entry in unevidenced[:MAX_EVIDENCED_MENTIONS]:
            reason = t["reason"].format(code=entry["reason_code"]) if entry["reason_code"] else ""
            lines.append(t["unevidenced_item"].format(
                id=entry["decision_id"],
                status=entry["counter_status"],
                reason=reason,
            ))
        if len(unevidenced) > MAX_EVIDENCED_MENTIONS:
            lines.append(t["fetched"].format(
                shown=MAX_EVIDENCED_MENTIONS, total=len(unevidenced)))
        lines.append("")
        prose_applied = True
    if not counter_rows:
        if adv["degraded"]:
            lines.append(t["none_degraded"].format(
                code=adv["degradation_code"] or "DEGRADED"))
            prose_applied = True
        elif adv["measured"]:
            lines.append(t["none_measured"])
            prose_applied = True
        else:
            lines.append(t["none_not_attempted"])
            # An unrun pass says nothing about counter-authorities: record it
            # in provenance only, never as an answer section.
            prose_applied = False
    while lines and lines[-1] == "":
        lines.pop()
    if prose_applied and counter_rows:
        lines += ["", t["footnote"]]
    section = "\n".join(lines).strip() if prose_applied else ""

    return {
        "schema": SCHEMA,
        "language": lang,
        "section": section,
        "applied": prose_applied,
        "n_counter_rows": len(counter_rows),
        "n_evidenced": len(evidenced),
        "n_unevidenced": len(unevidenced),
        "evidenced": evidenced,
        "unevidenced": unevidenced,
        "decision_ids": [e["decision_id"] for e in evidenced]
                     + [e["decision_id"] for e in unevidenced],
        "adversarial_status": adv["adversarial_status"],
        "degradation_code": adv["degradation_code"],
        "counter_pass_measured": adv["measured"],
        "verbatim_only": True,
        "claim_ceiling": CLAIM_CEILING,
    }


def apply_answer_counter_disclosure(bundle: dict) -> dict:
    """Append the disclosure section to ``bundle['answer']['prose']`` once.

    Mutates and returns ``bundle`` (same convention as the other seam stages in
    ``product.query.pipeline``).  Idempotent: the previously generated section
    is removed from the prose before the freshly computed one is appended, so
    re-running enrichment never stacks duplicate sections.
    """
    if not isinstance(bundle, dict):
        return bundle
    answer = bundle.get("answer")
    prov = bundle.setdefault("provenance", {})
    if not isinstance(answer, dict) or not isinstance(prov, dict):
        return bundle
    report = build_disclosure(bundle)

    prose = str(answer.get("prose") or "")
    prior = answer.get("counter_authority_disclosure")
    if isinstance(prior, dict) and str(prior.get("section") or "").strip():
        old_section = str(prior.get("section"))
        idx = prose.rfind(old_section)
        if idx != -1:
            prose = prose[:idx].rstrip("\n")
        # One blank separator line was inserted before the section; normalise.
        prose = prose.rstrip()

    status = str(answer.get("status") or "")
    if (not prose or report["section"] == ""
            or status not in ("ready", "degraded", "pending")):
        # Leave the prose untouched; record why in provenance only.
        answer["counter_authority_disclosure"] = {
            **report,
            "applied": False,
            "attached_to_prose": False,
        }
        prov["answer_counter_disclosure"] = {
            "schema": SCHEMA,
            "applied": False,
            "attached_to_prose": False,
            "n_counter_rows": report["n_counter_rows"],
            "n_evidenced": report["n_evidenced"],
            "n_unevidenced": report["n_unevidenced"],
            "adversarial_status": report["adversarial_status"],
        }
        return bundle

    answer["prose"] = (prose + "\n\n" + report["section"]).strip()
    answer["counter_authority_disclosure"] = {**report, "attached_to_prose": True}
    prov["answer_counter_disclosure"] = {
        "schema": SCHEMA,
        "applied": True,
        "attached_to_prose": True,
        "language": report["language"],
        "section_sha256": __import__("hashlib").sha256(
            report["section"].encode("utf-8")).hexdigest(),
        "n_counter_rows": report["n_counter_rows"],
        "n_evidenced": report["n_evidenced"],
        "n_unevidenced": report["n_unevidenced"],
        "decision_ids": report["decision_ids"],
        "adversarial_status": report["adversarial_status"],
        "verbatim_only": True,
    }
    return bundle


__all__ = ["build_disclosure", "apply_answer_counter_disclosure", "SCHEMA"]

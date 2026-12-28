from datetime import datetime
from pathlib import Path

from commun import PLAN_B, executer
from inventaire import equipements, jeton, lire

SEUIL_SANTE = 80
API = "/dna/intent/api/v1"


def rapport_sante():
    token = jeton()
    appareils = equipements(token)
    mesures = lire(f"{API}/network-health", token, "dnac_network_health.json")
    clients = lire(f"{API}/client-health", token, "dnac_client_health.json")
    incidents = lire(f"{API}/issues", token, "dnac_issues.json")

    mesure = max(mesures, key=lambda m: m.get("timeinMillis") or 0, default={})
    score = mesure.get("healthScore")
    ouverts = sorted(
        (i for i in incidents if i.get("status", "").lower() in {"active", "open"}),
        key=lambda i: i.get("priority") or "Z",
    )
    alertes = []
    if score is not None and 0 <= score < SEUIL_SANTE:
        alertes.append(f"Santé du réseau à {score}/100, sous le seuil de {SEUIL_SANTE}.")
    for appareil in appareils:
        if appareil.get("reachabilityStatus") == "Unreachable":
            alertes.append(f"Équipement injoignable : {appareil['hostname']}.")
    for incident in ouverts:
        if incident.get("priority") in {"P1", "P2"}:
            alertes.append(f"Incident {incident['priority']} : {incident['name']}.")

    source = "réponses enregistrées (plan B)" if PLAN_B else "sandbox en direct"
    lignes = [
        f"# État du campus Atlas · {datetime.now():%d/%m/%Y %H:%M}",
        "", f"Source : {source}.", "", "## Alertes", "",
    ]
    lignes.extend(f"- {alerte}" for alerte in alertes)
    if not alertes:
        lignes.append("Aucune alerte déclenchée par les données disponibles.")

    lignes.extend(["", "## Équipements", ""])
    score_affiche = f"{score}/100" if score is not None and score >= 0 else "indisponible"
    lignes.append(f"Santé du réseau : {score_affiche}.")
    lignes.append(f"Bonne santé : {mesure.get('goodCount', '—')} ; mauvaise santé : {mesure.get('badCount', '—')}.")
    lignes.append("")
    for appareil in appareils:
        lignes.append(f"- {appareil['hostname']} · {appareil.get('managementIpAddress', '—')} · {appareil.get('reachabilityStatus', '—')}")

    lignes.extend(["", "## Clients", "", "| Type | Nombre | Score |", "|---|---:|---|"])
    details = {
        d["scoreCategory"]["value"]: d
        for site in clients for d in site.get("scoreDetail", [])
        if d.get("scoreCategory", {}).get("scoreCategory") == "CLIENT_TYPE"
    }
    for categorie in ("ALL", "WIRED", "WIRELESS"):
        detail = details.get(categorie, {})
        valeur = detail.get("scoreValue")
        affichage = "Aucun client (-1)" if valeur == -1 else valeur
        lignes.append(f"| {categorie} | {detail.get('clientCount', '—')} | {affichage if affichage is not None else '—'} |")

    lignes.extend(["", "## Incidents ouverts", ""])
    lignes.extend(f"- {i.get('priority', '—')} · {i.get('name', 'Sans nom')}" for i in ouverts)
    if not ouverts:
        lignes.append("Aucun incident ouvert.")
    destination = Path("rapport_sante.md")
    destination.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print(f"{len(alertes)} alerte(s) · {source} · fichier : {destination}")


if __name__ == "__main__":
    executer(rapport_sante)

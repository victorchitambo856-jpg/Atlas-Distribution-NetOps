"""Niveau 3 : lecture de la configuration du routeur IOS XE."""

import argparse
import json
from ncclient import manager
from ncclient.operations.errors import OperationError
from ncclient.transport.errors import TransportError

import requests

from commun import DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer, numero_etudiant, param, planb


def nom_loopback():
    return f"Loopback{100 + numero_etudiant()}"


def adresse_loopback():
    return f"10.100.{numero_etudiant()}.1"


def creer():
    chemin = f"ietf-interfaces:interfaces/interface={nom_loopback()}"
    corps = {"ietf-interfaces:interface": {
        "name": nom_loopback(),
        "description": f"Projet Atlas - etudiant {ETUDIANT}",
        "type": "iana-if-type:softwareLoopback",
        "enabled": True,
        "ietf-ip:ipv4": {"address": [{"ip": adresse_loopback(), "netmask": "255.255.255.255"}]},
    }}
    if PLAN_B:
        print(f"Plan B : aperçu local, aucune requête envoyée.\nPUT /restconf/data/{chemin}")
        print(json.dumps(corps, indent=2))
        return
    url = f"https://{param('XE_HOST')}:{param('XE_RESTCONF_PORT', '443')}/restconf/data/{chemin}"
    media = "application/yang-data+json"
    reponse = requests.put(url, json=corps, headers={"Accept": media, "Content-Type": media},
                           auth=(param("XE_USER"), param("XE_PASSWORD")), timeout=DELAI, verify=VERIFIER_TLS)
    reponse.raise_for_status()
    print(f"{nom_loopback()} : PUT HTTP {reponse.status_code}")


def lire_ressource(chemin, fichier):
    if PLAN_B:
        return planb(fichier)
    url = f"https://{param('XE_HOST')}:{param('XE_RESTCONF_PORT', '443')}/restconf/data/{chemin}"
    reponse = requests.get(
        url,
        headers={"Accept": "application/yang-data+json"},
        auth=(param("XE_USER"), param("XE_PASSWORD")),
        timeout=DELAI,
        verify=VERIFIER_TLS,
    )
    reponse.raise_for_status()
    return reponse.json()


def lire():
    routeur = lire_ressource("Cisco-IOS-XE-native:native/hostname", "restconf_hostname.json")
    interfaces = lire_ressource("ietf-interfaces:interfaces", "restconf_interfaces.json")
    print("Source :", "plan B" if PLAN_B else "sandbox en direct")
    print("Routeur :", routeur["Cisco-IOS-XE-native:hostname"])
    print(f"{'Interface':<22} {'IPv4 / masque':<35} {'Activée':<9} Description")
    for interface in interfaces["ietf-interfaces:interfaces"]["interface"]:
        adresses = interface.get("ietf-ip:ipv4", {}).get("address", [])
        ipv4 = ", ".join(f"{a['ip']}/{a.get('netmask', a.get('prefix-length', '?'))}" for a in adresses)
        active = "non" if interface.get("enabled", True) is False else "oui"
        print(f"{interface['name']:<22} {ipv4 or '—':<35} {active:<9} {interface.get('description', '')}")
    print(f"Interface prévue pour cet étudiant : {nom_loopback()} ({adresse_loopback()}/32)")


def verifier():
    donnees = lire_ressource("ietf-interfaces:interfaces", "restconf_interfaces.json")
    for interface in donnees["ietf-interfaces:interfaces"]["interface"]:
        if interface["name"] != nom_loopback():
            continue
        for adresse in interface.get("ietf-ip:ipv4", {}).get("address", []):
            masque_ok = adresse.get("netmask") == "255.255.255.255" or str(adresse.get("prefix-length")) == "32"
            if adresse.get("ip") == adresse_loopback() and masque_ok:
                print(f"Vérifié : {nom_loopback()} {adresse_loopback()}/32 · {interface.get('description', '')}")
                return
        raise SystemExit(f"{nom_loopback()} présente, adresse ou masque inattendu.")
    raise SystemExit(f"{nom_loopback()} absente des interfaces lues.")


def netconf():
    if PLAN_B:
        print("Source : plan B (réponse XML enregistrée)")
        print(planb("netconf_loopback.xml"))
        return
    filtre = (
        '<interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">'
        f"<interface><name>{nom_loopback()}</name></interface></interfaces>"
    )
    try:
        with manager.connect(
            host=param("XE_HOST"), port=int(param("XE_NETCONF_PORT", "830")),
            username=param("XE_USER"), password=param("XE_PASSWORD"),
            hostkey_verify=False, allow_agent=False, look_for_keys=False,
            device_params={"name": "iosxe"}, timeout=DELAI,
        ) as session:
            reponse = session.get_config(source="running", filter=("subtree", filtre))
            print(reponse.data_xml)
    except (TransportError, OperationError, OSError) as erreur:
        raise SystemExit(f"Échec NETCONF : {erreur}") from erreur


def supprimer():
    nom = nom_loopback()
    chemin = f"ietf-interfaces:interfaces/interface={nom}"
    if PLAN_B:
        print(f"Plan B : aperçu local, aucune requête envoyée.\nDELETE /restconf/data/{chemin}")
        return
    url = f"https://{param('XE_HOST')}:{param('XE_RESTCONF_PORT', '443')}/restconf/data/{chemin}"
    reponse = requests.delete(
        url, headers={"Accept": "application/yang-data+json"},
        auth=(param("XE_USER"), param("XE_PASSWORD")), timeout=DELAI, verify=VERIFIER_TLS,
    )
    if reponse.status_code == 404:
        donnees = lire_ressource("ietf-interfaces:interfaces", "restconf_interfaces.json")
        if all(i["name"] != nom for i in donnees["ietf-interfaces:interfaces"]["interface"]):
            print(f"{nom} : déjà absente (HTTP 404, inventaire vérifié)")
            return
    reponse.raise_for_status()
    print(f"{nom} : DELETE HTTP {reponse.status_code}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = {"lire": lire, "creer": creer, "verifier": verifier, "netconf": netconf, "supprimer": supprimer}
    parser.add_argument("action", nargs="?", choices=actions)
    arguments = parser.parse_args()
    if arguments.action:
        executer(actions[arguments.action])
    else:
        for action in (lire, creer, verifier, netconf):
            executer(action)

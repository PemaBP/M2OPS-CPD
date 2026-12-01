
import os

import requests


def build_alert_message(result):
    """Construit le message d'alerte Discord."""
    lines = [
        "🚨 **Alerte qualité — M2OPS-CPD**",
        "",
        "**Statut : ECHEC**",
        f"Date : {result.get('date_controle', 'Non renseignée')}",
        f"Nombre de violations : {result['nombre_violations']}",
        "",
    ]

    for violation in result["violations"]:
        lines.extend([
            f"**Contrôle : {violation['controle']}**",
            f"Motif : {violation['message']}",
            f"Valeur observée : {violation['valeur']}",
            f"Seuil autorisé : {violation['seuil']}",
            "",
        ])

    lines.append(
        "Pipeline Gazette — Contrôle automatique de qualité"
    )

    return "\n".join(lines)


def send_alert(result, webhook_url=None):
    """Envoie une alerte Discord uniquement en cas d'échec."""
    if result["statut"] != "ECHEC":
        return False

    url = webhook_url or os.getenv("DISCORD_WEBHOOK_URL")

    if not url:
        raise RuntimeError(
            "La variable DISCORD_WEBHOOK_URL est absente"
        )

    message = build_alert_message(result)

    try:
        response = requests.post(
            url,
            json={
                "content": message[:2000],
                "allowed_mentions": {"parse": []},
            },
            timeout=10,
        )
        response.raise_for_status()

    except requests.RequestException:
        raise RuntimeError(
            "Échec de l'envoi de l'alerte Discord"
        ) from None

    print("Alerte qualité envoyée sur Discord.")

    return True

import os
import logging
import requests

logger = logging.getLogger(__name__)


class WebhookConfigError(Exception):
    pass


def send_alert(peaks, config, alert_requested):
    # peaks : liste de {"minute", "requests", "rate_5xx"} venant de compute_stats.
    # Renvoie True si l'alerte est partie, False sinon.
    if not alert_requested:
        return False

    # L'URL est un secret : lue uniquement dans l'environnement, jamais écrite dans les logs.
    webhook_url = os.environ.get("LOGWATCH_WEBHOOK_URL")
    if not webhook_url:
        raise WebhookConfigError("LOGWATCH_WEBHOOK_URL n'est pas défini")

    if not peaks:
        logger.info("Aucun pic : pas d'alerte envoyée")
        return False

    worst = max(peaks, key=lambda p: p["rate_5xx"])
    payload = {
        # La clé "content" est le format attendu par un webhook Discord.
        "content": (
            f"logwatch : {len(peaks)} minute(s) en pic de 5xx. "
            f"Pire : {worst['minute']} ({worst['rate_5xx']:.0%} sur "
            f"{worst['requests']} requêtes)."
        )
    }

    try:
        response = requests.post(
            webhook_url,
            json=payload,
            timeout=config.get("webhook_timeout_s", 5)
        )
        # requests ne lève rien sur une réponse 4xx/5xx : raise_for_status le fait.
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        # Seulement le type d'erreur : le message de e peut contenir l'URL.
        # Le code de sortie reste 1 : le pic existe, seule l'alerte a échoué.
        logger.error("Échec de l'envoi de l'alerte : %s", type(e).__name__)
        return False

    logger.info("Alerte envoyée (HTTP %d)", response.status_code)
    return True

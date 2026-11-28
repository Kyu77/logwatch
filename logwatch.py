"""logwatch : analyse d'un log nginx (santé du site, pics de 5xx, alerte webhook).

Ce fichier relie les autres :
config_cli -> logparser -> logstats -> webhook -> report
"""

import logging
import sys

from config_cli import parse_args, load_config, merge_config, setup_logging
from logparser import read_logs, new_stats
from logstats import compute_stats
from report import get_exit_code, build_report, write_report
from webhook import send_alert, WebhookConfigError

logger = logging.getLogger("logwatch")


def main(argv=None):
    # 1. Options de la ligne de commande (argparse sort tout seul avec le code 2 si une option est fausse)
    args = parse_args(argv)
    setup_logging(args.verbose)

    # 2. Configuration : défauts < fichier JSON < options tapées
    try:
        config = load_config(args.config)
        config = merge_config(config, args)
    except ValueError as error:
        logger.error("Configuration invalide : %s", error)
        return 2

    # 3. Lecture du log et calculs
    # read_logs lit le fichier pendant que compute_stats compte,
    # donc l'erreur "fichier absent" arrive ici
    parse_stats = new_stats()
    try:
        entries = read_logs(args.file, config["exclude_paths"], parse_stats)
        stats = compute_stats(entries, config["threshold_5xx"], config["min_requests"], config["top_n"])
    except OSError as error:
        logger.error("Impossible de lire le fichier de log : %s", error)
        return 2

    if stats is None:
        logger.error("Aucune ligne valide dans %s", args.file)
        return 2

    # 4. Code de sortie : 1 s'il y a un pic, sinon 0
    code = get_exit_code(stats)

    # 5. Alerte : seulement avec --alert et s'il y a un pic
    try:
        alert_sent = send_alert(stats["peaks"], config, args.alert)
    except WebhookConfigError as error:
        logger.error("%s", error)
        return 2

    # 6. Rapport
    report = build_report(args.file, parse_stats, stats, alert_sent, code)
    try:
        write_report(report, args.format, args.output)
    except OSError as error:
        logger.error("Impossible d'écrire le rapport : %s", error)
        return 2

    return code


if __name__ == "__main__":
    sys.exit(main())

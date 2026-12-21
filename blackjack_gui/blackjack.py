import argparse
import logging

from blackjack_gui import cli, gui
from blackjack_gui.i18n import LANGUAGES, set_language, system_language, tr
from blackjack_gui.lib import get_rules


class HelpFormatter(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, prefix or tr("usage: "))


def main():
    # Select the language before argparse renders any help, even for -h.
    language = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    language.add_argument("--lang", default=system_language())
    selection, _ = language.parse_known_args()
    set_language(selection.lang)

    parser = argparse.ArgumentParser(
        description="Blackjack",
        epilog=tr("Play responsibly!"),
        formatter_class=HelpFormatter,
        add_help=False,
    )
    options = parser.add_argument_group(tr("options"))
    options.add_argument(
        "-h",
        "--help",
        action="help",
        help=tr("show this help message and exit"),
    )
    options.add_argument(
        "--lang",
        choices=tuple(LANGUAGES),
        default=selection.lang,
        help=tr(
            "Interface language. Defaults to the system language if supported."
        ),
    )
    options.add_argument(
        "--cli", action="store_true", help=tr("Open CLI version.")
    )
    options.add_argument("--ai", action="store_true", help=tr("Computer play."))
    options.add_argument(
        "--count",
        action="store_true",
        help=tr("Count cards. Default is False. Can be used with --ai."),
    )
    options.add_argument(
        "--bet",
        metavar=tr("BET"),
        type=int,
        default=10,
        help=tr("Bet size (1-100). Default is 10."),
    )
    options.add_argument(
        "--stack",
        metavar=tr("STACK"),
        type=int,
        default=200,
        help=tr("Stack size. Default is 200."),
    )
    options.add_argument(
        "--n-games",
        metavar=tr("N_GAMES"),
        type=int,
        default=10,
        help=tr("Number of rounds to be played. Default is 10."),
    )
    options.add_argument(
        "--loglevel",
        metavar=tr("LOGLEVEL"),
        type=str,
        default="DEBUG",
        help=tr("Log level. Can be DEBUG or INFO. Default is DEBUG."),
    )
    options.add_argument(
        "--cards",
        metavar=tr("CARDS"),
        type=lambda s: s.split(","),
        default=None,
        help=tr(
            "Determine first player cards. E.g. --cards=A,7 to simulate soft 18."
        ),
    )
    options.add_argument(
        "--dealer-cards",
        metavar=tr("DEALER_CARDS"),
        type=lambda s: s.split(","),
        default=None,
        help=tr("Determine first dealer cards. Useful for tests."),
    )
    options.add_argument(
        "--subset",
        type=str,
        choices=["hard", "soft", "pairs", "hard/soft", "soft/pairs"],
        help=tr("Subset of hands to be played. Default is all."),
        default=None,
    )
    options.add_argument(
        "--rules",
        type=str,
        choices=["US", "Helsinki"],
        help=tr(
            "Rules to be used. US = H17, peek, no surrender. Helsinki = S17, no peek, surrender."
        ),
        default="US",
    )
    options.add_argument(
        "--running-count",
        metavar=tr("RUNNING_COUNT"),
        type=int,
        default=0,
        help=tr("Running count. Default is 0. For testing purposes."),
    )

    args = parser.parse_args()

    args.rules = get_rules(args.rules)

    if args.cli:
        logging.basicConfig(level=args.loglevel, format="%(message)s")
        cli.play(args)
    else:
        logging.basicConfig(level="WARNING")
        gui.settings(args)


if __name__ == "__main__":
    main()

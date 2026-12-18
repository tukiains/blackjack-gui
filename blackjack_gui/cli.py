import logging
import math
from time import sleep

from .i18n import get_language, number, tr
from .lib import (
    Dealer,
    Player,
    Shoe,
    format_hand,
    get_correct_play,
    get_starting_hand,
    Rules,
)


def _prompt(message: str) -> str:
    action = input(message)
    if get_language() == "sv":
        action = action.lower()
        return {"j": "y", "t": "h"}.get(action, action)
    return action


def _is_correct(correct_play: str, action: str, decisions: dict) -> dict:
    if correct_play == action:
        decisions["correct"] += 1
    else:
        decisions["incorrect"] += 1
    return decisions


def play(args):
    rules: Rules = args.rules
    decisions = {"correct": 0, "incorrect": 0}
    n_decs = 6
    n_total_hands = 0
    dealer = Dealer(rules.game_type)
    player = Player(rules)
    player.buy_in(args.stack)
    shoe = Shoe(n_decs)
    logging.debug("----------------")
    for _ in range(args.n_games):
        logging.debug(tr("New round starts"))
        logging.debug(tr("Stack: {stack}", stack=number(player.stack)))
        logging.debug("----------------")
        if args.ai is False:
            sleep(1)
        if (
            shoe.n_cards < 52
            or args.cards is not None
            or args.subset is not None
        ):
            shoe = Shoe(n_decs)
            player.init_count()
        player.hands = []
        if (
            args.ai is True
            and args.count is True
            and player.count.true_count > 0
        ):
            if player.count.true_count < 5:
                bet = args.bet * math.ceil(player.count.true_count)
            elif player.count.true_count < 6:
                bet = 8 * args.bet
            else:
                bet = 12 * args.bet
        else:
            bet = args.bet
        hand = player.start_new_hand(bet)
        dealer.init_hand()
        if args.dealer_cards is not None:
            shoe.arrange(args.dealer_cards)
        dealer.deal(shoe)
        player.update_counts(dealer.cards, shoe)
        dealer.deal(shoe)  # Hole card
        logging.debug(tr("Dealer: {cards}", cards=dealer.cards[0]))
        if args.cards is not None:
            shoe.arrange(args.cards)
        elif args.subset is not None:
            cards = get_starting_hand(args.subset)
            shoe.arrange(cards)
        hand.deal(shoe)
        hand.deal(shoe)
        player.update_counts(hand, shoe)
        logging.debug(tr("Player: {hand}", hand=hand))

        # Insurance
        if dealer.has_ace and hand.is_blackjack is False:
            should_insure = "yes" if player.count.true_count > 3 else "no"
            if args.ai is True:
                action = (
                    "y"
                    if should_insure == "yes" and args.count is True
                    else "n"
                )
            else:
                action = _prompt(tr("Take insurance? y/n [n]"))
            if action == "y":
                decisions = _is_correct(should_insure, "yes", decisions)
                insurance_bet = bet / 2
                player.stack -= insurance_bet
                player.invested += insurance_bet
                dealer.insurance_bet = insurance_bet
        # Even money
        elif dealer.has_ace and hand.is_blackjack is True:
            should_take_even_money = (
                "yes" if player.count.true_count > 3 else "no"
            )
            if args.ai is True:
                action = (
                    "y"
                    if should_take_even_money == "yes" and args.count is True
                    else "n"
                )
            else:
                action = _prompt(tr("Take even money? y/n [n]"))
            if action == "y":
                decisions = _is_correct(
                    should_take_even_money, "yes", decisions
                )
                dealer.even_money = True

        # Dealer peek
        if rules.region == "US" and dealer.is_blackjack is True:
            if dealer.insurance_bet > 0:
                logging.debug(tr("You win insurance bet."))
                player.stack += dealer.insurance_bet * 3
            elif dealer.even_money is True:
                player.stack += hand.bet * 2
            else:
                if hand.is_blackjack is True:
                    logging.debug(tr("Game is a push."))
                    player.stack += hand.bet
                else:
                    logging.debug(tr("Dealer has BJ, you lose!"))
            n_total_hands += 1
            player.update_counts(dealer.cards, shoe)
            continue

        if hand.is_blackjack is False:
            # Surrender can be done only here. And not against dealer's Ace.
            if rules.surrender == "2-10" and not dealer.has_ace:
                correct_play = get_correct_play(
                    hand,
                    dealer.cards[0],
                    len(player.hands),
                    rules,
                    player.count,
                    deviations=True,
                )
                if args.ai is True:
                    action = "y" if correct_play == "surrender" else "n"
                else:
                    action = _prompt(tr("Surrender? y/n [n]"))
                if action == "y":
                    decisions = _is_correct(
                        correct_play, "surrender", decisions
                    )
                    hand.is_hittable = False
                    hand.surrender = True
                    player.stack += bet / 2

            # Splitting
            done_splitting = False
            while done_splitting is False:
                if hand.surrender is True:
                    break
                n_hands = len(player.hands)
                for ind in range(n_hands):
                    hand = player.hands[ind]
                    if (
                        hand.cards[0].value == hand.cards[1].value
                        and hand.is_asked_to_split is False
                        and hand.is_allowed_to_split is True
                    ):
                        correct_play = get_correct_play(
                            hand,
                            dealer.cards[0],
                            len(player.hands),
                            rules,
                            player.count,
                            deviations=True,
                        )
                        if args.ai is True:
                            action = "y" if correct_play == "split" else "n"
                        else:
                            action = _prompt(
                                tr("Split {hand}? y/n [n]", hand=hand)
                            )
                        if action == "y":
                            decisions = _is_correct(
                                correct_play, "split", decisions
                            )
                            new_hand = player.start_new_hand(bet)
                            split_card = hand.cards.pop()
                            new_hand.deal(split_card)
                            # Only one card more if split card is Ace
                            # and this hand can not be doubled anymore
                            for handy in (hand, new_hand):
                                handy.deal(shoe)
                                handy.is_split_hand = True
                                handy.is_blackjack = False
                                if handy.cards[0].label == "A":
                                    handy.is_hittable = False
                                if (
                                    handy.cards[0].label == "A"
                                    and handy.cards[1].label == "A"
                                    and not rules.resplit_aces
                                ):
                                    handy.is_allowed_to_split = False
                            logging.debug(
                                tr(
                                    "Player: {hand}",
                                    hand=format_hand(player.hands),
                                )
                            )
                        else:
                            hand.is_asked_to_split = True
                        if len(player.hands) == 4:
                            break
                        if all(
                            [
                                not hand.is_allowed_to_split or not hand.is_pair
                                for hand in player.hands
                            ]
                        ):
                            break
                done_splitting = True
                for hand in player.hands:
                    if (
                        hand.is_pair
                        and not hand.is_asked_to_split
                        and hand.is_allowed_to_split
                    ):
                        done_splitting = False
                    player.update_counts(hand, shoe)
                if len(player.hands) == 4:
                    done_splitting = True

        # Deal Player:
        for hand in player.hands:
            hand_played = False
            while hand_played is False:
                if hand.surrender is True or hand.is_blackjack:
                    break
                if hand.is_split_hand and hand.sum != 21:
                    logging.debug(tr("You are playing hand: {hand}", hand=hand))
                if len(hand.cards) == 2 and hand.is_hittable is True:
                    # Doubling
                    correct_play = get_correct_play(
                        hand,
                        dealer.cards[0],
                        len(player.hands),
                        rules,
                        player.count,
                        deviations=True,
                    )
                    if hand.sum == 21:
                        hand.played = True
                        break
                    if args.ai is True:
                        action = "y" if correct_play == "double" else "n"
                    else:
                        action = _prompt(tr("Double down? y/n [n]"))
                    if action == "y":
                        player.stack -= bet
                        hand.bet += bet
                        player.invested += bet
                        hand.deal(shoe)
                        player.update_counts(hand, shoe)
                        # Hand can't be played anymore after doubling and dealing
                        hand.is_hittable = False
                        hand_played = True
                        decisions = _is_correct(
                            correct_play, "double", decisions
                        )
                    else:
                        if correct_play != "double":
                            decisions["correct"] += 1
                        else:
                            logging.info(
                                tr("Incorrect play, correct play was double")
                            )
                            decisions["incorrect"] += 1
                if hand.is_hittable is True:
                    # Hit or stay
                    correct_play = get_correct_play(
                        hand,
                        dealer.cards[0],
                        len(player.hands),
                        rules,
                        player.count,
                        deviations=True,
                    )
                    if args.ai is True:
                        if correct_play in ("hit", "surrender"):
                            # Can not surrender anymore
                            action = "h"
                        else:
                            action = "s"
                    else:
                        action = _prompt(tr("Hit or stay? h/s [h]"))
                    if action == "s":
                        decisions = _is_correct(correct_play, "stay", decisions)
                        break
                    decisions = _is_correct(correct_play, "hit", decisions)
                    hand.deal(shoe)
                    player.update_counts(hand, shoe)
                else:
                    hand_played = True
                logging.debug(tr("Player: {hand}", hand=hand))
                if hand.sum >= 21:
                    hand_played = True

        # Deal Dealer:
        if args.dealer_cards is not None and len(args.dealer_cards) > 2:
            shoe.arrange(args.dealer_cards[2:])
        hit_dealer = False
        for hand in player.hands:
            if (
                hand.is_over is False and hand.surrender is False
            ) or dealer.insurance_bet > 0:
                hit_dealer = True
        if player.hands[0].is_blackjack is True:
            if not dealer.has_ace and dealer.cards[0].value != 10:
                # Player already won
                hit_dealer = False
            else:
                hit_dealer = True
        while hit_dealer is True:
            player.update_counts(dealer.cards, shoe)
            logging.debug(tr("Dealer: {cards}", cards=dealer))
            if dealer.is_finished:
                hit_dealer = False
            if player.hands[0].is_blackjack is True and not dealer.is_blackjack:
                hit_dealer = False
            if hit_dealer is True:
                dealer.deal(shoe)

        # Payout

        # Even money
        if dealer.even_money is True:
            logging.debug(tr("You win with even money."))
            player.stack += hand.bet * 2

        # Insurance
        elif dealer.is_blackjack is True and dealer.insurance_bet > 0:
            logging.debug(tr("You win insurance bet."))
            player.stack += dealer.insurance_bet * 3

        for hand in player.hands:
            if dealer.even_money is True:
                continue

            # Losing hands
            if hand.surrender:
                logging.debug(tr("You lose by surrendering."))

            elif hand.sum > 21:
                logging.debug(tr("Player: {total}, you lose!", total=hand.sum))

            elif (
                dealer.is_blackjack is True
                and hand.is_blackjack is False
                and hand.is_triple_seven is False
            ):
                logging.debug(
                    tr(
                        "Dealer: BJ, Player: {total}, you lose to dealer BJ!",
                        total=hand.sum,
                    )
                )

            elif hand.sum < dealer.sum <= 21:
                logging.debug(
                    tr(
                        "Dealer: {dealer}, Player: {player}, you lose!",
                        dealer=dealer.sum,
                        player=hand.sum,
                    )
                )

            # Even hands
            elif dealer.is_blackjack is True and hand.is_blackjack is True:
                logging.debug(tr("Dealer: BJ, Player: BJ, game is a push."))
                player.stack += hand.bet

            elif (
                hand.is_blackjack is False
                and dealer.is_blackjack is False
                and hand.sum == dealer.sum
            ):
                logging.debug(
                    tr(
                        "Dealer: {dealer}, Player: {player}, game is a push.",
                        dealer=dealer.sum,
                        player=hand.sum,
                    )
                )
                player.stack += hand.bet

            # Winning hands
            elif hand.is_triple_seven is True:
                logging.debug(tr("You win with triple seven!"))
                player.stack += hand.bet * 3

            elif hand.is_blackjack is True and dealer.is_blackjack is False:
                logging.debug(tr("You win with BJ!"))
                player.stack += hand.bet * 2.5

            elif dealer.sum > 21:
                logging.debug(tr("Dealer: {total}, you win!", total=dealer.sum))
                player.stack += hand.bet * 2

            elif dealer.sum < hand.sum:
                logging.debug(
                    tr(
                        "Dealer: {dealer}, Player: {player}, you win!",
                        dealer=dealer.sum,
                        player=hand.sum,
                    )
                )
                player.stack += hand.bet * 2

            else:
                raise ValueError(tr("Unknown result"))

        n_total_hands += len(player.hands)
        if args.ai is False:
            sleep(1)
        logging.debug("----------------")

    profit = player.stack - args.stack
    average_bet_per_hand = player.invested / n_total_hands
    average_profit_per_hand = profit / n_total_hands
    average_return_per_hand = (
        1 + average_profit_per_hand / average_bet_per_hand
    ) * 100
    logging.info(tr("Number of rounds played: {rounds}", rounds=args.n_games))
    logging.info(
        tr(
            "Number of hands played (including splits): {hands}",
            hands=n_total_hands,
        )
    )
    logging.info(tr("Initial bet size: {bet} $", bet=args.bet))
    logging.info(tr("Total win: {profit} $", profit=number(profit)))
    logging.info(
        tr(
            "Average bet / hand: {bet} $",
            bet=number(average_bet_per_hand, ".3f"),
        )
    )
    logging.info(
        tr(
            "Average win / hand: {profit} $",
            profit=number(average_profit_per_hand, ".6f"),
        )
    )
    logging.info(
        tr(
            "Average return / hand: {rate} %",
            rate=number(average_return_per_hand, ".3f"),
        )
    )
    if args.ai is False:
        try:
            correct_decisions = (
                decisions["correct"]
                / (decisions["correct"] + decisions["incorrect"])
                * 100
            )
        except ZeroDivisionError:
            correct_decisions = 100
        logging.info(
            tr("Correct decisions: {rate} %", rate=number(correct_decisions))
        )
    if args.cards is not None and args.dealer_cards is not None:
        # For integration tests
        print(player.stack)

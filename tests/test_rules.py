from random import Random

import pytest

from core.errors import LocomotiveAsSecondCardError
from core.models import (
    CardColor,
    CardType,
    CardTypes,
    ClaimRoute,
    DrawCard,
    GameMap,
    GameState,
)
from core.rules import (
    COLORED_TRAIN_CARD_COUNT,
    FACE_UP_SIZE,
    LOCOMOTIVE_CARD_COUNT,
    MAX_FACE_UP_LOCOMOTIVES,
    MAX_PLAYERS,
    MIN_PLAYERS,
    STARTING_HAND_SIZE,
    STARTING_TRAINS,
    TOTAL_CARDS,
    RuleError,
    _fill_face_up,
    apply_action,
    new_game,
)

LOCOMOTIVE = CardType.LOCOMOTIVE
RED, WHITE, GREEN, YELLOW = (
    CardColor.RED,
    CardColor.WHITE,
    CardColor.GREEN,
    CardColor.YELLOW,
)


# region helper functions
def claim_route(route_id: str, cards: list[CardTypes]) -> ClaimRoute:
    return ClaimRoute(action="claim", route_id=route_id, cards=cards)


def draw(card_index: int | None = None) -> DrawCard:
    return DrawCard(action="draw", card_index=card_index)


def get_route_index_by_id(route_id: str, map: GameMap) -> int:
    return next(i for i, route in enumerate(map.routes) if route.id == route_id)


def with_hand(state: GameState, player_index: int, hand: list[CardTypes]) -> GameState:
    """Copy of the state where the given player holds exactly `hand`.
    The replaced cards go to the discard pile, so the card count stays the same."""
    new_state = state.model_copy(deep=True)
    new_state.discard_pile.extend(new_state.players[player_index].hand)
    new_state.players[player_index].hand = list(hand)
    for card in hand:
        _take_card_from_pool(new_state, card)
    return new_state


def _take_card_from_pool(state: GameState, card: CardTypes) -> None:
    for pile in (state.discard_pile, state.deck):
        if card in pile:
            pile.remove(card)
            return
    raise AssertionError(f"No {card} card left in deck or discard pile")


def all_cards(state: GameState) -> list[CardTypes]:
    cards = state.deck + state.face_up + state.discard_pile
    for player in state.players:
        cards += player.hand
    return cards


def find_face_up_index(state: GameState, is_locomotive: bool) -> int | None:
    return next(
        (
            i
            for i, card in enumerate(state.face_up)
            if (card == LOCOMOTIVE) == is_locomotive
        ),
        None,
    )


def with_face_up(state: GameState, index: int, card: CardTypes) -> GameState:
    """Copy of the state where face_up[index] is `card` (swapped with the pool)."""
    new_state = state.model_copy(deep=True)
    _take_card_from_pool(new_state, card)
    new_state.discard_pile.append(new_state.face_up[index])
    new_state.face_up[index] = card
    return new_state


# endregion


class TestNewGame:
    def test_short_list(self, game_map, rng):
        short_list = [""]

        with pytest.raises(RuleError) as excinfo:
            new_game(game_map=game_map, player_names=short_list, rng=rng)
        assert (
            excinfo.value.args[0]
            == f"At least {MIN_PLAYERS} players are needed for game start"
        )

    def test_non_unique_list(self, game_map, rng):
        non_unique_list = ["apple", "apple"]

        with pytest.raises(RuleError, match="player names must be unique"):
            new_game(game_map=game_map, player_names=non_unique_list, rng=rng)

    def test_new_game(self, game_map, state):
        assert state.players[0].name == "apple"
        assert state.players[0].trains_left == STARTING_TRAINS
        assert state.players[0].score == 0

        assert state.players[1].name == "pear"
        assert state.players[1].trains_left == STARTING_TRAINS
        assert state.players[1].score == 0

        empty_route_dict = {route.id: None for route in game_map.routes}
        assert empty_route_dict == state.route_owners
        assert state.current_player_index == 0
        assert state.draws_this_turn == 0

    def test_cards_dealt(self, state):
        for player in state.players:
            assert len(player.hand) == STARTING_HAND_SIZE
        assert len(state.face_up) == FACE_UP_SIZE
        assert state.face_up.count(LOCOMOTIVE) <= MAX_FACE_UP_LOCOMOTIVES

    def test_full_deck_exists(self, state):
        cards = all_cards(state)
        assert len(cards) == TOTAL_CARDS
        for color in CardColor:
            assert cards.count(color) == COLORED_TRAIN_CARD_COUNT
        assert cards.count(LOCOMOTIVE) == LOCOMOTIVE_CARD_COUNT

    def test_same_seed_same_game(self, game_map):
        state_1 = new_game(game_map, ["apple", "pear"], Random(7))
        state_2 = new_game(game_map, ["apple", "pear"], Random(7))
        assert state_1 == state_2


class TestClaim:
    @pytest.fixture
    def state(self, state) -> GameState:
        # apple can pay for the red bud-vie-1 route
        return with_hand(state, 0, [RED, RED, GREEN])

    def test_claim_success(self, game_map, state):
        test_route = game_map.routes[get_route_index_by_id("bud-vie-1", game_map)]
        testable_state = apply_action(
            state=state,
            player_name="apple",
            action=claim_route("bud-vie-1", [RED, RED]),
            game_map=game_map,
            rng=Random(0),
        )

        assert (
            testable_state.players[0].trains_left == STARTING_TRAINS - test_route.length
        )
        assert testable_state.players[0].score == 2
        assert testable_state.route_owners[test_route.id] == "apple"
        assert testable_state.current_player_index == 1

    def test_claim_moves_cards_to_discard(self, game_map, state):
        testable_state = apply_action(
            state=state,
            player_name="apple",
            action=claim_route("bud-vie-1", [RED, RED]),
            game_map=game_map,
            rng=Random(0),
        )

        assert testable_state.players[0].hand == [GREEN]
        assert testable_state.discard_pile == state.discard_pile + [RED, RED]
        assert len(all_cards(testable_state)) == TOTAL_CARDS

    def test_double_claim(self, game_map, state, rng):
        state = with_hand(state, 1, [RED, RED])
        testable_state = apply_action(
            state=state,
            player_name="apple",
            action=claim_route("bud-vie-1", [RED, RED]),
            game_map=game_map,
            rng=rng,
        )

        with pytest.raises(RuleError, match="already claimed"):
            apply_action(
                state=testable_state,
                player_name="pear",
                action=claim_route("bud-vie-1", [RED, RED]),
                game_map=game_map,
                rng=rng,
            )

    def test_not_players_turn(self, game_map, state, rng):
        test_state = state.model_copy(deep=True)
        test_state.current_player_index = 1

        with pytest.raises(RuleError, match="not the player's turn"):
            apply_action(
                state=test_state,
                player_name="apple",
                action=claim_route("bud-vie-1", [RED, RED]),
                game_map=game_map,
                rng=rng,
            )

    def test_unknown_player(self, game_map, state, rng):
        with pytest.raises(RuleError, match="Unknown player index"):
            apply_action(
                state=state,
                player_name="banana",
                action=claim_route("bud-vie-1", [RED, RED]),
                game_map=game_map,
                rng=rng,
            )

    def test_not_enough_trains(self, game_map, state, rng):
        test_state = state.model_copy(deep=True)
        test_state.players[0].trains_left = 1
        with pytest.raises(RuleError, match="Not enough trains"):
            apply_action(
                state=test_state,
                player_name="apple",
                action=claim_route("bud-vie-1", [RED, RED]),
                game_map=game_map,
                rng=rng,
            )

    def test_non_existant_route(self, game_map, state, rng):
        test_map = game_map.model_copy(deep=True)
        test_map.routes[get_route_index_by_id("bud-vie-1", test_map)].id = (
            "Seattle-Georgia"
        )

        with pytest.raises(RuleError, match="Non existant route"):
            apply_action(
                state=state,
                player_name="apple",
                action=claim_route("bud-vie-1", [RED, RED]),
                game_map=test_map,
                rng=rng,
            )

        with pytest.raises(RuleError, match="Non existant route"):
            apply_action(
                state=state,
                player_name="apple",
                action=claim_route("Non-existant-route", [RED, RED]),
                game_map=test_map,
                rng=rng,
            )

    def test_unknown_action(self, game_map, state, rng):
        for test_action in (None, ("some", [(1, "object")])):
            with pytest.raises(RuleError, match="Unknown action"):
                apply_action(
                    state=state,
                    player_name="apple",
                    action=test_action,
                    game_map=game_map,
                    rng=rng,
                )

    def test_no_change_to_base_state(self, game_map, state, rng):
        state_save = state.model_dump()
        new_state = apply_action(
            state=state,
            player_name="apple",
            action=claim_route("bud-vie-1", [RED, RED]),
            game_map=game_map,
            rng=rng,
        )
        assert state.model_dump() == state_save
        assert new_state != state

    def test_current_player_index_resets(self, game_map, state, rng):
        state = with_hand(state, 0, [RED, RED])
        state = with_hand(state, 1, [WHITE, WHITE])
        payments = [("bud-vie-1", [RED, RED]), ("bud-vie-2", [WHITE, WHITE])]

        for counter, (route_id, cards) in enumerate(payments):
            assert state.current_player_index == counter
            state = apply_action(
                state=state,
                player_name=state.players[counter].name,
                action=claim_route(route_id, cards),
                game_map=game_map,
                rng=rng,
            )

        assert state.current_player_index == 0

    def test_no_claim_after_draw(self, game_map, state, rng):
        state = apply_action(state, "apple", draw(), game_map, rng)

        with pytest.raises(RuleError, match="already drawn"):
            apply_action(
                state, "apple", claim_route("bud-vie-1", [RED, RED]), game_map, rng
            )


class TestClaimPayment:
    """bud-vie-1: red, 2 | vie-ber-1: green, 3 | vie-ber-2: gray, 3"""

    def claim(self, game_map, state, rng, route_id, hand, cards) -> GameState:
        state = with_hand(state, 0, hand)
        return apply_action(state, "apple", claim_route(route_id, cards), game_map, rng)

    def test_wrong_number_of_cards(self, game_map, state, rng):
        with pytest.raises(RuleError, match="must match route length"):
            self.claim(game_map, state, rng, "bud-vie-1", [RED] * 3, [RED] * 3)

        with pytest.raises(RuleError, match="must match route length"):
            self.claim(game_map, state, rng, "bud-vie-1", [RED], [RED])

    def test_wrong_color(self, game_map, state, rng):
        with pytest.raises(RuleError, match="do not match route color"):
            self.claim(game_map, state, rng, "bud-vie-1", [WHITE] * 2, [WHITE] * 2)

    def test_mixed_colors(self, game_map, state, rng):
        with pytest.raises(RuleError, match="one color"):
            self.claim(game_map, state, rng, "bud-vie-1", [RED, WHITE], [RED, WHITE])

    def test_cards_not_in_hand(self, game_map, state, rng):
        with pytest.raises(RuleError, match="does not have these cards"):
            self.claim(game_map, state, rng, "bud-vie-1", [RED], [RED, RED])

        with pytest.raises(RuleError, match="does not have these cards"):
            self.claim(game_map, state, rng, "bud-vie-1", [RED, RED], [RED, LOCOMOTIVE])

    def test_locomotive_as_wildcard(self, game_map, state, rng):
        new_state = self.claim(
            game_map,
            state,
            rng,
            "vie-ber-1",
            [GREEN, GREEN, LOCOMOTIVE],
            [GREEN, GREEN, LOCOMOTIVE],
        )
        assert new_state.route_owners["vie-ber-1"] == "apple"
        assert new_state.players[0].hand == []

    def test_only_locomotives(self, game_map, state, rng):
        with pytest.raises(RuleError, match="Too many locomotives"):
            self.claim(
                game_map,
                state,
                rng,
                "bud-vie-1",
                [LOCOMOTIVE, LOCOMOTIVE],
                [LOCOMOTIVE, LOCOMOTIVE],
            )

    def test_more_locomotives_than_normal_cards(self, game_map, state, rng):
        with pytest.raises(RuleError, match="Too many locomotives"):
            self.claim(
                game_map,
                state,
                rng,
                "vie-ber-1",
                [GREEN, LOCOMOTIVE, LOCOMOTIVE],
                [GREEN, LOCOMOTIVE, LOCOMOTIVE],
            )

    @pytest.mark.parametrize(
        "cards",
        [
            [RED, RED, RED],
            [GREEN, GREEN, LOCOMOTIVE],
            [YELLOW, YELLOW, LOCOMOTIVE],
        ],
    )
    def test_gray_route_any_single_color(self, game_map, state, rng, cards):
        hand = [RED] * 3 + [GREEN] * 2 + [YELLOW] * 2 + [LOCOMOTIVE] * 3
        new_state = self.claim(game_map, state, rng, "vie-ber-2", hand, cards)

        assert new_state.route_owners["vie-ber-2"] == "apple"
        remaining = list(hand)
        for card in cards:
            remaining.remove(card)
        assert sorted(new_state.players[0].hand) == sorted(remaining)

    def test_gray_route_mixed_colors(self, game_map, state, rng):
        with pytest.raises(RuleError, match="one color"):
            self.claim(
                game_map,
                state,
                rng,
                "vie-ber-2",
                [RED, RED, GREEN],
                [RED, RED, GREEN],
            )


class TestDraw:
    def test_draw_from_deck(self, game_map, state, rng):
        top_card = state.deck[-1]
        new_state = apply_action(state, "apple", draw(), game_map, rng)

        assert new_state.players[0].hand == state.players[0].hand + [top_card]
        assert len(new_state.deck) == len(state.deck) - 1
        assert new_state.draws_this_turn == 1
        assert new_state.current_player_index == 0

    def test_two_draws_end_turn(self, game_map, state, rng):
        state = apply_action(state, "apple", draw(), game_map, rng)
        state = apply_action(state, "apple", draw(), game_map, rng)

        assert len(state.players[0].hand) == STARTING_HAND_SIZE + 2
        assert state.draws_this_turn == 0
        assert state.current_player_index == 1

    def test_draw_face_up_keeps_position(self, game_map, state, rng):
        state = with_face_up(state, 2, RED)
        new_state = apply_action(state, "apple", draw(2), game_map, rng)

        assert new_state.players[0].hand[-1] == RED
        assert len(new_state.face_up) == FACE_UP_SIZE
        for i in (0, 1, 3, 4):
            assert new_state.face_up[i] == state.face_up[i]
        assert new_state.draws_this_turn == 1

    def test_face_up_locomotive_ends_turn(self, game_map, state, rng):
        state = with_face_up(state, 0, LOCOMOTIVE)
        new_state = apply_action(state, "apple", draw(0), game_map, rng)

        assert new_state.players[0].hand[-1] == LOCOMOTIVE
        assert new_state.draws_this_turn == 0
        assert new_state.current_player_index == 1

    def test_locomotive_as_second_card(self, game_map, state, rng):
        state = with_face_up(state, 0, LOCOMOTIVE)
        state = apply_action(state, "apple", draw(), game_map, rng)

        with pytest.raises(LocomotiveAsSecondCardError, match="second card"):
            apply_action(state, "apple", draw(0), game_map, rng)

    def test_deck_locomotive_counts_as_one(self, game_map, state, rng):
        state = state.model_copy(deep=True)
        _take_card_from_pool(state, LOCOMOTIVE)
        state.deck.append(LOCOMOTIVE)  # top of the deck
        new_state = apply_action(state, "apple", draw(), game_map, rng)

        assert new_state.players[0].hand[-1] == LOCOMOTIVE
        assert new_state.draws_this_turn == 1
        assert new_state.current_player_index == 0

    @pytest.mark.parametrize("card_index", [-1, FACE_UP_SIZE, 99])
    def test_invalid_card_index(self, game_map, state, rng, card_index):
        with pytest.raises(RuleError, match="Invalid card index"):
            apply_action(state, "apple", draw(card_index), game_map, rng)

    def test_not_players_turn(self, game_map, state, rng):
        with pytest.raises(RuleError, match="not the player's turn"):
            apply_action(state, "pear", draw(), game_map, rng)

    def test_unknown_player(self, game_map, state, rng):
        with pytest.raises(RuleError, match="Unknown player index"):
            apply_action(state, "banana", draw(), game_map, rng)

    def test_no_change_to_base_state(self, game_map, state, rng):
        state_save = state.model_dump()
        apply_action(state, "apple", draw(), game_map, rng)
        apply_action(state, "apple", draw(1), game_map, rng)
        assert state.model_dump() == state_save


class TestDeckAndFaceUp:
    def test_reshuffle_discard_when_deck_empty(self, game_map, state, rng):
        state = state.model_copy(deep=True)
        state.discard_pile.extend(state.deck)
        state.deck = []

        new_state = apply_action(state, "apple", draw(), game_map, rng)

        assert new_state.discard_pile == []
        assert len(new_state.deck) == len(state.discard_pile) - 1
        assert len(all_cards(new_state)) == TOTAL_CARDS

    def test_no_cards_left(self, game_map, state, rng):
        state = state.model_copy(deep=True)
        state.deck = []
        state.discard_pile = []

        with pytest.raises(RuleError, match="No cards left"):
            apply_action(state, "apple", draw(), game_map, rng)

    def test_face_up_draw_with_empty_deck(self, game_map, state, rng):
        state = state.model_copy(deep=True)
        state.deck = []
        state.discard_pile = []
        index = find_face_up_index(state, is_locomotive=False)
        assert index is not None

        new_state = apply_action(state, "apple", draw(index), game_map, rng)

        assert len(new_state.face_up) == FACE_UP_SIZE - 1

    def test_too_many_locomotives_reset(self, state, rng):
        state = state.model_copy(deep=True)
        state.discard_pile.extend(state.face_up)
        state.face_up = []
        state.deck += [
            RED,
            RED,
            LOCOMOTIVE,
            LOCOMOTIVE,
            LOCOMOTIVE,
        ]  # top 5 cards: 3 locomotives

        _fill_face_up(state, rng)

        assert len(state.face_up) == FACE_UP_SIZE
        assert state.face_up.count(LOCOMOTIVE) <= MAX_FACE_UP_LOCOMOTIVES

    def test_only_locomotives_left_terminates(self, state, rng):
        state = state.model_copy(deep=True)
        state.deck = [LOCOMOTIVE] * 10
        state.discard_pile = []
        state.face_up = []

        _fill_face_up(state, rng)

        assert len(state.face_up) == FACE_UP_SIZE
        assert len(state.face_up) + len(state.deck) + len(state.discard_pile) == 10

    def test_cards_conserved_over_many_draws(self, game_map, state, rng):
        for _ in range(100):
            player = state.players[state.current_player_index].name
            card_index = rng.choice([None, 0, 1, 2, 3, 4])
            try:
                state = apply_action(state, player, draw(card_index), game_map, rng)
            except RuleError:
                continue
            assert len(all_cards(state)) == TOTAL_CARDS

from collections import Counter
from random import Random

from core.errors import LocomotiveAsSecondCardError, RuleError
from core.models import (
    CardColor,
    CardType,
    CardTypes,
    ClaimRoute,
    DrawCard,
    GameMap,
    GameState,
    PlayerState,
    Route,
)

# region constants

STARTING_TRAINS = 5
STARTING_HAND_SIZE = 4

LIMIT_LOCOMOTIVES = True

MIN_PLAYERS, MAX_PLAYERS = 2, 5

RULE_POINTS = {1: 1, 2: 2, 3: 4, 4: 7, 5: 10, 6: 15, 7: 19}

COLORED_TRAIN_CARD_COUNT, LOCOMOTIVE_CARD_COUNT = (12, 14)

FACE_UP_SIZE = 5
MAX_FACE_UP_LOCOMOTIVES = 2
MAX_FACE_UP_RESETS = 3

TOTAL_CARDS = len(CardColor) * COLORED_TRAIN_CARD_COUNT + LOCOMOTIVE_CARD_COUNT

# endregion

Action = ClaimRoute | DrawCard


# region finders


def find_route(game_map: GameMap, route_id: str) -> Route | None:
    return next((route for route in game_map.routes if route.id == route_id), None)


def find_player_index(state: GameState, player_name: str) -> int | None:
    return next(
        (
            index
            for index, player in enumerate(state.players)
            if player.name == player_name
        ),
        None,
    )


# endregion

# region actions


def new_game(game_map: GameMap, player_names: list[str], rng: Random) -> GameState:
    if len(player_names) < MIN_PLAYERS:
        raise RuleError(f"At least {MIN_PLAYERS} players are needed for game start")

    if len(set(player_names)) != len(player_names):
        raise RuleError("All player names must be unique")

    deck = _create_initial_deck(rng)

    players = [
        PlayerState(
            name=name,
            trains_left=STARTING_TRAINS,
            score=0,
            hand=[deck.pop() for _ in range(STARTING_HAND_SIZE)],
        )
        for name in player_names
    ]

    route_owners = {route.id: None for route in game_map.routes}

    state = GameState(
        players=players,
        route_owners=route_owners,
        current_player_index=0,
        deck=deck,
        face_up=[],
        discard_pile=[],
        draws_this_turn=0,
    )
    _fill_face_up(state, rng)
    return state


def _create_initial_deck(rng: Random) -> list[CardTypes]:
    deck: list[CardTypes] = [
        color for color in CardColor for _ in range(COLORED_TRAIN_CARD_COUNT)
    ]
    deck.extend([CardType.LOCOMOTIVE] * LOCOMOTIVE_CARD_COUNT)
    rng.shuffle(deck)
    return deck


def _draw_card_from_deck(state: GameState, rng: Random) -> CardTypes:
    if not state.deck:
        if not state.discard_pile:
            raise RuleError("No cards left to draw")
        state.deck = state.discard_pile
        state.discard_pile = []
        rng.shuffle(state.deck)
    return state.deck.pop()


def _can_draw(state: GameState) -> bool:
    return bool(state.deck or state.discard_pile)


def _fill_face_up(state: GameState, rng: Random) -> None:
    resets = 0
    while True:
        while len(state.face_up) < FACE_UP_SIZE and _can_draw(state):
            state.face_up.append(_draw_card_from_deck(state, rng))

        too_many_locomotives = (
            state.face_up.count(CardType.LOCOMOTIVE) > MAX_FACE_UP_LOCOMOTIVES
        )
        if not too_many_locomotives or resets >= MAX_FACE_UP_RESETS:
            return

        state.discard_pile.extend(state.face_up)
        state.face_up.clear()
        resets += 1


def _refill_face_up_slot(state: GameState, index: int, rng: Random) -> None:
    if _can_draw(state):
        state.face_up.insert(index, _draw_card_from_deck(state, rng))
    _fill_face_up(state, rng)


def _validate_claim_payment(
    route: Route, cards: list[CardTypes], hand: list[CardTypes]
) -> None:
    if len(cards) != route.length:
        raise RuleError("Number of cards must match route length")

    colors = {color for color in cards if color != CardType.LOCOMOTIVE}
    if len(colors) > 1:
        raise RuleError("Cards must be of one color (plus locomotives)")

    if route.color != "gray" and colors and colors != {CardColor(route.color)}:
        raise RuleError("Cards do not match route color")

    if LIMIT_LOCOMOTIVES:
        locomotive_count = cards.count(CardType.LOCOMOTIVE)
        normal_card_count = len(cards) - locomotive_count
        if locomotive_count > normal_card_count:
            raise RuleError("Too many locomotives for this route")

    if Counter(cards) - Counter(hand):  # ami a kézben nincs meg
        raise RuleError("Player does not have these cards")


def apply_action(
    state: GameState, player_name: str, action: Action, game_map: GameMap, rng: Random
) -> GameState:
    match action:
        case ClaimRoute():
            return _claim_route(state, player_name, action, game_map)

        case DrawCard():
            return _draw_card(state, player_name, action, rng)

        case _:
            raise RuleError("Unknown action")


# endregion

# region applicable_actions


def _claim_route(
    state: GameState, player_name: str, action: Action, game_map: GameMap
) -> GameState:
    player_index = find_player_index(state, player_name)

    if player_index is None:
        raise RuleError("Unknown player index")
    if player_index != state.current_player_index:
        raise RuleError("It is not the player's turn")

    if state.draws_this_turn != 0:
        raise RuleError("Player has already drawn cards this turn")
    route = find_route(game_map, action.route_id)
    if route is None:
        raise RuleError("Non existant route")
    if state.route_owners[route.id] is not None:
        raise RuleError("Route is already claimed")

    player_hand = state.players[player_index].hand

    if state.players[player_index].trains_left < route.length:
        raise RuleError("Not enough trains for this action")

    _validate_claim_payment(route, action.cards, player_hand)
    new_state = state.model_copy(deep=True)
    new_state.route_owners[route.id] = player_name

    for card in action.cards:
        new_state.players[player_index].hand.remove(card)

    new_state.discard_pile.extend(action.cards)

    new_state.players[player_index].trains_left -= route.length

    new_state.players[player_index].score += RULE_POINTS[route.length]
    new_state.current_player_index = (state.current_player_index + 1) % len(
        new_state.players
    )

    return new_state


def _draw_card(
    state: GameState, player_name: str, action: Action, rng: Random
) -> GameState:
    player_index = find_player_index(state, player_name)

    if player_index is None:
        raise RuleError("Unknown player index")
    if player_index != state.current_player_index:
        raise RuleError("It is not the player's turn")

    new_state = state.model_copy(deep=True)
    drawn_card = None

    match action.card_index:
        case None:  # draw from deck
            drawn_card = _draw_card_from_deck(new_state, rng)
            draws_this_turn = 1
        case index if 0 <= index < len(new_state.face_up):

            drawn_card = new_state.face_up.pop(index)
            _refill_face_up_slot(new_state, index, rng)
            match drawn_card:
                case CardType.LOCOMOTIVE:
                    if new_state.draws_this_turn != 0:
                        raise LocomotiveAsSecondCardError(
                            "Cannot draw a locomotive as the second card"
                        )
                    draws_this_turn = 2
                case _:
                    draws_this_turn = 1
        case _:
            raise RuleError("Invalid card index")
    new_state.players[player_index].hand.append(drawn_card)
    new_state.draws_this_turn += draws_this_turn

    if new_state.draws_this_turn >= 2:
        new_state.current_player_index = (state.current_player_index + 1) % len(
            new_state.players
        )
        new_state.draws_this_turn = 0

    return new_state


# endregion

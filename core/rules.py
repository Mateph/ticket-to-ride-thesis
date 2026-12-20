from collections import Counter
from random import Random, shuffle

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

STARTING_TRAINS = 5
MIN_PLAYERS, MAX_PLAYERS = 2, 5

RULE_POINTS = {1: 1, 2: 2, 3: 4, 4: 7, 5: 10, 6: 15, 7: 19}

COLORED_TRAIN_CARD_COUNT, LOCOMOTIVE_CARD_COUNT = (12, 14)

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


def new_game(
    game_map: GameMap, player_names: list[str], seed: int | None = None
) -> GameState:
    if len(player_names) < MIN_PLAYERS:
        raise RuleError(f"At least {MIN_PLAYERS} players are needed for game start")

    if len(set(player_names)) != len(player_names):
        raise RuleError("All player names must be unique")

    deck = create_initial_deck(Random(seed) if seed is not None else None)
    face_up = [deck.pop() for _ in range(5)]
    players = [
        PlayerState(name=name, trains_left=STARTING_TRAINS, score=0, hand=[])
        for name in player_names
    ]
    route_owners = {route.id: None for route in game_map.routes}

    return GameState(
        players=players,
        route_owners=route_owners,
        current_player_index=0,
        deck=deck,
        face_up=face_up,
        discard_pile=[],
        draws_this_turn=0,
    )


def create_initial_deck(rng: Random | None) -> list[CardTypes]:
    deck: list[CardTypes] = [
        color for color in CardColor for _ in range(COLORED_TRAIN_CARD_COUNT)
    ]
    deck.extend([CardType.LOCOMOTIVE] * LOCOMOTIVE_CARD_COUNT)
    rng.shuffle(deck) if rng else shuffle(deck)

    return deck


def _draw_card_from_deck(state: GameState) -> CardTypes:
    if not state.deck:
        raise RuleError("Deck is empty")

    return state.deck.pop()


def apply_action(
    state: GameState, player_name: str, action: Action, game_map: GameMap
) -> GameState:
    match action:
        case ClaimRoute():
            return _claim_route(state, player_name, action, game_map)

        case DrawCard():
            return _draw_card(state, player_name, action)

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
    best_cards_to_use = {
        card: count
        for card, count in Counter(player_hand).items()
        if card == CardColor(route.color) or card == CardType.LOCOMOTIVE
    }

    if sum(best_cards_to_use.values()) < route.length:
        raise RuleError("Not required cards for this action")

    if state.players[player_index].trains_left < route.length:
        raise RuleError("Not enough trains for this action")

    new_state = state.model_copy(deep=True)
    new_state.route_owners[route.id] = player_name
    new_state.players[player_index].trains_left -= route.length
    if sum(best_cards_to_use[CardColor(route.color)]) < route.length:
        locomotives_needed = route.length - sum(
            best_cards_to_use[CardColor(route.color)]
        )
    else:
        locomotives_needed = 0
    removed_cards = []
    for _ in range(locomotives_needed):
        new_state.players[player_index].hand.remove(CardType.LOCOMOTIVE)
        removed_cards.append(CardType.LOCOMOTIVE)
    for _ in range(route.length - locomotives_needed):
        new_state.players[player_index].hand.remove(CardColor(route.color))
        removed_cards.append(CardColor(route.color))

    new_state.discard_pile.extend(removed_cards)

    new_state.players[player_index].score += RULE_POINTS[route.length]
    new_state.current_player_index = (state.current_player_index + 1) % len(
        new_state.players
    )

    return new_state


def _draw_card(state: GameState, player_name: str, action: Action) -> GameState:
    player_index = find_player_index(state, player_name)

    if player_index is None:
        raise RuleError("Unknown player index")
    if player_index != state.current_player_index:
        raise RuleError("It is not the player's turn")

    new_state = state.model_copy(deep=True)
    drawn_card = None

    match action.card_index:
        case None:
            drawn_card = _draw_card_from_deck(new_state)
        case index if 0 <= index < len(new_state.face_up):

            drawn_card = new_state.face_up.pop(index)
            match drawn_card:
                case CardType.LOCOMOTIVE:
                    if new_state.draws_this_turn != 0:
                        raise LocomotiveAsSecondCardError
                    draws_this_turn = 2
                case _:
                    draws_this_turn = 1
    new_state.players[player_index].hand.append(drawn_card)
    new_state.draws_this_turn += draws_this_turn

    if new_state.draws_this_turn >= 2:
        new_state.current_player_index = (state.current_player_index + 1) % len(
            new_state.players
        )
        new_state.draws_this_turn = 0

    return new_state


# endregion

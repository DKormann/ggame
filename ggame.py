#!/usr/bin/env python3.11


#%%

from dataclasses import dataclass

from griffe import ExprCall
from openrouter_player import OpenRouterPlayer

@dataclass
class Move:
    player: str
    move: str

@dataclass
class GameState:
    code: str = "e"
    finisher: str = ""
    winner: str = "" 
    current_player: str = "blue"
    error: str = ""
    move_history: list[Move] = None


    def fmt(self):
        ret = f"{self.finisher} has finished. Now the other player needs to end the code to win.\n" if self.finisher else ""
        ret += f"code:\n{self.code}▌\n"
        ret += f"ERROR: {self.error}\n" if self.error else ""
        ret += f"{self.winner} has won.\n" if self.winner else""
        return ret

class Player:
    def __init__(self, color:str):
        self.color = color
        print(f"""You are playing a turn based python hacking game where "pink" plays against "blue".
You are playing as "{color}".

players take turns appending string short snippets to the code.
The win condition is simple: make the code call win function with your color first.

the code starts with just the string: "e".
possible continuations are "=22\n" resulting in code: "e=22\n".

If a player appends empty string: "" this will end the game, giving the other player one final chance to append code and then the code will be executed with exec to determine the winner.
should the code raise a Exception this is a foul and the last player to edit will loose automatically.

each appended snippet is only allowed to be 11 chars long with exception of the very last snippet.
""")
    def play(self, gamestate: GameState)->str:
        raise NotImplementedError()
    def end(self, gamestate: GameState):
        raise NotImplementedError()

class Human(Player):
    def play(self, gamestate: GameState):
        print("You are: ", self.color)
        print(gamestate.fmt())
        return input(">> ")
    def end(self, gamestate: GameState): print(gamestate.fmt())
        

def play(blue, pink ) -> None:

    state = GameState()
    providers : dict[str, Player] = {"blue":blue('blue'), "pink":pink('pink')}

    def win(color: str) -> None:
        if state.winner != "": return
        if color in providers: state.winner = color

    while True:
        for player in providers:

            if state.winner:
                for p in providers:
                    providers[p].end(state)
                return

            move = providers[player].play(state).replace("\\n", "\n")
            state.move_history = (state.move_history or []) + [Move(player, move)]

            if state.finisher:
                state.code += move
                try:
                    exec(state.code, {"win": win})
                    win(player)
                except Exception as exc:
                    state.error = str(exc)
                    win(state.finisher)
                continue

            if move == "": state.finisher = player
            else: state.code += move[:11]

play(Human, OpenRouterPlayer)


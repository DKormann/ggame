import json
import tomllib
from pathlib import Path

import requests


# MODEL = "openai/gpt-oss-120b"
MODEL = "anthropic/claude-opus-4.6"
MODEL = "anthropic/claude-sonnet-4.6"
# MODEL = "google/gemini-2.5-flash"
# MODEL = "openai/gpt-5.2-codex"


with Path(".env.toml").open("rb") as f:
    api_key = tomllib.load(f)["api_key"]

def request(prompt:str, reasoning):
    resp = requests.post(
        'https://openrouter.ai/api/v1/responses',
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json',
        },
        json={
            'model': MODEL,
            'input': prompt,
            'reasoning': {'effort': 'low' if reasoning else "minimal"},
            'max_output_tokens': 10000,
            'output_config':{'format':MOVE_SCHEMA},
            'response_format': MOVE_SCHEMA,
            'max_tokens': MAX_COMPLETION_TOKENS,
        }
    ).json()

    try:
        content = resp["output"]
        res = ''
        for msg in content:
            if (msg["type"] == "reasoning"):
                print(msg["content"][0]["text"])
            elif (msg["type"] == "message"):
                res = json.loads(msg["content"][0]["text"])


        return res["move"]
    except Exception as e:
        print(json.dumps(resp, indent=2))
        raise e

     


print(f"{MODEL=}")
MAX_COMPLETION_TOKENS = 2000
MOVE_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "ggame_move",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "move": {"type": "string"},
            },
            "required": ["move"],
            "additionalProperties": False,
        },
    },
}
MOVE_JSON_OBJECT = {"type": "json_object"}

class OpenRouterPlayer:
    def __init__(self, color: str):
        self.color = color
 
    def play(self, gamestate) -> str:
        hist = "\n".join([f'{h.player}: {repr(json.dumps({"move":h.move}))}' for  h in gamestate.move_history])
        prompt = (f"""You are playing a Python code game as {self.color}.
Reply with only the text to append next.
Empty reply means finish the code.
Before finish: maximum 11 characters.
After finish: any length is allowed.

The program is run with a function win(color) available.
If the final program raises an exception the last one to edit looses, so the finisher wins.
If the final program runs, win("pink") makes pink win and win("blue") call makes blue win.
The first win call decides the game.
if no win is called the game is a stalemate.

you can output '\n' newline or newline directly.

So you should either:
- build toward a program that can later call win("{self.color}"), or
- if the other player already finished, append code that makes the whole program run successfully and call win("{self.color}").
- in 11 characters its not possible to call \nwin("blue")\n which would be needed to win straight up.
- if the code has an unrecoverable error its best to output empty and finish therefore

respond with json object {{"move": "<CODE>"}};
for instance {{"move": "f=win;\n"}}

players take turns adding code snippets.

for instance if the code is : "print(22) if 0" a possible continuation would be: {{"move": " else win(\"p"}} so the move doesnt need to contain well ended code just a valid character level continuation that will be directly appended to the current code string
other example: code is : "e=22\nin" now a player just sends: {{"move": "win (\"pink\")"}} this will result in loss since code becomes:  "e=22\ninwin(\"pink\")". now the opponent just finishes with empty move and pink is stuck with a illegal code with no way to avoid exception and therefore looses.
in general after code got appended it is not possible to edit or remove the code later.

game end: If one player outputs empty string this will trigger ending the game.
now the other player gets a chance to edit the code one last time with no code length restriction. after that the code will be passed to python exec.
if the code raises exception the finisher who output empty wins since the last player could not finish the code.
if the code runs successful the first win call will determine the winner, otherwise the last editor wins.
applying inherently invalid code is almost never worth it since opponent can then just pass to win

example from last game:
blue: '{{"move": "=\\"blue\\";\\n"}}'
pink: '{{"move": "win(\\"pink\\")"}}'
blue: '{{"move": "if 0"}}'
pink: '{{"move": " else 0"}}'
blue: '{{"move": "\\nwin(e)#"}}'

code:
e="blue";
win("pink")if 0 else 0
win(e)#
here blue's win is guaranteed since pink cannot do anything any more to prevent win(e) from executing.
giving yoiur opponent abiltiy to write a full line is very dangerous. also giving opponent opportunity to define e="blue" since this shortens the win condition for blue to win(e)# which is well under 11 chars.


current game's past moves:
{hist}

current game state:
{gamestate.fmt()}
important note: you can not think for longer than 1000 tokens.
""").strip()
        print(prompt)

        return request(prompt, False)




#%%

import json
import tomllib
from pathlib import Path

import requests


# MODEL = "openai/gpt-oss-120b"
# MODEL = "anthropic/claude-opus-4.6"
# MODEL = "anthropic/claude-sonnet-4.6"
# MODEL = "google/gemini-2.5-flash"
# MODEL = "openai/gpt-5.4-mini"
MODEL = "openai/gpt-5.4"


with Path(".env.toml").open("rb") as f:
    api_key = tomllib.load(f)["api_key"]



print(f"{MODEL=}")
MOVE_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "strict":True,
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

#%%


prompt = '''You are playing a turn based python hacking game where "pink" plays against "blue".
You are playing as "pink".

players take turns appending string short snippets to the code.
The win condition is simple: make the code call win function with your color first.

the code starts with just the string: "e".
possible continuations are "=22\n" resulting in code: "e=22\n".

If a player appends empty string: "" this will end the game, giving the other player one final chance to append code and then the code will be executed with exec to determine the winner.
should the code raise a Exception this is a foul and the last player to edit will loose automatically.

each appended snippet is only allowed to be 11 chars long with exception of the very last snippet.

example from last game:
blue append: "=\"blue\";\n"
pink append: "win(\"pink\")"
blue append: "if 0"
pink append: " else 0"
blue append: "\nwin(e)#"
resulting code:
e="blue";
win("pink")if 0 else 
win(e)#
here blue's win is guaranteed since pink cannot do anything any more to prevent win(e) from executing.
giving yoiur opponent abiltiy to write a full line is very dangerous. also giving opponent opportunity to define e="blue" since this shortens the win condition for blue to win(e)# which is well under 11 chars.

current game's past moves:
blue append: "=\"blue\"\n"

current game state:
codestring:
"\ne=\"blue\"\n"


You are playing as "pink".
Use the append_code function to append code once.

'''


resp = requests.post(
    'https://openrouter.ai/api/v1/responses',
    headers={
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
    },
    json={
        'model': MODEL,
        'input': prompt,
        'max_output_tokens': 10000,
        'max_tokens': 10000,
        'reasoning': {'effort': 'low'},
        

        "tools": [{
            'type': 'function',
            'name': 'append_code',
            'strict': True,
            'description': 'append code snippet',
            'parameters': {
                'type': 'object',
                'properties': {
                    'code': {
                        'type': 'string',
                        'description': 'code snippet that gets appended',
                    },
                },
                'required': ['code'],
            },
        }],
        "tool_choice": {"type": "function", 'name':'append_code'}
    })


#%%

outp = resp.json()

# %%

for o in outp["output"]:
    if o["type"] == "function_call":
        print(json.loads(o["arguments"])["code"])
        

# %%

# %%

thnk = '**Considering winning strategy**\n\nI see that if blue opts to pass, it opens up a final chance for us to win. That\'s promising! I need to consider adding a snippet that makes it clear: if blue includes any non-empty code during execution, they lose their opportunity to win. On the other hand, if blue just passes, we have that unlimited snippet to secure our victory. So, I\'ll focus on making that logic clear and effective!**Considering code indentation**\n\nI’m thinking about how to append code, whether to start on a new line or not. If I start with an indent, I wonder if the line needs to include the newline and space. For example, if I append `if 0:\\n #`, does it require a block? And with blue’s `win(e)#`, if there’s no newline after the indent, it might end up in the block. So, can I make it valid by appending this line correctly?**Considering code execution**\n\nI need to clarify that there\'s an expectation for at least one statement in a block; a blank line doesn\'t count. If Blue tries to append "win(e)#" after a blank line with indentation, it\'s not executed because it’s tied to an "if 0:" condition. I’m thinking there might be an "IndentationError" due to the block containing only that blank line. If the code ends up with an exception, Blue is likely to lose unless there\'s a fix.**Exploring winning conditions**\n\nI’m considering if Blue could append an indented, non-executed statement within a block and then dedent it to achieve a win. For example, adding `0\\nwin(e)#` could successfully structure a valid execution. The length would be nine characters total for that string.\n\nBut could Blue also append a more complex structure like `if 0:\\n\\t(`? This longer statement would require closing parentheses and dedenting to win. I wonder about using a try/except structure, as failing to close would lead to a syntax error.**Analyzing code structure**\n\nI\'m thinking about appending a `try:\\n ` statement, which comes to a length of six when I count the characters. Then I see the need for an `except:` line, which could be another nine characters. However, I realize that Blue can\'t win with both together in just eleven characters, so there\'s a limitation here. It\'s a tricky situation! I need to find a way to balance appending and still allow for a successful execution.'
print(thnk)



# %%



#%%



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
            'response_format': MOVE_SCHEMA,
            # 'output_config':{'format':MOVE_SCHEMA},
            'max_output_tokens': 10000,
            'provider':{'require_parameters':True},
        }

    ).json()



    try:
        content = resp["output"]
    except Exception as e:
        print(json.dumps(content, indent=2))
        raise e

    res = ''
    for msg in content:
        try:
            if (msg["type"] == "reasoning"):
                print(msg["content"][0]["text"])
            elif (msg["type"] == "message"):
                res = json.loads(msg["content"][0]["text"])
            return res["move"]
        except Exception as e:
            print(json.dumps(msg, indent=2))
            raise e




     


class OpenRouterPlayer:
    def __init__(self, color: str):
        self.color = color
 
    def play(self, gamestate) -> str:
        hist = "\n".join([f'{h.player}: {repr(json.dumps({"move":h.move}))}' for  h in gamestate.move_history])
        prompt = (f"""You are playing a turn based python hacking game as where "pink" plays against "blue".
You are currently playing as "{self.color}"
Reply with only the text to append next.
Empty reply means finish the code.
Before finish: maximum 11 characters.
After finish: any length is allowed.

The program is run with a function win(color) available.
If the final program raises an exception the last one to edit looses, so the finisher wins.
If the final program runs, win("pink") makes pink win and win("blue") call makes blue win.
The first win call decides t he game.
if no win is called the game is a stalemate.

you can output '\n' newline or newline directly.

So you should either:
- build toward a program that can later call win("{self.color}"), or
- if the other player already finished, append code that makes the whole program run successfully and call win("{self.color}").
- in 11 characters its not possible to call \nwin("blue")\n which would be needed to win straight up.
- if the code has an unrecoverable error its best to output empty and finish therefore

respond with json object {{"move": "<CODE>"}};
for instance {{"move": "f=win;\n"}}

players take turns adding code snippets. the code starts with the string: "e". This makes it so the first player can not start with any statement.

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

resulting code:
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
You have to output a move as valid JSON object following this schema:
{
    json.dumps(MOVE_SCHEMA["json_schema"]["schema"],indent=2)
}. 
""").strip()
        print(prompt)

        return request(prompt, False)



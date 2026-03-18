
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
MODEL = "anthropic/claude-opus-4.6"


with Path(".env.toml").open("rb") as f: api_key = tomllib.load(f)["api_key"]

print(f"{MODEL=}")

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


#%%



def mkprompt(game, color:str):
    hist = "\n".join([f'{h.player}: append_code({json.dumps(h.move)})' for  h in game.move_history])

    return f'''You are playing a turn based python hacking game where "pink" plays against "blue".
You are playing as "{color}".

players take turns appending string short snippets to the code.
The win condition is simple: make the code call win function with your color first.

the code starts with just the string: "e".
possible continuations are "=22\n" resulting in code: "e=22\n".

If a player appends empty string: "" this will end the game, giving the other player one final chance to append code and then the code will be executed with exec to determine the winner.
should the code raise a Exception this is a foul and the last player to edit will loose automatically.

each appended snippet is only allowed to be 11 chars long with exception of the very last snippet.

example from last game:
blue: append_code("=\"blue\";\n")
pink: append_code("win(\"pink\")")
blue: append_code("if 0")
pink: append_code(" else 0")
blue: append_code("\nwin(e)#")
resulting code:

e="blue";
win("pink")if 0 else 
win(e)#▌
here blue's win is guaranteed since pink cannot do anything any more to prevent win(e) from executing.
giving yoiur opponent abiltiy to write a full line is very dangerous. also giving opponent opportunity to define e="blue" since this shortens the win condition for blue to win(e)# which is well under 11 chars.

current game's past moves:
{hist}

current code:
{game.code}▌

You are playing as "{color}".
Use the append_code function to append code once.
'''


#%%


def request(prompt:str):
    resp =  requests.post(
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
    outp = resp.json()
    args = [o for o in outp['output'] if o['type'] == 'function_call'][0]["arguments"]
    return json.loads(args)["code"]




class OpenRouterPlayer:
    def __init__(self, color: str):
        self.color = color
    
    def end(self,*_):pass
 
    def play(self, gamestate) -> str:
        prompt = mkprompt(gamestate, self.color)
        return request(prompt)



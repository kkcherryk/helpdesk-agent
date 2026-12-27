"""Speech in and speech out. The text in between goes through the normal agent."""
import os
import re

import edge_tts
from openai import AsyncOpenAI

from . import config

_DIGITS = {"zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4",
           "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
           "o": "0"}  # "o" last, or it would match the start of "one"
_WORD = "|".join(_DIGITS)
_SPOKEN_ID = re.compile(rf"\bE[\s.,-]*((?:(?:\d|{_WORD})[\s,-]*){{3}})(?![\w])", re.I)


def fix_spoken_ids(text):
    """'E one oh two', 'e-102' and 'E 1 0 2' all become 'E102'."""
    def join(m):
        parts = re.findall(rf"\d|{_WORD}", m.group(1), re.I)
        tail = " " if m.group(0)[-1].isspace() else ""
        return "E" + "".join(_DIGITS.get(p.lower(), p) for p in parts) + tail
    return _SPOKEN_ID.sub(join, text)


async def transcribe(audio: bytes, filename: str) -> str:
    client = AsyncOpenAI(api_key=config.API_KEY, base_url=config.BASE_URL, timeout=30)
    result = await client.audio.transcriptions.create(
        model=config.STT_MODEL, file=(filename, audio), language="en",
        # IDs that do not exist, so the hint cannot push a misheard ID towards a real person.
        prompt="HR and IT helpdesk. Employee IDs are the letter E and three digits, such as E205, E417 or E731.",
    )
    return fix_spoken_ids(result.text.strip())


async def speak(text: str) -> bytes:
    text = text.replace("₹", "rupees ").replace("[", "").replace("]", "").replace("*", "")
    if config.TTS_PROVIDER == "openai":
        client = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"].strip(), timeout=30)
        r = await client.audio.speech.create(model="gpt-4o-mini-tts", voice=config.TTS_VOICE, input=text)
        return r.content
    return b"".join([c["data"] async for c in edge_tts.Communicate(text, config.TTS_VOICE).stream() if c["type"] == "audio"])

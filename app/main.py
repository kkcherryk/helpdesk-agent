"""Web server: chat page, text endpoint and voice endpoint."""
import base64
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import config, voice
from .agent import open_helpdesk

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app):
    async with open_helpdesk() as desk:
        app.state.desk = desk
        yield


app = FastAPI(title="HR/IT Helpdesk Agent", lifespan=lifespan)
Thread = Field(min_length=8, max_length=64)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=config.MAX_QUESTION_CHARS)
    thread_id: str = Thread


async def ask(question, thread_id):
    try:
        return await app.state.desk.ask(question, thread_id)
    except Exception:
        log.exception("agent failed")
        raise HTTPException(502, "The assistant is unavailable right now. Please try again.")


@app.get("/")
def page():
    return FileResponse(config.ROOT / "app" / "static" / "index.html")


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/chat")
async def chat(q: Question):
    return await ask(q.question, q.thread_id)


@app.post("/api/voice")
async def voice_chat(audio: UploadFile = File(), thread_id: str = Form(min_length=8, max_length=64)):
    data = await audio.read(config.MAX_AUDIO_BYTES + 1)
    if len(data) > config.MAX_AUDIO_BYTES:
        raise HTTPException(413, "That recording is too long.")
    try:
        question = await voice.transcribe(data, audio.filename or "question.webm")
    except Exception:
        log.exception("speech-to-text failed")
        raise HTTPException(502, "I couldn't process that recording. Please try again.")
    if not question:
        raise HTTPException(422, "I didn't hear a question. Please try again.")
    # Same call as typed questions, so the same guardrails apply.
    result = await ask(question, thread_id)
    try:
        result["audio"] = base64.b64encode(await voice.speak(result["answer"])).decode()
    except Exception:
        log.exception("text-to-speech failed")  # still show the written answer
        result["audio"] = None
    return result

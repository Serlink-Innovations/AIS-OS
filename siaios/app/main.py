"""SIAIOS server: FastAPI, one shared conversation, one WebSocket per open HUD."""
from __future__ import annotations

import asyncio
import base64
import hmac
import json
import logging
import platform
import time
from contextlib import asynccontextmanager

import psutil
from fastapi import FastAPI, File, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import uploads
from .brain import Brain
from .config import APP_DIR, settings
from .listener import Listener, WakeWord
from .tts import SentenceStream, TextToSpeech, speakable

log = logging.getLogger("siaios")
WEB = APP_DIR / "web"
BOOT = time.time()


class Core:
    """Heavy, shared components. Loaded once at startup."""

    def __init__(self) -> None:
        self.brain = Brain()
        self.stt = None
        self.tts = None
        self.wake_ok = False
        self.errors: dict[str, str] = {}

    def load(self) -> None:
        try:
            from .stt import SpeechToText
            self.stt = SpeechToText()
        except Exception as exc:  # noqa: BLE001
            self.errors["stt"] = str(exc)
            log.exception("speech to text unavailable")
        try:
            self.tts = TextToSpeech()
            if not self.tts.available():
                self.errors["tts"] = "no Piper voices found, run scripts/setup_models.py"
        except Exception as exc:  # noqa: BLE001
            self.errors["tts"] = str(exc)
            log.exception("text to speech unavailable")
        try:
            WakeWord()  # probe once so /api/health can report it
            self.wake_ok = True
        except Exception as exc:  # noqa: BLE001
            self.errors["wake"] = str(exc)
            log.exception("wake word unavailable")


core = Core()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await asyncio.to_thread(core.load)
    yield
    await conversation.cancel()
    await core.brain.shutdown()  # keeps the saved thread


app = FastAPI(title="SIAIOS", lifespan=lifespan, docs_url=None, redoc_url=None)


MAX_TEXT = 4000  # characters per typed message: caps cost and oversized prompts


def _authorised(token: str | None) -> bool:
    # Fail closed: no configured token means nobody gets in (run.py also refuses to start).
    if len(settings.token) < 16:
        return False
    return bool(token) and hmac.compare_digest(token.encode(), settings.token.encode())


@app.get("/")
async def index():
    return FileResponse(WEB / "index.html")


@app.get("/manifest.json")
async def manifest():
    return FileResponse(WEB / "manifest.json", media_type="application/manifest+json")


app.mount("/static", StaticFiles(directory=WEB), name="static")


@app.middleware("http")
async def no_stale_ui(request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static"):
        response.headers["Cache-Control"] = "no-cache"  # revalidate so UI updates show up
    return response


@app.get("/api/health")
async def health(token: str | None = Query(None)):
    if not _authorised(token):
        raise HTTPException(401, "bad token")
    return {
        "name": "SIAIOS",
        "model": settings.model,
        "stt": core.stt is not None and settings.whisper_model,
        "tts": core.tts.available() if core.tts else [],
        "voices": {"arc": settings.voice_arc, "ember": settings.voice_ember},
        "wake": core.wake_ok and settings.wake_model,
        "errors": core.errors,
        "host": platform.node(),
    }


@app.post("/api/upload")
async def upload(files: list[UploadFile] = File(...), token: str | None = Query(None)):
    """Save files for review. Returns an id per file; the HUD sends the ids with its next message."""
    if not _authorised(token):
        raise HTTPException(401, "bad token")
    if not 0 < len(files) <= uploads.MAX_FILES:
        raise HTTPException(400, f"Send 1 to {uploads.MAX_FILES} files at a time.")
    saved: list[dict] = []  # a rejected file stops the batch; earlier files stay saved but unreferenced
    for f in files:
        name = uploads.safe_name(f.filename or "")
        head = await f.read(8192)
        try:
            uploads.check(name, head)
        except uploads.UploadError as exc:
            raise HTTPException(400, str(exc)) from exc
        upload_id, path = uploads.new_path(name)
        size = 0
        too_big = False
        with path.open("wb") as out:
            chunk = head
            while chunk and not too_big:
                size += len(chunk)
                too_big = size > uploads.MAX_BYTES
                if not too_big:
                    out.write(chunk)
                    chunk = await f.read(1 << 20)
        if too_big:
            path.unlink(missing_ok=True)  # the partial file this request just made
            raise HTTPException(413, f"{name}: larger than {uploads.MAX_BYTES // 1048576} MB.")
        try:
            uploads.finish(path)  # surfaces an unreadable Word file now, not mid-conversation
        except uploads.UploadError as exc:
            raise HTTPException(400, str(exc)) from exc
        saved.append({"id": upload_id, "name": name, "size": size})
    return {"files": saved}


def _telemetry() -> dict:
    mem = psutil.virtual_memory()
    return {
        "type": "telemetry",
        "cpu": psutil.cpu_percent(interval=None),
        "ram": mem.percent,
        "uptime": int(time.time() - BOOT),
        "cost": round(core.brain.total_cost, 4),
        "turns": core.brain.turns,
    }


class Conversation:
    """The one SIAIOS thread, shared by every connected HUD.

    Lives on the server, not the socket: a dropped connection never cancels an
    answer, and reconnecting gets the transcript plus any reply still streaming.
    """

    MAX_HISTORY = 120

    def __init__(self) -> None:
        self.sessions: set[Session] = set()
        self.owner: Session | None = None  # the device that asked; it gets the audio
        self.task: asyncio.Task | None = None
        self.partial = ""  # reply text streamed so far
        self.state = "idle"
        self._file = settings.state_dir / "history.json"
        self.history: list[dict] = self._load()

    # -- persistence ---------------------------------------------------------
    def _load(self) -> list[dict]:
        try:
            return json.loads(self._file.read_text(encoding="utf-8"))[-self.MAX_HISTORY:]
        except (OSError, ValueError):
            return []

    def _save(self) -> None:
        try:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps(self.history), encoding="utf-8")
        except OSError:
            log.exception("could not save history")

    def record(self, role: str, text: str) -> None:
        if not text.strip():
            return
        self.history.append({"role": role, "text": text, "ts": time.time()})
        self.history = self.history[-self.MAX_HISTORY:]
        self._save()

    # -- connections ---------------------------------------------------------
    async def join(self, session: Session) -> None:
        self.sessions.add(session)
        if self.owner not in self.sessions:
            self.owner = session  # pick up the voice of a reply already in flight
        busy = self.task is not None and not self.task.done()
        await session.send(type="history", items=self.history[-60:],
                           live=self.partial if busy else None,
                           state=self.state if busy else "idle")

    def leave(self, session: Session) -> None:
        self.sessions.discard(session)
        if self.owner is session:
            self.owner = None

    async def broadcast(self, **msg) -> None:
        for s in list(self.sessions):
            try:
                await s.send(**msg)
            except Exception:  # noqa: BLE001 - socket died mid-send; its loop cleans up
                self.leave(s)

    async def status(self, state: str) -> None:
        self.state = state
        await self.broadcast(type="status", state=state)

    # -- turns ---------------------------------------------------------------
    async def ask(self, text: str, origin: Session, files: list | None = None) -> None:
        text = text.strip()
        attached = [(p, uid) for uid in (files or [])[:uploads.MAX_FILES] if (p := uploads.resolve(uid))]
        if not text and not attached:
            return
        shown = text
        prompt = text
        if attached:
            if not text:
                text = shown = prompt = "Review the uploaded file and tell me what matters."
            names = ", ".join(uid.split("/", 1)[1].split("-", 1)[1] for _, uid in attached)
            shown = f"{text}\n[Attached: {names}]"
            prompt = text + "".join(
                f"\n[Uploaded for review: {p} (original name: {uid.split('/', 1)[1].split('-', 1)[1]})]"
                for p, uid in attached)
        await self.cancel()
        self.owner = origin
        self.record("user", shown)
        await self.broadcast(type="transcript", text=shown)
        self.task = asyncio.create_task(self._respond(prompt, origin.profile))

    async def cancel(self) -> None:
        if self.task and not self.task.done():
            await core.brain.interrupt()
            self.task.cancel()
            try:
                await self.task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
        self.task = None

    async def new_thread(self) -> None:
        await self.cancel()
        await core.brain.new_thread()
        self.history = []
        self._save()
        await self.broadcast(type="reset")

    async def _respond(self, text: str, profile: str) -> None:
        self.partial = ""
        await self.status("thinking")
        sentences = SentenceStream()
        speech: asyncio.Queue[str | None] = asyncio.Queue()
        speaker = asyncio.create_task(self._speak(speech, profile))
        try:
            async for ev in core.brain.ask(text, profile):
                if ev.kind == "text":
                    self.partial += ev.text
                    await self.broadcast(type="delta", text=ev.text)
                    for s in sentences.feed(ev.text):
                        await speech.put(s)
                elif ev.kind == "tool":
                    await self.broadcast(type="tool", text=ev.text)
                elif ev.kind == "error":
                    await self.broadcast(type="error", text=ev.text)
                    await speech.put("I hit a problem reaching my core. Details are on screen.")
            for s in sentences.flush():
                await speech.put(s)
            self.record("ai", self.partial)
            self.partial = ""
            self.state = "idle"
            await self.broadcast(type="reply_done")
            await speech.put(None)
            await speaker
            await self.broadcast(**_telemetry())
        except asyncio.CancelledError:
            speaker.cancel()  # stop synthesising queued sentences right away
            if self.partial:
                self.record("ai", self.partial.rstrip() + " [stopped]")
            self.partial = ""
            self.state = "idle"
            raise

    async def _speak(self, queue: asyncio.Queue, profile: str) -> None:
        seq = 0
        while (chunk := await queue.get()) is not None:
            line = speakable(chunk)
            # If the asking device dropped mid-reply (phone locked), speak on another one that is connected.
            target = self.owner if self.owner in self.sessions else next(iter(self.sessions), None)
            if not line or core.tts is None or target is None:
                continue  # nobody listening: the text is still in the transcript
            wav = await asyncio.to_thread(core.tts.synthesize, line, profile)
            if wav and target in self.sessions:
                seq += 1
                try:
                    await target.send(type="audio", seq=seq, wav=base64.b64encode(wav).decode())
                except Exception:  # noqa: BLE001
                    self.leave(target)


conversation = Conversation()


class Session:
    """One connected HUD: its socket, mic pipeline, and voice profile."""

    def __init__(self, ws: WebSocket, wake: WakeWord | None = None) -> None:
        self.ws = ws
        self.profile = "arc"
        self.listener = Listener(wake)
        self.send_lock = asyncio.Lock()

    async def send(self, **msg) -> None:
        async with self.send_lock:
            await self.ws.send_text(json.dumps(msg))

    async def status(self, state: str) -> None:
        await self.send(type="status", state=state)

    async def on_audio(self, chunk: bytes) -> None:
        # Off the event loop: wake-word inference must not stall other sockets or telemetry.
        event, audio = await asyncio.to_thread(self.listener.feed, chunk)
        if event == "wake":
            log.info("wake word heard")
            await conversation.cancel()  # barge-in: wake word interrupts speech
            await self.send(type="wake")
            await self.status("listening")
        elif event == "timeout":
            log.info("wake word heard but no speech followed")
            await self.status("idle")
        elif event == "utterance" and audio:
            await self.handle_audio(audio)

    async def on_message(self, msg: dict) -> None:
        kind = msg.get("type")
        if kind == "text":
            text = str(msg.get("text", ""))
            if len(text) > MAX_TEXT:
                await self.send(type="error", text=f"Message too long ({len(text)} characters, max {MAX_TEXT}).")
                return
            files = msg.get("files")
            await conversation.ask(text, self, files if isinstance(files, list) else None)
        elif kind == "ptt_start":
            await conversation.cancel()
            self.listener.start_ptt()
            await self.status("listening")
        elif kind == "ptt_end":
            audio = self.listener.stop_ptt()
            if audio:
                await self.handle_audio(audio)
            else:
                await self.status("idle")
        elif kind == "wake_mode":
            self.listener.set_armed(bool(msg.get("on")))
            await self.send(type="wake_mode", on=self.listener.armed)
        elif kind == "profile":
            self.profile = "ember" if msg.get("profile") == "ember" else "arc"
        elif kind == "stop":
            await conversation.cancel()
            await conversation.status("idle")
        elif kind == "reset":
            await conversation.new_thread()

    async def handle_audio(self, audio: bytes) -> None:
        if core.stt is None:
            await self.send(type="error", text="Speech to text is not loaded.")
            return
        await self.status("transcribing")
        t0 = time.monotonic()
        text = await asyncio.to_thread(core.stt.transcribe, audio)
        log.info("heard %r (%.1fs of audio, transcribed in %.1fs)", text, len(audio) / 32000, time.monotonic() - t0)
        if not text:
            # Never fail silently: say so, or it looks like the mic simply didn't work.
            await self.send(type="error", text="I didn't catch that. Try again, a little closer or louder.")
            await self.status("idle")
            return
        await conversation.ask(text, self)


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket, token: str | None = Query(None)):
    if not _authorised(token):
        await ws.close(code=4401)
        return
    await ws.accept()
    wake = None
    if core.wake_ok:
        try:
            wake = await asyncio.to_thread(WakeWord)  # loads a model: keep it off the event loop
        except Exception:  # noqa: BLE001
            log.exception("wake word init failed")
    session = Session(ws, wake)
    await session.send(type="hello", wake=session.listener.wake is not None,
                       stt=core.stt is not None, tts=bool(core.tts and core.tts.available()))
    await conversation.join(session)
    await session.send(**_telemetry())

    async def ticker():
        while True:
            await asyncio.sleep(3)
            await session.send(**_telemetry())

    tick = asyncio.create_task(ticker())
    try:
        while True:
            msg = await ws.receive()
            if msg["type"] == "websocket.disconnect":
                break
            if msg.get("bytes"):
                await session.on_audio(msg["bytes"])
            elif msg.get("text"):
                try:
                    data = json.loads(msg["text"])
                except ValueError:
                    continue  # ignore malformed frames instead of dropping the connection
                if isinstance(data, dict):
                    await session.on_message(data)
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        tick.cancel()
        conversation.leave(session)  # the reply keeps going; reconnect picks it up

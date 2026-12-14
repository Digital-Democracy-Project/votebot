"""A fake OpenAI client for the streaming tests (VOTEBOT-93). No network: it plays back scripted events and records
exactly what the code under test sent."""

from __future__ import annotations

from types import SimpleNamespace


def text(delta: str):
    return SimpleNamespace(type="response.output_text.delta", delta=delta)


def completed(response_id: str = "resp_1", calls: list[tuple[str, str, str]] | None = None):
    """The event that ends a round. `calls` are (call_id, name, arguments) function calls the model made."""
    output = [
        SimpleNamespace(type="function_call", id=f"fc_{cid}", call_id=cid, name=name, arguments=args)
        for cid, name, args in (calls or [])
    ]
    return SimpleNamespace(type="response.completed", response=SimpleNamespace(id=response_id, output=output))


class _Stream:
    def __init__(self, script, hook=None):
        self.script = script
        self.hook = hook

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def __aiter__(self):
        return self._events()

    async def _events(self):
        if isinstance(self.script, Exception):
            raise self.script
        for event in self.script:
            if isinstance(event, Exception):
                raise event
            if self.hook:
                await self.hook(event)
            yield event


class _Completions:
    def __init__(self, owner):
        self.owner = owner

    async def create(self, **kwargs):
        self.owner.calls.append(("chat.completions.create", kwargs))

        async def chunks():
            for piece in self.owner.chat_pieces:
                delta = SimpleNamespace(content=piece)
                yield SimpleNamespace(choices=[SimpleNamespace(delta=delta, finish_reason=None)])
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=None), finish_reason="stop")])

        return chunks()


class FakeClient:
    """`responses.stream(**kw)` plays the next script in `scripts` (a list of events, or an Exception to raise);
    `chat.completions.create` plays `chat_pieces`. Every call lands in `calls` as (name, kwargs)."""

    def __init__(self, scripts=None, chat_pieces=("Hello ", "there.")):
        self.scripts = list(scripts or [])
        self.chat_pieces = chat_pieces
        self.calls: list[tuple[str, dict]] = []
        self.hook = None
        self.responses = SimpleNamespace(stream=self._stream)
        self.chat = SimpleNamespace(completions=_Completions(self))

    def _stream(self, **kwargs):
        self.calls.append(("responses.stream", kwargs))
        return _Stream(self.scripts.pop(0), self.hook)

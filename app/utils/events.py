"""
Simple WebSocket event broadcaster using Server-Sent Events (SSE).
SSE is supported natively by browsers without extra libraries,
making it ideal for real-time kitchen dashboard updates.
"""
import threading
import queue
import json
import time
from flask import Response

_clients: list[queue.Queue] = []
_lock = threading.Lock()


def subscribe() -> queue.Queue:
    """Register a new SSE client."""
    q: queue.Queue = queue.Queue(maxsize=20)
    with _lock:
        _clients.append(q)
    return q


def unsubscribe(q: queue.Queue):
    """Remove a client from the broadcast list."""
    with _lock:
        try:
            _clients.remove(q)
        except ValueError:
            pass


def broadcast(event_type: str, data: dict):
    """Push an event to all connected SSE clients."""
    payload = json.dumps({"type": event_type, "data": data, "timestamp": time.time()})
    with _lock:
        dead = []
        for q in _clients:
            try:
                q.put_nowait(payload)
            except queue.Full:
                dead.append(q)
        for q in dead:
            _clients.remove(q)


def sse_stream(client_queue: queue.Queue):
    """Generator that yields SSE-formatted events."""
    try:
        # Send initial heartbeat
        yield "data: {\"type\": \"connected\"}\n\n"
        while True:
            try:
                message = client_queue.get(timeout=30)
                yield f"data: {message}\n\n"
            except queue.Empty:
                # Send heartbeat to keep connection alive
                yield ": heartbeat\n\n"
    except GeneratorExit:
        pass
    finally:
        unsubscribe(client_queue)


def create_sse_response(client_queue: queue.Queue) -> Response:
    return Response(
        sse_stream(client_queue),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
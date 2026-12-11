"""Optional live push through Flask-SocketIO. Messages are always saved by normal HTTP requests first, so if
Flask-SocketIO is not installed (or the browser cannot connect) the chat simply refreshes by polling instead."""
sio = None


def init(app):
    global sio
    try:
        from flask import session
        from flask_socketio import SocketIO, join_room
    except ImportError:
        return None
    sio = SocketIO(app, async_mode="threading")   # same-origin connections only (the default)

    @sio.on("connect")
    def _connect():
        uid = session.get("user_id")
        if not uid:
            return False            # refuse anonymous sockets
        join_room(f"user_{uid}")

    return sio


def enabled():
    return sio is not None


def push(user_id, event, payload):
    if sio is not None and user_id:
        try:
            sio.emit(event, payload, to=f"user_{user_id}")
        except Exception:           # a failed push must never break saving the message
            pass

"""The port of a server on 127.0.0.1 that a client finds as "localhost" (secure.py, web.py)."""
import socket


def hold(start):
    """Gives start(port), a server on 127.0.0.1, and a socket that keeps its port on ::1. Without
    that socket, a test that runs at the same time can have the same port on ::1, and
    "localhost" is then the server of that test."""
    for k in range(20):
        try:
            other = socket.socket(socket.AF_INET6)
            other.bind(("::1", 0))
        except OSError:
            break       # no IPv6 here
        try:
            return start(other.getsockname()[1]), other
        except OSError:
            other.close()
    return start(0), None

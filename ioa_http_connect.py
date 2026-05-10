#!/usr/bin/env python3
import os
import socket
import sys
import threading


PROXY_HOST = os.environ.get("IOA_PROXY_HOST", "127.0.0.1")
PROXY_PORT = int(os.environ.get("IOA_PROXY_PORT", "12639"))


def fail(message: str) -> None:
    print(message, file=sys.stderr)
    sys.exit(1)


def main() -> None:
    if len(sys.argv) != 3:
        fail(f"usage: {sys.argv[0]} <host> <port>")

    target_host = sys.argv[1]
    target_port = sys.argv[2]

    sock = socket.create_connection((PROXY_HOST, PROXY_PORT), timeout=10)
    request = (
        f"CONNECT {target_host}:{target_port} HTTP/1.1\r\n"
        f"Host: {target_host}:{target_port}\r\n"
        "Proxy-Connection: Keep-Alive\r\n\r\n"
    ).encode()
    sock.sendall(request)

    response = b""
    while b"\r\n\r\n" not in response:
        chunk = sock.recv(4096)
        if not chunk:
            fail("proxy closed before CONNECT completed")
        response += chunk
        if len(response) > 65536:
            fail("proxy response too large")

    header = response.split(b"\r\n\r\n", 1)[0].decode("iso-8859-1", errors="replace")
    status_line = header.splitlines()[0] if header else ""
    if " 200 " not in status_line:
        fail(f"proxy CONNECT failed: {status_line or header}")

    def stdin_to_sock() -> None:
        try:
            while True:
                data = os.read(sys.stdin.fileno(), 32768)
                if not data:
                    break
                sock.sendall(data)
        finally:
            try:
                sock.shutdown(socket.SHUT_WR)
            except OSError:
                pass

    writer = threading.Thread(target=stdin_to_sock, daemon=True)
    writer.start()

    while True:
        data = sock.recv(32768)
        if not data:
            return
        os.write(sys.stdout.fileno(), data)


if __name__ == "__main__":
    main()

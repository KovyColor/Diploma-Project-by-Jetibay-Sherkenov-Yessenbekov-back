"""Tries to reach the internet from inside a network namespace.

Exit code 0 means every attempt failed (no egress), 1 means at least one
attempt succeeded. Standard library only.
"""

import socket
import sys

TARGETS = [("1.1.1.1", 443), ("8.8.8.8", 53), ("9.9.9.9", 443)]
NAMES = ["example.com", "pypi.org"]


def main() -> int:
    reached = []
    for name in NAMES:
        try:
            socket.getaddrinfo(name, 443)
            reached.append(f"dns:{name}")
        except OSError:
            pass
    for host, port in TARGETS:
        try:
            socket.create_connection((host, port), timeout=3).close()
            reached.append(f"tcp:{host}:{port}")
        except OSError:
            pass
    if reached:
        print("EGRESS POSSIBLE: " + ", ".join(reached))
        return 1
    print("no egress: all DNS and TCP attempts failed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

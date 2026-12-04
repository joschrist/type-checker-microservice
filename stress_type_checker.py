import json
import time

import zmq

ADDRESS = "tcp://localhost:3251"
TYPES = ["book", "movie", "game", "album"]
OK = {"status": "ok", "code": "OK"}
INVALID = {"status": "error", "code": "INVALID_TYPE"}

context = zmq.Context()
socket = None

def connect():
    global socket
    if socket is not None:
        socket.close(linger=0)
    socket = context.socket(zmq.REQ)
    socket.connect(ADDRESS)

    
def ask_raw(text):
    """Send text exactly as given. Return the parsed reply, or None if nothing came back in 3 seconds."""
    socket.send_string(text)
    if socket.poll(3000) == 0:
        connect()          # a REQ socket that got no reply is stuck, so start over
        return None
    return json.loads(socket.recv_string())


def ask(request):
    return ask_raw(json.dumps(request))


def same(reply, expected):
    """Compare only status and code, so an extra message is allowed."""
    return reply is not None and reply.get("status") == expected["status"] and reply.get("code") == expected["code"]


# (name, request, expected reply)
CASES = [
    ("exact match",   {"type": "book", "valid_types": TYPES}, OK),
    ("capitalized",   {"type": "Book", "valid_types": TYPES}, OK),
    ("stray spaces",  {"type": " book ", "valid_types": TYPES}, OK),
    ("upper case",    {"type": "MOVIE", "valid_types": TYPES}, OK),
    ("near miss",     {"type": "BOOKS", "valid_types": TYPES}, INVALID),
    ("not in list",   {"type": "podcast", "valid_types": TYPES}, INVALID),
    ("empty type",    {"type": "", "valid_types": TYPES}, INVALID),
    ("spaces only",   {"type": "   ", "valid_types": TYPES}, INVALID),
    ("list mixed case", {"type": "book", "valid_types": ["Book"]}, OK),
    ("number in list", {"type": "book", "valid_types": ["book", 5]}, OK),
    ("type is number", {"type": 5, "valid_types": TYPES}, {"status": "error", "code": "MISSING_FIELD"}),
    ("no type",       {"valid_types": TYPES}, {"status": "error", "code": "MISSING_FIELD"}),
    ("no list",       {"type": "book"}, {"status": "error", "code": "MISSING_FIELD"}),
    ("empty list",    {"type": "book", "valid_types": []}, {"status": "error", "code": "EMPTY_LIST"}),
    ("list is text",  {"type": "book", "valid_types": "book"}, {"status": "error", "code": "BAD_REQUEST"}),
    ("not an object", [1, 2], {"status": "error", "code": "BAD_REQUEST"}),
]

connect()
failures = 0

for name, request, expected in CASES:
    ok = same(ask(request), expected)
    failures += not ok
    print(("PASS: " if ok else "FAIL: ") + name)

# Raw text that is not JSON
ok = same(ask_raw("this is not json"), {"status": "error", "code": "BAD_REQUEST"})
failures += not ok
print(("PASS: " if ok else "FAIL: ") + "text that is not JSON")

# A good request right after bad ones
ask({"type": "book"})
ask_raw("garbage")
ok = same(ask(CASES[0][1]), OK)
failures += not ok
print(("PASS: " if ok else "FAIL: ") + "good request right after errors")

# Responsiveness: 100 requests in a row, each under 100 ms
slowest = 0
for _ in range(100):
    start = time.perf_counter()
    reply = ask(CASES[0][1])
    slowest = max(slowest, time.perf_counter() - start)
    if not same(reply, OK):
        failures += 1
ok = slowest < 0.1
failures += not ok
print(("PASS: " if ok else "FAIL: ") + f"100 requests, slowest {slowest * 1000:.1f} ms (limit 100 ms)")

print(f"\n{failures} failures")
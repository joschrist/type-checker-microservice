# Type Checker microservice.
# It waits for one request at a time on port 3251 (ZeroMQ), then sends back one reply.

import json
import zmq

PORT = 3251

INVALID_TYPE = "INVALID_TYPE"
MISSING_FIELD = "MISSING_FIELD"
EMPTY_LIST = "EMPTY_LIST"
BAD_REQUEST = "BAD_REQUEST"


def ok_reply():
    """Build the reply used when the type is in the list."""
    return {"status": "ok", "code": "OK"}


def error_reply(code, message=None):
    """Build the reply used when the type is in the list."""
    reply = {"status": "error", "code": code}
    if message:
        reply["message"] = message
    return reply


def clean(text):
    """Return text with stray spaces removed and in lower case, or None if it is not text."""
    if not isinstance(text, str):
         return None
    return text.strip().lower()


def shorten(text, limit=300):  # pragma: no cover
    """Cut long text so it fits on the screen."""
    return text if len(text) <= limit else text[:limit] + " ..."


def check_type(submitted, vaild_types):
    """Return True if submitted matches one of valid_types, ignoring case and stray spaces."""
    wanted = clean(submitted)
    if not wanted:
        return False
    for item in vaild_types:
        if clean(item) == wanted:
            return True
    return False


def find_problem(request):
    """Return an error reply if the request is unusable, or None if it is fine."""
    if not isinstance(request, dict):
        return error_reply(BAD_REQUEST, "Request must be a JSON object")
    if not isinstance(request.get("type"), str):
        return error_reply(MISSING_FIELD, "Missig required field: type")
    valid_types = request.get("valid_types")
    if valid_types is None:
        return error_reply(MISSING_FIELD, "Missing required field: valid_types")
    if not isinstance(valid_types, list):
        return error_reply(BAD_REQUEST, "valid_types must be a list")
    if len(valid_types) == 0:
        return error_reply(EMPTY_LIST, "valid_types must not be empty")
    return None


def handle_request(request):
    """Look at one request and return the reply (a dictionary)."""
    problem = find_problem(request)
    if problem:
        return problem
    if check_type(request["type"], request["valid_types"]):
        return ok_reply()
    return error_reply(INVALID_TYPE)

def reply_for_message(message):
    """Turn one received text message into a reply dictionary."""
    try:
        return handle_request(json.loads(message))
    except json.JSONDecodeError:
        return error_reply(BAD_REQUEST, "Request must be valid JSON text")
    except Exception as problem:
        return error_reply(BAD_REQUEST, "Something went wrong: " + str(problem))

def main(): # pragma: no cover
    context = zmq.Context()
    socket = context.socket(zmq.REP)
    socket.bind("tcp://*:" + str(PORT))
    print("Type Checker microservice is running on port " + str(PORT))
    print("Press the Control + C keys together to stop it.")

    try:
        while True:
            # Wait up to half a second for a request. This short wait is what
            # lets Control and C stop the program on Windows.
            if socket.poll(500) == 0:
                continue
            message = socket.recv_string()
            print("REQUEST  received: " + shorten(message))
            reply = reply_for_message(message)
            socket.send_string(json.dumps(reply))
            print("RESPONSE sent:     " + shorten(json.dumps(reply)))
            print()            
    except KeyboardInterrupt:
        print("Type Checker microservice stopped.")
    finally:
        socket.close()
        context.term()

if __name__ == "__main__": # pragma: no
    main()
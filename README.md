# Type Checker Microservice

    Checks whether a submitted type is in a list of valid types, ignoring
    capitalization and stray spaces. Runs on ZeroMQ (REP socket) on port 3251.

## Running the service

    Requires Python 3 and pyzmq (`python -m pip install pyzmq`).

        python type_checker_service.py

    Press Ctrl+C to stop it.

    ## How to REQUEST data

    Send one JSON object per request:

    | Field | Type | Required | Meaning |
    |---|---|---|---|
    | `type` | string | yes | The type to check |
    | `valid_types` | list of strings | yes | The allowed types |

    Example:

        {"type": "Book", "valid_types": ["book, "movie", "game", "album"]}

## Replies

    The reply is JSON text. Parse it with `json.loads`

    | Situation | Reply |
    |---|---|
    | Type is in the list | `{"status": "ok", "code": "OK"}` |
    | Type is not in the list | `{"status": "error", "code": "INVALID_TYPE"}` |
    | `type` or `valid_types` is missing, or `type` is not a string | `{"status": "error", "code": "MISSING_FIELD", "message" "..."}` |
    | `valid_types` is an empty list | `{"status": "error", "code": "EMPTY_LIST", "message": "..."}` |
    | Request is not a JSON object, `valid_types` is not a list, the text is not valid JSON, or an unexpected error occurred | `{"status": "error", "code": "BAD_REQUEST", "message": "..."}` |

    Check the `code` field to decide what to do. The `message` text is only
    for people to read and may change.

## Matching rules

    - Capitalization and spaces at the start or end are ignored, for both the
    submitted type and the items in `valid_types`.
    - The whole cleaned text must match, so `"BOOKS"` does not match `"book"`.
    - Items in `valid_types` that are not strings are skipped.
    - A blank `type` (`""` or only spaces) is `INVALID_TYPE`, not `MISSING_FIELD`.

## Order of checks

    If a request has more than one problem, the first one found is reported:

    1. The request is not a JSON object: `BAD_REQUEST`
    2. `type` is missing or not a string: `MISSING_FIELD`
    3. `valid_types` is missing: `MISSING_FIELD`
    4. `valid_types` is not a list: `BAD_REQUEST`
    5. `valid_types` is empty: `EMPTY_LIST`

## Example client (Python)

    import json, zmq

    socket = zmq.Context().socket(zmq.REQ)
    socket.connect("tcp://localhost:3251")

    request = {"type": " Book ", "valid_types": ["book", "movie"]}
    socket.send_string(json.dumps(request))

    reply = json.loads(socket.recv_string())
    print(reply)        # {'status': 'ok', 'code': 'OK'}

## How to test

    python -m pip install pytest pytest-cov
    pytest --cov=type_checker_service --cov-report=term-missing

The stress test needs the service running in another terminal:

    python stress_type_checker.py
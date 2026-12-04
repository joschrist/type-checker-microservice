import json

import pytest

import type_checker_service as svc

TYPES = ["book", "movie", "game", "album"]
OK = {"status": "ok", "code": "OK"}


def request(submitted, valid=TYPES):
    return {"type": submitted, "valid_types": valid}


# ---- clean -------------------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("book", "book"),
    ("Book", "book"),
    ("  BoOk ", "book"),
    ("\tbook\n", "book"),
])
def test_clean_strips_and_lowercases(text, expected):
    assert svc.clean(text) == expected


@pytest.mark.parametrize("value", [5, None, ["book"]])
def test_clean_returns_none_for_non_text(value):
    assert svc.clean(value) is None


# ---- check_type --------------------------------------------------------

@pytest.mark.parametrize("submitted", ["book", "Book", " book ", "MOVIE"])
def test_check_type_accepts_forgiving_matches(submitted):
    assert svc.check_type(submitted, TYPES) is True


@pytest.mark.parametrize("submitted", ["BOOKS", "podcast", "", "   ", 5, None])
def test_check_type_rejects(submitted):
    assert svc.check_type(submitted, TYPES) is False


def test_check_type_cleans_the_list_too():
    assert svc.check_type("book", ["Book"]) is True


def test_check_type_skips_non_text_in_the_list():
    assert svc.check_type("book", ["book", 5]) is True


# ---- reply builders (must equal the cards exactly) ---------------------

def test_ok_reply_matches_the_card():
    assert svc.ok_reply() == OK


def test_invalid_type_reply_matches_the_card():
    assert svc.error_reply(svc.INVALID_TYPE) == {"status": "error", "code": "INVALID_TYPE"}


def test_error_reply_includes_a_message_when_given():
    assert svc.error_reply(svc.EMPTY_LIST, "x")["message"] == "x"

def test_unexpected_error_becomes_an_error_reply(monkeypatch):
    def explode(request):
        raise Exception("boom")

    monkeypatch.setattr(svc, "handle_request", explode)
    reply = svc.reply_for_message('{"type": "book", "valid_types": ["book"]}')

    assert reply["status"] == "error"
    assert reply["code"] == svc.BAD_REQUEST
    assert "boom" in reply["message"]


# ---- handle_request: the acceptance criteria ---------------------------

def test_criterion_book_is_ok():
    assert svc.handle_request(request("book")) == OK


def test_criterion_podcast_is_invalid_type():
    assert svc.handle_request(request("podcast")) == {"status": "error", "code": "INVALID_TYPE"}


def test_criterion_capital_book_is_ok():
    assert svc.handle_request(request("Book")) == OK


def test_criterion_near_miss_is_invalid_type():
    assert svc.handle_request(request("BOOKS"))["code"] == "INVALID_TYPE"


# ---- handle_request: bad requests --------------------------------------

@pytest.mark.parametrize("bad_request, code", [
    ({"valid_types": TYPES}, svc.MISSING_FIELD),
    ({"type": 5, "valid_types": TYPES}, svc.MISSING_FIELD),
    ({"type": "book"}, svc.MISSING_FIELD),
    ({"type": "book", "valid_types": []}, svc.EMPTY_LIST),
    ({"type": "book", "valid_types": "book"}, svc.BAD_REQUEST),
    ([1, 2], svc.BAD_REQUEST),
])
def test_bad_requests_get_the_right_code(bad_request, code):
    reply = svc.handle_request(bad_request)
    assert reply["status"] == "error"
    assert reply["code"] == code


# ---- reply_for_message -------------------------------------------------

def test_message_that_is_not_json_gets_bad_request():
    assert svc.reply_for_message("this is not json")["code"] == svc.BAD_REQUEST


def test_valid_message_gets_a_reply():
    assert svc.reply_for_message(json.dumps(request("book"))) == OK
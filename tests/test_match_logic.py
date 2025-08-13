import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import process_emails
from datetime import datetime, timezone



# Ensure project root is in sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import process_emails


# ---------- Helpers ----------
def make_email(sender="Example <noreply@linkedin.com>",
               subject="Flash SALE ends today!",
               date_received=None):
    if date_received is None:
        # naive datetime; the app sets tzinfo during comparison
        date_received = datetime(2025, 8, 12, 13, 0, 0)
    return {
        "id": "test-id",
        "sender": sender,
        "subject": subject,
        "date_received": date_received,
    }


# ---------- match_condition tests ----------

def test_from_contains_match():
    email = make_email(sender='Updates <jobalerts-noreply@linkedin.com>')
    cond = {"field": "from", "predicate": "contains", "value": "linkedin.com"}
    assert process_emails.match_condition(email, cond) is True


def test_subject_contains_case_insensitive():
    email = make_email(subject="Flash SALE ends today!")
    cond = {"field": "subject", "predicate": "contains", "value": "flash sale"}
    assert process_emails.match_condition(email, cond) is True


def test_received_within_1_day_true(monkeypatch):
    # Freeze "now" inside process_emails to a fixed UTC time
    class FixedDateTime(process_emails.datetime.__class__):
        @classmethod
        def now(cls, tz=None):
            return datetime(2025, 8, 13, 12, 0, 0, tzinfo=timezone.utc)

    monkeypatch.setattr(process_emails, "datetime", FixedDateTime)

    # Email received 23 hours earlier -> should be within 1 day
    email = make_email(date_received=datetime(2025, 8, 12, 13, 0, 0))
    cond = {"field": "received", "predicate": "contains", "value": "1 day"}
    assert process_emails.match_condition(email, cond) is True


def test_received_within_1_day_false(monkeypatch):
    class FixedDateTime(process_emails.datetime.__class__):
        @classmethod
        def now(cls, tz=None):
            return datetime(2025, 8, 13, 12, 0, 0, tzinfo=timezone.utc)

    monkeypatch.setattr(process_emails, "datetime", FixedDateTime)

    # Email received 25 hours earlier -> should NOT be within 1 day
    email = make_email(date_received=datetime(2025, 8, 12, 10, 30, 0))
    cond = {"field": "received", "predicate": "contains", "value": "1 day"}
    assert process_emails.match_condition(email, cond) is False


def test_unknown_field_returns_false():
    email = make_email()
    cond = {"field": "status", "predicate": "contains", "value": "UNREAD"}
    assert process_emails.match_condition(email, cond) is False


def test_unknown_predicate_returns_false():
    email = make_email(subject="Hello World")
    cond = {"field": "subject", "predicate": "equals", "value": "Hello World"}
    assert process_emails.match_condition(email, cond) is False


# ---------- matches_rule tests ----------

def test_matches_rule_all_true():
    email = make_email(
        sender="LinkedIn <jobalerts-noreply@linkedin.com>",
        subject="Data Scientist opening"
    )
    rule = {
        "match": "all",
        "conditions": [
            {"field": "from", "predicate": "contains", "value": "linkedin.com"},
            {"field": "subject", "predicate": "contains", "value": "data scientist"},
        ],
    }
    assert process_emails.matches_rule(email, rule) is True


def test_matches_rule_all_one_false():
    email = make_email(
        sender="LinkedIn <jobalerts-noreply@linkedin.com>",
        subject="Random newsletter"
    )
    rule = {
        "match": "all",
        "conditions": [
            {"field": "from", "predicate": "contains", "value": "linkedin.com"},
            {"field": "subject", "predicate": "contains", "value": "data scientist"},
        ],
    }
    assert process_emails.matches_rule(email, rule) is False


def test_matches_rule_any_true_if_one_matches():
    email = make_email(
        sender="random@example.com",
        subject="Flash sale ends now"
    )
    rule = {
        "match": "any",
        "conditions": [
            {"field": "from", "predicate": "contains", "value": "linkedin.com"},
            {"field": "subject", "predicate": "contains", "value": "flash sale"},
        ],
    }
    assert process_emails.matches_rule(email, rule) is True

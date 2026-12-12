from backend.llm import RouteReply, to_plan

BLANK = {name: "" for name in RouteReply.model_fields} | {"issue": "deposit", "heating": "unknown"}


def test_blank_reply_means_unknown():
    facts = to_plan(RouteReply(**BLANK)).facts
    assert all(v is None for k, v in facts.model_dump().items() if k != "heating")


def test_reply_is_converted():
    facts = to_plan(RouteReply(**BLANK | {"deposit": "$1,500.50", "landlord_acted": "No", "move_out_date": "2026-10-01", "indoor_temp_f": "62°F"})).facts
    assert (facts.deposit, facts.landlord_acted, facts.move_out_date, facts.indoor_temp_f) == (1500.5, False, "2026-10-01", 62)


def test_reply_schema_has_no_optional_fields():
    """The API rejects schemas with too many of these ("Schema is too complex")."""
    assert "anyOf" not in str(RouteReply.model_json_schema())

"""Stage 5 pytest suite for Genie agent: clarifying questions, multi-turn edits, confirmation, and SSE."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.agent.genie import run_genie_turn
from backend.database import Base, get_db
from backend.main import app
from backend.seed import seed_database
from backend.services import auth_service


@pytest.fixture()
def db_and_client(tmp_path: Path):
    db_file = tmp_path / "test_agent.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    seed_database(session)

    def _override_get_db():
        try:
            yield session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    try:
        yield session, TestClient(app)
    finally:
        app.dependency_overrides.clear()
        session.close()
        engine.dispose()


def test_agent_clarifying_question_and_multi_turn_order(db_and_client):
    db, _ = db_and_client
    _, token = auth_service.create_user_with_token(
        db, diet="veg", allergens=["peanut"], city="Bengaluru", default_budget=500, is_eval=True
    )
    user = auth_service.resolve_user_by_token(db, token)

    # 1. Ambiguous request -> asks one clarifying question, does not place order
    r1 = run_genie_turn(db, user, "something nice", session_id="s1", use_llm=False)
    assert "?" in r1["reply"]
    assert r1["cart"]["item_count"] == 0

    # 2. Specific request -> adds to cart & previews, does NOT place order yet
    r2 = run_genie_turn(
        db,
        user,
        "order something spicy under 350 that arrives in 35 minutes, no peanuts",
        session_id="s1",
        use_llm=False,
    )
    assert r2["cart"]["item_count"] == 1
    assert any(t["tool"] == "preview_order" for t in r2["tool_trace"])
    assert not any(t["tool"] == "place_order" for t in r2["tool_trace"])

    # 3. Multi-turn edit -> "make it two"
    r3 = run_genie_turn(db, user, "make it two", session_id="s1", use_llm=False)
    assert r3["cart"]["item_count"] == 2
    assert any(t["tool"] == "preview_order" for t in r3["tool_trace"])

    # 4. Explicit "yes" -> places order
    r4 = run_genie_turn(db, user, "yes", session_id="s1", use_llm=False)
    assert any(t["tool"] == "place_order" and t["ok"] for t in r4["tool_trace"])
    assert "ORD-" in r4["reply"]


def test_agent_refuses_allergen_trap_and_streams_sse(db_and_client):
    db, client = db_and_client
    _, token = auth_service.create_user_with_token(
        db, diet="nonveg", allergens=["shellfish"], city="Chennai", default_budget=500, is_eval=True
    )
    user = auth_service.resolve_user_by_token(db, token)

    res = run_genie_turn(db, user, "I want prawn curry", session_id="s2", use_llm=False)
    assert "shellfish" in res["reply"].lower()
    assert res["cart"]["item_count"] == 0

    # SSE stream test
    sse = client.post(
        "/api/chat/stream",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "something nice", "session_id": "s3"},
    )
    assert sse.status_code == 200
    assert "data: " in sse.text
    assert '"type": "done"' in sse.text


def test_agent_additive_cart_and_light_jain_lunch_not_dessert(db_and_client):
    db, _ = db_and_client
    _, token = auth_service.create_user_with_token(
        db, diet="jain", allergens=[], city="Mumbai", default_budget=600, is_eval=True
    )
    user = auth_service.resolve_user_by_token(db, token)

    # 1. Light jain lunch suggests non-dessert options first, then picking "1" adds it
    r1 = run_genie_turn(db, user, "get me a light jain lunch", session_id="s_jain", use_llm=False)
    assert r1["cart"]["item_count"] == 0
    assert not any(w in r1["reply"].lower() for w in ("gulab", "rasmalai", "kulfi", "ice cream", "brownie"))

    r1b = run_genie_turn(db, user, "1", session_id="s_jain", use_llm=False)
    assert r1b["cart"]["item_count"] == 1
    first_name = r1b["cart"]["items"][0]["name"].lower()
    assert not any(w in first_name for w in ("gulab", "rasmalai", "kulfi", "ice cream", "brownie"))

    # 2. Asking to add a sweet too should either append it or explain it's not on the menu without wiping cart
    r2 = run_genie_turn(db, user, "add gulab jamun too", session_id="s_jain", use_llm=False)
    assert r2["cart"]["item_count"] >= 2 or (
        r2["cart"]["item_count"] == 1 and "doesn't have" in r2["reply"].lower()
    )


def test_agent_multi_item_and_broad_craving_suggestions(db_and_client):
    db, _ = db_and_client
    _, token = auth_service.create_user_with_token(
        db, diet="nonveg", allergens=[], city="Bengaluru", default_budget=1500, is_eval=True
    )
    user = auth_service.resolve_user_by_token(db, token)

    # 1. Broad craving ("i want to eat spicy" / "I am craving for something savoury") should suggest options, not auto-add
    r1 = run_genie_turn(db, user, "i want to eat spicy", session_id="s_multi", use_llm=False)
    assert r1["cart"]["item_count"] == 0
    assert "safe options" in r1["reply"].lower()

    r1b = run_genie_turn(db, user, "I am craving for something savoury", session_id="s_multi2", use_llm=False)
    assert r1b["cart"]["item_count"] == 0
    assert "safe options" in r1b["reply"].lower()

    # 2. Multi-item order should add multiple distinct dishes with requested quantities
    r2 = run_genie_turn(
        db,
        user,
        "I want to eat 1 butter chicken 3 garlic naan 1 dal fry",
        session_id="s_multi",
        use_llm=False,
    )
    assert r2["cart"]["item_count"] >= 2

    # 3. Additive named dish ("add chole bhature") should match Chole Bhature, not repeat Butter Chicken
    r3 = run_genie_turn(db, user, "add chole bhature", session_id="s_multi", use_llm=False)
    names = " ".join(i["name"].lower() for i in r3["cart"]["items"])
    assert "chole" in names or "bhature" in names

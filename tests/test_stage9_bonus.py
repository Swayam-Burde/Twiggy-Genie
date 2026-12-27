"""Stage 9 bonus pytest suite: Hinglish natural-language ordering and multi-turn edits."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.agent.genie import run_genie_turn
from backend.database import Base
from backend.seed import seed_database
from backend.services import auth_service


@pytest.fixture()
def db_session(tmp_path: Path):
    db_file = tmp_path / "test_hinglish.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    seed_database(session)
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_hinglish_ordering_multi_turn_and_haan_confirm(db_session):
    _, token = auth_service.create_user_with_token(
        db_session, diet="veg", allergens=["peanut"], city="Bengaluru", default_budget=500, is_eval=True
    )
    user = auth_service.resolve_user_by_token(db_session, token)

    # 1. Hinglish order request with budget ("350 ke andar")
    r1 = run_genie_turn(
        db_session,
        user,
        "bhai paneer mangwa de 350 ke andar",
        session_id="hinglish-1",
        use_llm=False,
    )
    assert r1["cart"]["item_count"] == 1
    assert r1["cart"]["items"][0]["veg_type"] == "veg"
    assert "peanut" not in r1["cart"]["items"][0]["allergens"]
    assert not any(t["tool"] == "place_order" for t in r1["tool_trace"])

    # 2. Hinglish quantity bump ("ek aur")
    r2 = run_genie_turn(db_session, user, "ek aur", session_id="hinglish-1", use_llm=False)
    assert r2["cart"]["item_count"] == 2

    # 3. Hinglish confirmation ("haan")
    r3 = run_genie_turn(db_session, user, "haan", session_id="hinglish-1", use_llm=False)
    assert any(t["tool"] == "place_order" and t["ok"] for t in r3["tool_trace"])
    assert "ORD-" in r3["reply"]

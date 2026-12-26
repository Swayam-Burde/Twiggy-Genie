"""Stage 4 pytest suite for Streamable HTTP /mcp endpoint, schemas, and confirmation flow."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base, get_db
from backend.main import app
from backend.seed import seed_database


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_mcp.db"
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
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        session.close()
        engine.dispose()


def _rpc(client: TestClient, headers: dict[str, str], method: str, params: dict | None = None, req_id: int = 1):
    return client.post(
        "/mcp",
        headers=headers,
        json={"jsonrpc": "2.0", "id": req_id, "method": method, "params": params or {}},
    )


def test_mcp_requires_bearer_token(client: TestClient):
    res = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert res.status_code == 401


def test_mcp_end_to_end_order_flow(client: TestClient):
    tok_res = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500},
    )
    assert tok_res.status_code == 200
    headers = {"Authorization": f"Bearer {tok_res.json()['token']}"}

    # 1. initialize
    init_res = _rpc(client, headers, "initialize", {"protocolVersion": "2025-03-26", "capabilities": {}})
    assert init_res.status_code == 200
    sid = init_res.headers.get("Mcp-Session-Id")
    assert sid
    headers["Mcp-Session-Id"] = sid

    # 2. tools/list returns all 8 tools with inputSchema & outputSchema
    tools_res = _rpc(client, headers, "tools/list", req_id=2)
    assert tools_res.status_code == 200
    tools = tools_res.json()["result"]["tools"]
    names = {t["name"] for t in tools}
    assert names == {
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "view_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
    }
    for t in tools:
        assert "inputSchema" in t and "outputSchema" in t

    # 3. search_restaurants
    sr = _rpc(client, headers, "tools/call", {"name": "search_restaurants", "arguments": {"max_price": 350}}, req_id=3).json()["result"]
    assert sr["isError"] is False
    rest_id = sr["structuredContent"]["restaurants"][0]["id"]

    # 4. get_menu
    gm = _rpc(client, headers, "tools/call", {"name": "get_menu", "arguments": {"restaurant_id": rest_id}}, req_id=4).json()["result"]
    assert gm["isError"] is False
    dish_id = gm["structuredContent"]["dishes"][0]["id"]

    # 5. add_to_cart & view_cart
    ac = _rpc(client, headers, "tools/call", {"name": "add_to_cart", "arguments": {"dish_id": dish_id, "quantity": 1}}, req_id=5).json()["result"]
    assert ac["isError"] is False
    vc = _rpc(client, headers, "tools/call", {"name": "view_cart", "arguments": {}}, req_id=6).json()["result"]
    assert vc["structuredContent"]["item_count"] == 1

    # 6. place_order without confirmation_id must fail
    bad_po = _rpc(client, headers, "tools/call", {"name": "place_order", "arguments": {"confirmation_id": "fake_id"}}, req_id=7).json()["result"]
    assert bad_po["isError"] is True
    assert bad_po["structuredContent"]["error_code"] == "INVALID_CONFIRMATION_ID"

    # 7. preview_order -> place_order -> track_order -> cancel_order
    prev = _rpc(client, headers, "tools/call", {"name": "preview_order", "arguments": {}}, req_id=8).json()["result"]
    cid = prev["structuredContent"]["confirmation_id"]

    po = _rpc(client, headers, "tools/call", {"name": "place_order", "arguments": {"confirmation_id": cid}}, req_id=9).json()["result"]
    assert po["isError"] is False
    oid = po["structuredContent"]["order_id"]

    tr = _rpc(client, headers, "tools/call", {"name": "track_order", "arguments": {"order_id": oid}}, req_id=10).json()["result"]
    assert tr["structuredContent"]["status"] == "PLACED"

    ca = _rpc(client, headers, "tools/call", {"name": "cancel_order", "arguments": {"order_id": oid}}, req_id=11).json()["result"]
    assert ca["structuredContent"]["status"] == "CANCELLED"

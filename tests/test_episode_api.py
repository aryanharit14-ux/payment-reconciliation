from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from fastapi.testclient import TestClient
from app.episode_api import app

client = TestClient(app)


def test_retries_isolation_and_completion():
    def create():
        response = client.post("/episodes")
        assert response.status_code == 201
        assert set(response.json()) == {"episode_id", "task", "difference_convention", "max_steps"}
        return "/episodes/" + response.json()["episode_id"]

    first, second = create(), create()
    def step(index, action):
        return client.post(first + "/steps", json=dict(index=index, action=action))

    with ThreadPoolExecutor(2) as pool:
        a, b = pool.map(lambda _: step(0, {"type": "list"}), range(2))
    assert a.json() == b.json()
    refs = a.json()["observation"]["transactions"]
    assert len(client.get(first + "/trace").json()) == 1
    assert client.get(second + "/trace").json() == []
    inspect = {"type": "inspect", "transaction_ref": refs[0]}
    assert step(0, inspect).status_code == 409
    for index in range(1, 20):
        result = step(index, inspect)
        assert result.status_code == 200
        assert result.json()["done"] == (index == 19)
    assert step(20, inspect).status_code == 409
    assert client.get("/episodes/" + str(uuid4()) + "/trace").status_code == 404
    assert "/runs/" not in str(client.get("/openapi.json").json()["paths"])

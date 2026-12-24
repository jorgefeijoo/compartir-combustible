def test_api_root_responds_without_session(db, client) -> None:
    response = client.get("/api/v1/")

    assert response.status_code == 200
    assert response.json() == {"name": "compartir-combustible", "version": "v1"}

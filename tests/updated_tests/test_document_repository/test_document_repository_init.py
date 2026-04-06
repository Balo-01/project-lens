def test_init_wires_dependencies(repo, fake_session, embeddings_client):
    assert repo._session is fake_session
    assert repo._client.api_key == "fake-api-key"
    assert repo._client.embeddings is embeddings_client
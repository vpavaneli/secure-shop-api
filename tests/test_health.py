from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check_retorna_status_ok():
    response = client.get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_rota_sem_versao_nao_existe():
    response = client.get("/health")

    assert response.status_code == 404
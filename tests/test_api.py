from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient

from app.main import app

API_KEY = "week6-secret-key"
HEADERS = {"X-API-Key": API_KEY}


def mock_resources():
    model = MagicMock()
    client = MagicMock()
    client.collection_exists.return_value = True
    client.count.return_value.count = 5
    return model, client


def test_upload_document_success():
    with patch(
        "app.main.initialize_resources",
        side_effect=mock_resources
    ), patch(
        "app.main.ingest_document",
        return_value=3
    ):
        with TestClient(app) as client:
            response = client.post(
                "/documents",
                headers=HEADERS,
                files={
                    "file": (
                        "sample.txt",
                        b"This is test document content.",
                        "text/plain"
                    )
                }
            )

            assert response.status_code == 200
            assert response.json()["chunks"] == 3
            assert response.json()["source"] == "sample.txt"


def test_upload_unsupported_file():
    with patch(
        "app.main.initialize_resources",
        side_effect=mock_resources
    ):
        with TestClient(app) as client:
            response = client.post(
                "/documents",
                headers=HEADERS,
                files={
                    "file": (
                        "sample.csv",
                        b"unsupported content",
                        "text/csv"
                    )
                }
            )

            assert response.status_code == 415


def test_upload_empty_file():
    with patch(
        "app.main.initialize_resources",
        side_effect=mock_resources
    ):
        with TestClient(app) as client:
            response = client.post(
                "/documents",
                headers=HEADERS,
                files={
                    "file": (
                        "empty.txt",
                        b"",
                        "text/plain"
                    )
                }
            )

            assert response.status_code == 400


def test_delete_document_success():
    with patch(
        "app.main.initialize_resources",
        side_effect=mock_resources
    ), patch(
        "app.main.delete_document"
    ) as mock_delete:
        with TestClient(app) as client:
            response = client.delete(
                "/documents/sample.txt",
                headers=HEADERS
            )

            assert response.status_code == 200
            assert response.json()["deleted_chunks"] == 5
            mock_delete.assert_called_once()


def test_delete_missing_document():
    model = MagicMock()
    client_mock = MagicMock()
    client_mock.collection_exists.return_value = True
    client_mock.count.return_value.count = 0

    with patch(
        "app.main.initialize_resources",
        return_value=(model, client_mock)
    ):
        with TestClient(app) as client:
            response = client.delete(
                "/documents/missing.txt",
                headers=HEADERS
            )

            assert response.status_code == 404


def test_upload_storage_failure():
    with patch(
        "app.main.initialize_resources",
        side_effect=mock_resources
    ), patch(
        "app.main.ingest_document",
        side_effect=RuntimeError("Storage unavailable")
    ):
        with TestClient(app) as client:
            response = client.post(
                "/documents",
                headers=HEADERS,
                files={
                    "file": (
                        "sample.txt",
                        b"Test content",
                        "text/plain"
                    )
                }
            )

            assert response.status_code == 503
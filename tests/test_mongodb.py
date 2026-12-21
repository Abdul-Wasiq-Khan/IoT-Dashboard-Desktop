from app.cloud import mongodb_auth
from app.cloud.mongodb_client import MongoDBClient, describe_mongo_error, validate_mongo_uri
from pymongo.errors import ConfigurationError, OperationFailure, ServerSelectionTimeoutError


def test_validate_mongo_uri_rejects_atlas_api_key():
    ok, msg = validate_mongo_uri("abc123def456-not-a-uri")
    assert not ok
    assert "mongodb+srv://" in msg


def test_validate_mongo_uri_rejects_password_placeholder():
    ok, msg = validate_mongo_uri("mongodb+srv://user:<db_password>@cluster0.example.mongodb.net/")
    assert not ok
    assert "password" in msg.lower()


def test_validate_mongo_uri_accepts_valid_schemes():
    assert validate_mongo_uri("mongodb+srv://user:pass@cluster0.example.mongodb.net/")[0] is True
    assert validate_mongo_uri("mongodb://127.0.0.1:27017")[0] is True


def test_describe_mongo_errors():
    assert "configuration" in describe_mongo_error(ConfigurationError("bad dns")).lower()
    assert "authentication" in describe_mongo_error(OperationFailure("bad auth", code=8000)).lower()
    assert "timed out" in describe_mongo_error(ServerSelectionTimeoutError("timeout")).lower()


def test_client_test_connection_rejects_bad_uri_without_network():
    client = MongoDBClient()
    ok, msg, cols = client.test_connection("not-a-uri", "iot_dashboard")
    assert not ok
    assert cols == []
    assert "mongodb" in msg.lower()


def test_keyring_helpers_never_crash(monkeypatch):
    def boom(*_args, **_kwargs):
        raise OSError("Access denied")

    monkeypatch.setattr(mongodb_auth.keyring, "get_password", boom)
    monkeypatch.setattr(mongodb_auth.keyring, "set_password", boom)
    assert mongodb_auth.load_uri("default") is None
    assert mongodb_auth.save_uri("default", "mongodb://127.0.0.1:27017") is False

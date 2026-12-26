from app.services.audit import sanitize_audit_metadata


def test_audit_metadata_removes_sensitive_values_recursively():
    cleaned = sanitize_audit_metadata({
        "ip_address": "192.0.2.1",
        "password": "do-not-store",
        "details": {
            "access_token": "secret-token",
            "operation": "login",
            "nested": [{"api_key": "secret", "count": 2}],
        },
    })
    assert cleaned == {
        "ip_address": "192.0.2.1",
        "details": {
            "operation": "login",
            "nested": [{"count": 2}],
        },
    }


def test_audit_metadata_handles_empty_input():
    assert sanitize_audit_metadata(None) == {}
    assert sanitize_audit_metadata({}) == {}

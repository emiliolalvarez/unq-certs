from __future__ import annotations


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_list_templates(client):
    resp = client.get("/v1/templates")
    assert resp.status_code == 200
    data = resp.json()
    assert "academic-degree" in data["templates"]


def test_get_template(client):
    resp = client.get("/v1/templates/academic-degree")
    assert resp.status_code == 200
    data = resp.json()
    assert data["type"] == ["VerifiableCredential", "BlockcertsCredential"]
    # Template should still have placeholders visible
    assert "*|DATE|*" in data["issuanceDate"]


def test_get_template_not_found(client):
    resp = client.get("/v1/templates/nonexistent")
    assert resp.status_code == 404


def test_create_certificates_happy_path(client, sample_request_body):
    resp = client.post("/v1/certificates/unsigned", json=sample_request_body)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["certificates"]) == 1
    cert = data["certificates"][0]
    assert cert["id"].startswith("urn:uuid:")
    assert cert["filename"].endswith(".json")

    c = cert["certificate"]
    assert c["@context"][0] == "https://www.w3.org/2018/credentials/v1"
    assert c["type"] == ["VerifiableCredential", "BlockcertsCredential"]
    assert c["nonce"] == "sec:nonce"
    assert c["credentialSubject"]["name"] == "Juan Pérez"
    assert c["credentialSubject"]["alumniOf"] == {"id": "https://www.unq.edu.ar"}
    assert c["credentialSubject"]["finalGrade"] == "9.5"
    assert c["name"] == "Licenciado en Informática"
    assert c["display"]["contentMediaType"] == "text/html"
    # No leftover placeholders
    assert "*|" not in str(c)


def test_create_certificates_with_save(client, sample_request_body):
    resp = client.post(
        "/v1/certificates/unsigned?save=true", json=sample_request_body
    )
    assert resp.status_code == 200
    data = resp.json()
    cert = data["certificates"][0]
    assert cert["saved"] is True


def test_create_certificates_without_save(client, sample_request_body):
    resp = client.post("/v1/certificates/unsigned", json=sample_request_body)
    assert resp.status_code == 200
    data = resp.json()
    cert = data["certificates"][0]
    assert cert["saved"] is None


def test_create_certificates_template_not_found(client):
    resp = client.post(
        "/v1/certificates/unsigned",
        json={"template": "nonexistent", "recipients": [{"foo": "bar"}]},
    )
    assert resp.status_code == 422


def test_create_certificates_missing_fields(client):
    resp = client.post(
        "/v1/certificates/unsigned",
        json={
            "template": {
                "credentialSubject": {
                    "name": "*|RECIPIENT_NAME|*",
                    "educationalCredentialAwarded": "*|DEGREE_NAME|*",
                }
            },
            "recipients": [{"recipient_name": "Test"}],
        },
    )
    assert resp.status_code == 400
    assert "missing" in resp.json()["detail"]["message"].lower()


def test_create_certificates_empty_recipients(client):
    resp = client.post(
        "/v1/certificates/unsigned",
        json={"template": {"name": "*|RECIPIENT_NAME|*"}, "recipients": []},
    )
    assert resp.status_code == 422


def test_create_certificates_multiple_recipients(client):
    body = {
        "template": {
            "@context": ["https://www.w3.org/2018/credentials/v1"],
            "type": ["VerifiableCredential", "BlockcertsCredential"],
            "issuer": "did:web:example.com",
            "issuanceDate": "*|DATE|*",
            "id": "urn:uuid:*|CERTUID|*",
            "credentialSubject": {
                "id": "ecdsa-koblitz-pubkey:*|PUBKEY|*",
                "name": "*|RECIPIENT_NAME|*",
                "alumniOf": {"id": "*|ALUMNI_OF|*"},
                "finalGrade": "*|FINAL_GRADE|*",
                "educationalCredentialAwarded": "*|DEGREE_NAME|*",
            },
            "display": {
                "contentMediaType": "text/html",
                "content": "*|DISPLAY_CONTENT|*",
            },
            "name": "*|DEGREE_NAME|*",
            "nonce": "sec:nonce",
        },
        "recipients": [
            {
                "recipient_name": "Juan Pérez",
                "pubkey": "key1",
                "identity": "juan@test.com",
                "final_grade": "9.5",
                "alumni_of": "https://www.unq.edu.ar",
                "degree_name": "Lic. Informática",
                "display_content": "<div>Juan</div>",
            },
            {
                "recipient_name": "María García",
                "pubkey": "key2",
                "identity": "maria@test.com",
                "final_grade": "8.7",
                "alumni_of": "https://www.unq.edu.ar",
                "degree_name": "Lic. Informática",
                "display_content": "<div>María</div>",
            },
        ],
    }
    resp = client.post("/v1/certificates/unsigned", json=body)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["certificates"]) == 2
    assert data["certificates"][0]["id"] != data["certificates"][1]["id"]


def test_schema_validation_present(client, sample_request_body):
    resp = client.post("/v1/certificates/unsigned", json=sample_request_body)
    assert resp.status_code == 200
    data = resp.json()
    cert = data["certificates"][0]
    assert cert["validation"]["schema_valid"] is True
    assert cert["validation"]["schema_version"] == "blockcerts-v3"

from __future__ import annotations

import io

import pytest
from httpx import AsyncClient

from tests.factories import make_contractor_data


async def _create_contractor(client: AsyncClient) -> str:
    resp = await client.post("/api/v1/contractors", json=make_contractor_data())
    return resp.json()["id"]


def _make_pdf_bytes() -> bytes:
    """Create a minimal valid PDF."""
    return (
        b"%PDF-1.0\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj "
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj "
        b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R>>endobj\n"
        b"xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n"
        b"0000000058 00000 n \n0000000115 00000 n \n"
        b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n190\n%%EOF"
    )


@pytest.mark.asyncio
async def test_upload_document(client: AsyncClient):
    cid = await _create_contractor(client)

    files = {"file": ("test.pdf", io.BytesIO(_make_pdf_bytes()), "application/pdf")}
    data = {"title": "Cedula de Juan", "document_type": "cedula"}
    resp = await client.post(f"/api/v1/contractors/{cid}/documents", files=files, data=data)
    assert resp.status_code == 201
    body = resp.json()
    assert body["document"]["title"] == "Cedula de Juan"
    assert body["document"]["document_type"] == "cedula"
    assert body["version"]["version_number"] == 1
    assert body["version"]["mime_type"] == "application/pdf"


@pytest.mark.asyncio
async def test_upload_duplicate_file(client: AsyncClient):
    cid = await _create_contractor(client)

    pdf_bytes = _make_pdf_bytes()
    files1 = {"file": ("test1.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
    data1 = {"title": "Cedula 1", "document_type": "cedula"}
    resp1 = await client.post(f"/api/v1/contractors/{cid}/documents", files=files1, data=data1)
    assert resp1.status_code == 201

    files2 = {"file": ("test2.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
    data2 = {"title": "Cedula 2", "document_type": "cedula"}
    resp2 = await client.post(f"/api/v1/contractors/{cid}/documents", files=files2, data=data2)
    assert resp2.status_code == 409


@pytest.mark.asyncio
async def test_list_documents(client: AsyncClient):
    cid = await _create_contractor(client)

    files = {"file": ("test.pdf", io.BytesIO(_make_pdf_bytes()), "application/pdf")}
    data = {"title": "Cedula", "document_type": "cedula"}
    await client.post(f"/api/v1/contractors/{cid}/documents", files=files, data=data)

    resp = await client.get(f"/api/v1/contractors/{cid}/documents")
    assert resp.status_code == 200
    assert resp.json()["total"] == 1


@pytest.mark.asyncio
async def test_get_document(client: AsyncClient):
    cid = await _create_contractor(client)

    files = {"file": ("test.pdf", io.BytesIO(_make_pdf_bytes()), "application/pdf")}
    data = {"title": "RUT", "document_type": "rut"}
    upload_resp = await client.post(
        f"/api/v1/contractors/{cid}/documents", files=files, data=data
    )
    doc_id = upload_resp.json()["document"]["id"]

    resp = await client.get(f"/api/v1/documents/{doc_id}")
    assert resp.status_code == 200
    assert resp.json()["title"] == "RUT"


@pytest.mark.asyncio
async def test_update_document(client: AsyncClient):
    cid = await _create_contractor(client)

    files = {"file": ("test.pdf", io.BytesIO(_make_pdf_bytes()), "application/pdf")}
    data = {"title": "Cedula", "document_type": "cedula"}
    upload_resp = await client.post(
        f"/api/v1/contractors/{cid}/documents", files=files, data=data
    )
    doc_id = upload_resp.json()["document"]["id"]

    resp = await client.patch(
        f"/api/v1/documents/{doc_id}", json={"title": "Cedula Actualizada"}
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "Cedula Actualizada"


@pytest.mark.asyncio
async def test_soft_delete_document(client: AsyncClient):
    cid = await _create_contractor(client)

    files = {"file": ("test.pdf", io.BytesIO(_make_pdf_bytes()), "application/pdf")}
    data = {"title": "Cedula", "document_type": "cedula"}
    upload_resp = await client.post(
        f"/api/v1/contractors/{cid}/documents", files=files, data=data
    )
    doc_id = upload_resp.json()["document"]["id"]

    resp = await client.delete(f"/api/v1/documents/{doc_id}")
    assert resp.status_code == 200

    get_resp = await client.get(f"/api/v1/documents/{doc_id}")
    assert get_resp.json()["is_active"] is False


@pytest.mark.asyncio
async def test_upload_new_version(client: AsyncClient):
    cid = await _create_contractor(client)

    files1 = {"file": ("v1.pdf", io.BytesIO(_make_pdf_bytes()), "application/pdf")}
    data1 = {"title": "Cedula", "document_type": "cedula"}
    upload_resp = await client.post(
        f"/api/v1/contractors/{cid}/documents", files=files1, data=data1
    )
    doc_id = upload_resp.json()["document"]["id"]

    # Upload v2 (different content)
    v2_bytes = _make_pdf_bytes() + b"\n% version 2"
    files2 = {"file": ("v2.pdf", io.BytesIO(v2_bytes), "application/pdf")}
    resp = await client.post(f"/api/v1/documents/{doc_id}/versions", files=files2)
    assert resp.status_code == 201
    assert resp.json()["version_number"] == 2

    # List versions
    versions_resp = await client.get(f"/api/v1/documents/{doc_id}/versions")
    assert len(versions_resp.json()) == 2


@pytest.mark.asyncio
async def test_document_auto_tags(client: AsyncClient):
    cid = await _create_contractor(client)

    files = {"file": ("test.pdf", io.BytesIO(_make_pdf_bytes()), "application/pdf")}
    data = {"title": "Cedula", "document_type": "cedula"}
    upload_resp = await client.post(
        f"/api/v1/contractors/{cid}/documents", files=files, data=data
    )
    doc_id = upload_resp.json()["document"]["id"]

    # Check auto-tags
    tags_resp = await client.get(f"/api/v1/documents/{doc_id}/tags")
    assert tags_resp.status_code == 200
    tag_names = [t["tag_name"] for t in tags_resp.json()]
    assert "identificacion" in tag_names
    assert "persona_natural" in tag_names


@pytest.mark.asyncio
async def test_add_remove_tag(client: AsyncClient):
    cid = await _create_contractor(client)

    files = {"file": ("test.pdf", io.BytesIO(_make_pdf_bytes()), "application/pdf")}
    data = {"title": "Cedula", "document_type": "cedula"}
    upload_resp = await client.post(
        f"/api/v1/contractors/{cid}/documents", files=files, data=data
    )
    doc_id = upload_resp.json()["document"]["id"]

    # Add custom tag
    tag_resp = await client.post(
        f"/api/v1/documents/{doc_id}/tags",
        json={"tag_name": "urgente", "tag_category": "status"},
    )
    assert tag_resp.status_code == 201
    tag_id = tag_resp.json()["id"]

    # Remove tag
    del_resp = await client.delete(f"/api/v1/documents/{doc_id}/tags/{tag_id}")
    assert del_resp.status_code == 200


@pytest.mark.asyncio
async def test_list_all_tags(client: AsyncClient):
    cid = await _create_contractor(client)

    files = {"file": ("test.pdf", io.BytesIO(_make_pdf_bytes()), "application/pdf")}
    data = {"title": "Cedula", "document_type": "cedula"}
    await client.post(f"/api/v1/contractors/{cid}/documents", files=files, data=data)

    resp = await client.get("/api/v1/tags")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1

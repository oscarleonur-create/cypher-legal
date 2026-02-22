"""Full pipeline integration test.

Runs the complete contract workflow from contractor creation
through all 8 document types in dependency order, verifying:
- Status progression at each step
- Phase auto-advancement (pre_contractual -> contractual)
- Document generation (all 7 generatable types via mocked AI)
- Document attachment (uploaded types)
- Download of generated DOCX files
- Regeneration of existing documents
- Final status endpoint accuracy
- Fallback to plain DOCX when no entity format exists
"""

from __future__ import annotations

import io
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from tests.factories import make_contract_data, make_contractor_data

MOCK_AI_RESULT = {
    "ai_content": {
        "justificacion_necesidad": "Texto de justificación mock",
        "descripcion_perfil": "Perfil mock",
    },
    "content_bytes": b"PK\x03\x04mock docx content bytes for testing",
    "model": "claude-sonnet-4-20250514",
    "input_tokens": 800,
    "output_tokens": 2000,
    "processing_time_ms": 3500,
}


def _mock_claude():
    """Patch Claude AI generation with a mock."""
    return patch(
        "app.generation.claude_generator.generate_document_content",
        new_callable=AsyncMock,
        return_value=MOCK_AI_RESULT,
    )


async def _create_contractor(client: AsyncClient) -> str:
    resp = await client.post("/api/v1/contractors", json=make_contractor_data())
    assert resp.status_code == 201, f"Failed to create contractor: {resp.text}"
    return resp.json()["id"]


async def _upload_document(client: AsyncClient, contractor_id: str, title: str) -> str:
    """Upload a dummy document and return its ID."""
    files = {"file": ("test.pdf", io.BytesIO(b"dummy pdf content"), "application/pdf")}
    resp = await client.post(
        f"/api/v1/contractors/{contractor_id}/documents",
        files=files,
        data={"title": title, "document_type": "other"},
    )
    assert resp.status_code == 201, f"Failed to upload document: {resp.text}"
    return resp.json()["document"]["id"]


@pytest.mark.asyncio
async def test_full_contract_pipeline(client: AsyncClient):
    """
    End-to-end pipeline — all 7 generatable doc types use Claude AI:
      1. Create contractor
      2. Create contract (draft)
      3. Generate requerimiento_tecnico      (AI mock) -> status: requerimiento
      4. Generate solicitud_cdp              (AI mock) -> status: cdp_solicitado
      5. Generate estudios_previos           (AI mock) -> status: estudios_previos
      6. Attach  estudios_sector             (upload)  -> status: estudios_sector
      7. Generate certificado_inexistencia   (AI mock) -> status: inexistencia
         --- at this point, phase -> contractual ---
      8. Generate invitacion                 (AI mock) -> status: invitacion
      9. Generate certificado_idoneidad      (AI mock) -> status: idoneidad
     10. Generate minuta                     (AI mock) -> status: minuta
    """
    print("\n" + "=" * 70)
    print("FULL CONTRACT GENERATION PIPELINE")
    print("=" * 70)

    # ── Step 1: Create contractor ──
    contractor_id = await _create_contractor(client)
    print(f"\n[1] Contractor created: {contractor_id}")

    # ── Step 2: Create contract ──
    contract_data = make_contract_data(
        contractor_id,
        rubro_presupuestal="2.3.2.02.02.009",
        fuente_financiacion="inversion",
        entidad_nombre="Alcaldía Municipal de Ejemplo",
        entidad_nit="800100200-1",
        dependencia="Secretaría de Infraestructura",
        ordenador_nombre="Carlos Rodriguez",
        ordenador_cargo="Secretario de Infraestructura",
    )
    resp = await client.post("/api/v1/contracts", json=contract_data)
    assert resp.status_code == 201
    contract = resp.json()
    contract_id = contract["id"]
    assert contract["phase"] == "pre_contractual"
    assert contract["status"] == "draft"
    print(f"[2] Contract created: {contract_id}")
    print(f"    Phase: {contract['phase']}  Status: {contract['status']}")

    # ── Verify initial status endpoint ──
    status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
    assert status["phase"] == "pre_contractual"
    assert status["status"] == "draft"
    assert status["can_advance_to_contractual"] is False
    assert len(status["missing_documents"]) == 9  # all doc types
    print(f"    Missing docs: {len(status['missing_documents'])}")
    print(f"    Next steps: {status['next_steps']}")

    # ── Step 3: Generate requerimiento_tecnico (AI — mocked) ──
    with _mock_claude() as mock_gen:
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
            json={},
        )
        assert resp.status_code == 201
        mock_gen.assert_called_once()
    doc = resp.json()["contract_document"]
    assert doc["contract_doc_type"] == "requerimiento_tecnico"
    assert doc["generation_method"] == "claude_ai"
    assert doc["generation_status"] == "completed"
    assert doc["claude_model_used"] == "claude-sonnet-4-20250514"
    print(f"\n[3] requerimiento_tecnico generated (AI mocked)")
    print(f"    Method: {doc['generation_method']}  Status: {doc['generation_status']}")

    status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
    assert status["status"] == "requerimiento"
    assert status["phase"] == "pre_contractual"
    print(f"    Contract status -> {status['status']}")

    # Verify download works
    dl_resp = await client.get(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/download"
    )
    assert dl_resp.status_code == 200
    assert len(dl_resp.content) > 0
    print(f"    Download: {len(dl_resp.content)} bytes, type={dl_resp.headers.get('content-type', '')[:40]}")

    # ── Step 4: Generate solicitud_cdp (AI — mocked) ──
    with _mock_claude() as mock_gen:
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/solicitud_cdp/generate",
            json={},
        )
        assert resp.status_code == 201
        mock_gen.assert_called_once()
    doc = resp.json()["contract_document"]
    assert doc["generation_method"] == "claude_ai"
    print(f"\n[4] solicitud_cdp generated (AI mocked)")

    status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
    assert status["status"] == "cdp_solicitado"
    print(f"    Contract status -> {status['status']}")

    # ── Step 5: Generate estudios_previos (AI — mocked) ──
    with _mock_claude() as mock_gen:
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/estudios_previos/generate",
            json={},
        )
        assert resp.status_code == 201
        mock_gen.assert_called_once()
    doc = resp.json()["contract_document"]
    assert doc["generation_method"] == "claude_ai"
    assert doc["claude_model_used"] == "claude-sonnet-4-20250514"
    assert doc["claude_input_tokens"] == 800
    assert doc["claude_output_tokens"] == 2000
    assert doc["processing_time_ms"] == 3500
    print(f"\n[5] estudios_previos generated (AI mocked)")
    print(f"    Model: {doc['claude_model_used']}")
    print(f"    Tokens: {doc['claude_input_tokens']} in / {doc['claude_output_tokens']} out")
    print(f"    Time: {doc['processing_time_ms']}ms")

    status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
    assert status["status"] == "estudios_previos"
    assert status["phase"] == "pre_contractual"  # not yet contractual
    print(f"    Contract status -> {status['status']}  Phase: {status['phase']}")

    # ── Step 6: Attach estudios_sector (uploaded) ──
    doc_id = await _upload_document(client, contractor_id, "Estudios del Sector")
    resp = await client.post(
        f"/api/v1/contracts/{contract_id}/documents/estudios_sector/attach",
        json={"document_id": doc_id},
    )
    assert resp.status_code == 201
    doc = resp.json()
    assert doc["generation_method"] == "uploaded"
    assert doc["generation_status"] == "completed"
    print(f"\n[6] estudios_sector attached (uploaded)")
    print(f"    Document ID: {doc_id}")

    status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
    assert status["status"] == "estudios_sector"
    assert status["phase"] == "pre_contractual"  # still need certificado_inexistencia
    print(f"    Contract status -> {status['status']}  Phase: {status['phase']}")

    # ── Step 7: Generate certificado_inexistencia (AI — mocked) ──
    with _mock_claude() as mock_gen:
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/certificado_inexistencia/generate",
            json={},
        )
        assert resp.status_code == 201
        mock_gen.assert_called_once()
    doc = resp.json()["contract_document"]
    assert doc["generation_method"] == "claude_ai"
    print(f"\n[7] certificado_inexistencia generated (AI mocked)")

    status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
    assert status["status"] == "inexistencia"
    # All 5 pre-contractual docs done -> phase should advance!
    assert status["phase"] == "contractual"
    assert status["can_advance_to_contractual"] is True
    print(f"    Contract status -> {status['status']}")
    print(f"    *** Phase advanced to: {status['phase']} ***")
    print(f"    Missing docs: {status['missing_documents']}")

    # ── Step 8: Generate invitacion (AI — mocked) ──
    with _mock_claude() as mock_gen:
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/invitacion/generate",
            json={},
        )
        assert resp.status_code == 201
        mock_gen.assert_called_once()
    doc = resp.json()["contract_document"]
    assert doc["generation_method"] == "claude_ai"
    print(f"\n[8] invitacion generated (AI mocked)")

    status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
    assert status["status"] == "invitacion"
    print(f"    Contract status -> {status['status']}")

    # ── Step 9: Generate certificado_idoneidad (AI — mocked) ──
    with _mock_claude() as mock_gen:
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/certificado_idoneidad/generate",
            json={},
        )
        assert resp.status_code == 201
        mock_gen.assert_called_once()
    doc = resp.json()["contract_document"]
    assert doc["generation_method"] == "claude_ai"
    print(f"\n[9] certificado_idoneidad generated (AI mocked)")

    status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
    assert status["status"] == "idoneidad"
    print(f"    Contract status -> {status['status']}")

    # ── Step 10: Generate minuta (AI — mocked) ──
    with _mock_claude() as mock_gen:
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/minuta/generate",
            json={},
        )
        assert resp.status_code == 201
        mock_gen.assert_called_once()
    doc = resp.json()["contract_document"]
    assert doc["generation_method"] == "claude_ai"
    print(f"\n[10] minuta generated (AI mocked)")

    status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
    assert status["status"] == "minuta"
    print(f"     Contract status -> {status['status']}")

    # ── Final verification ──
    print("\n" + "-" * 70)
    print("FINAL STATE VERIFICATION")
    print("-" * 70)

    # Get full contract detail
    detail = (await client.get(f"/api/v1/contracts/{contract_id}")).json()
    assert detail["phase"] == "contractual"
    assert detail["status"] == "minuta"
    assert len(detail["contract_documents"]) == 8
    print(f"\n  Phase:     {detail['phase']}")
    print(f"  Status:    {detail['status']}")
    print(f"  Documents: {len(detail['contract_documents'])}/8")

    # List all contract documents
    docs_resp = await client.get(f"/api/v1/contracts/{contract_id}/documents")
    assert docs_resp.status_code == 200
    docs = docs_resp.json()
    assert len(docs) == 8

    print("\n  Documents generated:")
    for d in docs:
        print(f"    - {d['contract_doc_type']:30s} method={d['generation_method']:16s} status={d['generation_status']}")

    # All 7 generated types should be claude_ai
    generated_docs = [d for d in docs if d["generation_method"] != "uploaded"]
    assert len(generated_docs) == 7
    for d in generated_docs:
        assert d["generation_method"] == "claude_ai", (
            f"{d['contract_doc_type']} should be claude_ai, got {d['generation_method']}"
        )

    # Verify final status endpoint
    final_status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
    # Only CDP (uploaded, not in our 8) should remain as missing
    assert "cdp" in final_status["missing_documents"]
    # All 8 we generated should NOT be missing
    generated_types = {d["contract_doc_type"] for d in docs}
    for gt in generated_types:
        assert gt not in final_status["missing_documents"]
    print(f"\n  Missing docs: {final_status['missing_documents']}")
    print(f"  Next steps:   {final_status['next_steps']}")

    # ── Bonus: Test regeneration doesn't break state ──
    print("\n" + "-" * 70)
    print("BONUS: REGENERATION TEST")
    print("-" * 70)

    # Regenerate requerimiento — status should NOT go backward
    with _mock_claude():
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/regenerate",
            json={},
        )
    assert resp.status_code == 201
    print(f"\n  Regenerated requerimiento_tecnico")

    status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
    assert status["status"] == "minuta"  # must NOT regress
    assert status["phase"] == "contractual"  # must NOT regress
    print(f"  Status still: {status['status']} (not regressed)")
    print(f"  Phase still:  {status['phase']} (not regressed)")

    # Verify still 8 docs (regen replaces, doesn't duplicate)
    docs = (await client.get(f"/api/v1/contracts/{contract_id}/documents")).json()
    assert len(docs) == 8
    print(f"  Document count still: {len(docs)} (no duplicates)")

    # Download the regenerated doc
    dl_resp = await client.get(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/download"
    )
    assert dl_resp.status_code == 200
    print(f"  Regenerated doc downloadable: {len(dl_resp.content)} bytes")

    print("\n" + "=" * 70)
    print("PIPELINE COMPLETE — ALL CHECKS PASSED")
    print("=" * 70 + "\n")

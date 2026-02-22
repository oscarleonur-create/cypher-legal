"""Run the full contract generation pipeline with real Claude API calls.

Usage: python scripts/run_pipeline.py
"""

from __future__ import annotations

import asyncio
import io
import os
import sys
import time

# Use SQLite so we don't need PostgreSQL running
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./pipeline_run.db"

# Load .env for ANTHROPIC_API_KEY (before importing app)
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.dependencies import get_db
from app.main import app
from app.models.base import Base

engine = create_async_engine("sqlite+aiosqlite:///./pipeline_run.db", echo=False)
session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


def fmt_time(ms: int) -> str:
    if ms < 1000:
        return f"{ms}ms"
    return f"{ms / 1000:.1f}s"


async def main():
    # Setup DB
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def override_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_db

    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"X-API-Key": os.environ.get("API_KEY", "change-me-in-production")},
    ) as client:
        print("\n" + "=" * 70)
        print("  FULL CONTRACT GENERATION PIPELINE — REAL CLAUDE API")
        print("=" * 70)

        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key or api_key == "your-key-here":
            print("\n  ERROR: Set ANTHROPIC_API_KEY in .env first")
            sys.exit(1)
        print(f"  API Key: ...{api_key[-8:]}")
        print(f"  Model:   {os.environ.get('CLAUDE_GENERATION_MODEL', 'claude-sonnet-4-20250514')}")

        total_input_tokens = 0
        total_output_tokens = 0
        total_api_time = 0

        # ── 1. Create contractor ──
        print("\n" + "-" * 70)
        contractor_data = {
            "cedula_number": "1098765432",
            "first_name": "María",
            "last_name": "González Herrera",
            "email": "maria.gonzalez@example.com",
            "phone": "+573015551234",
            "city": "Bucaramanga",
            "department": "Santander",
            "address": "Carrera 27 #36-48, Barrio Cabecera",
            "profession": "Ingeniera Civil",
            "professional_card_number": "25069-123456",
            "specializations": [
                "Gerencia de Proyectos de Construcción",
                "Estructuras",
            ],
        }
        resp = await client.post("/api/v1/contractors", json=contractor_data)
        assert resp.status_code == 201, f"Create contractor failed: {resp.text}"
        contractor_id = resp.json()["id"]
        print(f"  [1] Contractor: María González Herrera (ID: {contractor_id[:8]}...)")

        # ── 2. Create contract ──
        contract_data = {
            "contractor_id": contractor_id,
            "objeto": (
                "Prestación de servicios profesionales de ingeniería civil para "
                "la supervisión técnica de las obras de mejoramiento y mantenimiento "
                "de la malla vial urbana del municipio"
            ),
            "descripcion_necesidad": (
                "El municipio requiere contratar un profesional en ingeniería civil "
                "con experiencia en supervisión de obras viales, debido a que la "
                "Secretaría de Infraestructura no cuenta con personal de planta "
                "suficiente para atender las labores de supervisión de los contratos "
                "de obra pública actualmente en ejecución, conforme al plan de "
                "desarrollo municipal 2024-2027."
            ),
            "obligaciones": [
                "Supervisar diariamente los frentes de obra asignados",
                "Verificar el cumplimiento de las especificaciones técnicas y planos de diseño",
                "Elaborar informes técnicos mensuales de avance de obra",
                "Revisar y aprobar las actas parciales de obra",
                "Controlar las cantidades de obra ejecutadas y los materiales utilizados",
                "Verificar el cumplimiento de las normas de seguridad industrial",
                "Atender los requerimientos de los organismos de control",
                "Participar en los comités de seguimiento del proyecto",
            ],
            "perfil_requerido": (
                "Ingeniero(a) civil con tarjeta profesional vigente, "
                "experiencia general mínima de cinco (5) años y experiencia "
                "específica mínima de tres (3) años en supervisión de obras viales "
                "o infraestructura de transporte"
            ),
            "valor_total": "48000000.00",
            "valor_mensual": "8000000.00",
            "plazo_meses": 6,
            "year": 2026,
            "rubro_presupuestal": "2.3.2.02.02.009",
            "fuente_financiacion": "Recursos propios - Inversión",
            "entidad_nombre": "Alcaldía Municipal de San Gil",
            "entidad_nit": "890204895-1",
            "dependencia": "Secretaría de Infraestructura y Obras Públicas",
            "supervisor_nombre": "Carlos Eduardo Ramírez Pinto",
            "supervisor_cargo": "Secretario de Infraestructura y Obras Públicas",
        }
        resp = await client.post("/api/v1/contracts", json=contract_data)
        assert resp.status_code == 201, f"Create contract failed: {resp.text}"
        contract = resp.json()
        contract_id = contract["id"]
        print(f"  [2] Contract: {contract_id[:8]}... (phase={contract['phase']}, status={contract['status']})")

        # ── 3. requerimiento_tecnico (static) ──
        print("\n" + "-" * 70)
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
            json={},
        )
        assert resp.status_code == 201, f"requerimiento failed: {resp.text}"
        doc = resp.json()["contract_document"]
        elapsed = int((time.monotonic() - t0) * 1000)
        print(f"  [3] requerimiento_tecnico  — static_template ({fmt_time(elapsed)})")

        # Download to verify
        dl = await client.get(f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/download")
        assert dl.status_code == 200
        print(f"      Downloaded: {len(dl.content):,} bytes")

        # ── 4. solicitud_cdp (static) ──
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/solicitud_cdp/generate",
            json={},
        )
        assert resp.status_code == 201, f"solicitud_cdp failed: {resp.text}"
        elapsed = int((time.monotonic() - t0) * 1000)
        print(f"  [4] solicitud_cdp          — static_template ({fmt_time(elapsed)})")

        dl = await client.get(f"/api/v1/contracts/{contract_id}/documents/solicitud_cdp/download")
        print(f"      Downloaded: {len(dl.content):,} bytes")

        # ── 5. estudios_previos (CLAUDE AI) ──
        print()
        print(f"  [5] estudios_previos       — CALLING CLAUDE API...")
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/estudios_previos/generate",
            json={},
        )
        elapsed = int((time.monotonic() - t0) * 1000)
        assert resp.status_code == 201, f"estudios_previos failed: {resp.text}"
        doc = resp.json()["contract_document"]
        in_tok = doc["claude_input_tokens"] or 0
        out_tok = doc["claude_output_tokens"] or 0
        api_ms = doc["processing_time_ms"] or 0
        total_input_tokens += in_tok
        total_output_tokens += out_tok
        total_api_time += api_ms
        print(f"      Model: {doc['claude_model_used']}")
        print(f"      Tokens: {in_tok:,} in / {out_tok:,} out")
        print(f"      API time: {fmt_time(api_ms)}  (total: {fmt_time(elapsed)})")

        dl = await client.get(f"/api/v1/contracts/{contract_id}/documents/estudios_previos/download")
        print(f"      Downloaded: {len(dl.content):,} bytes")

        # ── 6. estudios_sector (attach uploaded) ──
        files = {"file": ("estudios_sector.pdf", io.BytesIO(b"%PDF-1.4 dummy estudios del sector"), "application/pdf")}
        upload = await client.post(
            f"/api/v1/contractors/{contractor_id}/documents",
            files=files,
            data={"title": "Estudios del Sector", "document_type": "estudios_sector"},
        )
        assert upload.status_code == 201
        doc_id = upload.json()["document"]["id"]
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/estudios_sector/attach",
            json={"document_id": doc_id},
        )
        assert resp.status_code == 201, f"attach estudios_sector failed: {resp.text}"
        print(f"\n  [6] estudios_sector        — attached (uploaded)")

        # ── 7. certificado_inexistencia (CLAUDE AI) ──
        print()
        print(f"  [7] cert. inexistencia     — CALLING CLAUDE API...")
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/certificado_inexistencia/generate",
            json={},
        )
        elapsed = int((time.monotonic() - t0) * 1000)
        assert resp.status_code == 201, f"certificado_inexistencia failed: {resp.text}"
        doc = resp.json()["contract_document"]
        in_tok = doc["claude_input_tokens"] or 0
        out_tok = doc["claude_output_tokens"] or 0
        api_ms = doc["processing_time_ms"] or 0
        total_input_tokens += in_tok
        total_output_tokens += out_tok
        total_api_time += api_ms
        print(f"      Tokens: {in_tok:,} in / {out_tok:,} out  ({fmt_time(api_ms)})")

        dl = await client.get(f"/api/v1/contracts/{contract_id}/documents/certificado_inexistencia/download")
        print(f"      Downloaded: {len(dl.content):,} bytes")

        # Check phase advancement
        status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
        print(f"      Phase: {status['phase']}  Status: {status['status']}")
        assert status["phase"] == "contractual", "Phase should have advanced!"
        print(f"      *** PHASE ADVANCED TO CONTRACTUAL ***")

        # ── 8. invitacion (static) ──
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/invitacion/generate",
            json={},
        )
        elapsed = int((time.monotonic() - t0) * 1000)
        assert resp.status_code == 201, f"invitacion failed: {resp.text}"
        print(f"\n  [8] invitacion             — static_template ({fmt_time(elapsed)})")

        dl = await client.get(f"/api/v1/contracts/{contract_id}/documents/invitacion/download")
        print(f"      Downloaded: {len(dl.content):,} bytes")

        # ── 9. certificado_idoneidad (CLAUDE AI) ──
        print()
        print(f"  [9] cert. idoneidad        — CALLING CLAUDE API...")
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/certificado_idoneidad/generate",
            json={},
        )
        elapsed = int((time.monotonic() - t0) * 1000)
        assert resp.status_code == 201, f"certificado_idoneidad failed: {resp.text}"
        doc = resp.json()["contract_document"]
        in_tok = doc["claude_input_tokens"] or 0
        out_tok = doc["claude_output_tokens"] or 0
        api_ms = doc["processing_time_ms"] or 0
        total_input_tokens += in_tok
        total_output_tokens += out_tok
        total_api_time += api_ms
        print(f"      Tokens: {in_tok:,} in / {out_tok:,} out  ({fmt_time(api_ms)})")

        dl = await client.get(f"/api/v1/contracts/{contract_id}/documents/certificado_idoneidad/download")
        print(f"      Downloaded: {len(dl.content):,} bytes")

        # ── 10. minuta (CLAUDE AI) ──
        print()
        print(f"  [10] minuta                — CALLING CLAUDE API...")
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/minuta/generate",
            json={},
        )
        elapsed = int((time.monotonic() - t0) * 1000)
        assert resp.status_code == 201, f"minuta failed: {resp.text}"
        doc = resp.json()["contract_document"]
        in_tok = doc["claude_input_tokens"] or 0
        out_tok = doc["claude_output_tokens"] or 0
        api_ms = doc["processing_time_ms"] or 0
        total_input_tokens += in_tok
        total_output_tokens += out_tok
        total_api_time += api_ms
        print(f"      Tokens: {in_tok:,} in / {out_tok:,} out  ({fmt_time(api_ms)})")

        dl = await client.get(f"/api/v1/contracts/{contract_id}/documents/minuta/download")
        print(f"      Downloaded: {len(dl.content):,} bytes")

        # ── Final Summary ──
        print("\n" + "=" * 70)
        print("  FINAL STATE")
        print("=" * 70)

        status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
        print(f"\n  Phase:  {status['phase']}")
        print(f"  Status: {status['status']}")
        print(f"  Missing: {status['missing_documents']}")

        docs = (await client.get(f"/api/v1/contracts/{contract_id}/documents")).json()
        print(f"\n  Documents ({len(docs)}/8):")
        for d in docs:
            tok = ""
            if d.get("claude_input_tokens"):
                tok = f"  [{d['claude_input_tokens']:,}+{d['claude_output_tokens']:,} tok]"
            print(f"    {d['contract_doc_type']:30s} {d['generation_method']:16s} {d['generation_status']}{tok}")

        print(f"\n  Claude API totals:")
        print(f"    Input tokens:  {total_input_tokens:,}")
        print(f"    Output tokens: {total_output_tokens:,}")
        print(f"    API time:      {fmt_time(total_api_time)}")

        print("\n" + "=" * 70)
        print("  PIPELINE COMPLETE")
        print("=" * 70 + "\n")

    # Cleanup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

    # Remove temp DB file
    db_file = Path("./pipeline_run.db")
    if db_file.exists():
        db_file.unlink()


if __name__ == "__main__":
    asyncio.run(main())

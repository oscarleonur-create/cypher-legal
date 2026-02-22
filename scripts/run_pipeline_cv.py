"""Run the full contract generation pipeline using the Quintero CV reference.

Uploads the hoja de vida, creates work experiences, then generates all documents
so AI prompts can reference the contractor's dossier.

Usage: python scripts/run_pipeline_cv.py
"""

from __future__ import annotations

import asyncio
import io
import os
import sys
import time

# Use SQLite so we don't need PostgreSQL running
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./pipeline_run.db"

from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

import logging
logging.disable(logging.DEBUG)

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.dependencies import get_db
from app.main import app
from app.models.base import Base

engine = create_async_engine("sqlite+aiosqlite:///./pipeline_run.db", echo=False)
session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

CV_PDF_PATH = Path(__file__).parent.parent / "HV SEBASTIAN QUINTERO (1).pdf"


def fmt_time(ms: int) -> str:
    if ms < 1000:
        return f"{ms}ms"
    return f"{ms / 1000:.1f}s"


async def main():
    if not CV_PDF_PATH.exists():
        print(f"  ERROR: CV file not found: {CV_PDF_PATH}")
        sys.exit(1)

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
        print("  FULL PIPELINE — QUINTERO CV REFERENCE")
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

        # ── 1. Create contractor (from CV data) ──
        print("\n" + "-" * 70)
        contractor_data = {
            "cedula_number": "1098806004",
            "first_name": "Juan Sebastián",
            "last_name": "Quintero Pinzón",
            "email": "quinteropinzon1204@gmail.com",
            "phone": "3138620682",
            "city": "Bucaramanga",
            "department": "Santander",
            "address": "CR 29 51 07 ED ZARDOYA AP 502 BRR SOTOMAYOR, Bucaramanga",
            "profession": "Bachiller Académico",
            "specializations": [
                "Atención y Servicio al Cliente (SENA)",
                "Excel Intermedio (SENA)",
            ],
        }
        resp = await client.post("/api/v1/contractors", json=contractor_data)
        assert resp.status_code == 201, f"Create contractor failed: {resp.text}"
        contractor_id = resp.json()["id"]
        print(f"  [1] Contractor: Juan Sebastián Quintero Pinzón (ID: {contractor_id[:8]}...)")

        # ── 2. Upload hoja de vida PDF ──
        print(f"  [2] Uploading hoja de vida ({CV_PDF_PATH.stat().st_size // 1024}KB)...")
        with open(CV_PDF_PATH, "rb") as f:
            files = {"file": ("HV_QUINTERO.pdf", f, "application/pdf")}
            resp = await client.post(
                f"/api/v1/contractors/{contractor_id}/documents",
                files=files,
                data={"title": "Hoja de Vida Juan Sebastián Quintero", "document_type": "hoja_de_vida"},
            )
        assert resp.status_code == 201, f"Upload HV failed: {resp.text}"
        hv_doc_id = resp.json()["document"]["id"]
        print(f"      Document ID: {hv_doc_id[:8]}...")

        # ── 3. Create work experiences (from CV extraction) ──
        print("  [3] Creating work experiences from CV...")
        work_experiences = [
            {
                "entity_name": "Almacén y Ferretería El Vapor",
                "entity_nit": "5546603-3",
                "position_title": "Auxiliar Contable y Jefe de Cartera",
                "contract_object": "Gestión de cobranza, planificación de estrategias de mantenimiento de cartera de crédito, análisis de cartera vencida, auxiliar contable y de archivo",
                "start_date": "2017-01-01",
                "end_date": "2017-11-27",
                "duration_months": 11,
                "keywords": ["contable", "cartera", "archivo"],
            },
            {
                "entity_name": "TempoGold E.S.T. S.A.S.",
                "entity_nit": "900831878-1",
                "position_title": "Auxiliar de Temporada",
                "start_date": "2017-12-15",
                "end_date": "2017-12-24",
                "duration_months": 1,
                "keywords": ["temporal"],
            },
            {
                "entity_name": "TempoGold E.S.T. S.A.S.",
                "entity_nit": "900831878-1",
                "position_title": "Asesor Integral",
                "start_date": "2020-12-05",
                "end_date": "2020-12-24",
                "duration_months": 1,
                "keywords": ["asesor", "temporal"],
            },
            {
                "entity_name": "TeamWorking S.A.S. (Cámara de Comercio de Bucaramanga)",
                "entity_nit": "901002452-3",
                "position_title": "Auxiliar para Atención del Canal Virtual",
                "contract_object": "Funcionario en Misión para atención al canal virtual de la Cámara de Comercio de Bucaramanga",
                "contract_value": "1117172.00",
                "start_date": "2022-03-01",
                "end_date": "2022-03-31",
                "duration_months": 1,
                "keywords": ["atención", "canal virtual", "cámara de comercio"],
            },
            {
                "entity_name": "Cooperativa de Transportadores del Sur COTRASUR",
                "entity_nit": "890200219-3",
                "position_title": "Auxiliar Contable",
                "start_date": "2023-04-01",
                "end_date": "2023-06-30",
                "duration_months": 3,
                "keywords": ["contable", "cooperativa"],
            },
            {
                "entity_name": "Área Metropolitana de Bucaramanga",
                "entity_nit": "890210581-8",
                "entity_type": "public",
                "position_title": "Apoyo a la Gestión - Atención al Usuario",
                "contract_object": "Prestación de servicios de apoyo a la gestión para atención al usuario externo, recepción y radicación de correspondencia remitida al AMB",
                "contract_number": "000354 de 2024",
                "contract_value": "4400000.00",
                "start_date": "2024-05-27",
                "end_date": "2024-07-27",
                "duration_months": 2,
                "keywords": ["gestión", "atención al usuario", "correspondencia"],
            },
            {
                "entity_name": "Área Metropolitana de Bucaramanga",
                "entity_nit": "890210581-8",
                "entity_type": "public",
                "position_title": "Apoyo a la Gestión - Atención al Usuario",
                "contract_object": "Prestación de servicios de apoyo a la gestión para atención al usuario externo, recepción y radicación de correspondencia remitida al AMB",
                "contract_number": "000739 de 2024",
                "contract_value": "5353333.00",
                "start_date": "2024-10-16",
                "end_date": "2024-12-30",
                "duration_months": 3,
                "keywords": ["gestión", "atención al usuario", "correspondencia"],
            },
            {
                "entity_name": "Área Metropolitana de Bucaramanga",
                "entity_nit": "890210581-8",
                "entity_type": "public",
                "position_title": "Apoyo a la Gestión - Atención al Usuario",
                "contract_object": "Prestación de servicios de apoyo a la gestión para atención al usuario externo, recepción y radicación de correspondencia remitida al AMB",
                "contract_number": "000013 de 2025",
                "contract_value": "10000000.00",
                "start_date": "2025-01-23",
                "end_date": "2025-05-23",
                "duration_months": 4,
                "keywords": ["gestión", "atención al usuario"],
            },
            {
                "entity_name": "Área Metropolitana de Bucaramanga",
                "entity_nit": "890210581-8",
                "entity_type": "public",
                "position_title": "Apoyo a la Gestión - Atención al Usuario",
                "contract_object": "Prestación de servicios de apoyo a la gestión para atención al usuario externo, recepción y radicación de correspondencia remitida al AMB",
                "contract_number": "000401 de 2025",
                "contract_value": "7500000.00",
                "start_date": "2025-06-12",
                "end_date": "2025-09-12",
                "duration_months": 3,
                "keywords": ["gestión", "atención al usuario"],
            },
            {
                "entity_name": "Área Metropolitana de Bucaramanga",
                "entity_nit": "890210581-8",
                "entity_type": "public",
                "position_title": "Apoyo a la Gestión - Catastro",
                "contract_object": "Prestación de servicios de apoyo a la gestión para apoyar las actividades de Catastro del AMB",
                "contract_number": "000748 de 2025",
                "contract_value": "9000000.00",
                "start_date": "2025-09-24",
                "end_date": "2025-12-24",
                "duration_months": 3,
                "keywords": ["gestión", "catastro"],
            },
        ]
        for we in work_experiences:
            resp = await client.post(
                f"/api/v1/contractors/{contractor_id}/experiences",
                json=we,
            )
            assert resp.status_code == 201, f"Create WE failed: {resp.text}"
        print(f"      Created {len(work_experiences)} work experiences")

        # ── 4. Create contract (tailored to this contractor's profile) ──
        contract_data = {
            "contractor_id": contractor_id,
            "objeto": (
                "Prestación de servicios de apoyo a la gestión para atención "
                "al usuario externo, recepción y radicación de correspondencia "
                "remitida al Área Metropolitana de Bucaramanga"
            ),
            "descripcion_necesidad": (
                "El Área Metropolitana de Bucaramanga requiere contratar una persona "
                "de apoyo a la gestión para la atención al usuario externo, recepción "
                "y radicación de correspondencia, debido a que la Secretaría General "
                "no cuenta con personal de planta suficiente para atender la demanda "
                "de servicios al ciudadano y la gestión documental institucional."
            ),
            "obligaciones": [
                "Apoyar el proceso de control y gestión de la correspondencia institucional recibida",
                "Atender y direccionar a los diferentes usuarios que visitan las instalaciones del AMB",
                "Apoyar las actividades de gestión documental requeridas por la Secretaría General",
                "Apoyar en la creación de documentos en la plataforma BPM.Gov según la clasificación documental",
                "Brindar soporte administrativo en los procesos de atención al usuario",
                "Apoyar en la formulación o ejecución de proyectos, planes y estrategias de la Secretaría General",
            ],
            "perfil_requerido": (
                "Bachiller académico con experiencia mínima de seis (6) meses en "
                "actividades de apoyo administrativo, atención al usuario o gestión documental"
            ),
            "valor_total": "7500000.00",
            "valor_mensual": "2500000.00",
            "plazo_meses": 3,
            "year": 2026,
            "rubro_presupuestal": "2.1.2.02.02.008",
            "fuente_financiacion": "Recursos propios - Funcionamiento",
            "entidad_nombre": "Área Metropolitana de Bucaramanga",
            "entidad_nit": "890210581-8",
            "dependencia": "Secretaría General",
            "supervisor_nombre": "Gerson Vega Vargas",
            "supervisor_cargo": "Secretario General",
        }
        resp = await client.post("/api/v1/contracts", json=contract_data)
        assert resp.status_code == 201, f"Create contract failed: {resp.text}"
        contract = resp.json()
        contract_id = contract["id"]
        print(f"\n  [4] Contract: {contract_id[:8]}... (phase={contract['phase']}, status={contract['status']})")

        # ── 5. requerimiento_tecnico (static) ──
        print("\n" + "-" * 70)
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
            json={},
        )
        assert resp.status_code == 201, f"requerimiento failed: {resp.text}"
        elapsed = int((time.monotonic() - t0) * 1000)
        print(f"  [5] requerimiento_tecnico  — static_template ({fmt_time(elapsed)})")

        # ── 6. solicitud_cdp (static) ──
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/solicitud_cdp/generate",
            json={},
        )
        assert resp.status_code == 201, f"solicitud_cdp failed: {resp.text}"
        elapsed = int((time.monotonic() - t0) * 1000)
        print(f"  [6] solicitud_cdp          — static_template ({fmt_time(elapsed)})")

        # ── 7. estudios_previos (CLAUDE AI) ──
        print()
        print(f"  [7] estudios_previos       — CALLING CLAUDE API...")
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

        # ── 8. estudios_sector (attach dummy) ──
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
        print(f"\n  [8] estudios_sector        — attached (uploaded)")

        # ── 9. certificado_inexistencia (CLAUDE AI) ──
        print()
        print(f"  [9] cert. inexistencia     — CALLING CLAUDE API...")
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

        # Check phase advancement
        status = (await client.get(f"/api/v1/contracts/{contract_id}/status")).json()
        print(f"      Phase: {status['phase']}  Status: {status['status']}")

        # ── 10. invitacion (static) ──
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/invitacion/generate",
            json={},
        )
        elapsed = int((time.monotonic() - t0) * 1000)
        assert resp.status_code == 201, f"invitacion failed: {resp.text}"
        print(f"\n  [10] invitacion            — static_template ({fmt_time(elapsed)})")

        # ── 11. certificado_idoneidad (CLAUDE AI) — KEY TEST ──
        print()
        print(f"  [11] cert. idoneidad       — CALLING CLAUDE API (KEY TEST)...")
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

        # ── 12. minuta (CLAUDE AI) ──
        print()
        print(f"  [12] minuta                — CALLING CLAUDE API...")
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

    db_file = Path("./pipeline_run.db")
    if db_file.exists():
        db_file.unlink()


if __name__ == "__main__":
    asyncio.run(main())

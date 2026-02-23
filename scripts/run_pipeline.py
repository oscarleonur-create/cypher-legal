"""Run the full contract generation pipeline with real Claude API calls.

Uses Floridablanca entity-specific format templates for all 7 doc types.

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

# Path to the CV PDF
CV_PATH = Path(__file__).parent.parent / "cv.pdf"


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
        print("  FULL CONTRACT GENERATION PIPELINE")
        print("  Área Metropolitana de Bucaramanga — Floridablanca format")
        print("  All 7 doc types via Claude AI + entity format templates")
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

        # ── 1. Create contractor (from CV: Juan Sebastian Duarte Suarez) ──
        print("\n" + "-" * 70)
        contractor_data = {
            "cedula_number": "1095822775",
            "first_name": "Juan Sebastian",
            "last_name": "Duarte Suarez",
            "email": "jsebastian.arq17@gmail.com",
            "phone": "3176352496",
            "city": "Bucaramanga",
            "department": "Santander",
            "address": "Calle 46 1 15 Este Ed Guzmania Apto 1304",
            "profession": "Arquitecto",
            "professional_card_number": "A3012019-1095822775",
            "specializations": [],
        }
        resp = await client.post("/api/v1/contractors", json=contractor_data)
        assert resp.status_code == 201, f"Create contractor failed: {resp.text}"
        contractor_id = resp.json()["id"]
        print(f"  [1] Contractor: Juan Sebastian Duarte Suarez (ID: {contractor_id[:8]}...)")

        # ── 1b. Upload CV and extract (hoja_de_vida) ──
        if CV_PATH.exists():
            cv_bytes = CV_PATH.read_bytes()
            files = {"file": ("cv.pdf", io.BytesIO(cv_bytes), "application/pdf")}
            upload = await client.post(
                f"/api/v1/contractors/{contractor_id}/documents",
                files=files,
                data={"title": "Hoja de Vida - Juan Sebastian Duarte Suarez", "document_type": "hoja_de_vida"},
            )
            assert upload.status_code == 201, f"CV upload failed: {upload.text}"
            hv_doc_id = upload.json()["document"]["id"]
            print(f"      CV uploaded: {len(cv_bytes):,} bytes")

            # Trigger extraction → auto-populates contractor profile + work experiences
            print(f"      Extracting CV (CLAUDE API)...")
            t0 = time.monotonic()
            resp = await client.post(f"/api/v1/documents/{hv_doc_id}/extract")
            elapsed = int((time.monotonic() - t0) * 1000)
            assert resp.status_code in (200, 201), f"CV extraction failed: {resp.text}"
            ext = resp.json()
            ext_in = ext.get("claude_input_tokens", 0) or 0
            ext_out = ext.get("claude_output_tokens", 0) or 0
            ext_ms = ext.get("processing_time_ms", 0) or 0
            total_input_tokens += ext_in
            total_output_tokens += ext_out
            total_api_time += ext_ms
            print(f"      Extraction done ({fmt_time(elapsed)}): {ext_in:,} in / {ext_out:,} out")

            # Verify auto-populated data
            we_resp = await client.get(f"/api/v1/contractors/{contractor_id}/experiences")
            assert we_resp.status_code == 200
            we_list = we_resp.json()
            print(f"      Auto-created work experiences: {len(we_list)}")
        else:
            print(f"      WARNING: CV not found at {CV_PATH}")

        # ── 2. Create contract (Área Metropolitana de Bucaramanga) ──
        contract_data = {
            "contractor_id": contractor_id,
            "objeto": (
                "PRESTACIÓN DE SERVICIOS PROFESIONALES PARA DESARROLLAR LAS ACTIVIDADES "
                "NECESARIAS DENTRO DEL MARCO DE LA GESTIÓN CATASTRAL DEL ÁREA METROPOLITANA "
                "DE BUCARAMANGA"
            ),
            "descripcion_necesidad": (
                "El desarrollo del proyecto \"Actualización de la información catastral con enfoque "
                "multipropósito en el municipio de Bucaramanga\" requiere la ejecución de diversas "
                "actividades de alta complejidad técnica, administrativa y operativa, orientadas a "
                "garantizar la correcta implementación de los procesos de actualización, conservación "
                "y difusión catastral, en estricto cumplimiento del marco normativo vigente y de los "
                "lineamientos del Instituto Geográfico Agustín Codazzi (IGAC).\n\n"
                "Con el fin de asegurar el cumplimiento eficiente y oportuno de las metas establecidas "
                "en el Plan Anual de Adquisiciones y en la programación del proyecto, se hace necesaria "
                "la contratación de un equipo interdisciplinario de profesionales, especialistas y "
                "personal con amplia experiencia, que reúna perfiles en las áreas administrativa, "
                "catastral, geodesia, ingeniería, topografía, sistemas de información geográfica (SIG) "
                "y afines, para liderar y ejecutar las actividades técnicas y de gestión requeridas.\n\n"
                "Estos perfiles profesionales son fundamentales para garantizar la calidad, precisión y "
                "sostenibilidad de los resultados del proyecto, asumiendo responsabilidades tales como:\n"
                "- Diseñar, coordinar y supervisar las acciones de actualización y conservación catastral\n"
                "- Analizar, validar y consolidar información alfanumérica, cartográfica y geoespacial\n"
                "- Liderar la gestión administrativa, documental y contractual del proyecto\n"
                "- Coordinar la atención a la ciudadanía y las actividades de socialización\n"
                "- Dirigir y apoyar técnicamente la recolección, levantamiento y sistematización de información\n"
                "- Elaborar informes técnicos, reportes y productos cartográficos y catastrales\n\n"
                "La participación de profesionales y especialistas con experiencia comprobada en materia "
                "catastral, geodésica, jurídica, administrativa y tecnológica permitirá fortalecer las "
                "capacidades técnicas y operativas de la Secretaría de Planeación, conforme a lo dispuesto "
                "en el artículo 24 de la Ley 1450 de 2011, la Resolución IGAC 1040 de 2023 y demás normas aplicables.\n\n"
                "En consecuencia, la contratación propuesta se fundamenta en la necesidad de contar con "
                "personal idóneo, altamente calificado y con experiencia certificada, que lidere y apoye "
                "las labores técnicas, administrativas y estratégicas del proyecto, contribuyendo directamente "
                "al logro de los objetivos específicos y metas de la vigencia 2025-2026."
            ),
            "obligaciones": [
                "Apoyar la revisión, estudio y trámite oportunamente de las mutaciones de oficina y campo, que le sean asignados, conforme a las normas y procedimientos catastrales (Resolución IGAC 1040 de 2023, resolución conjunta IGAC 1101 SNR 11344 de 2020 y/o las normas que las modifiquen o sustituyan), elaborando la respectiva Resolución y cumpliendo con los rendimientos establecidos y asignados por el supervisor.",
                "Apoyar la entidad en la práctica de las inspecciones catastrales requeridas para capturar en campo y oficina la información física, jurídica, y económica de los predios; igualmente diligenciar la correspondiente acta de visita y registro fotográfico del inmueble.",
                "Apoyar la institución proyectando y grabando las resoluciones resultantes del trámite de mutaciones asignadas.",
                "Apoyar la proyección y/o revisión de los aspectos técnicos en la respuesta a las peticiones, quejas, reclamos y solicitudes que sean presentadas por los usuarios y/o entes de control, autoridades judiciales, administrativas y/o demás interesados, conforme a las normas y procedimientos vigentes.",
                "Apoyo profesional en la realización del informe técnico y las visitas a terreno asignadas por parte del líder del proceso, anexando registro fotográfico y acta de visita, como soporte del trámite o la revisión realizada, de acuerdo al instructivo de reconocimiento.",
                "Apoyo institucional brindando atención al usuario por los diferentes canales de comunicación con el AMB, a fin de suministrar información general.",
                "Apoyar la entidad levantando las actas de acuerdo o colindancia cuando la norma lo exija, caso de ser requerido y que le sean asignadas por parte del líder de reconocimiento.",
                "Apoyar la institución determinando linderos y cabidas de predios en caso de ser requerido y que le sean asignados por parte del líder de procesos, según corresponda, con base en la Resolución IGAC 1040 de 2023, resolución conjunta IGAC 1101 SNR 11344 de 2020 y/o las normas que las modifiquen o sustituyan.",
                "Apoyar profesionalmente la entidad concertando con el supervisor las condiciones generales de ejecución de las actividades asignadas a su cargo, una vez suscrita el acta de inicio.",
                "Presentar las cuentas de cobro correspondientes al servicio prestado, junto con los documentos establecidos por el AMB para la presentación de cuentas, las evidencias que acrediten el cumplimiento de las obligaciones contractuales, y los soportes de pago de los aportes al Sistema de Seguridad Social Integral, dentro de los cinco (5) días hábiles siguientes al vencimiento de cada período de cobro.",
                "Apoyar las demás actividades relacionadas con el objeto contractual, asignadas por el supervisor.",
            ],
            "perfil_requerido": (
                "Persona natural, mayor de dieciocho (18) años, con Título profesional con estudios "
                "en educación informal en: reconocimiento predial en conservación y/o actualización "
                "catastral o temas catastrales o sistemas de información geográfica o en manejo de "
                "herramientas de dibujo asistido por computador (AUTOCAD - ARCGIS - QGIS - ARCHICAD), "
                "con experiencia Profesional específica: Mínimo 8 meses de experiencia relacionada en "
                "reconocimiento predial o en conservación y/o actualización catastral.\n\n"
                "Alternativa 1: Mínimo 8 semestres aprobados de carrera profesional, Técnico o tecnólogo "
                "con estudios en educación informal en: manejo de herramientas de dibujo asistido por "
                "computador (AUTOCAD - ARCGIS - QGIS - ARCHICAD). Experiencia específica: Mínimo 18 meses "
                "en reconocimiento predial catastral o Auxiliar catastral para oficina y terreno.\n\n"
                "Alternativa 2: Profesional en ingeniería civil, ambiental, arquitectura, geología, urbanismo. "
                "Experiencia específica: Mínimo 12 meses de experiencia relacionada en reconocimiento predial "
                "o en conservación y/o actualización catastral.\n\n"
                "Alternativa 3: Título de Bachiller con estudios en educación informal en: reconocimiento "
                "predial en conservación y/o actualización catastral dictado por el IGAC o el SENA y en "
                "manejo de herramientas de dibujo asistido por computador. Experiencia laboral: Mínimo 36 meses.\n\n"
                "Alternativa 4: Ingeniero catastral y geodesta o geógrafo o Ingeniero topógrafo. "
                "Experiencia profesional: Mínimo de 06 meses en entidades públicas y/o privadas.\n\n"
                "Alternativa 5: Profesional en ingeniería civil, ambiental, arquitectura, geología, urbanismo "
                "con estudios en educación informal en: manejo de herramientas de dibujo asistido por computador. "
                "Experiencia profesional: Mínimo 12 meses. Experiencia específica: Mínimo 06 meses en "
                "reconocimiento predial o en conservación y/o actualización catastral."
            ),
            "valor_total": "27000000.00",
            "valor_mensual": "4500000.00",
            "plazo_meses": 6,
            "year": 2026,
            "rubro_presupuestal": "2.3.5.02.008.01.04.0406.0406016",
            "fuente_financiacion": "Actualización Catastral con enfoque multipropósito para el Municipio de Bucaramanga",
            "entidad_nombre": "Área Metropolitana de Bucaramanga",
            "entidad_nit": "890.210.581-8",
            "dependencia": "Subdirección de Planeación e Infraestructura",
            "ordenador_nombre": "Alix Johanna Rojas Borja",
            "ordenador_cargo": "Directora General del Área Metropolitana de Bucaramanga",
        }
        resp = await client.post("/api/v1/contracts", json=contract_data)
        assert resp.status_code == 201, f"Create contract failed: {resp.text}"
        contract = resp.json()
        contract_id = contract["id"]
        print(f"  [2] Contract: {contract_id[:8]}... (phase={contract['phase']}, status={contract['status']})")
        print(f"      Entity: Área Metropolitana de Bucaramanga (format: floridablanca)")

        # ── 3. requerimiento_tecnico (Claude AI + format) ──
        print("\n" + "-" * 70)
        print(f"  [3] requerimiento_tecnico  — CALLING CLAUDE API...")
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
            json={},
        )
        elapsed = int((time.monotonic() - t0) * 1000)
        assert resp.status_code == 201, f"requerimiento failed: {resp.text}"
        doc = resp.json()["contract_document"]
        in_tok = doc["claude_input_tokens"] or 0
        out_tok = doc["claude_output_tokens"] or 0
        api_ms = doc["processing_time_ms"] or 0
        total_input_tokens += in_tok
        total_output_tokens += out_tok
        total_api_time += api_ms
        print(f"      Tokens: {in_tok:,} in / {out_tok:,} out  ({fmt_time(api_ms)})")

        dl = await client.get(f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/download")
        assert dl.status_code == 200
        print(f"      Downloaded: {len(dl.content):,} bytes")

        # ── 4. solicitud_cdp (Claude AI + format) ──
        print()
        print(f"  [4] solicitud_cdp          — CALLING CLAUDE API...")
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/solicitud_cdp/generate",
            json={},
        )
        elapsed = int((time.monotonic() - t0) * 1000)
        assert resp.status_code == 201, f"solicitud_cdp failed: {resp.text}"
        doc = resp.json()["contract_document"]
        in_tok = doc["claude_input_tokens"] or 0
        out_tok = doc["claude_output_tokens"] or 0
        api_ms = doc["processing_time_ms"] or 0
        total_input_tokens += in_tok
        total_output_tokens += out_tok
        total_api_time += api_ms
        print(f"      Tokens: {in_tok:,} in / {out_tok:,} out  ({fmt_time(api_ms)})")

        dl = await client.get(f"/api/v1/contracts/{contract_id}/documents/solicitud_cdp/download")
        print(f"      Downloaded: {len(dl.content):,} bytes")

        # ── 5. estudios_previos (Claude AI + format) ──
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
        print(f"      Tokens: {in_tok:,} in / {out_tok:,} out  ({fmt_time(api_ms)})")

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

        # ── 7. certificado_inexistencia (Claude AI + format) ──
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

        # ── 8. invitacion (Claude AI + format) ──
        print()
        print(f"  [8] invitacion             — CALLING CLAUDE API...")
        t0 = time.monotonic()
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/invitacion/generate",
            json={},
        )
        elapsed = int((time.monotonic() - t0) * 1000)
        assert resp.status_code == 201, f"invitacion failed: {resp.text}"
        doc = resp.json()["contract_document"]
        in_tok = doc["claude_input_tokens"] or 0
        out_tok = doc["claude_output_tokens"] or 0
        api_ms = doc["processing_time_ms"] or 0
        total_input_tokens += in_tok
        total_output_tokens += out_tok
        total_api_time += api_ms
        print(f"      Tokens: {in_tok:,} in / {out_tok:,} out  ({fmt_time(api_ms)})")

        dl = await client.get(f"/api/v1/contracts/{contract_id}/documents/invitacion/download")
        print(f"      Downloaded: {len(dl.content):,} bytes")

        # ── 9. certificado_idoneidad (Claude AI + format) ──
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

        # ── 10. minuta (Claude AI + format) ──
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

        # Copy generated docs to output directory for easy access
        output_dir = Path(__file__).parent.parent / "output" / "bucaramanga_amb"
        output_dir.mkdir(parents=True, exist_ok=True)
        doc_types = [
            "requerimiento_tecnico", "solicitud_cdp", "estudios_previos",
            "certificado_inexistencia", "invitacion", "certificado_idoneidad", "minuta",
        ]
        for dt in doc_types:
            dl = await client.get(f"/api/v1/contracts/{contract_id}/documents/{dt}/download")
            if dl.status_code == 200:
                out_path = output_dir / f"{dt}.docx"
                out_path.write_bytes(dl.content)
                print(f"    Saved: {out_path}")

        print("\n" + "=" * 70)
        print("  PIPELINE COMPLETE — ALL 7 DOCS VIA CLAUDE AI + FLORIDABLANCA FORMAT")
        print("  Output: output/bucaramanga_amb/")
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

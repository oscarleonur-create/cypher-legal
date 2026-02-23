from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import event_bus
from app.exceptions import ExtractionError
from app.models.document import Document, DocumentVersion
from app.parsing.claude_extractor import classify_document, extract_structured_data
from app.parsing.text_extractor import extract_text
from app.services import extraction_service
from app.services.storage_service import BaseStorageService

logger = logging.getLogger(__name__)


async def run_extraction_pipeline(
    db: AsyncSession,
    storage: BaseStorageService,
    document: Document,
    version: DocumentVersion,
) -> None:
    """Run the full extraction pipeline for a single document version.

    Steps:
    1. Read file and extract text (if not already extracted)
    2. Classify document type (if generic)
    3. Claude structured extraction
    4. Save extraction fields
    5. Build extraction index
    6. Auto-populate work experience (certificaciones + hoja de vida)
    7. Emit extraction_completed event
    """
    extraction = await extraction_service.create_extraction(
        db=db,
        document_id=document.id,
        document_version_id=version.id,
        extraction_type=document.document_type,
    )

    try:
        extraction.status = "processing"
        await db.flush()

        # Step 1: Get text
        text = version.extracted_text
        if not text:
            file_path = await storage.get_file_path(version.file_path)
            content = file_path.read_bytes()
            text, page_count = extract_text(content, version.mime_type)
            version.extracted_text = text
            if page_count:
                version.page_count = page_count
            await db.flush()

        if not text or not text.strip():
            raise ExtractionError("No text could be extracted from document")

        # Step 2: Classify if needed
        doc_type = document.document_type
        if doc_type == "other" or not doc_type:
            doc_type = await classify_document(text)
            document.document_type = doc_type
            extraction.extraction_type = doc_type
            await db.flush()

        # Step 3: Claude structured extraction
        result = await extract_structured_data(text, doc_type)

        # Step 4: Save extraction result
        extraction = await extraction_service.update_extraction_result(
            db=db,
            extraction=extraction,
            data=result["data"],
            model=result["model"],
            input_tokens=result["input_tokens"],
            output_tokens=result["output_tokens"],
            processing_time_ms=result["processing_time_ms"],
            raw_response=result["raw_response"],
        )

        # Step 5: Build index
        await extraction_service.build_extraction_index(
            db=db,
            extraction=extraction,
            document=document,
            data=result["data"],
            document_type=doc_type,
        )

        # Step 6: Auto-populate work experience
        await extraction_service.auto_populate_work_experience(
            db=db,
            document=document,
            data=result["data"],
            document_type=doc_type,
        )

        # Step 6b: Auto-populate contractor profile + work experiences from hoja de vida
        await extraction_service.auto_populate_from_hoja_de_vida(
            db=db,
            document=document,
            data=result["data"],
            document_type=doc_type,
        )

        await db.flush()

        # Step 7: Emit event
        event_bus.emit_background(
            "extraction.completed",
            document_id=str(document.id),
            extraction_id=str(extraction.id),
        )

        logger.info("Extraction completed for document %s (type: %s)", document.id, doc_type)

    except Exception as e:
        logger.exception("Extraction failed for document %s", document.id)
        await extraction_service.update_extraction_error(
            db=db, extraction=extraction, error_message=str(e)
        )
        raise

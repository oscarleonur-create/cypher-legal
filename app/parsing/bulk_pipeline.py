from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import event_bus
from app.models.document import Document, DocumentVersion, UploadBundle
from app.parsing.document_detector import detect_documents
from app.parsing.pdf_splitter import split_pdf_by_pages
from app.parsing.pipeline import run_extraction_pipeline
from app.parsing.text_extractor import extract_text_per_page
from app.schemas.document import DocumentCreate
from app.services import document_service
from app.services.storage_service import BaseStorageService, get_storage_service

logger = logging.getLogger(__name__)


async def initiate_bulk_upload(
    db: AsyncSession,
    storage: BaseStorageService,
    contractor_id: uuid.UUID,
    file_content: bytes,
    original_filename: str,
) -> uuid.UUID:
    """Create the upload bundle and return its ID immediately.

    The actual processing (detect → split → extract) is done in the background
    via ``process_bulk_upload_background``.
    """
    page_texts = extract_text_per_page(file_content)
    page_count = len(page_texts)

    bundle = await document_service.create_upload_bundle(
        db=db,
        storage=storage,
        contractor_id=contractor_id,
        file_content=file_content,
        original_filename=original_filename,
        page_count=page_count,
    )
    return bundle.id


async def process_bulk_upload_background(
    bundle_id: uuid.UUID,
    contractor_id: uuid.UUID,
    file_content: bytes,
    original_filename: str,
) -> None:
    """Background task: detect documents, split PDF, run extraction for each.

    Opens its own database session since the original request session is closed.
    """
    from app.database import async_session_factory

    storage = get_storage_service()

    async with async_session_factory() as db:
        try:
            bundle = await db.get(UploadBundle, bundle_id)
            if not bundle:
                logger.error("Bundle %s not found in background task", bundle_id)
                return

            page_texts = extract_text_per_page(file_content)

            # Step 1: Detect documents via Claude
            detection_result = await detect_documents(page_texts)

            bundle.documents_detected = len(detection_result.documents)
            bundle.detection_result = detection_result.model_dump()
            await db.flush()

            # Step 2: For each detected document, split + create + extract
            created_count = 0

            for detected in detection_result.documents:
                try:
                    # Split PDF
                    output_dir = storage.root / str(contractor_id)
                    split_bytes, split_filename = split_pdf_by_pages(
                        pdf_content=file_content,
                        start_page=detected.start_page,
                        end_page=detected.end_page,
                        output_dir=output_dir,
                    )

                    # Create document
                    data = DocumentCreate(
                        title=detected.title,
                        document_type=detected.document_type,
                        description=f"Extracted from bundle: {original_filename} "
                        f"(pages {detected.start_page}-{detected.end_page})",
                    )

                    result = await document_service.upload_document(
                        db=db,
                        storage=storage,
                        contractor_id=contractor_id,
                        data=data,
                        file_content=split_bytes,
                        original_filename=f"{detected.title}.pdf",
                        mime_type="application/pdf",
                        upload_note=f"From bulk upload: {original_filename}",
                        page_count=detected.end_page - detected.start_page + 1,
                    )

                    # Link to bundle
                    doc = await db.get(Document, result.document.id)
                    if doc:
                        doc.bundle_id = bundle.id
                        doc.bundle_page_start = detected.start_page
                        doc.bundle_page_end = detected.end_page
                        await db.flush()

                    # Run extraction pipeline
                    version = await db.get(DocumentVersion, result.version.id)
                    if doc and version:
                        try:
                            await run_extraction_pipeline(db, storage, doc, version)
                        except Exception:
                            logger.exception(
                                "Extraction failed for split document %s", doc.id
                            )

                    created_count += 1

                except Exception:
                    logger.exception(
                        "Failed to process detected document: %s", detected.title
                    )
                    continue

            # Update bundle status
            bundle.status = "completed"
            await db.commit()

            # Emit event
            event_bus.emit_background(
                "bundle.processed",
                bundle_id=str(bundle.id),
                documents_created=created_count,
            )

            logger.info(
                "Bulk upload completed for bundle %s: %d documents created",
                bundle_id,
                created_count,
            )

        except Exception:
            logger.exception("Bulk upload failed for bundle %s", bundle_id)
            try:
                bundle.status = "failed"
                await db.commit()
            except Exception:
                logger.exception("Failed to mark bundle %s as failed", bundle_id)

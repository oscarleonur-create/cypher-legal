from __future__ import annotations

import math
import uuid

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ConflictError, NotFoundError
from app.models.contractor import Contractor, RecurringDeclaration, WorkExperience
from app.schemas.common import PaginatedResponse
from app.schemas.contractor import (
    ContractorCreate,
    ContractorListResponse,
    ContractorResponse,
    ContractorUpdate,
    RecurringDeclarationCreate,
    RecurringDeclarationResponse,
    RecurringDeclarationUpdate,
    WorkExperienceCreate,
    WorkExperienceResponse,
    WorkExperienceUpdate,
)


# --- Contractor ---


async def create_contractor(db: AsyncSession, data: ContractorCreate) -> ContractorResponse:
    # Check uniqueness
    existing = await db.execute(
        select(Contractor).where(
            or_(
                Contractor.cedula_number == data.cedula_number,
                Contractor.email == data.email,
            )
        )
    )
    if existing.scalar_one_or_none():
        raise ConflictError("Contractor with this cedula or email already exists")

    contractor = Contractor(**data.model_dump())
    db.add(contractor)
    await db.flush()
    await db.refresh(contractor)
    return ContractorResponse.model_validate(contractor)


async def list_contractors(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    is_active: bool | None = None,
) -> PaginatedResponse[ContractorListResponse]:
    query = select(Contractor)

    if search:
        term = f"%{search}%"
        query = query.where(
            or_(
                Contractor.first_name.ilike(term),
                Contractor.last_name.ilike(term),
                Contractor.cedula_number.ilike(term),
                Contractor.email.ilike(term),
            )
        )

    if is_active is not None:
        query = query.where(Contractor.is_active == is_active)

    # Count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Paginate
    offset = (page - 1) * page_size
    query = query.order_by(Contractor.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    items = [ContractorListResponse.model_validate(c) for c in result.scalars().all()]

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if page_size else 0,
    )


async def get_contractor(db: AsyncSession, contractor_id: uuid.UUID) -> ContractorResponse:
    contractor = await db.get(Contractor, contractor_id)
    if not contractor:
        raise NotFoundError("Contractor", str(contractor_id))
    return ContractorResponse.model_validate(contractor)


async def get_contractor_model(db: AsyncSession, contractor_id: uuid.UUID) -> Contractor:
    contractor = await db.get(Contractor, contractor_id)
    if not contractor:
        raise NotFoundError("Contractor", str(contractor_id))
    return contractor


async def update_contractor(
    db: AsyncSession, contractor_id: uuid.UUID, data: ContractorUpdate
) -> ContractorResponse:
    contractor = await db.get(Contractor, contractor_id)
    if not contractor:
        raise NotFoundError("Contractor", str(contractor_id))

    update_data = data.model_dump(exclude_unset=True)
    if not update_data:
        return ContractorResponse.model_validate(contractor)

    # Check email uniqueness if changing
    if "email" in update_data:
        existing = await db.execute(
            select(Contractor).where(
                Contractor.email == update_data["email"],
                Contractor.id != contractor_id,
            )
        )
        if existing.scalar_one_or_none():
            raise ConflictError("Email already in use")

    for key, value in update_data.items():
        setattr(contractor, key, value)

    await db.flush()
    await db.refresh(contractor)
    return ContractorResponse.model_validate(contractor)


async def delete_contractor(db: AsyncSession, contractor_id: uuid.UUID) -> None:
    contractor = await db.get(Contractor, contractor_id)
    if not contractor:
        raise NotFoundError("Contractor", str(contractor_id))
    contractor.is_active = False
    await db.flush()


# --- Work Experience ---


async def create_work_experience(
    db: AsyncSession, contractor_id: uuid.UUID, data: WorkExperienceCreate
) -> WorkExperienceResponse:
    await get_contractor_model(db, contractor_id)
    exp = WorkExperience(contractor_id=contractor_id, **data.model_dump())
    db.add(exp)
    await db.flush()
    await db.refresh(exp)
    return WorkExperienceResponse.model_validate(exp)


async def list_work_experiences(
    db: AsyncSession, contractor_id: uuid.UUID
) -> list[WorkExperienceResponse]:
    await get_contractor_model(db, contractor_id)
    result = await db.execute(
        select(WorkExperience)
        .where(WorkExperience.contractor_id == contractor_id)
        .order_by(WorkExperience.start_date.desc().nullslast())
    )
    return [WorkExperienceResponse.model_validate(e) for e in result.scalars().all()]


async def get_work_experience(
    db: AsyncSession, contractor_id: uuid.UUID, exp_id: uuid.UUID
) -> WorkExperienceResponse:
    exp = await db.get(WorkExperience, exp_id)
    if not exp or exp.contractor_id != contractor_id:
        raise NotFoundError("WorkExperience", str(exp_id))
    return WorkExperienceResponse.model_validate(exp)


async def update_work_experience(
    db: AsyncSession, contractor_id: uuid.UUID, exp_id: uuid.UUID, data: WorkExperienceUpdate
) -> WorkExperienceResponse:
    exp = await db.get(WorkExperience, exp_id)
    if not exp or exp.contractor_id != contractor_id:
        raise NotFoundError("WorkExperience", str(exp_id))

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(exp, key, value)

    await db.flush()
    await db.refresh(exp)
    return WorkExperienceResponse.model_validate(exp)


async def delete_work_experience(
    db: AsyncSession, contractor_id: uuid.UUID, exp_id: uuid.UUID
) -> None:
    exp = await db.get(WorkExperience, exp_id)
    if not exp or exp.contractor_id != contractor_id:
        raise NotFoundError("WorkExperience", str(exp_id))
    await db.delete(exp)
    await db.flush()


# --- Recurring Declarations ---


async def create_declaration(
    db: AsyncSession, contractor_id: uuid.UUID, data: RecurringDeclarationCreate
) -> RecurringDeclarationResponse:
    await get_contractor_model(db, contractor_id)
    decl = RecurringDeclaration(contractor_id=contractor_id, **data.model_dump())
    db.add(decl)
    await db.flush()
    await db.refresh(decl)
    return RecurringDeclarationResponse.model_validate(decl)


async def list_declarations(
    db: AsyncSession, contractor_id: uuid.UUID
) -> list[RecurringDeclarationResponse]:
    await get_contractor_model(db, contractor_id)
    result = await db.execute(
        select(RecurringDeclaration)
        .where(RecurringDeclaration.contractor_id == contractor_id)
        .order_by(RecurringDeclaration.created_at.desc())
    )
    return [RecurringDeclarationResponse.model_validate(d) for d in result.scalars().all()]


async def get_declaration(
    db: AsyncSession, contractor_id: uuid.UUID, dec_id: uuid.UUID
) -> RecurringDeclarationResponse:
    decl = await db.get(RecurringDeclaration, dec_id)
    if not decl or decl.contractor_id != contractor_id:
        raise NotFoundError("RecurringDeclaration", str(dec_id))
    return RecurringDeclarationResponse.model_validate(decl)


async def update_declaration(
    db: AsyncSession,
    contractor_id: uuid.UUID,
    dec_id: uuid.UUID,
    data: RecurringDeclarationUpdate,
) -> RecurringDeclarationResponse:
    decl = await db.get(RecurringDeclaration, dec_id)
    if not decl or decl.contractor_id != contractor_id:
        raise NotFoundError("RecurringDeclaration", str(dec_id))

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(decl, key, value)

    await db.flush()
    await db.refresh(decl)
    return RecurringDeclarationResponse.model_validate(decl)


async def delete_declaration(
    db: AsyncSession, contractor_id: uuid.UUID, dec_id: uuid.UUID
) -> None:
    decl = await db.get(RecurringDeclaration, dec_id)
    if not decl or decl.contractor_id != contractor_id:
        raise NotFoundError("RecurringDeclaration", str(dec_id))
    await db.delete(decl)
    await db.flush()

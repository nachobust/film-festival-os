"""Generic CRUD building blocks so each module only declares what is specific to it.

NOTE: this file must not use `from __future__ import annotations`: FastAPI reads the
schema classes passed in at runtime from the endpoint annotations.
"""

from typing import Any, TypeVar

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, create_model
from sqlalchemy import select
from sqlalchemy.orm import Session

from ffos.core.db import Base, get_session

M = TypeVar("M", bound=Base)

ALL_OPS = frozenset({"list", "get", "create", "update", "delete"})


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def partial(schema: type[BaseModel]) -> type[BaseModel]:
    """Build an 'update' schema from a 'create' schema: every field optional."""
    fields: dict[str, Any] = {
        name: (field.annotation | None, None) for name, field in schema.model_fields.items()
    }
    return create_model(f"{schema.__name__.removesuffix('Create')}Update", **fields)


def get_or_404(session: Session, model: type[M], obj_id: int) -> M:
    obj = session.get(model, obj_id)
    if obj is None:
        raise HTTPException(status_code=404, detail=f"{model.__name__} {obj_id} not found")
    return obj


def crud_router(
    *,
    model: type[Base],
    path: str,
    create_schema: type[BaseModel],
    read_schema: type[BaseModel],
    update_schema: type[BaseModel] | None = None,
    ops: frozenset[str] = ALL_OPS,
) -> APIRouter:
    """Return a router with list/get/create/update/delete endpoints for `model` under `/path`."""
    router = APIRouter()
    update_schema = update_schema or partial(create_schema)
    label = model.__name__.lower()

    if "list" in ops:

        @router.get(f"/{path}", response_model=list[read_schema], name=f"list_{path}")
        def list_items(
            offset: int = 0,
            limit: int = Query(100, le=1000),
            session: Session = Depends(get_session),
        ):
            stmt = select(model).order_by(model.id).offset(offset).limit(limit)
            return session.scalars(stmt).all()

    if "get" in ops:

        @router.get(f"/{path}/{{obj_id}}", response_model=read_schema, name=f"get_{label}")
        def get_item(obj_id: int, session: Session = Depends(get_session)):
            return get_or_404(session, model, obj_id)

    if "create" in ops:

        @router.post(
            f"/{path}", response_model=read_schema, status_code=201, name=f"create_{label}"
        )
        def create_item(payload: create_schema, session: Session = Depends(get_session)):
            obj = model(**payload.model_dump())
            session.add(obj)
            session.commit()
            session.refresh(obj)
            return obj

    if "update" in ops:

        @router.patch(f"/{path}/{{obj_id}}", response_model=read_schema, name=f"update_{label}")
        def update_item(
            obj_id: int, payload: update_schema, session: Session = Depends(get_session)
        ):
            obj = get_or_404(session, model, obj_id)
            for key, value in payload.model_dump(exclude_unset=True).items():
                setattr(obj, key, value)
            session.commit()
            session.refresh(obj)
            return obj

    if "delete" in ops:

        @router.delete(f"/{path}/{{obj_id}}", status_code=204, name=f"delete_{label}")
        def delete_item(obj_id: int, session: Session = Depends(get_session)):
            session.delete(get_or_404(session, model, obj_id))
            session.commit()

    return router

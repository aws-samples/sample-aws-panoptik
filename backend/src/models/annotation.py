"""Pydantic models for resource annotations."""

from pydantic import BaseModel, Field


class AnnotationCreate(BaseModel):
    """Request body for creating an annotation."""

    text: str = Field(min_length=1, max_length=2000)


class AnnotationUpdate(BaseModel):
    """Request body for updating an annotation."""

    text: str = Field(min_length=1, max_length=2000)


class Annotation(BaseModel):
    """An annotation attached to a resource."""

    annotation_id: str
    resource_arn: str
    user_id: str
    user_name: str = ""
    text: str
    created_at: str
    updated_at: str = ""

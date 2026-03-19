"""Pydantic models for monitored AWS accounts."""

from pydantic import BaseModel


class MonitoredAccount(BaseModel):
    """A monitored AWS account."""

    account_id: str
    name: str
    role_arn: str
    external_id: str
    enabled: bool = True


class AccountPublicResponse(BaseModel):
    """Public-facing account info — excludes sensitive credentials."""

    account_id: str
    name: str
    enabled: bool = True


class AccountListResponse(BaseModel):
    """Response for the accounts list endpoint."""

    accounts: list[AccountPublicResponse]

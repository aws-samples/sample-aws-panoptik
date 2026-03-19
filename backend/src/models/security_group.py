"""Pydantic models for security group rules."""

from pydantic import BaseModel, Field


class SecurityGroupRule(BaseModel):
    """A single security group rule (inbound or outbound)."""

    direction: str  # "inbound" or "outbound"
    protocol: str
    port_range: str
    source_dest: str
    description: str = ""


class SecurityGroupInfo(BaseModel):
    """A security group with its rules."""

    group_id: str
    group_name: str
    vpc_id: str = ""
    rules: list[SecurityGroupRule] = Field(default_factory=list)


class SecurityGroupResponse(BaseModel):
    """Response containing security groups for a resource."""

    resource_id: str
    security_groups: list[SecurityGroupInfo] = Field(default_factory=list)

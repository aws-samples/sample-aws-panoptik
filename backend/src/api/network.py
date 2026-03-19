"""Network Topology API endpoints -- VPCs, subnets, gateways, security groups."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from src.auth.dependencies import get_current_user
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.network import (
    NetworkTopology,
    NetworkTopologyGraph,
    SecurityGroupSummary,
    VpcSummary,
)
from src.services.network_service import NetworkService

router = APIRouter(tags=["network"])

_network_service = NetworkService()


@router.get("/network/vpcs", response_model=list[VpcSummary])
@limiter.limit("60/minute")
async def list_vpcs(
    request: Request,
    account_id: str | None = Query(default=None),
    region: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> list[VpcSummary]:
    """List VPCs with optional account/region filters."""
    return await _network_service.get_vpcs(
        account_id=account_id, region=region
    )


@router.get("/network/vpcs/{vpc_id}/topology", response_model=NetworkTopology)
@limiter.limit("30/minute")
async def get_vpc_topology(
    request: Request,
    vpc_id: str,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> NetworkTopology:
    """Get full network topology for a VPC."""
    result = await _network_service.get_vpc_topology(vpc_id)
    if result is None:
        raise HTTPException(status_code=404, detail="VPC not found")
    return result


@router.get("/network/vpcs/{vpc_id}/graph", response_model=NetworkTopologyGraph)
@limiter.limit("30/minute")
async def get_vpc_graph(
    request: Request,
    vpc_id: str,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> NetworkTopologyGraph:
    """Get Cytoscape-ready graph data for a VPC topology."""
    result = await _network_service.build_topology_graph(vpc_id)
    if result is None:
        raise HTTPException(status_code=404, detail="VPC not found")
    return result


@router.get(
    "/network/security-groups/{sg_id}",
    response_model=SecurityGroupSummary,
)
@limiter.limit("60/minute")
async def get_security_group_detail(
    request: Request,
    sg_id: str,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> SecurityGroupSummary:
    """Get security group detail with rules."""
    result = await _network_service.get_security_group_detail(sg_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Security group not found")
    return result

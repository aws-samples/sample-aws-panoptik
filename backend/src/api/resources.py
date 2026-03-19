"""Resource detail API endpoint."""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from src.auth.dependencies import get_current_user
from src.middleware.rate_limit import limiter
from src.models.activity import ActivityResponse
from src.models.alarm import Alarm
from src.models.auth import CurrentUser
from src.models.blast_radius import BlastRadiusResult
from src.models.graph import DependencyGraph
from src.models.network_path import NetworkPathResponse
from src.models.history import DiffResponse, HistoryResponse
from src.models.logs import LogQueryResponse, LogsResponse
from src.models.metrics import MetricsResponse
from src.models.resource import Resource
from src.models.security import SecurityContext, SecurityFinding
from src.models.security_group import SecurityGroupResponse
from src.services.account_service import get_enabled_accounts
from src.services.blast_radius_service import analyze_blast_radius, export_blast_radius_markdown
from src.services.network_path_service import get_network_path
from src.services.cloudtrail_service import CloudTrailService
from src.services.graph_service import GraphService
from src.services.history_service import HistoryService
from src.services.logs_service import LogsService
from src.services.metrics_service import MetricsService
from src.services.resource_service import ResourceService
from src.services.security_service import SecurityService

router = APIRouter(tags=["resources"])

_resource_service = ResourceService()
_metrics_service = MetricsService()
_graph_service = GraphService()
_logs_service = LogsService()
_cloudtrail_service = CloudTrailService()
_security_service = SecurityService()
_history_service = HistoryService()


def _resolve_account_credentials(account_id: str) -> tuple[str, str]:
    """Resolve role_arn and external_id for an account from config."""
    for account in get_enabled_accounts():
        if account.account_id == account_id:
            return account.role_arn, account.external_id
    return "", ""


@router.get("/resources/metrics", response_model=MetricsResponse)
@limiter.limit("30/minute")
async def get_resource_metrics(
    request: Request,
    resource_id: str = Query(...),
    period: str = Query(default="1h", pattern="^(1h|6h|1d|7d)$"),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> MetricsResponse:
    """Get CloudWatch metrics for a resource."""
    resource = await _resource_service.get_resource_detail(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")

    role_arn, external_id = _resolve_account_credentials(resource.account_id)

    return await _metrics_service.get_resource_metrics(
        resource_id=resource.resource_id,
        resource_type=resource.resource_type,
        region=resource.region,
        account_id=resource.account_id,
        role_arn=role_arn,
        external_id=external_id,
        period=period,
        name=resource.name,
    )


@router.get("/resources/logs", response_model=LogsResponse)
@limiter.limit("30/minute")
async def get_resource_logs(
    request: Request,
    resource_id: str = Query(...),
    limit: int = Query(default=100, ge=1, le=500),
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    filter: str = Query(default="", max_length=256, alias="filter"),  # noqa: A002
    next_token: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> LogsResponse:
    """Get CloudWatch logs for a resource."""
    resource = await _resource_service.get_resource_detail(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")

    role_arn, external_id = _resolve_account_credentials(resource.account_id)

    return await _logs_service.get_resource_logs(
        resource_id=resource.resource_id,
        resource_type=resource.resource_type,
        resource_name=resource.name,
        resource_arn=resource.arn,
        region=resource.region,
        account_id=resource.account_id,
        role_arn=role_arn,
        external_id=external_id,
        limit=limit,
        start_time=start,
        end_time=end,
        filter_pattern=filter,
        next_token=next_token,
    )


@router.get("/resources/activity", response_model=ActivityResponse)
@limiter.limit("20/minute")
async def get_resource_activity(
    request: Request,
    resource_id: str = Query(...),
    days: int = Query(default=7, ge=1, le=90),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> ActivityResponse:
    """Get CloudTrail activity for a resource."""
    resource = await _resource_service.get_resource_detail(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")

    role_arn, external_id = _resolve_account_credentials(resource.account_id)

    return await _cloudtrail_service.get_resource_activity(
        resource_id=resource.resource_id,
        resource_name=resource.name,
        resource_arn=resource.arn,
        region=resource.region,
        account_id=resource.account_id,
        role_arn=role_arn,
        external_id=external_id,
        days=days,
    )


@router.get("/resources/security-context", response_model=SecurityContext)
@limiter.limit("60/minute")
async def get_resource_security_context(
    request: Request,
    resource_id: str = Query(...),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> SecurityContext:
    """Extract security context from AWS Config resource configuration."""
    resource = await _resource_service.get_resource_detail(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")
    return _extract_security_context(resource)


@router.get("/resources/detail", response_model=Resource)
@limiter.limit("60/minute")
async def get_resource(
    request: Request,
    resource_id: str = Query(...),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> Resource:
    """Get full resource detail by ID."""
    resource = await _resource_service.get_resource_detail(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")
    return resource


@router.get("/resources/alarms", response_model=list[Alarm])
@limiter.limit("60/minute")
async def get_resource_alarms(
    request: Request,
    resource_id: str = Query(...),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> list[Alarm]:
    """Get active alarms for a resource."""
    return await _resource_service.get_resource_alarms(resource_id)


@router.get("/resources/security-groups", response_model=SecurityGroupResponse)
@limiter.limit("60/minute")
async def get_resource_security_groups(
    request: Request,
    resource_id: str = Query(...),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> SecurityGroupResponse:
    """Get security group rules for a resource."""
    return await _resource_service.get_resource_security_groups(resource_id)


@router.get("/resources/dependencies", response_model=DependencyGraph)
@limiter.limit("30/minute")
async def get_resource_dependencies(
    request: Request,
    resource_id: str = Query(...),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> DependencyGraph:
    """Get dependency graph for a resource."""
    return await _graph_service.build_subgraph(resource_id)


@router.get("/resources/logs/query", response_model=LogQueryResponse)
@limiter.limit("10/minute")
async def query_resource_logs(
    request: Request,
    resource_id: str = Query(...),
    q: str = Query(max_length=256),
    limit: int = Query(default=100, ge=1, le=500),
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> LogQueryResponse:
    """Run a Logs Insights query for a resource."""
    resource = await _resource_service.get_resource_detail(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")

    role_arn, external_id = _resolve_account_credentials(resource.account_id)

    return await _logs_service.query_resource_logs(
        resource_id=resource.resource_id,
        resource_type=resource.resource_type,
        resource_name=resource.name,
        resource_arn=resource.arn,
        region=resource.region,
        account_id=resource.account_id,
        role_arn=role_arn,
        external_id=external_id,
        query_string=q,
        limit=limit,
        start_time=start,
        end_time=end,
    )


@router.get("/resources/findings", response_model=list[SecurityFinding])
@limiter.limit("30/minute")
async def get_resource_findings(
    request: Request,
    resource_id: str = Query(...),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> list[SecurityFinding]:
    """Get security findings for a specific resource."""
    resource = await _resource_service.get_resource_detail(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")

    if not resource.arn:
        return []

    return await _security_service.get_resource_findings(
        resource_arn=resource.arn,
        account_id=resource.account_id,
    )


def _extract_security_context(resource: Resource) -> SecurityContext:
    """Derive encryption, public access, and IAM role from Config data."""
    cfg: dict[str, Any] = dict(resource.configuration)
    rtype = resource.resource_type

    encrypted_at_rest: bool | None = None
    encrypted_in_transit: bool | None = None
    public_access: bool | None = None
    iam_role: str | None = None

    if rtype == "AWS::S3::Bucket":
        sse = cfg.get("serverSideEncryptionConfiguration") or cfg.get(
            "ServerSideEncryptionConfiguration"
        )
        encrypted_at_rest = sse is not None
        pab = cfg.get("publicAccessBlockConfiguration") or cfg.get(
            "PublicAccessBlockConfiguration"
        )
        if isinstance(pab, dict):
            public_access = not all(
                pab.get(k, False)
                for k in [
                    "blockPublicAcls",
                    "blockPublicPolicy",
                    "ignorePublicAcls",
                    "restrictPublicBuckets",
                ]
            )
        else:
            public_access = True

    elif rtype == "AWS::RDS::DBInstance":
        encrypted_at_rest = bool(
            cfg.get("storageEncrypted") or cfg.get("StorageEncrypted")
        )
        public_access = bool(
            cfg.get("publiclyAccessible") or cfg.get("PubliclyAccessible")
        )
        iam_auth = cfg.get("iamDatabaseAuthenticationEnabled") or cfg.get(
            "IAMDatabaseAuthenticationEnabled"
        )
        if iam_auth:
            iam_role = "IAM Database Authentication Enabled"

    elif rtype == "AWS::DynamoDB::Table":
        sse_desc = cfg.get("ssedescription") or cfg.get("SSEDescription")
        if isinstance(sse_desc, dict):
            encrypted_at_rest = sse_desc.get("status") in ("ENABLED", "UPDATING")

    elif rtype == "AWS::ECS::Service":
        role_val = cfg.get("role") or cfg.get("taskRoleArn")
        iam_role = str(role_val) if role_val else None

    elif rtype == "AWS::Lambda::Function":
        role_val = cfg.get("role") or cfg.get("Role")
        iam_role = str(role_val) if role_val else None
        kms = cfg.get("kmsKeyArn") or cfg.get("KMSKeyArn")
        encrypted_at_rest = kms is not None

    elif rtype == "AWS::EC2::SecurityGroup":
        ingress = cfg.get("ipPermissions") or cfg.get("IpPermissions") or []
        if isinstance(ingress, list):
            public_access = any(
                any(
                    r.get("cidrIp") == "0.0.0.0/0" or r.get("CidrIp") == "0.0.0.0/0"
                    for r in rule.get("ipRanges", rule.get("IpRanges", []))
                )
                for rule in ingress
                if isinstance(rule, dict)
            )

    elif rtype == "AWS::ECS::TaskDefinition":
        role_val = cfg.get("taskRoleArn") or cfg.get("TaskRoleArn")
        iam_role = str(role_val) if role_val else None

    elif rtype == "AWS::ECS::Cluster":
        settings_list = cfg.get("settings") or cfg.get("Settings") or []
        if isinstance(settings_list, list):
            for s in settings_list:
                if isinstance(s, dict) and s.get("name") == "containerInsights":
                    encrypted_in_transit = s.get("value") == "enabled"
        exec_cfg = cfg.get("configuration") or cfg.get("Configuration") or {}
        if isinstance(exec_cfg, dict):
            exec_role = exec_cfg.get("executeCommandConfiguration", {}).get(
                "kmsKeyId"
            )
            if exec_role:
                encrypted_at_rest = True

    elif rtype == "AWS::OpenSearch::Domain":
        ear_opts = cfg.get("encryptionAtRestOptions") or cfg.get("EncryptionAtRestOptions") or {}
        if isinstance(ear_opts, dict):
            encrypted_at_rest = bool(ear_opts.get("enabled") or ear_opts.get("Enabled"))
        n2n = cfg.get("nodeToNodeEncryptionOptions") or cfg.get("NodeToNodeEncryptionOptions") or {}
        if isinstance(n2n, dict):
            encrypted_in_transit = bool(n2n.get("enabled") or n2n.get("Enabled"))
        vpc_opts = cfg.get("vpcOptions") or cfg.get("VPCOptions")
        public_access = vpc_opts is None
        access_policies = cfg.get("accessPolicies") or cfg.get("AccessPolicies")
        if isinstance(access_policies, str) and '"Principal":"*"' in access_policies:
            public_access = True

    elif rtype == "AWS::CloudFront::Distribution":
        dist_cfg = (
            cfg.get("distributionConfig")
            or cfg.get("DistributionConfig")
            or {}
        )
        if isinstance(dist_cfg, dict):
            default_cb = (
                dist_cfg.get("defaultCacheBehavior")
                or dist_cfg.get("DefaultCacheBehavior")
                or {}
            )
            viewer_policy = (
                default_cb.get("viewerProtocolPolicy")
                or default_cb.get("ViewerProtocolPolicy", "")
            )
            encrypted_in_transit = viewer_policy in (
                "https-only",
                "redirect-to-https",
            )
            origins = (
                dist_cfg.get("origins") or dist_cfg.get("Origins") or {}
            )
            items = origins.get("items") or origins.get("Items") or []
            if isinstance(items, list):
                for origin in items:
                    co = (
                        origin.get("customOriginConfig")
                        or origin.get("CustomOriginConfig")
                        or {}
                    )
                    op = (
                        co.get("originProtocolPolicy")
                        or co.get("OriginProtocolPolicy", "")
                    )
                    if op == "http-only":
                        encrypted_in_transit = False

    elif rtype in ("AWS::EBS::Volume", "AWS::EC2::Volume"):
        encrypted_at_rest = bool(cfg.get("encrypted") or cfg.get("Encrypted"))

    return SecurityContext(
        encrypted_at_rest=encrypted_at_rest,
        encrypted_in_transit=encrypted_in_transit,
        public_access=public_access,
        iam_role=iam_role,
    )


@router.get("/resources/blast-radius", response_model=BlastRadiusResult)
@limiter.limit("10/minute")
async def get_blast_radius(
    request: Request,
    resource_id: str = Query(...),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> BlastRadiusResult:
    """Get blast radius analysis for a resource."""
    return await analyze_blast_radius(resource_id)


@router.get("/resources/blast-radius/export")
@limiter.limit("10/minute")
async def export_blast_radius(
    request: Request,
    resource_id: str = Query(...),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> dict[str, str]:
    """Export blast radius as Markdown."""
    result = await analyze_blast_radius(resource_id)
    md = export_blast_radius_markdown(result)
    return {"markdown": md}


@router.get("/resources/network-path", response_model=NetworkPathResponse)
@limiter.limit("30/minute")
async def get_resource_network_path(
    request: Request,
    arn: str = Query(...),
    region: str = Query(...),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> NetworkPathResponse:
    """Get network hierarchy path for a resource."""
    # Extract account_id and resource_id from ARN
    # ARN format: arn:aws:service:region:account_id:resource_type/resource_id
    arn_parts = arn.split(":")
    if len(arn_parts) < 5:
        raise HTTPException(status_code=400, detail="Invalid ARN format")
    account_id = arn_parts[4] if len(arn_parts) > 4 else ""
    # resource_id is typically the last segment after : or /
    resource_segment = arn_parts[-1] if arn_parts else ""
    resource_id = resource_segment.split("/")[-1] if "/" in resource_segment else resource_segment

    return await get_network_path(
        resource_id=resource_id,
        region=region,
        account_id=account_id,
        resource_arn=arn,
    )


@router.get("/resources/history", response_model=HistoryResponse)
@limiter.limit("10/minute")
async def get_resource_history(
    request: Request,
    resource_id: str = Query(...),
    start: str = Query(default="", description="Start date YYYY-MM-DD"),
    end: str = Query(default="", description="End date YYYY-MM-DD"),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> HistoryResponse:
    """Get resource configuration history from AWS Config."""
    resource = await _resource_service.get_resource_detail(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")

    role_arn, external_id = _resolve_account_credentials(resource.account_id)

    return await _history_service.get_resource_history(
        resource_id=resource.resource_id,
        resource_type=resource.resource_type,
        start_date=start,
        end_date=end,
        account_id=resource.account_id,
        role_arn=role_arn,
        external_id=external_id,
    )


@router.get("/resources/history/diff", response_model=DiffResponse)
@limiter.limit("10/minute")
async def get_resource_history_diff(
    request: Request,
    resource_id: str = Query(...),
    date_a: str = Query(description="First date YYYY-MM-DD"),
    date_b: str = Query(description="Second date YYYY-MM-DD"),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> DiffResponse:
    """Get config diff between two dates."""
    resource = await _resource_service.get_resource_detail(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")

    role_arn, external_id = _resolve_account_credentials(resource.account_id)

    # Get snapshots for both dates
    history_a = await _history_service.get_resource_history(
        resource_id=resource.resource_id,
        resource_type=resource.resource_type,
        start_date=date_a,
        end_date=date_a,
        account_id=resource.account_id,
        role_arn=role_arn,
        external_id=external_id,
    )
    history_b = await _history_service.get_resource_history(
        resource_id=resource.resource_id,
        resource_type=resource.resource_type,
        start_date=date_b,
        end_date=date_b,
        account_id=resource.account_id,
        role_arn=role_arn,
        external_id=external_id,
    )

    if not history_a.snapshots or not history_b.snapshots:
        return DiffResponse(diffs=[], timestamp_a=date_a, timestamp_b=date_b)

    return _history_service.diff_snapshots(
        history_a.snapshots[0], history_b.snapshots[0]
    )

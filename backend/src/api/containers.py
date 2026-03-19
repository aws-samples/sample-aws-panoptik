"""Container Observatory API endpoints — ECS clusters, services, tasks, metrics."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from src.auth.dependencies import get_current_user
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.container import (
    ContainerHierarchy,
    ContainerMetrics,
    EcsClusterSummary,
    EcsServiceDetail,
    EcsTaskDetail,
    LogAnalysis,
)
from src.models.logs import LogsResponse
from src.services.ecs_service import EcsService

router = APIRouter(tags=["containers"])

_ecs_service = EcsService()


@router.get("/containers/clusters", response_model=list[EcsClusterSummary])
@limiter.limit("60/minute")
async def list_clusters(
    request: Request,
    account_id: str | None = Query(default=None),
    region: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> list[EcsClusterSummary]:
    """List ECS clusters with optional account/region filters."""
    return await _ecs_service.get_clusters(
        account_id=account_id, region=region
    )


@router.get(
    "/containers/clusters/{cluster_arn:path}/hierarchy",
    response_model=ContainerHierarchy,
)
@limiter.limit("60/minute")
async def get_cluster_hierarchy(
    request: Request,
    cluster_arn: str,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> ContainerHierarchy:
    """Get cluster detail with service hierarchy."""
    result = await _ecs_service.get_cluster_detail(cluster_arn)
    if result is None:
        raise HTTPException(status_code=404, detail="Cluster not found")
    return result


@router.get(
    "/containers/services/{service_arn:path}/detail",
    response_model=EcsServiceDetail,
)
@limiter.limit("60/minute")
async def get_service_detail(
    request: Request,
    service_arn: str,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> EcsServiceDetail:
    """Get ECS service detail."""
    result = await _ecs_service.get_service_detail(service_arn)
    if result is None:
        raise HTTPException(status_code=404, detail="Service not found")
    return result


@router.get(
    "/containers/services/{service_arn:path}/tasks",
    response_model=list[EcsTaskDetail],
)
@limiter.limit("60/minute")
async def get_service_tasks(
    request: Request,
    service_arn: str,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> list[EcsTaskDetail]:
    """Get tasks for an ECS service."""
    return await _ecs_service.get_service_tasks(service_arn)


@router.get(
    "/containers/tasks/{task_arn:path}",
    response_model=EcsTaskDetail,
)
@limiter.limit("60/minute")
async def get_task_detail(
    request: Request,
    task_arn: str,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> EcsTaskDetail:
    """Get ECS task detail."""
    result = await _ecs_service.get_task_detail(task_arn)
    if result is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return result


@router.get(
    "/containers/services/{service_arn:path}/metrics",
    response_model=list[ContainerMetrics],
)
@limiter.limit("30/minute")
async def get_container_metrics(
    request: Request,
    service_arn: str,
    period: str = Query(default="1h"),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> list[ContainerMetrics]:
    """Get Container Insights metrics for a service."""
    # Extract cluster and service names from ARN
    # ARN format: arn:aws:ecs:region:account:service/cluster-name/service-name
    parts = service_arn.split("/")
    if len(parts) < 3:
        raise HTTPException(
            status_code=400, detail="Invalid service ARN format"
        )
    cluster_name = parts[1]
    service_name = parts[2]

    return await _ecs_service.get_container_metrics(
        cluster_name=cluster_name,
        service_name=service_name,
        period=period,
    )


@router.get(
    "/containers/services/{service_arn:path}/logs",
    response_model=LogsResponse,
)
@limiter.limit("30/minute")
async def get_container_logs(
    request: Request,
    service_arn: str,
    container: str = Query(default=""),
    limit: int = Query(default=100, le=500),
    hours: int = Query(default=1, ge=1, le=168),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> LogsResponse:
    """Get container logs for a service."""
    parts = service_arn.split("/")
    if len(parts) < 3:
        raise HTTPException(
            status_code=400, detail="Invalid service ARN format"
        )
    cluster_name = parts[1]

    return await _ecs_service.get_container_logs(
        service_arn=service_arn,
        cluster_name=cluster_name,
        container_name=container,
        limit=limit,
        hours=hours,
    )


@router.get(
    "/containers/services/{service_arn:path}/logs/analyze",
    response_model=LogAnalysis,
)
@limiter.limit("10/minute")
async def analyze_container_logs(
    request: Request,
    service_arn: str,
    container: str = Query(default=""),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> LogAnalysis:
    """AI analysis of container log errors using Amazon Bedrock."""
    parts = service_arn.split("/")
    if len(parts) < 3:
        raise HTTPException(
            status_code=400, detail="Invalid service ARN format"
        )
    cluster_name = parts[1]

    # Get recent logs first
    logs = await _ecs_service.get_container_logs(
        service_arn=service_arn,
        cluster_name=cluster_name,
        container_name=container,
        limit=200,
    )

    messages = [entry.message for entry in logs.entries]
    return await _ecs_service.analyze_logs(messages)

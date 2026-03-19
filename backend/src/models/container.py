"""Pydantic models for ECS container data."""

from pydantic import BaseModel, Field


class DeploymentEvent(BaseModel):
    """An ECS service deployment event."""

    id: str
    status: str = ""  # PRIMARY, ACTIVE, INACTIVE
    task_definition: str = ""
    desired_count: int = 0
    running_count: int = 0
    pending_count: int = 0
    created_at: str = ""
    updated_at: str = ""
    rollout_state: str = ""  # COMPLETED, IN_PROGRESS, FAILED


class EcsContainerDetail(BaseModel):
    """Detail for a single container within a task."""

    container_arn: str = ""
    name: str
    image: str = ""
    status: str = ""  # RUNNING, STOPPED, PENDING
    exit_code: int | None = None
    reason: str = ""
    cpu: int = 0
    memory: int = 0
    network_bindings: list[dict[str, object]] = Field(default_factory=list)
    log_group: str = ""
    log_stream: str = ""
    log_region: str = ""


class EcsTaskDetail(BaseModel):
    """Detail for an ECS task."""

    task_arn: str
    task_definition_arn: str = ""
    cluster_arn: str = ""
    service_name: str = ""
    status: str = ""  # RUNNING, STOPPED, PENDING
    launch_type: str = ""  # FARGATE, EC2
    started_at: str = ""
    stopped_at: str = ""
    stop_code: str = ""
    stopped_reason: str = ""
    containers: list[EcsContainerDetail] = Field(default_factory=list)
    cpu: str = ""
    memory: str = ""
    health_status: str = ""


class EcsServiceDetail(BaseModel):
    """Detail for an ECS service."""

    service_arn: str
    service_name: str
    cluster_arn: str = ""
    cluster_name: str = ""
    status: str = ""
    launch_type: str = ""  # FARGATE, EC2
    task_definition: str = ""
    desired_count: int = 0
    running_count: int = 0
    pending_count: int = 0
    deployments: list[DeploymentEvent] = Field(default_factory=list)
    load_balancers: list[dict[str, object]] = Field(default_factory=list)
    health_check_grace_period: int | None = None


class EcsClusterSummary(BaseModel):
    """Summary of an ECS cluster."""

    cluster_arn: str
    cluster_name: str
    region: str
    account_id: str
    status: str = ""  # ACTIVE, INACTIVE
    active_services_count: int = 0
    running_tasks_count: int = 0
    pending_tasks_count: int = 0
    registered_container_instances_count: int = 0


class ContainerHierarchy(BaseModel):
    """Full cluster hierarchy: cluster + services."""

    cluster: EcsClusterSummary
    services: list[EcsServiceDetail] = Field(default_factory=list)


class ContainerMetrics(BaseModel):
    """Container Insights metrics for sparklines."""

    container_name: str = ""
    cpu_utilization: list[float] = Field(default_factory=list)
    memory_utilization: list[float] = Field(default_factory=list)
    network_rx_bytes: list[float] = Field(default_factory=list)
    network_tx_bytes: list[float] = Field(default_factory=list)
    timestamps: list[str] = Field(default_factory=list)


class LogAnalysis(BaseModel):
    """AI analysis of container log errors."""

    error_summary: str = ""
    likely_cause: str = ""
    recommended_fix: str = ""
    error_count: int = 0

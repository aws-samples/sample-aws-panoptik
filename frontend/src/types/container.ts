export interface DeploymentEvent {
  id: string;
  status: string;
  task_definition: string;
  desired_count: number;
  running_count: number;
  pending_count: number;
  created_at: string;
  updated_at: string;
  rollout_state: string;
}

export interface EcsContainerDetail {
  container_arn: string;
  name: string;
  image: string;
  status: string;
  exit_code: number | null;
  reason: string;
  cpu: number;
  memory: number;
  network_bindings: Record<string, unknown>[];
  log_group: string;
  log_stream: string;
}

export interface EcsTaskDetail {
  task_arn: string;
  task_definition_arn: string;
  cluster_arn: string;
  service_name: string;
  status: string;
  launch_type: string;
  started_at: string;
  stopped_at: string;
  stop_code: string;
  stopped_reason: string;
  containers: EcsContainerDetail[];
  cpu: string;
  memory: string;
  health_status: string;
}

export interface EcsServiceDetail {
  service_arn: string;
  service_name: string;
  cluster_arn: string;
  cluster_name: string;
  status: string;
  launch_type: string;
  task_definition: string;
  desired_count: number;
  running_count: number;
  pending_count: number;
  deployments: DeploymentEvent[];
  load_balancers: Record<string, unknown>[];
  health_check_grace_period: number | null;
}

export interface EcsClusterSummary {
  cluster_arn: string;
  cluster_name: string;
  region: string;
  account_id: string;
  status: string;
  active_services_count: number;
  running_tasks_count: number;
  pending_tasks_count: number;
  registered_container_instances_count: number;
}

export interface ContainerHierarchy {
  cluster: EcsClusterSummary;
  services: EcsServiceDetail[];
}

export interface ContainerMetrics {
  container_name: string;
  cpu_utilization: number[];
  memory_utilization: number[];
  network_rx_bytes: number[];
  network_tx_bytes: number[];
  timestamps: string[];
}

export interface LogAnalysis {
  error_summary: string;
  likely_cause: string;
  recommended_fix: string;
  error_count: number;
}

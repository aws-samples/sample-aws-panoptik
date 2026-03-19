"""Metrics service: CloudWatch GetMetricData with resource-type-specific metric sets."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from src.models.metrics import MetricDataPoint, MetricSeries, MetricsResponse
from src.services.cache_service import cache_get_json, cache_set_json
from src.utils.aws_client import get_client

logger = logging.getLogger(__name__)

METRICS_TTL = 300  # 5 minutes

PERIOD_MAP: dict[str, timedelta] = {
    "1h": timedelta(hours=1),
    "6h": timedelta(hours=6),
    "1d": timedelta(days=1),
    "7d": timedelta(days=7),
}

STAT_PERIOD_MAP: dict[str, int] = {
    "1h": 60,       # 1-minute datapoints
    "6h": 300,      # 5-minute datapoints
    "1d": 300,      # 5-minute datapoints
    "7d": 3600,     # 1-hour datapoints
}

RESOURCE_METRICS: dict[str, list[dict[str, str]]] = {
    "AWS::EC2::Instance": [
        {"namespace": "AWS/EC2", "metric": "CPUUtilization", "dim_name": "InstanceId", "unit": "Percent"},
        {"namespace": "AWS/EC2", "metric": "NetworkIn", "dim_name": "InstanceId", "unit": "Bytes"},
        {"namespace": "AWS/EC2", "metric": "NetworkOut", "dim_name": "InstanceId", "unit": "Bytes"},
        {"namespace": "AWS/EC2", "metric": "DiskReadOps", "dim_name": "InstanceId", "unit": "Count"},
        {"namespace": "AWS/EC2", "metric": "DiskWriteOps", "dim_name": "InstanceId", "unit": "Count"},
        {"namespace": "AWS/EC2", "metric": "StatusCheckFailed", "dim_name": "InstanceId", "unit": "Count"},
    ],
    "AWS::RDS::DBInstance": [
        {"namespace": "AWS/RDS", "metric": "CPUUtilization", "dim_name": "DBInstanceIdentifier", "unit": "Percent"},
        {"namespace": "AWS/RDS", "metric": "FreeableMemory", "dim_name": "DBInstanceIdentifier", "unit": "Bytes"},
        {"namespace": "AWS/RDS", "metric": "ReadIOPS", "dim_name": "DBInstanceIdentifier", "unit": "Count"},
        {"namespace": "AWS/RDS", "metric": "WriteIOPS", "dim_name": "DBInstanceIdentifier", "unit": "Count"},
        {
            "namespace": "AWS/RDS",
            "metric": "DatabaseConnections",
            "dim_name": "DBInstanceIdentifier",
            "unit": "Count",
        },
        {
            "namespace": "AWS/RDS",
            "metric": "FreeStorageSpace",
            "dim_name": "DBInstanceIdentifier",
            "unit": "Bytes",
        },
    ],
    "AWS::Lambda::Function": [
        {"namespace": "AWS/Lambda", "metric": "Invocations", "dim_name": "FunctionName", "unit": "Count"},
        {"namespace": "AWS/Lambda", "metric": "Duration", "dim_name": "FunctionName", "unit": "Milliseconds"},
        {"namespace": "AWS/Lambda", "metric": "Errors", "dim_name": "FunctionName", "unit": "Count"},
        {"namespace": "AWS/Lambda", "metric": "Throttles", "dim_name": "FunctionName", "unit": "Count"},
        {
            "namespace": "AWS/Lambda",
            "metric": "ConcurrentExecutions",
            "dim_name": "FunctionName",
            "unit": "Count",
        },
    ],
    "AWS::ElasticLoadBalancingV2::LoadBalancer": [
        {
            "namespace": "AWS/ApplicationELB",
            "metric": "RequestCount",
            "dim_name": "LoadBalancer",
            "unit": "Count",
        },
        {
            "namespace": "AWS/ApplicationELB",
            "metric": "TargetResponseTime",
            "dim_name": "LoadBalancer",
            "unit": "Seconds",
        },
        {
            "namespace": "AWS/ApplicationELB",
            "metric": "HTTPCode_Target_5XX_Count",
            "dim_name": "LoadBalancer",
            "unit": "Count",
        },
    ],
    "AWS::DynamoDB::Table": [
        {
            "namespace": "AWS/DynamoDB",
            "metric": "ConsumedReadCapacityUnits",
            "dim_name": "TableName",
            "unit": "Count",
        },
        {
            "namespace": "AWS/DynamoDB",
            "metric": "ConsumedWriteCapacityUnits",
            "dim_name": "TableName",
            "unit": "Count",
        },
        {"namespace": "AWS/DynamoDB", "metric": "ThrottledRequests", "dim_name": "TableName", "unit": "Count"},
    ],
    "AWS::ECS::Service": [
        {
            "namespace": "ECS/ContainerInsights",
            "metric": "CpuUtilized",
            "dim_name": "ServiceName",
            "dim_name_2": "ClusterName",
            "unit": "Megabytes",
        },
        {
            "namespace": "ECS/ContainerInsights",
            "metric": "MemoryUtilized",
            "dim_name": "ServiceName",
            "dim_name_2": "ClusterName",
            "unit": "Megabytes",
        },
        {
            "namespace": "ECS/ContainerInsights",
            "metric": "NetworkRxBytes",
            "dim_name": "ServiceName",
            "dim_name_2": "ClusterName",
            "unit": "Bytes",
        },
        {
            "namespace": "ECS/ContainerInsights",
            "metric": "NetworkTxBytes",
            "dim_name": "ServiceName",
            "dim_name_2": "ClusterName",
            "unit": "Bytes",
        },
    ],
    "AWS::S3::Bucket": [
        {
            "namespace": "AWS/S3",
            "metric": "BucketSizeBytes",
            "dim_name": "BucketName",
            "dim_name_2": "StorageType",
            "unit": "Bytes",
        },
        {
            "namespace": "AWS/S3",
            "metric": "NumberOfObjects",
            "dim_name": "BucketName",
            "dim_name_2": "StorageType",
            "unit": "Count",
        },
    ],
    "AWS::ECS::Cluster": [
        {
            "namespace": "ECS/ContainerInsights",
            "metric": "CpuUtilized",
            "dim_name": "ClusterName",
            "unit": "Megabytes",
        },
        {
            "namespace": "ECS/ContainerInsights",
            "metric": "MemoryUtilized",
            "dim_name": "ClusterName",
            "unit": "Megabytes",
        },
        {
            "namespace": "ECS/ContainerInsights",
            "metric": "CpuReserved",
            "dim_name": "ClusterName",
            "unit": "Megabytes",
        },
        {
            "namespace": "ECS/ContainerInsights",
            "metric": "MemoryReserved",
            "dim_name": "ClusterName",
            "unit": "Megabytes",
        },
        {
            "namespace": "ECS/ContainerInsights",
            "metric": "TaskCount",
            "dim_name": "ClusterName",
            "unit": "Count",
        },
        {
            "namespace": "ECS/ContainerInsights",
            "metric": "ServiceCount",
            "dim_name": "ClusterName",
            "unit": "Count",
        },
    ],
    "AWS::OpenSearch::Domain": [
        {
            "namespace": "AWS/ES",
            "metric": "ClusterStatus.green",
            "dim_name": "DomainName",
            "dim_name_2": "ClientId",
            "unit": "Count",
        },
        {
            "namespace": "AWS/ES",
            "metric": "ClusterStatus.yellow",
            "dim_name": "DomainName",
            "dim_name_2": "ClientId",
            "unit": "Count",
        },
        {
            "namespace": "AWS/ES",
            "metric": "ClusterStatus.red",
            "dim_name": "DomainName",
            "dim_name_2": "ClientId",
            "unit": "Count",
        },
        {
            "namespace": "AWS/ES",
            "metric": "FreeStorageSpace",
            "dim_name": "DomainName",
            "dim_name_2": "ClientId",
            "unit": "Megabytes",
        },
        {
            "namespace": "AWS/ES",
            "metric": "CPUUtilization",
            "dim_name": "DomainName",
            "dim_name_2": "ClientId",
            "unit": "Percent",
        },
        {
            "namespace": "AWS/ES",
            "metric": "JVMMemoryPressure",
            "dim_name": "DomainName",
            "dim_name_2": "ClientId",
            "unit": "Percent",
        },
    ],
    "AWS::ElastiCache::CacheCluster": [
        {"namespace": "AWS/ElastiCache", "metric": "CPUUtilization", "dim_name": "CacheClusterId", "unit": "Percent"},
        {"namespace": "AWS/ElastiCache", "metric": "FreeableMemory", "dim_name": "CacheClusterId", "unit": "Bytes"},
        {"namespace": "AWS/ElastiCache", "metric": "CurrConnections", "dim_name": "CacheClusterId", "unit": "Count"},
    ],
    "AWS::ApiGateway::RestApi": [
        {"namespace": "AWS/ApiGateway", "metric": "Count", "dim_name": "ApiName", "unit": "Count"},
        {"namespace": "AWS/ApiGateway", "metric": "Latency", "dim_name": "ApiName", "unit": "Milliseconds"},
        {"namespace": "AWS/ApiGateway", "metric": "5XXError", "dim_name": "ApiName", "unit": "Count"},
        {"namespace": "AWS/ApiGateway", "metric": "4XXError", "dim_name": "ApiName", "unit": "Count"},
    ],
    "AWS::CloudFront::Distribution": [
        {
            "namespace": "AWS/CloudFront",
            "metric": "Requests",
            "dim_name": "DistributionId",
            "dim_name_2": "Region",
            "unit": "Count",
        },
        {
            "namespace": "AWS/CloudFront",
            "metric": "BytesDownloaded",
            "dim_name": "DistributionId",
            "dim_name_2": "Region",
            "unit": "Bytes",
        },
        {
            "namespace": "AWS/CloudFront",
            "metric": "4xxErrorRate",
            "dim_name": "DistributionId",
            "dim_name_2": "Region",
            "unit": "Percent",
        },
        {
            "namespace": "AWS/CloudFront",
            "metric": "5xxErrorRate",
            "dim_name": "DistributionId",
            "dim_name_2": "Region",
            "unit": "Percent",
        },
    ],
    "AWS::SNS::Topic": [
        {
            "namespace": "AWS/SNS",
            "metric": "NumberOfMessagesPublished",
            "dim_name": "TopicName",
            "unit": "Count",
        },
        {
            "namespace": "AWS/SNS",
            "metric": "NumberOfNotificationsDelivered",
            "dim_name": "TopicName",
            "unit": "Count",
        },
    ],
    "AWS::SQS::Queue": [
        {
            "namespace": "AWS/SQS",
            "metric": "ApproximateNumberOfMessagesVisible",
            "dim_name": "QueueName",
            "unit": "Count",
        },
        {"namespace": "AWS/SQS", "metric": "NumberOfMessagesSent", "dim_name": "QueueName", "unit": "Count"},
    ],
    "AWS::Kinesis::Stream": [
        {"namespace": "AWS/Kinesis", "metric": "IncomingRecords", "dim_name": "StreamName", "unit": "Count"},
        {"namespace": "AWS/Kinesis", "metric": "GetRecords.Latency", "dim_name": "StreamName", "unit": "Milliseconds"},
    ],
    "AWS::EFS::FileSystem": [
        {"namespace": "AWS/EFS", "metric": "ClientConnections", "dim_name": "FileSystemId", "unit": "Count"},
        {"namespace": "AWS/EFS", "metric": "TotalIOBytes", "dim_name": "FileSystemId", "unit": "Bytes"},
        {"namespace": "AWS/EFS", "metric": "DataReadIOBytes", "dim_name": "FileSystemId", "unit": "Bytes"},
        {"namespace": "AWS/EFS", "metric": "DataWriteIOBytes", "dim_name": "FileSystemId", "unit": "Bytes"},
        {"namespace": "AWS/EFS", "metric": "PercentIOLimit", "dim_name": "FileSystemId", "unit": "Percent"},
        {
            "namespace": "AWS/EFS",
            "metric": "StorageBytes",
            "dim_name": "FileSystemId",
            "dim_name_2": "StorageClass",
            "unit": "Bytes",
        },
    ],
}


def _get_dimension_value(resource_id: str, resource_type: str, name: str) -> str:
    """Extract the dimension value from resource_id based on type and dim name.

    The ``name`` parameter is the human-readable resource name from AWS Config
    and takes priority when present, since CloudWatch dimensions typically use
    names (FunctionName, BucketName, …) rather than ARNs.
    """
    # Lambda: FunctionName — last segment after ':'
    if resource_type == "AWS::Lambda::Function":
        if name:
            return name
        if ":" in resource_id:
            return resource_id.rsplit(":", 1)[-1]
        return resource_id

    # ECS Cluster: ClusterName — last segment after '/'
    if resource_type == "AWS::ECS::Cluster":
        if name:
            return name
        if "/" in resource_id:
            return resource_id.rsplit("/", 1)[-1]
        return resource_id

    # ECS Service: ServiceName — last segment after '/'
    if resource_type == "AWS::ECS::Service":
        if name:
            return name
        if "/" in resource_id:
            return resource_id.rsplit("/", 1)[-1]
        return resource_id

    # OpenSearch: DomainName — last segment after '/'
    if resource_type == "AWS::OpenSearch::Domain":
        if name:
            return name
        if "/" in resource_id:
            return resource_id.rsplit("/", 1)[-1]
        return resource_id

    # S3: BucketName — name is the bucket name
    if resource_type == "AWS::S3::Bucket":
        if name:
            return name
        return resource_id

    # DynamoDB: TableName — last segment after '/'
    if resource_type == "AWS::DynamoDB::Table":
        if name:
            return name
        if "/" in resource_id:
            return resource_id.rsplit("/", 1)[-1]
        return resource_id

    # RDS: DBInstanceIdentifier — name is the instance identifier
    if resource_type == "AWS::RDS::DBInstance":
        if name:
            return name
        if ":" in resource_id:
            return resource_id.rsplit(":", 1)[-1]
        return resource_id

    # ElastiCache: CacheClusterId — last segment after ':'
    if resource_type == "AWS::ElastiCache::CacheCluster":
        if name:
            return name
        if ":" in resource_id:
            return resource_id.rsplit(":", 1)[-1]
        return resource_id

    # API Gateway: ApiName — dimension uses the API name, not the REST API ID
    if resource_type == "AWS::ApiGateway::RestApi":
        if name:
            return name
        return resource_id

    # CloudFront: DistributionId — must use distribution ID, not human-readable name
    if resource_type == "AWS::CloudFront::Distribution":
        if "/" in resource_id:
            return resource_id.rsplit("/", 1)[-1]
        return resource_id

    # SNS: TopicName — last segment after ':'
    if resource_type == "AWS::SNS::Topic":
        if name:
            return name
        if ":" in resource_id:
            return resource_id.rsplit(":", 1)[-1]
        return resource_id

    # SQS: QueueName — last segment of the URL after '/'
    if resource_type == "AWS::SQS::Queue":
        if name:
            return name
        if "/" in resource_id:
            return resource_id.rsplit("/", 1)[-1]
        return resource_id

    # Kinesis: StreamName — last segment after '/'
    if resource_type == "AWS::Kinesis::Stream":
        if name:
            return name
        if "/" in resource_id:
            return resource_id.rsplit("/", 1)[-1]
        return resource_id

    # EFS: FileSystemId — last segment after '/'
    if resource_type == "AWS::EFS::FileSystem":
        if "/" in resource_id:
            return resource_id.rsplit("/", 1)[-1]
        return resource_id

    # Default: prefer name if available
    if name:
        return name
    return resource_id


def _get_ecs_cluster_name(resource_id: str) -> str:
    """Extract ECS cluster name from resource ID or ARN.

    ECS service ARNs: arn:aws:ecs:region:account:service/cluster-name/service-name
    """
    if "/" in resource_id:
        parts = resource_id.split("/")
        if len(parts) >= 2:
            return parts[-2]
    return ""


class MetricsService:
    """Service for fetching CloudWatch metrics."""

    async def get_resource_metrics(
        self,
        resource_id: str,
        resource_type: str,
        region: str,
        account_id: str,
        role_arn: str,
        external_id: str,
        period: str = "1h",
        name: str = "",
    ) -> MetricsResponse:
        """Get metrics for a specific resource."""
        cache_key = f"aws:metrics:{resource_id}:{period}"
        cached = await cache_get_json(cache_key)
        if isinstance(cached, dict):
            return MetricsResponse.model_validate(cached)

        metric_defs = RESOURCE_METRICS.get(resource_type, [])
        if not metric_defs:
            return MetricsResponse(
                resource_id=resource_id, resource_type=resource_type, period=period
            )

        time_delta = PERIOD_MAP.get(period, timedelta(hours=1))
        stat_period = STAT_PERIOD_MAP.get(period, 300)
        end_time = datetime.now(tz=UTC)
        start_time = end_time - time_delta

        try:
            # CloudFront metrics are only available in us-east-1
            if resource_type == "AWS::CloudFront::Distribution" and region == "global":
                effective_region = "us-east-1"
            else:
                effective_region = region

            client = await get_client(
                "cloudwatch", account_id, effective_region, role_arn, external_id
            )

            dim_value = _get_dimension_value(
                resource_id, resource_type, name
            )

            # Build metric data queries (batch up to 500 per call)
            queries: list[dict[str, Any]] = []
            for i, metric_def in enumerate(metric_defs):
                dimensions = [
                    {
                        "Name": metric_def["dim_name"],
                        "Value": dim_value,
                    },
                ]
                # Multi-dimension metrics (ECS ClusterName, OpenSearch ClientId, etc.)
                if "dim_name_2" in metric_def:
                    dim2_name = metric_def["dim_name_2"]
                    dim2_value = ""
                    if dim2_name == "ClusterName":
                        dim2_value = _get_ecs_cluster_name(resource_id)
                    elif dim2_name == "ClientId":
                        dim2_value = account_id
                    elif dim2_name == "StorageType":
                        dim2_value = (
                            "StandardStorage"
                            if metric_def["metric"] == "BucketSizeBytes"
                            else "AllStorageTypes"
                        )
                    elif dim2_name == "StorageClass":
                        dim2_value = "Total"
                    elif dim2_name == "Region":
                        dim2_value = "Global"
                    if dim2_value:
                        dimensions.append(
                            {"Name": dim2_name, "Value": dim2_value}
                        )

                queries.append({
                    "Id": f"m{i}",
                    "MetricStat": {
                        "Metric": {
                            "Namespace": metric_def["namespace"],
                            "MetricName": metric_def["metric"],
                            "Dimensions": dimensions,
                        },
                        "Period": stat_period,
                        "Stat": "Average",
                    },
                })

            response = await asyncio.to_thread(
                client.get_metric_data,
                MetricDataQueries=queries,
                StartTime=start_time,
                EndTime=end_time,
            )

            series_list: list[MetricSeries] = []
            results = response.get("MetricDataResults", [])
            for i, result in enumerate(results):
                timestamps = result.get("Timestamps", [])
                values = result.get("Values", [])
                data_points = [
                    MetricDataPoint(
                        timestamp=ts.isoformat() if hasattr(ts, "isoformat") else str(ts),
                        value=val,
                    )
                    for ts, val in sorted(zip(timestamps, values, strict=False))
                ]
                if i < len(metric_defs):
                    series_list.append(
                        MetricSeries(
                            metric_name=metric_defs[i]["metric"],
                            namespace=metric_defs[i]["namespace"],
                            unit=metric_defs[i].get("unit", ""),
                            data_points=data_points,
                        )
                    )

            metrics_response = MetricsResponse(
                resource_id=resource_id,
                resource_type=resource_type,
                period=period,
                series=series_list,
            )

            await cache_set_json(
                cache_key, metrics_response.model_dump(), ttl=METRICS_TTL
            )
            return metrics_response

        except Exception:
            logger.error(
                "Failed to fetch metrics for %s in %s", resource_id, region, exc_info=True
            )
            return MetricsResponse(
                resource_id=resource_id, resource_type=resource_type, period=period
            )

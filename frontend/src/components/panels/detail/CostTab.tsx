import { useMemo } from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  BarChart,
  Bar,
} from "recharts";
import { useCostSummary, useCostTrend } from "../../../lib/queries/costQueries";
import { Skeleton } from "../../ui/Skeleton";

/** Map AWS Config resource type prefixes to Cost Explorer service names.
 *  Names must match exactly what AWS Cost Explorer returns in the SERVICE dimension.
 *  Verified against: aws ce get-cost-and-usage --group-by Type=DIMENSION,Key=SERVICE
 */
const RESOURCE_TYPE_TO_CE_SERVICE: Record<string, string> = {
  "AWS::EC2": "Amazon Elastic Compute Cloud - Compute",
  "AWS::Lambda": "AWS Lambda",
  "AWS::S3": "Amazon Simple Storage Service",
  "AWS::RDS": "Amazon Relational Database Service",
  "AWS::DynamoDB": "Amazon DynamoDB",
  "AWS::ECS": "Amazon Elastic Container Service",
  "AWS::EKS": "Amazon Elastic Kubernetes Service",
  "AWS::ElasticLoadBalancing": "Amazon Elastic Load Balancing",
  "AWS::ElasticLoadBalancingV2": "Amazon Elastic Load Balancing",
  "AWS::CloudFront": "Amazon CloudFront",
  "AWS::SNS": "Amazon Simple Notification Service",
  "AWS::SQS": "Amazon Simple Queue Service",
  "AWS::KMS": "AWS Key Management Service",
  "AWS::Bedrock": "Amazon Bedrock Service",
  "AWS::SageMaker": "Amazon SageMaker",
  "AWS::Redshift": "Amazon Redshift",
  "AWS::ElastiCache": "Amazon ElastiCache",
  "AWS::Kinesis": "Amazon Kinesis",
  "AWS::StepFunctions": "AWS Step Functions",
  "AWS::ApiGateway": "Amazon API Gateway",
  "AWS::ApiGatewayV2": "Amazon API Gateway",
  "AWS::CloudWatch": "AmazonCloudWatch",
  "AWS::Config": "AWS Config",
  "AWS::IAM": "AWS Identity and Access Management",
  "AWS::SecretsManager": "AWS Secrets Manager",
  "AWS::SSM": "AWS Systems Manager",
  "AWS::Route53": "Amazon Route 53",
  "AWS::ECR": "Amazon EC2 Container Registry (ECR)",
  "AWS::CodeBuild": "CodeBuild",
  "AWS::CodePipeline": "AWS CodePipeline",
  "AWS::Glue": "AWS Glue",
  "AWS::Athena": "Amazon Athena",
  "AWS::OpenSearch": "Amazon OpenSearch Service",
  "AWS::OpenSearchService": "Amazon OpenSearch Service",
  "AWS::EFS": "Amazon Elastic File System",
  "AWS::WAFv2": "AWS WAF",
  "AWS::Backup": "AWS Backup",
  "AWS::CloudTrail": "AWS CloudTrail",
  "AWS::Inspector": "Amazon Inspector",
  "AWS::Detective": "Amazon Detective",
  "AWS::SecurityHub": "AWS Security Hub",
  "AWS::GuardDuty": "Amazon GuardDuty",
  "AWS::Cognito": "Amazon Cognito",
  "AWS::CloudFormation": "AWS CloudFormation",
  "AWS::WorkSpaces": "Amazon WorkSpaces",
  "AWS::QuickSight": "Amazon QuickSight",
  "AWS::ResilienceHub": "AWS Resilience Hub",
  "AWS::Macie": "Amazon Macie",
  "AWS::XRay": "AWS X-Ray",
  "AWS::ServiceCatalog": "AWS Service Catalog",
  "AWS::SecurityLake": "Amazon Security Lake",
};

function getServiceNameFromResourceType(resourceType: string): string | null {
  const prefix = resourceType.split("::").slice(0, 2).join("::");
  return RESOURCE_TYPE_TO_CE_SERVICE[prefix] ?? null;
}

interface CostTabProps {
  resourceType?: string;
}

export function CostTab({ resourceType = "" }: CostTabProps) {
  const ceServiceName = useMemo(
    () => getServiceNameFromResourceType(resourceType),
    [resourceType],
  );
  const { data: summary, isLoading: summaryLoading } = useCostSummary();
  const { data: trend, isLoading: trendLoading } = useCostTrend("30d", ceServiceName);

  if (summaryLoading || trendLoading) {
    return (
      <div className="space-y-4 p-4">
        <Skeleton className="h-6 w-32" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  // If we have a matching CE service name, show only that service's cost
  const matchedService = ceServiceName
    ? summary?.by_service.find(
        (s) => s.service_name.toLowerCase() === ceServiceName.toLowerCase(),
      )
    : null;

  const trendData =
    trend?.data_points.map((dp) => ({
      date: dp.date.slice(5), // MM-DD
      amount: dp.amount,
    })) ?? [];

  const serviceData =
    summary?.by_service.slice(0, 8).map((s) => ({
      name: s.service_name.replace("Amazon ", "").replace("AWS ", ""),
      amount: Math.round(s.amount * 100) / 100,
    })) ?? [];

  const displayLabel = ceServiceName
    ? `Estimated cost for ${ceServiceName.replace("Amazon ", "").replace("AWS ", "")}`
    : "Cost Overview (account-level)";

  return (
    <div className="space-y-4 p-4" data-testid="cost-tab">
      <div className="flex items-center gap-4">
        <h3 className="text-sm font-medium text-foreground">{displayLabel}</h3>
      </div>

      {matchedService && (
        <div className="flex gap-4 text-xs text-muted-foreground">
          <span>
            Service cost: <strong className="text-foreground">${matchedService.amount.toFixed(2)}</strong>/day
          </span>
          {summary?.as_of && (
            <span>As of {new Date(summary.as_of).toLocaleDateString()}</span>
          )}
        </div>
      )}

      {!matchedService && summary && (
        <>
          <div className="rounded-md border border-yellow-600/30 bg-yellow-950/30 px-3 py-2 text-xs text-yellow-400">
            Service-level cost not available for this resource type. Showing account-level cost.
          </div>
          <div className="flex flex-wrap gap-4 text-xs text-muted-foreground">
            <span>
              Daily avg: <strong className="text-foreground">${summary.total_daily.toFixed(2)}</strong>
            </span>
            <span>
              Monthly: <strong className="text-foreground">${summary.total_monthly.toFixed(2)}</strong>
            </span>
            {summary.as_of && (
              <span>As of {new Date(summary.as_of).toLocaleDateString()}</span>
            )}
          </div>
        </>
      )}

      {trendData.length > 0 && (
        <div className="rounded-lg border border-border p-3">
          <p className="mb-2 text-xs font-medium text-muted-foreground">
            30-Day Cost Trend{ceServiceName ? ` — ${ceServiceName.replace("Amazon ", "").replace("AWS ", "")}` : ""}
          </p>
          <ResponsiveContainer width="100%" height={180}>
            <AreaChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis
                dataKey="date"
                tick={{ fontSize: 10, fill: "#9ca3af" }}
                interval="preserveStartEnd"
              />
              <YAxis tick={{ fontSize: 10, fill: "#9ca3af" }} width={60} />
              <Tooltip
                contentStyle={{
                  background: "#1a1a2e",
                  border: "1px solid #374151",
                  borderRadius: 8,
                  fontSize: 12,
                }}
                formatter={(value) => [`$${Number(value).toFixed(2)}`, "Cost"]}
              />
              <Area
                type="monotone"
                dataKey="amount"
                stroke="#10b981"
                fill="#10b981"
                fillOpacity={0.15}
                strokeWidth={2}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}

      {serviceData.length > 0 && (
        <div className="rounded-lg border border-border p-3">
          <p className="mb-2 text-xs font-medium text-muted-foreground">Cost by Service</p>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={serviceData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis type="number" tick={{ fontSize: 10, fill: "#9ca3af" }} />
              <YAxis
                type="category"
                dataKey="name"
                tick={{ fontSize: 10, fill: "#9ca3af" }}
                width={120}
              />
              <Tooltip
                contentStyle={{
                  background: "#1a1a2e",
                  border: "1px solid #374151",
                  borderRadius: 8,
                  fontSize: 12,
                }}
                formatter={(value) => [`$${Number(value).toFixed(2)}`, "Cost"]}
              />
              <Bar dataKey="amount" fill="#3b82f6" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {trendData.length === 0 && serviceData.length === 0 && (
        <p className="py-8 text-center text-sm text-muted-foreground">
          Cost data unavailable. Ensure Cost Explorer is enabled and ce:GetCostAndUsage
          permission is granted.
        </p>
      )}
    </div>
  );
}

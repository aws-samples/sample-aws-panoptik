#!/usr/bin/env bash
set -euo pipefail

# Build Docker image, push to ECR, update ECS service
# Usage: ./scripts/deploy-backend.sh <env>

ENV="${1:-dev}"
REGION="us-east-1"
STACK_PREFIX="panoptik-${ENV}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=== Backend Deploy: env=${ENV} ==="

get_output() {
    aws cloudformation describe-stacks \
        --stack-name "${STACK_PREFIX}-compute" \
        --query "Stacks[0].Outputs[?OutputKey=='${1}'].OutputValue" \
        --output text \
        --region "${REGION}"
}

# Get ECR repo URI
ECR_URI=$(get_output "ECRRepositoryUri")
CLUSTER_NAME=$(get_output "ClusterName")
SERVICE_NAME=$(get_output "ServiceName")
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# Generate unique image tag (git SHA or timestamp fallback)
if git rev-parse --short HEAD &>/dev/null; then
    IMAGE_TAG=$(git rev-parse --short HEAD)
else
    IMAGE_TAG=$(date +%Y%m%d%H%M%S)
fi

echo "ECR: ${ECR_URI}"
echo "Tag: ${IMAGE_TAG}"
echo "Cluster: ${CLUSTER_NAME}"
echo "Service: ${SERVICE_NAME}"

# Check if image already exists in ECR (IMMUTABLE tags can't be re-pushed)
REPO_NAME=$(basename "${ECR_URI}")
if aws ecr describe-images --repository-name "${REPO_NAME}" --image-ids imageTag="${IMAGE_TAG}" --region "${REGION}" &>/dev/null; then
    echo ""
    echo "--- Image ${REPO_NAME}:${IMAGE_TAG} already exists in ECR — skipping build+push ---"
else
    # ECR Login
    echo ""
    echo "--- ECR Login ---"
    aws ecr get-login-password --region "${REGION}" | \
        docker login --username AWS --password-stdin "${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com"

    # Docker build (ARM64 for Fargate Graviton)
    echo ""
    echo "--- Building Docker image ---"
    docker build \
        --platform linux/arm64 \
        -t "${ECR_URI}:${IMAGE_TAG}" \
        -f "${ROOT_DIR}/backend/Dockerfile" \
        "${ROOT_DIR}/backend"

    # Push
    echo ""
    echo "--- Pushing to ECR ---"
    docker push "${ECR_URI}:${IMAGE_TAG}"
fi

# Get current task definition and create new revision with updated image
echo ""
echo "--- Updating task definition ---"
TASK_DEF_ARN=$(aws ecs describe-services \
    --cluster "${CLUSTER_NAME}" \
    --services "${SERVICE_NAME}" \
    --query "services[0].taskDefinition" \
    --output text \
    --region "${REGION}")

TASK_DEF_JSON=$(aws ecs describe-task-definition \
    --task-definition "${TASK_DEF_ARN}" \
    --query "taskDefinition" \
    --region "${REGION}")

# Create new task definition revision with updated image tag
NEW_TASK_DEF=$(echo "${TASK_DEF_JSON}" | \
    python3 -c "
import sys, json
td = json.load(sys.stdin)
# Update container image to new tag
for c in td['containerDefinitions']:
    img = c['image']
    c['image'] = img.rsplit(':', 1)[0] + ':${IMAGE_TAG}'
# Remove fields not accepted by register-task-definition
for key in ['taskDefinitionArn', 'revision', 'status', 'requiresAttributes', 'compatibilities', 'registeredAt', 'registeredBy']:
    td.pop(key, None)
print(json.dumps(td))
")

NEW_TASK_DEF_ARN=$(aws ecs register-task-definition \
    --cli-input-json "${NEW_TASK_DEF}" \
    --query "taskDefinition.taskDefinitionArn" \
    --output text \
    --region "${REGION}")

echo "New task definition: ${NEW_TASK_DEF_ARN}"

# Update service with new task definition
echo ""
echo "--- Updating ECS service ---"
aws ecs update-service \
    --cluster "${CLUSTER_NAME}" \
    --service "${SERVICE_NAME}" \
    --task-definition "${NEW_TASK_DEF_ARN}" \
    --force-new-deployment \
    --region "${REGION}" > /dev/null

echo "--- Updating CloudFormation ImageTag parameter ---"
aws cloudformation update-stack \
    --stack-name "${STACK_PREFIX}-compute" \
    --use-previous-template \
    --parameters \
        ParameterKey=EnvironmentName,UsePreviousValue=true \
        ParameterKey=VpcId,UsePreviousValue=true \
        ParameterKey=PublicSubnetA,UsePreviousValue=true \
        ParameterKey=PublicSubnetB,UsePreviousValue=true \
        ParameterKey=PrivateSubnetA,UsePreviousValue=true \
        ParameterKey=PrivateSubnetB,UsePreviousValue=true \
        ParameterKey=ALBSecurityGroupId,UsePreviousValue=true \
        ParameterKey=ECSSecurityGroupId,UsePreviousValue=true \
        ParameterKey=RedisEndpoint,UsePreviousValue=true \
        ParameterKey=CognitoUserPoolId,UsePreviousValue=true \
        ParameterKey=CognitoAppClientId,UsePreviousValue=true \
        ParameterKey=CorsOrigins,UsePreviousValue=true \
        "ParameterKey=ImageTag,ParameterValue=${IMAGE_TAG}" \
    --capabilities CAPABILITY_NAMED_IAM \
    --region "${REGION}" > /dev/null 2>&1 || echo "  (Stack update skipped — no CFN changes or already in progress)"

echo "--- Waiting for service stability ---"
aws ecs wait services-stable \
    --cluster "${CLUSTER_NAME}" \
    --services "${SERVICE_NAME}" \
    --region "${REGION}"

echo ""
echo "=== Backend deployed successfully ==="

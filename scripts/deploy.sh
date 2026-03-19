#!/usr/bin/env bash
set -euo pipefail
export AWS_PAGER=""

# Full deploy: validate templates, deploy stacks, build+push backend, build+upload frontend, create admin user
# Usage: ./scripts/deploy.sh <env>

ENV="${1:-dev}"
REGION="us-east-1"
STACK_PREFIX="panoptik-${ENV}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
TEMPLATES_DIR="${ROOT_DIR}/infrastructure/templates"

echo "=== Panoptik Full Deploy: env=${ENV}, region=${REGION} ==="

# 1. Check AWS credentials
echo ""
echo "--- Checking AWS credentials ---"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text --region "${REGION}")
echo "AWS Account: ${ACCOUNT_ID}"

# 2. Create/ensure S3 bucket for templates
TEMPLATES_BUCKET="${STACK_PREFIX}-templates-${ACCOUNT_ID}"
echo ""
echo "--- Ensuring templates bucket: ${TEMPLATES_BUCKET} ---"
if ! aws s3api head-bucket --bucket "${TEMPLATES_BUCKET}" --region "${REGION}" 2>/dev/null 1>/dev/null; then
    aws s3api create-bucket --bucket "${TEMPLATES_BUCKET}" --region "${REGION}" > /dev/null
    aws s3api put-bucket-versioning --bucket "${TEMPLATES_BUCKET}" --versioning-configuration Status=Enabled --region "${REGION}"
    echo "Created templates bucket"
else
    echo "Templates bucket already exists"
fi

# 3. Validate all CloudFormation templates
echo ""
echo "--- Validating CloudFormation templates ---"
for template in "${TEMPLATES_DIR}"/*.yaml; do
    name=$(basename "${template}")
    echo "  Validating ${name}..."
    aws cloudformation validate-template --template-body "file://${template}" --region "${REGION}" > /dev/null
done
echo "All templates valid"

# 4. Upload templates to S3
echo ""
echo "--- Uploading templates to S3 ---"
aws s3 sync "${TEMPLATES_DIR}/" "s3://${TEMPLATES_BUCKET}/templates/" --delete --region "${REGION}"
echo "Templates uploaded"

# 5. Deploy individual stacks (not nested — more control, easier debugging)
deploy_stack() {
    local stack_name="$1"
    local template_file="$2"
    shift 2
    local params=("$@")

    echo ""
    echo "--- Deploying ${stack_name} ---"

    local param_args=""
    if [ ${#params[@]} -gt 0 ]; then
        param_args="--parameters ${params[*]}"
    fi

    if aws cloudformation describe-stacks --stack-name "${stack_name}" --region "${REGION}" &>/dev/null; then
        echo "  Updating existing stack..."
        # shellcheck disable=SC2086
        if aws cloudformation update-stack \
            --stack-name "${stack_name}" \
            --template-body "file://${template_file}" \
            ${param_args} \
            --capabilities CAPABILITY_NAMED_IAM \
            --region "${REGION}" 2>/dev/null; then
            echo "  Waiting for update to complete..."
            aws cloudformation wait stack-update-complete --stack-name "${stack_name}" --region "${REGION}"
        else
            echo "  No updates needed (stack is up to date)"
        fi
    else
        echo "  Creating new stack..."
        # shellcheck disable=SC2086
        aws cloudformation create-stack \
            --stack-name "${stack_name}" \
            --template-body "file://${template_file}" \
            ${param_args} \
            --capabilities CAPABILITY_NAMED_IAM \
            --region "${REGION}" > /dev/null
        echo "  Waiting for creation to complete..."
        aws cloudformation wait stack-create-complete --stack-name "${stack_name}" --region "${REGION}"
    fi
    echo "  ${stack_name}: DONE"
}

get_output() {
    local stack_name="$1"
    local output_key="$2"
    aws cloudformation describe-stacks \
        --stack-name "${stack_name}" \
        --query "Stacks[0].Outputs[?OutputKey=='${output_key}'].OutputValue" \
        --output text \
        --region "${REGION}"
}

# Deploy network
deploy_stack "${STACK_PREFIX}-network" "${TEMPLATES_DIR}/network.yaml" \
    "ParameterKey=EnvironmentName,ParameterValue=${ENV}"

# Deploy storage (needs network outputs)
PRIVATE_SUBNET_A=$(get_output "${STACK_PREFIX}-network" "PrivateSubnetA")
PRIVATE_SUBNET_B=$(get_output "${STACK_PREFIX}-network" "PrivateSubnetB")
REDIS_SG=$(get_output "${STACK_PREFIX}-network" "RedisSecurityGroupId")

deploy_stack "${STACK_PREFIX}-storage" "${TEMPLATES_DIR}/storage.yaml" \
    "ParameterKey=EnvironmentName,ParameterValue=${ENV}" \
    "ParameterKey=PrivateSubnetA,ParameterValue=${PRIVATE_SUBNET_A}" \
    "ParameterKey=PrivateSubnetB,ParameterValue=${PRIVATE_SUBNET_B}" \
    "ParameterKey=RedisSecurityGroupId,ParameterValue=${REDIS_SG}"

# Deploy auth (no VPC dependency — can run in parallel with storage, but sequential for simplicity)
deploy_stack "${STACK_PREFIX}-auth" "${TEMPLATES_DIR}/auth.yaml" \
    "ParameterKey=EnvironmentName,ParameterValue=${ENV}"

# Get outputs from storage + auth + network for compute
VPC_ID=$(get_output "${STACK_PREFIX}-network" "VpcId")
PUBLIC_SUBNET_A=$(get_output "${STACK_PREFIX}-network" "PublicSubnetA")
PUBLIC_SUBNET_B=$(get_output "${STACK_PREFIX}-network" "PublicSubnetB")
ALB_SG=$(get_output "${STACK_PREFIX}-network" "ALBSecurityGroupId")
ECS_SG=$(get_output "${STACK_PREFIX}-network" "ECSSecurityGroupId")
REDIS_ENDPOINT=$(get_output "${STACK_PREFIX}-storage" "RedisEndpoint")
COGNITO_POOL_ID=$(get_output "${STACK_PREFIX}-auth" "UserPoolId")
COGNITO_CLIENT_ID=$(get_output "${STACK_PREFIX}-auth" "AppClientId")

# Pre-build backend Docker image so ECR has an image before ECS service starts.
# This solves the chicken-and-egg problem on fresh environments where the ECR repo
# is empty and the ECS service can't pull during initial stack creation.
#
# Strategy: Deploy compute stack in two phases.
#   Phase 1: Create the stack (ECR repo, ALB, IAM roles, etc.) — ECS service will
#            initially fail health checks but that's OK, we just need the ECR repo.
#   Phase 2: Build+push image, then deploy-backend.sh updates the ECS service.
#
# For existing stacks (re-deploy), the ECR repo already has images, so this is a no-op.

echo ""
echo "--- Preparing backend Docker image ---"
ECR_REPO_NAME="panoptik-${ENV}-backend"

# Generate image tag from git SHA
if git rev-parse --short HEAD &>/dev/null; then
    IMAGE_TAG=$(git rev-parse --short HEAD)
else
    IMAGE_TAG=$(date +%Y%m%d%H%M%S)
fi

# Check if ECR repo already has this image (skip build if so)
IMAGE_EXISTS=false
if aws ecr describe-images --repository-name "${ECR_REPO_NAME}" --image-ids imageTag="${IMAGE_TAG}" --region "${REGION}" &>/dev/null; then
    echo "  Image ${ECR_REPO_NAME}:${IMAGE_TAG} already exists in ECR — skipping build"
    IMAGE_EXISTS=true
else
    # Build now so image is ready to push after compute stack creates the ECR repo
    echo "  Building Docker image (tag: ${IMAGE_TAG})..."
    docker build --platform linux/arm64 \
        -t "${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/${ECR_REPO_NAME}:${IMAGE_TAG}" \
        -f "${ROOT_DIR}/backend/Dockerfile" \
        "${ROOT_DIR}/backend"
fi

# Deploy compute — custom flow for fresh deploys to handle the image chicken-and-egg:
# 1. Kick off stack creation (async)
# 2. Wait for ECR repo to exist
# 3. Push Docker image so ECS service can pull it
# 4. Wait for stack creation to complete
COMPUTE_STACK="${STACK_PREFIX}-compute"
COMPUTE_PARAMS=(
    "ParameterKey=EnvironmentName,ParameterValue=${ENV}"
    "ParameterKey=VpcId,ParameterValue=${VPC_ID}"
    "ParameterKey=PublicSubnetA,ParameterValue=${PUBLIC_SUBNET_A}"
    "ParameterKey=PublicSubnetB,ParameterValue=${PUBLIC_SUBNET_B}"
    "ParameterKey=PrivateSubnetA,ParameterValue=${PRIVATE_SUBNET_A}"
    "ParameterKey=PrivateSubnetB,ParameterValue=${PRIVATE_SUBNET_B}"
    "ParameterKey=ALBSecurityGroupId,ParameterValue=${ALB_SG}"
    "ParameterKey=ECSSecurityGroupId,ParameterValue=${ECS_SG}"
    "ParameterKey=RedisEndpoint,ParameterValue=${REDIS_ENDPOINT}"
    "ParameterKey=CognitoUserPoolId,ParameterValue=${COGNITO_POOL_ID}"
    "ParameterKey=CognitoAppClientId,ParameterValue=${COGNITO_CLIENT_ID}"
    "ParameterKey=ImageTag,ParameterValue=${IMAGE_TAG}"
)

echo ""
echo "--- Deploying ${COMPUTE_STACK} ---"

if aws cloudformation describe-stacks --stack-name "${COMPUTE_STACK}" --region "${REGION}" &>/dev/null; then
    # Existing stack — standard update (image already in ECR from previous deploys)
    echo "  Updating existing stack..."
    if aws cloudformation update-stack \
        --stack-name "${COMPUTE_STACK}" \
        --template-body "file://${TEMPLATES_DIR}/compute.yaml" \
        --parameters "${COMPUTE_PARAMS[@]}" \
        --capabilities CAPABILITY_NAMED_IAM \
        --region "${REGION}" 2>/dev/null; then
        echo "  Waiting for update to complete..."
        aws cloudformation wait stack-update-complete --stack-name "${COMPUTE_STACK}" --region "${REGION}"
    else
        echo "  No updates needed (stack is up to date)"
    fi
else
    # Fresh deploy — need to push image mid-creation
    echo "  Creating new stack..."
    aws cloudformation create-stack \
        --stack-name "${COMPUTE_STACK}" \
        --template-body "file://${TEMPLATES_DIR}/compute.yaml" \
        --parameters "${COMPUTE_PARAMS[@]}" \
        --capabilities CAPABILITY_NAMED_IAM \
        --region "${REGION}" > /dev/null

    if [ "${IMAGE_EXISTS}" = "false" ]; then
        # Wait for ECR repo to be created before pushing
        echo "  Waiting for ECR repository to be created..."
        for i in $(seq 1 60); do
            STATUS=$(aws cloudformation describe-stack-resource \
                --stack-name "${COMPUTE_STACK}" \
                --logical-resource-id ECRRepository \
                --query 'StackResourceDetail.ResourceStatus' \
                --output text --region "${REGION}" 2>/dev/null || echo "PENDING")
            if [ "${STATUS}" = "CREATE_COMPLETE" ]; then
                echo "  ECR repository ready — pushing image..."
                aws ecr get-login-password --region "${REGION}" | \
                    docker login --username AWS --password-stdin "${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com"
                docker push "${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/${ECR_REPO_NAME}:${IMAGE_TAG}"
                echo "  Image pushed: ${ECR_REPO_NAME}:${IMAGE_TAG}"
                break
            fi
            sleep 5
        done
    fi

    echo "  Waiting for stack creation to complete..."
    aws cloudformation wait stack-create-complete --stack-name "${COMPUTE_STACK}" --region "${REGION}"
fi
echo "  ${COMPUTE_STACK}: DONE"

# Get outputs from compute for frontend stack
ALB_DNS=$(get_output "${STACK_PREFIX}-compute" "ALBDnsName")
ACCESS_LOGS_BUCKET=$(get_output "${STACK_PREFIX}-compute" "AccessLogsBucketName")
ACCESS_LOGS_DOMAIN=$(get_output "${STACK_PREFIX}-compute" "AccessLogsBucketDomainName")

# Deploy frontend hosting
deploy_stack "${STACK_PREFIX}-frontend" "${TEMPLATES_DIR}/frontend-hosting.yaml" \
    "ParameterKey=EnvironmentName,ParameterValue=${ENV}" \
    "ParameterKey=ALBDnsName,ParameterValue=${ALB_DNS}" \
    "ParameterKey=AccessLogsBucketName,ParameterValue=${ACCESS_LOGS_BUCKET}" \
    "ParameterKey=AccessLogsBucketDomainName,ParameterValue=${ACCESS_LOGS_DOMAIN}"

# Re-deploy auth stack with CloudFront callback URLs (eliminates CFN drift on Cognito client)
CF_DOMAIN_AUTH=$(get_output "${STACK_PREFIX}-frontend" "DistributionDomainName")
deploy_stack "${STACK_PREFIX}-auth" "${TEMPLATES_DIR}/auth.yaml" \
    "ParameterKey=EnvironmentName,ParameterValue=${ENV}" \
    "ParameterKey=CallbackUrls,ParameterValue='http://localhost:5173/auth/callback,https://${CF_DOMAIN_AUTH}/auth/callback'" \
    "ParameterKey=LogoutUrls,ParameterValue='http://localhost:5173/login,https://${CF_DOMAIN_AUTH}/login'"

# Deploy WAF
deploy_stack "${STACK_PREFIX}-waf" "${TEMPLATES_DIR}/waf.yaml" \
    "ParameterKey=EnvironmentName,ParameterValue=${ENV}"

echo ""
echo "=== All CloudFormation stacks deployed ==="

# 6. Get all outputs
ECR_URI=$(get_output "${STACK_PREFIX}-compute" "ECRRepositoryUri")
CLUSTER_NAME=$(get_output "${STACK_PREFIX}-compute" "ClusterName")
SERVICE_NAME=$(get_output "${STACK_PREFIX}-compute" "ServiceName")
CF_DOMAIN=$(get_output "${STACK_PREFIX}-frontend" "DistributionDomainName")
CF_URL="https://${CF_DOMAIN}"
CF_DIST_ID=$(get_output "${STACK_PREFIX}-frontend" "DistributionId")
S3_BUCKET=$(get_output "${STACK_PREFIX}-frontend" "BucketName")
COGNITO_DOMAIN=$(get_output "${STACK_PREFIX}-auth" "CognitoDomain")

# 7. Deploy backend
echo ""
echo "--- Deploying backend ---"
"${SCRIPT_DIR}/deploy-backend.sh" "${ENV}"

# 8. Deploy frontend
echo ""
echo "--- Deploying frontend ---"
"${SCRIPT_DIR}/deploy-frontend.sh" "${ENV}"

# 9. Create admin user (if not exists)
echo ""
echo "--- Creating admin user ---"
TEMP_PASSWORD="Panoptik-Admin-$(date +%s | shasum -a 256 | head -c 8)!A1"
if aws cognito-idp admin-get-user \
    --user-pool-id "${COGNITO_POOL_ID}" \
    --username admin@panoptik.local \
    --region "${REGION}" &>/dev/null; then
    echo "Admin user already exists"
else
    aws cognito-idp admin-create-user \
        --user-pool-id "${COGNITO_POOL_ID}" \
        --username admin@panoptik.local \
        --user-attributes Name=email,Value=admin@panoptik.local Name=email_verified,Value=true \
        --temporary-password "${TEMP_PASSWORD}" \
        --region "${REGION}"

    aws cognito-idp admin-add-user-to-group \
        --user-pool-id "${COGNITO_POOL_ID}" \
        --username admin@panoptik.local \
        --group-name panoptik-admin \
        --region "${REGION}"

    # Store temp password in SSM
    aws ssm put-parameter \
        --name "/panoptik/${ENV}/admin-temp-password" \
        --value "${TEMP_PASSWORD}" \
        --type SecureString \
        --overwrite \
        --region "${REGION}"

    echo "Admin user created. Temp password stored in SSM: /panoptik/${ENV}/admin-temp-password"
fi

# 10. Store outputs in SSM
echo ""
echo "--- Storing outputs in SSM ---"
aws ssm put-parameter --name "/panoptik/${ENV}/alb-url" --value "http://${ALB_DNS}" --type String --overwrite --region "${REGION}"
aws ssm put-parameter --name "/panoptik/${ENV}/cloudfront-url" --value "${CF_URL}" --type String --overwrite --region "${REGION}"
aws ssm put-parameter --name "/panoptik/${ENV}/cognito-domain" --value "${COGNITO_DOMAIN}" --type String --overwrite --region "${REGION}"
aws ssm put-parameter --name "/panoptik/${ENV}/cognito-pool-id" --value "${COGNITO_POOL_ID}" --type String --overwrite --region "${REGION}"
aws ssm put-parameter --name "/panoptik/${ENV}/cognito-client-id" --value "${COGNITO_CLIENT_ID}" --type String --overwrite --region "${REGION}"

# 11. Summary
echo ""
echo "============================================"
echo "  Panoptik ${ENV} Deploy Complete"
echo "============================================"
echo "  Frontend URL:  ${CF_URL}"
echo "  API URL:       http://${ALB_DNS}/api/health"
echo "  Cognito:       ${COGNITO_DOMAIN}"
echo "  User Pool ID:  ${COGNITO_POOL_ID}"
echo "  Client ID:     ${COGNITO_CLIENT_ID}"
echo "  ECR Repo:      ${ECR_URI}"
echo "  Admin password: aws ssm get-parameter --name /panoptik/${ENV}/admin-temp-password --with-decryption --query Parameter.Value --output text"
echo "============================================"

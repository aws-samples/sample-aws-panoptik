#!/usr/bin/env bash
set -euo pipefail

# Build frontend, sync to S3, invalidate CloudFront
# Usage: ./scripts/deploy-frontend.sh <env>

ENV="${1:-dev}"
REGION="us-east-1"
STACK_PREFIX="panoptik-${ENV}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
FRONTEND_DIR="${ROOT_DIR}/frontend"

echo "=== Frontend Deploy: env=${ENV} ==="

get_output() {
    local stack="$1"
    local key="$2"
    aws cloudformation describe-stacks \
        --stack-name "${STACK_PREFIX}-${stack}" \
        --query "Stacks[0].Outputs[?OutputKey=='${key}'].OutputValue" \
        --output text \
        --region "${REGION}"
}

# Get stack outputs
S3_BUCKET=$(get_output "frontend" "BucketName")
CF_DIST_ID=$(get_output "frontend" "DistributionId")
CF_DOMAIN=$(get_output "frontend" "DistributionDomainName")
COGNITO_POOL_ID=$(get_output "auth" "UserPoolId")
COGNITO_CLIENT_ID=$(get_output "auth" "AppClientId")
COGNITO_DOMAIN=$(get_output "auth" "CognitoDomain")

CF_URL="https://${CF_DOMAIN}"

echo "S3 Bucket: ${S3_BUCKET}"
echo "CloudFront: ${CF_DIST_ID} (${CF_DOMAIN})"

# Create .env.production
echo ""
echo "--- Writing .env.production ---"
cat > "${FRONTEND_DIR}/.env.production" <<EOF
VITE_API_BASE_URL=
VITE_COGNITO_USER_POOL_ID=${COGNITO_POOL_ID}
VITE_COGNITO_APP_CLIENT_ID=${COGNITO_CLIENT_ID}
VITE_COGNITO_DOMAIN=${COGNITO_DOMAIN}
VITE_COGNITO_REDIRECT_URI=${CF_URL}/auth/callback
EOF
echo "Environment variables written"

# Build frontend
echo ""
echo "--- Building frontend ---"
cd "${FRONTEND_DIR}"
npm ci
npm run build
cd "${ROOT_DIR}"

# Sync to S3
echo ""
echo "--- Syncing to S3 ---"
aws s3 sync "${FRONTEND_DIR}/dist/" "s3://${S3_BUCKET}/" --delete --region "${REGION}"

# Invalidate CloudFront
echo ""
echo "--- Invalidating CloudFront ---"
INVALIDATION_ID=$(aws cloudfront create-invalidation \
    --distribution-id "${CF_DIST_ID}" \
    --paths "/*" \
    --query "Invalidation.Id" \
    --output text)
echo "Invalidation: ${INVALIDATION_ID}"

echo ""
echo "=== Frontend deployed: ${CF_URL} ==="

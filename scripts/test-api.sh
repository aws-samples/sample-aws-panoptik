#!/usr/bin/env bash
# =============================================================================
# test-api.sh — Automated API test script for AWS Panoptik
#
# Tests all major API endpoints against the deployed environment.
# Authenticates via Cognito, discovers resources dynamically, and compares
# API responses with AWS CLI ground truth.
#
# Usage:
#   ./scripts/test-api.sh              # Run all tests
#   ./scripts/test-api.sh --fail-fast  # Stop on first failure
#
# Requires:
#   - .env file with TEST_USERNAME and TEST_PASSWORD
#   - AWS CLI configured with appropriate permissions
#   - jq installed
#   - curl installed
# =============================================================================
set -uo pipefail

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
ENV_FILE="${PROJECT_DIR}/.env"

FAIL_FAST=false
if [[ "${1:-}" == "--fail-fast" ]]; then
    FAIL_FAST=true
fi

# Prerequisite checks
for cmd in curl jq python3 aws; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "ERROR: $cmd is required but not found"; exit 1; }
done

# Counters
PASS=0
FAIL=0
WARN=0
TOTAL=0
FAILURES=()
LAST_BODY=""
LAST_HTTP_CODE=""

# Cleanup trap — remove temp files and unset secrets on exit
cleanup() {
    unset JWT_TOKEN AUTH_RESULT TEST_PASSWORD 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
print_summary() {
    echo ""
    echo -e "${BOLD}=====================================================${NC}"
    echo -e "${BOLD}  TEST SUMMARY${NC}"
    echo -e "${BOLD}=====================================================${NC}"
    echo -e "  ${GREEN}PASSED:${NC}   $PASS"
    echo -e "  ${RED}FAILED:${NC}   $FAIL"
    echo -e "  ${YELLOW}WARNINGS:${NC} $WARN"
    echo -e "  ${BLUE}TOTAL:${NC}    $TOTAL"
    echo -e "${BOLD}=====================================================${NC}"

    if [[ ${#FAILURES[@]} -gt 0 ]]; then
        echo ""
        echo -e "${RED}${BOLD}Failures:${NC}"
        for f in "${FAILURES[@]}"; do
            echo -e "  ${RED}-${NC} $f"
        done
    fi

    echo ""
    if [[ $FAIL -eq 0 ]]; then
        echo -e "${GREEN}${BOLD}ALL TESTS PASSED${NC}"
    else
        echo -e "${RED}${BOLD}$FAIL TEST(S) FAILED${NC}"
    fi
}

log_header() {
    echo ""
    echo -e "${BLUE}${BOLD}=== $1 ===${NC}"
}

log_pass() {
    ((PASS++))
    ((TOTAL++))
    echo -e "  ${GREEN}[PASS]${NC} $1"
}

log_fail() {
    ((FAIL++))
    ((TOTAL++))
    FAILURES+=("$1: $2")
    echo -e "  ${RED}[FAIL]${NC} $1 — $2"
    if $FAIL_FAST; then
        print_summary
        exit 1
    fi
}

log_warn() {
    ((WARN++))
    ((TOTAL++))
    echo -e "  ${YELLOW}[WARN]${NC} $1"
}

log_info() {
    echo -e "  ${BLUE}[INFO]${NC} $1"
}

# Make an authenticated API request. Returns HTTP status code.
# Captures response in LAST_BODY and LAST_HTTP_CODE without writing to disk.
api_get() {
    local path="$1"
    local url="${BASE_URL}${path}"
    local response

    response=$(curl -s -w '\n%{http_code}' \
        -H "Authorization: Bearer ${JWT_TOKEN}" \
        -H "Content-Type: application/json" \
        --max-time 30 \
        "$url" 2>/dev/null)

    LAST_HTTP_CODE=$(echo "$response" | tail -1)
    LAST_BODY=$(echo "$response" | sed '$d')
    echo "$LAST_HTTP_CODE"
}

# Test an endpoint: expect a specific HTTP status
# Usage: test_endpoint <test_name> <path> <expected_status>
test_endpoint() {
    local name="$1"
    local path="$2"
    local expected="${3:-200}"

    local code
    code=$(api_get "$path")

    if [[ "$code" == "$expected" ]]; then
        log_pass "$name (HTTP $code)"
    else
        log_fail "$name" "expected HTTP $expected, got $code"
    fi
}

# URL-encode a string (for resource IDs containing special characters)
urlencode() {
    python3 -c "import urllib.parse, sys; print(urllib.parse.quote(sys.argv[1], safe=''))" "$1"
}

# ---------------------------------------------------------------------------
# Load environment
# ---------------------------------------------------------------------------
log_header "Loading Environment"

if [[ ! -f "$ENV_FILE" ]]; then
    echo -e "${RED}ERROR: .env file not found at $ENV_FILE${NC}"
    echo "Create a .env file with TEST_USERNAME and TEST_PASSWORD"
    exit 1
fi

# Parse .env safely — no arbitrary code execution
while IFS='=' read -r key value; do
    # Skip comments and blank lines
    [[ -z "$key" || "$key" =~ ^[[:space:]]*# ]] && continue
    # Strip leading/trailing whitespace from key
    key=$(echo "$key" | xargs)
    # Strip surrounding quotes from value
    value="${value%\"}"
    value="${value#\"}"
    value="${value%\'}"
    value="${value#\'}"
    # Only export valid variable names
    if [[ "$key" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
        export "$key=$value"
    fi
done < "$ENV_FILE"

# Validate required variables
if [[ -z "${TEST_USERNAME:-}" || -z "${TEST_PASSWORD:-}" ]]; then
    echo -e "${RED}ERROR: TEST_USERNAME and TEST_PASSWORD must be set in .env${NC}"
    exit 1
fi

log_info "Environment loaded from $ENV_FILE"

# ---------------------------------------------------------------------------
# Discover CloudFormation outputs
# ---------------------------------------------------------------------------
log_header "Discovering CloudFormation Outputs"

USER_POOL_ID=$(aws cloudformation describe-stacks \
    --stack-name panoptik-dev-auth \
    --query "Stacks[0].Outputs[?OutputKey=='UserPoolId'].OutputValue" \
    --output text 2>/dev/null || echo "")

CLIENT_ID=$(aws cloudformation describe-stacks \
    --stack-name panoptik-dev-auth \
    --query "Stacks[0].Outputs[?OutputKey=='AppClientId'].OutputValue" \
    --output text 2>/dev/null || echo "")

CF_DOMAIN=$(aws cloudformation describe-stacks \
    --stack-name panoptik-dev-frontend \
    --query "Stacks[0].Outputs[?OutputKey=='DistributionDomainName'].OutputValue" \
    --output text 2>/dev/null || echo "")

if [[ -z "$USER_POOL_ID" || -z "$CLIENT_ID" || -z "$CF_DOMAIN" ]]; then
    echo -e "${RED}ERROR: Could not discover CloudFormation outputs.${NC}"
    echo "  USER_POOL_ID=$USER_POOL_ID"
    echo "  CLIENT_ID=$CLIENT_ID"
    echo "  CF_DOMAIN=$CF_DOMAIN"
    echo "Ensure panoptik-dev-auth and panoptik-dev-frontend stacks are deployed."
    exit 1
fi

BASE_URL="https://${CF_DOMAIN}/api"

log_info "User Pool ID: $USER_POOL_ID"
log_info "Client ID:    $CLIENT_ID"
log_info "Base URL:     $BASE_URL"

# ---------------------------------------------------------------------------
# Authenticate via Cognito
# ---------------------------------------------------------------------------
log_header "Authenticating via Cognito"

AUTH_RESULT=$(aws cognito-idp admin-initiate-auth \
    --user-pool-id "$USER_POOL_ID" \
    --client-id "$CLIENT_ID" \
    --auth-flow ADMIN_USER_PASSWORD_AUTH \
    --auth-parameters "USERNAME=${TEST_USERNAME},PASSWORD=${TEST_PASSWORD}" \
    --output json 2>/dev/null || echo "")

if [[ -z "$AUTH_RESULT" ]]; then
    echo -e "${RED}ERROR: Cognito authentication failed.${NC}"
    echo "Verify TEST_USERNAME and TEST_PASSWORD in .env are correct."
    exit 1
fi

JWT_TOKEN=$(echo "$AUTH_RESULT" | jq -r '.AuthenticationResult.IdToken // empty')
CHALLENGE=$(echo "$AUTH_RESULT" | jq -r '.ChallengeName // empty')
unset AUTH_RESULT  # Clear sensitive auth response from memory

if [[ -z "$JWT_TOKEN" ]]; then
    if [[ -n "$CHALLENGE" ]]; then
        echo -e "${RED}ERROR: Auth challenge required: $CHALLENGE${NC}"
        echo "Complete the challenge manually first (e.g., set permanent password)."
    else
        echo -e "${RED}ERROR: No IdToken in auth response.${NC}"
    fi
    exit 1
fi

log_info "JWT token acquired (${#JWT_TOKEN} chars)"

# ---------------------------------------------------------------------------
# A. Health Check
# ---------------------------------------------------------------------------
log_header "A. Health Check"
test_endpoint "GET /api/health" "/health"

# ---------------------------------------------------------------------------
# B. Regions
# ---------------------------------------------------------------------------
log_header "B. Regions"
api_get "/regions" > /dev/null

if [[ "$LAST_HTTP_CODE" == "200" ]]; then
    REGION_COUNT=$(echo "$LAST_BODY" | jq '.regions | length' 2>/dev/null || echo "0")
    log_pass "GET /api/regions (HTTP 200, $REGION_COUNT regions)"

    # Ground truth: compare with AWS Config aggregated resource counts
    CLI_REGIONS=$(aws configservice describe-configuration-aggregators \
        --query 'ConfigurationAggregators[0].AccountAggregationSources[0].AllAwsRegions' \
        --output text 2>/dev/null || echo "")

    if [[ "$CLI_REGIONS" == "True" ]]; then
        log_info "Config aggregator covers all regions — count comparison skipped (API filters to active regions)"
    elif [[ -n "$CLI_REGIONS" ]]; then
        log_info "Config aggregator region info: $CLI_REGIONS"
    else
        log_warn "Could not query Config aggregator for ground truth comparison"
    fi
else
    log_fail "GET /api/regions" "HTTP $LAST_HTTP_CODE"
fi

# ---------------------------------------------------------------------------
# C. Resources List
# ---------------------------------------------------------------------------
log_header "C. Resources List"

# Fetch multiple pages to collect diverse resource types
ALL_ITEMS="[]"
for PAGE in 1 2 3 4 5 6 7; do
    api_get "/regions/us-east-1/resources?pageSize=200&page=${PAGE}" > /dev/null
    if [[ "$LAST_HTTP_CODE" != "200" ]]; then
        break
    fi
    PAGE_ITEMS=$(echo "$LAST_BODY" | jq '.items // []' 2>/dev/null || echo "[]")
    PAGE_LEN=$(echo "$PAGE_ITEMS" | jq 'length' 2>/dev/null || echo "0")
    ALL_ITEMS=$(echo "$ALL_ITEMS $PAGE_ITEMS" | jq -s 'add' 2>/dev/null || echo "$ALL_ITEMS")
    if [[ "$PAGE_LEN" -lt 200 ]]; then
        break
    fi
done

RESOURCE_COUNT=$(echo "$ALL_ITEMS" | jq 'length' 2>/dev/null || echo "0")
TOTAL_FROM_API=$(echo "$LAST_BODY" | jq '.total // 0' 2>/dev/null || echo "0")

if [[ "$RESOURCE_COUNT" -gt 0 ]]; then
    log_pass "GET /api/regions/us-east-1/resources (HTTP 200, $RESOURCE_COUNT fetched, $TOTAL_FROM_API total)"

    # Count unique resource types
    TYPE_COUNT=$(echo "$ALL_ITEMS" | jq '[.[].resource_type] | unique | length' 2>/dev/null || echo "0")
    log_info "Found $TYPE_COUNT unique resource types"

    # Check if alarm_description is populated for any resource
    ALARM_RESOURCES=$(echo "$ALL_ITEMS" | jq '[.[] | select(.alarm_description != null and .alarm_description != "")] | length' 2>/dev/null || echo "0")
    if [[ "$ALARM_RESOURCES" -gt 0 ]]; then
        log_info "Resources with active alarms: $ALARM_RESOURCES"
    else
        log_info "No resources with active alarms (alarm_description empty)"
    fi

    # Ground truth: AWS Config resource counts
    CLI_RESOURCE_COUNT=$(aws configservice get-discovered-resource-counts \
        --query 'totalDiscoveredResources' \
        --output text 2>/dev/null || echo "")

    if [[ -n "$CLI_RESOURCE_COUNT" && "$CLI_RESOURCE_COUNT" != "None" ]]; then
        log_info "AWS Config total resources (all regions): $CLI_RESOURCE_COUNT, API us-east-1: $TOTAL_FROM_API"
    else
        log_warn "Could not query Config for ground truth resource count"
    fi
else
    log_fail "GET /api/regions/us-east-1/resources" "no items returned (HTTP $LAST_HTTP_CODE)"
fi

# ---------------------------------------------------------------------------
# Helper: Find a resource ID by type from the collected items
# ---------------------------------------------------------------------------
find_resource_id() {
    local resource_type="$1"
    echo "$ALL_ITEMS" | jq -r \
        --arg t "$resource_type" \
        '.[]? | select(.resource_type == $t) | .resource_id' \
        2>/dev/null | head -1
}

find_resource_name() {
    local resource_type="$1"
    echo "$ALL_ITEMS" | jq -r \
        --arg t "$resource_type" \
        '.[]? | select(.resource_type == $t) | .name' \
        2>/dev/null | head -1
}

# ---------------------------------------------------------------------------
# D. Resource Detail (BUG-71 verification — ARN with slashes)
# ---------------------------------------------------------------------------
log_header "D. Resource Detail (BUG-71: ARN encoding)"

# Find an ECS service (ARNs contain slashes)
ECS_SERVICE_ID=$(find_resource_id "AWS::ECS::Service")
if [[ -n "$ECS_SERVICE_ID" ]]; then
    ENCODED_ID=$(urlencode "$ECS_SERVICE_ID")
    test_endpoint "GET /api/resources/{ecs_service_id} (BUG-71)" "/resources/${ENCODED_ID}"
else
    log_warn "No ECS Service found in us-east-1 — trying Lambda"
    LAMBDA_ID=$(find_resource_id "AWS::Lambda::Function")
    if [[ -n "$LAMBDA_ID" ]]; then
        ENCODED_ID=$(urlencode "$LAMBDA_ID")
        test_endpoint "GET /api/resources/{lambda_id}" "/resources/${ENCODED_ID}"
    else
        log_warn "No resources found for detail test"
    fi
fi

# Also test a resource whose ARN has multiple slashes (if available)
ECS_TASK_ID=$(find_resource_id "AWS::ECS::TaskDefinition")
if [[ -n "$ECS_TASK_ID" ]]; then
    ENCODED_ID=$(urlencode "$ECS_TASK_ID")
    test_endpoint "GET /api/resources/{ecs_task_def} (multi-slash ARN)" "/resources/${ENCODED_ID}"
fi

# ---------------------------------------------------------------------------
# E. Metrics (for every type in RESOURCE_METRICS)
# ---------------------------------------------------------------------------
log_header "E. Metrics"

METRIC_TYPES=(
    "AWS::EC2::Instance"
    "AWS::RDS::DBInstance"
    "AWS::Lambda::Function"
    "AWS::ElasticLoadBalancingV2::LoadBalancer"
    "AWS::DynamoDB::Table"
    "AWS::ECS::Service"
    "AWS::S3::Bucket"
    "AWS::ECS::Cluster"
    "AWS::OpenSearch::Domain"
    "AWS::ElastiCache::CacheCluster"
    "AWS::ApiGateway::RestApi"
    "AWS::CloudFront::Distribution"
    "AWS::SNS::Topic"
    "AWS::SQS::Queue"
    "AWS::Kinesis::Stream"
)

METRICS_TESTED=0
METRICS_SKIPPED=0
# Track which resource types returned metrics data (for cross-check with logs)
# Use space-delimited string instead of associative array (bash 3.2 compat)
METRICS_WITH_DATA=""

for rtype in "${METRIC_TYPES[@]}"; do
    RID=$(find_resource_id "$rtype")
    SHORT_TYPE="${rtype##*::}"

    if [[ -z "$RID" ]]; then
        log_warn "Metrics: No $SHORT_TYPE found — skipped"
        ((METRICS_SKIPPED++))
        continue
    fi

    ENCODED_RID=$(urlencode "$RID")
    api_get "/resources/metrics?resource_id=${ENCODED_RID}&period=7d" > /dev/null

    if [[ "$LAST_HTTP_CODE" == "200" ]]; then
        METRIC_COUNT=$(echo "$LAST_BODY" | jq '.metrics | length' 2>/dev/null || echo "0")
        log_pass "Metrics $SHORT_TYPE (HTTP 200, $METRIC_COUNT metrics)"
        ((METRICS_TESTED++))
        if [[ "$METRIC_COUNT" -gt 0 ]]; then
            METRICS_WITH_DATA="${METRICS_WITH_DATA} ${SHORT_TYPE}"
        fi
    else
        log_fail "Metrics $SHORT_TYPE" "HTTP $LAST_HTTP_CODE for resource $RID"
    fi
done

log_info "Metrics: $METRICS_TESTED tested, $METRICS_SKIPPED skipped (no resources)"

# Ground truth: Lambda invocations
log_header "E.1 Metrics Ground Truth — Lambda"

LAMBDA_NAME=$(find_resource_name "AWS::Lambda::Function")

if [[ -n "$LAMBDA_NAME" ]]; then
    END_TIME=$(date -u +%Y-%m-%dT%H:%M:%S 2>/dev/null || date -u +%Y-%m-%dT%H:%M:%S)
    START_TIME=$(date -u -v-7d +%Y-%m-%dT%H:%M:%S 2>/dev/null || date -u -d '7 days ago' +%Y-%m-%dT%H:%M:%S 2>/dev/null || echo "")

    if [[ -n "$START_TIME" ]]; then
        CLI_INVOCATIONS=$(aws cloudwatch get-metric-statistics \
            --namespace AWS/Lambda \
            --metric-name Invocations \
            --dimensions "Name=FunctionName,Value=${LAMBDA_NAME}" \
            --start-time "$START_TIME" \
            --end-time "$END_TIME" \
            --period 604800 \
            --statistics Sum \
            --query 'Datapoints[0].Sum' \
            --output text 2>/dev/null || echo "N/A")

        log_info "Lambda '$LAMBDA_NAME' invocations (7d CLI): $CLI_INVOCATIONS"
    else
        log_warn "Could not compute start time for Lambda ground truth"
    fi
else
    log_warn "No Lambda function found for ground truth comparison"
fi

# ---------------------------------------------------------------------------
# F. Logs (for every type in LOG_GROUP_MAPPINGS)
# ---------------------------------------------------------------------------
log_header "F. Logs"

LOG_TYPES=(
    "AWS::Lambda::Function"
    "AWS::ECS::Service"      # BUG-71: tests task-definition log group discovery path
    "AWS::RDS::DBInstance"
    "AWS::ApiGateway::RestApi"
    "AWS::ECS::Cluster"
    "AWS::OpenSearch::Domain"
)

LOGS_TESTED=0
LOGS_SKIPPED=0
# Track which resource types returned 0 log events (for cross-check with metrics)
# Use space-delimited string instead of associative array (bash 3.2 compat)
LOGS_WITH_ZERO=""

for rtype in "${LOG_TYPES[@]}"; do
    RID=$(find_resource_id "$rtype")
    SHORT_TYPE="${rtype##*::}"

    if [[ -z "$RID" ]]; then
        log_warn "Logs: No $SHORT_TYPE found — skipped"
        ((LOGS_SKIPPED++))
        continue
    fi

    ENCODED_RID=$(urlencode "$RID")
    api_get "/resources/logs?resource_id=${ENCODED_RID}&limit=10" > /dev/null

    if [[ "$LAST_HTTP_CODE" == "200" ]]; then
        LOG_COUNT=$(echo "$LAST_BODY" | jq '.events | length' 2>/dev/null || echo "0")
        log_pass "Logs $SHORT_TYPE (HTTP 200, $LOG_COUNT events)"
        ((LOGS_TESTED++))
        if [[ "$LOG_COUNT" -eq 0 ]]; then
            LOGS_WITH_ZERO="${LOGS_WITH_ZERO} ${SHORT_TYPE}"
        fi
    else
        log_fail "Logs $SHORT_TYPE" "HTTP $LAST_HTTP_CODE for resource $RID"
    fi
done

log_info "Logs: $LOGS_TESTED tested, $LOGS_SKIPPED skipped (no resources)"

# ---------------------------------------------------------------------------
# F.1 Cross-check: Metrics vs Logs (informational WARNs)
# ---------------------------------------------------------------------------
log_header "F.1 Metrics-vs-Logs Cross-Check"

CROSS_CHECK_TYPES=(
    "AWS::Lambda::Function"
    "AWS::ECS::Service"
    "AWS::ECS::Cluster"
    "AWS::OpenSearch::Domain"
    "AWS::ApiGateway::RestApi"
    "AWS::RDS::DBInstance"
)

CROSS_ISSUES=0
for rtype in "${CROSS_CHECK_TYPES[@]}"; do
    SHORT_TYPE="${rtype##*::}"
    has_metrics=false
    has_zero_logs=false
    [[ "$METRICS_WITH_DATA" == *"$SHORT_TYPE"* ]] && has_metrics=true
    [[ "$LOGS_WITH_ZERO" == *"$SHORT_TYPE"* ]] && has_zero_logs=true
    if $has_metrics && $has_zero_logs; then
        log_warn "$SHORT_TYPE has metrics but 0 logs — possible log group pattern mismatch"
        ((CROSS_ISSUES++))
    elif $has_metrics && ! $has_zero_logs; then
        log_info "$SHORT_TYPE: metrics present, logs present — consistent"
    fi
done

if [[ "$CROSS_ISSUES" -eq 0 ]]; then
    log_info "No metrics-vs-logs mismatches detected"
fi

# ---------------------------------------------------------------------------
# G. Activity (CloudTrail)
# ---------------------------------------------------------------------------
log_header "G. Activity"

LAMBDA_ID=$(find_resource_id "AWS::Lambda::Function")
if [[ -n "$LAMBDA_ID" ]]; then
    ENCODED_RID=$(urlencode "$LAMBDA_ID")
    api_get "/resources/activity?resource_id=${ENCODED_RID}&days=7" > /dev/null

    if [[ "$LAST_HTTP_CODE" == "200" ]]; then
        EVENT_COUNT=$(echo "$LAST_BODY" | jq '.events | length' 2>/dev/null || echo "0")
        log_pass "Activity Lambda (HTTP 200, $EVENT_COUNT events)"
    else
        log_fail "Activity Lambda" "HTTP $LAST_HTTP_CODE"
    fi
else
    log_warn "No Lambda function found for activity test"
fi

# ---------------------------------------------------------------------------
# H. Security
# ---------------------------------------------------------------------------
log_header "H. Security"

test_endpoint "GET /api/security/summary" "/security/summary"

# Security context for a resource
LAMBDA_ID=$(find_resource_id "AWS::Lambda::Function")
if [[ -n "$LAMBDA_ID" ]]; then
    ENCODED_RID=$(urlencode "$LAMBDA_ID")
    test_endpoint "GET /api/resources/security-context (Lambda)" "/resources/security-context?resource_id=${ENCODED_RID}"
else
    log_warn "No Lambda for security-context test"
fi

# Ground truth: Security Hub findings count
CLI_FINDINGS=$(aws securityhub get-findings \
    --max-items 1 \
    --query 'length(Findings)' \
    --output text 2>/dev/null | head -1 || echo "N/A")

if [[ "$CLI_FINDINGS" != "N/A" ]]; then
    API_FINDINGS=$(echo "$LAST_BODY" | jq '.total_findings // "N/A"' 2>/dev/null || echo "N/A")
    log_info "Security Hub findings — CLI: $CLI_FINDINGS (first page), API summary queried above"
else
    log_warn "Could not query Security Hub for ground truth"
fi

# ---------------------------------------------------------------------------
# I. Cost
# ---------------------------------------------------------------------------
log_header "I. Cost"

test_endpoint "GET /api/costs/summary" "/costs/summary"
test_endpoint "GET /api/costs/trend?period=7d" "/costs/trend?period=7d"

# ---------------------------------------------------------------------------
# J. Additional Endpoints (bonus coverage)
# ---------------------------------------------------------------------------
log_header "J. Additional Endpoints"

test_endpoint "GET /api/drift/summary" "/drift/summary"
test_endpoint "GET /api/capacity/summary" "/capacity/summary"
test_endpoint "GET /api/containers/clusters" "/containers/clusters"
test_endpoint "GET /api/finops/summary" "/finops/summary"
test_endpoint "GET /api/compliance/frameworks" "/compliance/frameworks"
test_endpoint "GET /api/network/vpcs" "/network/vpcs"
test_endpoint "GET /api/dr/scorecard" "/dr/scorecard"
test_endpoint "GET /api/tags/compliance" "/tags/compliance"

# ---------------------------------------------------------------------------
# K. Resource Detail Endpoints (BUG-62C verification)
# ---------------------------------------------------------------------------
log_header "K. Resource Detail Endpoints (BUG-62C verification)"

# Use a Lambda function resource (should exist)
TEST_RID=$(find_resource_id "AWS::Lambda::Function")
if [[ -n "$TEST_RID" ]]; then
    ENCODED_RID=$(urlencode "$TEST_RID")

    test_endpoint "GET /resources/detail (query param)" "/resources/detail?resource_id=${ENCODED_RID}"
    test_endpoint "GET /resources/alarms (query param)" "/resources/alarms?resource_id=${ENCODED_RID}"
    test_endpoint "GET /resources/security-groups (query param)" "/resources/security-groups?resource_id=${ENCODED_RID}"
    test_endpoint "GET /resources/dependencies (query param)" "/resources/dependencies?resource_id=${ENCODED_RID}"
    test_endpoint "GET /resources/findings (query param)" "/resources/findings?resource_id=${ENCODED_RID}"
    test_endpoint "GET /resources/blast-radius (query param)" "/resources/blast-radius?resource_id=${ENCODED_RID}"
    test_endpoint "GET /resources/history (query param)" "/resources/history?resource_id=${ENCODED_RID}"
    test_endpoint "GET /resources/annotations (query param)" "/resources/annotations?resource_id=${ENCODED_RID}"
    test_endpoint "GET /resources/security-context (query param)" "/resources/security-context?resource_id=${ENCODED_RID}"

    # Capacity forecast and DR detail (also migrated in BUG-62C)
    test_endpoint "GET /capacity/forecast (query param)" "/capacity/forecast?resource_id=${ENCODED_RID}"
    test_endpoint "GET /dr/resources/detail (query param)" "/dr/resources/detail?resource_id=${ENCODED_RID}"
else
    log_warn "No Lambda function found for detail endpoint tests"
fi

# Also test with an ECS Service (ARN with slashes — the whole point of BUG-62C)
ECS_RID=$(find_resource_id "AWS::ECS::Service")
if [[ -n "$ECS_RID" ]]; then
    ENCODED_ECS=$(urlencode "$ECS_RID")
    test_endpoint "GET /resources/detail (ECS ARN with slashes)" "/resources/detail?resource_id=${ENCODED_ECS}"
    test_endpoint "GET /resources/alarms (ECS ARN)" "/resources/alarms?resource_id=${ENCODED_ECS}"
    test_endpoint "GET /resources/findings (ECS ARN)" "/resources/findings?resource_id=${ENCODED_ECS}"
else
    log_warn "No ECS Service found for slash-ARN tests"
fi

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print_summary

if [[ $FAIL -gt 0 ]]; then
    exit 1
fi
exit 0

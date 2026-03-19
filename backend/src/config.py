"""Application configuration via Pydantic Settings."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    environment: str = "dev"
    log_level: str = "INFO"
    # Production Redis should use rediss:// for TLS
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:5173"
    backend_port: int = 8000

    # AWS settings
    aws_role_arn: str = ""
    aws_external_id: str = ""
    aws_region: str = "us-east-1"
    accounts_config_path: str = "accounts.dev.json"

    # Cognito auth
    cognito_user_pool_id: str = ""
    cognito_app_client_id: str = ""
    cognito_region: str = "us-east-1"

    # CloudTrail cache
    cloudtrail_cache_ttl: int = 900  # 15 minutes

    # Multi-account mode
    multi_account_mode: str = "config"  # "config" or "organizations"

    # Amazon Bedrock AI (NL search + incident analysis)
    bedrock_model_id: str = "global.anthropic.claude-sonnet-4-6"
    bedrock_region: str = "us-east-1"

    # DynamoDB
    dynamodb_table_prefix: str = "panoptik"

    # Tag compliance
    required_tags: str = "Environment,Team,CostCenter"

    # FinOps collection interval (minutes)
    finops_collection_interval: int = 60

    # Incident Commander
    incident_collection_interval: int = 2  # minutes
    incident_ttl: int = 86400  # 24 hours

    # Drift collection interval (minutes)
    drift_collection_interval: int = 60

    # Compliance collection interval (minutes)
    compliance_collection_interval: int = 60

    # ECS collection interval (minutes)
    ecs_collection_interval: int = 5

    # Network topology collection interval (minutes)
    network_collection_interval: int = 5

    # Capacity forecast collection interval (minutes)
    capacity_collection_interval: int = 30

    # DR readiness collection interval (minutes)
    dr_collection_interval: int = 60

    # Scheduler
    scheduler_enabled: bool = True

    model_config = {"env_prefix": "", "case_sensitive": False}

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def is_dev(self) -> bool:
        """Check if running in development mode."""
        return self.environment == "dev"


settings = Settings()

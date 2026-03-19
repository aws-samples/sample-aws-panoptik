"""Tests for DR readiness service: grading and criteria logic."""

import pytest

from src.models.dr import DRGrade
from src.services.dr_service import grade_from_score


class TestGradeFromScore:
    """Tests for the grade_from_score function."""

    def test_grade_A(self) -> None:
        """Score >= 90 returns grade A."""
        assert grade_from_score(100.0) == DRGrade.A
        assert grade_from_score(90.0) == DRGrade.A

    def test_grade_B(self) -> None:
        """Score 80-89 returns grade B."""
        assert grade_from_score(85.0) == DRGrade.B
        assert grade_from_score(80.0) == DRGrade.B

    def test_grade_C(self) -> None:
        """Score 70-79 returns grade C."""
        assert grade_from_score(75.0) == DRGrade.C
        assert grade_from_score(70.0) == DRGrade.C

    def test_grade_D(self) -> None:
        """Score 60-69 returns grade D."""
        assert grade_from_score(65.0) == DRGrade.D
        assert grade_from_score(60.0) == DRGrade.D

    def test_grade_F(self) -> None:
        """Score < 60 returns grade F."""
        assert grade_from_score(59.9) == DRGrade.F
        assert grade_from_score(0.0) == DRGrade.F

    def test_grade_boundary_89(self) -> None:
        """Score 89.9 returns grade B."""
        assert grade_from_score(89.9) == DRGrade.B

    def test_grade_boundary_79(self) -> None:
        """Score 79.9 returns grade C."""
        assert grade_from_score(79.9) == DRGrade.C

    def test_grade_boundary_69(self) -> None:
        """Score 69.9 returns grade D."""
        assert grade_from_score(69.9) == DRGrade.D


class TestDRCriteria:
    """Tests for DR criteria assessment via the collector's compute_status."""

    def test_rds_fully_protected(self) -> None:
        """RDS with all three criteria met scores 100 (grade A)."""
        from src.collectors.dr_collector import DRCollector

        collector = DRCollector()
        status = collector._compute_status(
            resource_id="db-prod",
            resource_type="AWS::RDS::DBInstance",
            region="us-east-1",
            account_id="123456789012",
            backup_enabled=True,
            replication_enabled=True,
            multi_az=True,
        )
        assert status["score"] == pytest.approx(100.0, abs=0.1)
        assert status["grade"] == "A"
        assert status["gaps"] == []

    def test_rds_no_backup(self) -> None:
        """RDS without backup scores 66.7 (2/3 criteria, grade D)."""
        from src.collectors.dr_collector import DRCollector

        collector = DRCollector()
        status = collector._compute_status(
            resource_id="db-prod",
            resource_type="AWS::RDS::DBInstance",
            region="us-east-1",
            account_id="123456789012",
            backup_enabled=False,
            replication_enabled=True,
            multi_az=True,
        )
        assert status["score"] == pytest.approx(66.7, abs=0.1)
        assert status["grade"] == "D"
        assert "Automated Backups" in status["gaps"]

    def test_rds_nothing_enabled(self) -> None:
        """RDS with nothing enabled scores 0 (grade F)."""
        from src.collectors.dr_collector import DRCollector

        collector = DRCollector()
        status = collector._compute_status(
            resource_id="db-prod",
            resource_type="AWS::RDS::DBInstance",
            region="us-east-1",
            account_id="123456789012",
            backup_enabled=False,
            replication_enabled=False,
            multi_az=False,
        )
        assert status["score"] == pytest.approx(0.0, abs=0.1)
        assert status["grade"] == "F"
        assert len(status["gaps"]) == 3

    def test_s3_fully_protected(self) -> None:
        """S3 with versioning + replication scores 100 (grade A)."""
        from src.collectors.dr_collector import DRCollector

        collector = DRCollector()
        status = collector._compute_status(
            resource_id="my-bucket",
            resource_type="AWS::S3::Bucket",
            region="us-east-1",
            account_id="123456789012",
            backup_enabled=True,
            replication_enabled=True,
            multi_az=True,
        )
        assert status["score"] == pytest.approx(100.0, abs=0.1)
        assert status["grade"] == "A"

    def test_dynamodb_with_pitr_only(self) -> None:
        """DynamoDB with only PITR scores 50 (grade F)."""
        from src.collectors.dr_collector import DRCollector

        collector = DRCollector()
        status = collector._compute_status(
            resource_id="my-table",
            resource_type="AWS::DynamoDB::Table",
            region="us-east-1",
            account_id="123456789012",
            backup_enabled=True,
            replication_enabled=False,
            multi_az=True,
        )
        assert status["score"] == pytest.approx(50.0, abs=0.1)
        assert status["grade"] == "F"
        assert "Global Tables" in status["gaps"]

    def test_dynamodb_fully_protected(self) -> None:
        """DynamoDB with PITR + global tables scores 100 (grade A)."""
        from src.collectors.dr_collector import DRCollector

        collector = DRCollector()
        status = collector._compute_status(
            resource_id="my-table",
            resource_type="AWS::DynamoDB::Table",
            region="us-east-1",
            account_id="123456789012",
            backup_enabled=True,
            replication_enabled=True,
            multi_az=True,
        )
        assert status["score"] == pytest.approx(100.0, abs=0.1)
        assert status["grade"] == "A"

    def test_ecs_fully_protected(self) -> None:
        """ECS with desired >= 2 and multi-AZ scores 100 (grade A)."""
        from src.collectors.dr_collector import DRCollector

        collector = DRCollector()
        status = collector._compute_status(
            resource_id="my-service",
            resource_type="AWS::ECS::Service",
            region="us-east-1",
            account_id="123456789012",
            backup_enabled=True,
            replication_enabled=False,
            multi_az=True,
        )
        assert status["score"] == pytest.approx(100.0, abs=0.1)
        assert status["grade"] == "A"

    def test_ecs_single_task(self) -> None:
        """ECS with desired < 2 and single AZ scores 0 (grade F)."""
        from src.collectors.dr_collector import DRCollector

        collector = DRCollector()
        status = collector._compute_status(
            resource_id="my-service",
            resource_type="AWS::ECS::Service",
            region="us-east-1",
            account_id="123456789012",
            backup_enabled=False,
            replication_enabled=False,
            multi_az=False,
        )
        assert status["score"] == pytest.approx(0.0, abs=0.1)
        assert status["grade"] == "F"

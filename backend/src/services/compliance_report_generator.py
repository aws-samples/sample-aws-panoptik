"""CSV-only compliance report generator."""

from __future__ import annotations

import csv
import io

from src.models.compliance import ComplianceEvaluation


def generate_csv_report(evaluation: ComplianceEvaluation) -> str:
    """Generate a CSV compliance report from an evaluation result."""
    output = io.StringIO()
    writer = csv.writer(output)

    # Header metadata rows
    writer.writerow(["Compliance Report"])
    writer.writerow(["Framework", evaluation.framework_name])
    writer.writerow(["Framework ID", evaluation.framework_id])
    writer.writerow(["Evaluated At", evaluation.evaluated_at])
    writer.writerow(["Overall Grade", evaluation.grade.value])
    writer.writerow(
        ["Compliance Percentage", f"{evaluation.compliance_percentage:.1f}%"]
    )
    writer.writerow(
        [
            "Total Controls",
            evaluation.total_controls,
            "Passing",
            evaluation.passing,
            "Failing",
            evaluation.failing,
        ]
    )
    writer.writerow([])

    # Column headers
    writer.writerow(
        [
            "Control ID",
            "Name",
            "Status",
            "Severity",
            "Category",
            "Affected Resources",
            "Remediation",
        ]
    )

    # Data rows
    for control in evaluation.controls:
        writer.writerow(
            [
                control.control_id,
                control.name,
                control.status,
                control.severity,
                control.category,
                control.affected_resource_count,
                control.remediation,
            ]
        )

    return output.getvalue()

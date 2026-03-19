import { Link } from "react-router-dom";
import type { VpcSummary } from "../../../types/network";

interface VpcListTableProps {
  vpcs: VpcSummary[];
}

export function VpcListTable({ vpcs }: VpcListTableProps) {
  return (
    <div className="overflow-x-auto rounded border border-border">
      <table className="w-full text-sm" data-testid="vpc-list-table">
        <thead>
          <tr className="border-b border-border bg-muted/50 text-left text-xs font-medium text-muted-foreground">
            <th className="px-4 py-2">VPC ID</th>
            <th className="px-4 py-2">Name</th>
            <th className="px-4 py-2">CIDR</th>
            <th className="px-4 py-2">Region</th>
            <th className="px-4 py-2">State</th>
            <th className="px-4 py-2">Subnets</th>
            <th className="px-4 py-2">Default</th>
          </tr>
        </thead>
        <tbody>
          {vpcs.map((vpc) => (
            <tr
              key={vpc.vpc_id}
              className="border-b border-border last:border-b-0 hover:bg-muted/30"
            >
              <td className="px-4 py-2">
                <Link
                  to={`/network/${encodeURIComponent(vpc.vpc_id)}`}
                  className="text-blue-400 hover:underline"
                >
                  {vpc.vpc_id}
                </Link>
              </td>
              <td className="px-4 py-2 text-foreground">{vpc.name || "-"}</td>
              <td className="px-4 py-2 font-mono text-xs text-foreground">
                {vpc.cidr_block}
              </td>
              <td className="px-4 py-2 text-muted-foreground">{vpc.region}</td>
              <td className="px-4 py-2">
                <span
                  className={
                    vpc.state === "available"
                      ? "text-green-400"
                      : "text-yellow-400"
                  }
                >
                  {vpc.state}
                </span>
              </td>
              <td className="px-4 py-2 text-center text-foreground">
                {vpc.subnet_count}
              </td>
              <td className="px-4 py-2 text-center text-muted-foreground">
                {vpc.is_default ? "Yes" : "No"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

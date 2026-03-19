export interface SecurityGroupRule {
  protocol: string;
  from_port: number;
  to_port: number;
  cidr_ranges: string[];
  prefix_list_ids: string[];
  security_groups: string[];
  description: string;
}

export interface VpcSummary {
  vpc_id: string;
  cidr_block: string;
  state: string;
  region: string;
  account_id: string;
  is_default: boolean;
  name: string;
  subnet_count: number;
}

export interface SubnetSummary {
  subnet_id: string;
  vpc_id: string;
  cidr_block: string;
  availability_zone: string;
  state: string;
  map_public_ip: boolean;
  available_ips: number;
  name: string;
}

export interface InternetGatewaySummary {
  igw_id: string;
  vpc_id: string;
  state: string;
  name: string;
}

export interface NatGatewaySummary {
  nat_gw_id: string;
  vpc_id: string;
  subnet_id: string;
  state: string;
  connectivity_type: string;
  name: string;
}

export interface RouteTableAssociation {
  association_id: string;
  subnet_id: string;
  is_main: boolean;
}

export interface RouteEntry {
  destination: string;
  target: string;
  state: string;
}

export interface RouteTableSummary {
  route_table_id: string;
  vpc_id: string;
  associations: RouteTableAssociation[];
  routes: RouteEntry[];
  name: string;
}

export interface SecurityGroupSummary {
  group_id: string;
  group_name: string;
  vpc_id: string;
  description: string;
  inbound_rules: SecurityGroupRule[];
  outbound_rules: SecurityGroupRule[];
}

export interface NetworkTopology {
  vpc: VpcSummary;
  subnets: SubnetSummary[];
  internet_gateways: InternetGatewaySummary[];
  nat_gateways: NatGatewaySummary[];
  route_tables: RouteTableSummary[];
  security_groups: SecurityGroupSummary[];
}

export interface NetworkGraphNode {
  id: string;
  label: string;
  resource_type: string;
  parent: string;
  metadata: Record<string, string>;
}

export interface NetworkGraphEdge {
  source: string;
  target: string;
  label: string;
  style: string;
}

export interface NetworkTopologyGraph {
  nodes: NetworkGraphNode[];
  edges: NetworkGraphEdge[];
}

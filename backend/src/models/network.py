"""Pydantic models for VPC network topology data."""

from pydantic import BaseModel, Field


class SecurityGroupRule(BaseModel):
    """A single inbound or outbound rule in a security group."""

    protocol: str = ""
    from_port: int = -1
    to_port: int = -1
    cidr_ranges: list[str] = Field(default_factory=list)
    prefix_list_ids: list[str] = Field(default_factory=list)
    security_groups: list[str] = Field(default_factory=list)
    description: str = ""


class VpcSummary(BaseModel):
    """Summary of a VPC."""

    vpc_id: str
    cidr_block: str = ""
    state: str = ""
    region: str = ""
    account_id: str = ""
    is_default: bool = False
    name: str = ""
    subnet_count: int = 0


class SubnetSummary(BaseModel):
    """Summary of a subnet."""

    subnet_id: str
    vpc_id: str = ""
    cidr_block: str = ""
    availability_zone: str = ""
    state: str = ""
    map_public_ip: bool = False
    available_ips: int = 0
    name: str = ""


class InternetGatewaySummary(BaseModel):
    """Summary of an internet gateway."""

    igw_id: str
    vpc_id: str = ""
    state: str = ""
    name: str = ""


class NatGatewaySummary(BaseModel):
    """Summary of a NAT gateway."""

    nat_gw_id: str
    vpc_id: str = ""
    subnet_id: str = ""
    state: str = ""
    connectivity_type: str = ""
    name: str = ""


class RouteTableAssociation(BaseModel):
    """A route table association to a subnet or VPC."""

    association_id: str = ""
    subnet_id: str = ""
    is_main: bool = False


class RouteEntry(BaseModel):
    """A single route in a route table."""

    destination: str = ""
    target: str = ""
    state: str = ""


class RouteTableSummary(BaseModel):
    """Summary of a route table."""

    route_table_id: str
    vpc_id: str = ""
    associations: list[RouteTableAssociation] = Field(default_factory=list)
    routes: list[RouteEntry] = Field(default_factory=list)
    name: str = ""


class SecurityGroupSummary(BaseModel):
    """Summary of a security group with rules."""

    group_id: str
    group_name: str = ""
    vpc_id: str = ""
    description: str = ""
    inbound_rules: list[SecurityGroupRule] = Field(default_factory=list)
    outbound_rules: list[SecurityGroupRule] = Field(default_factory=list)


class NetworkTopology(BaseModel):
    """Full network topology for a VPC."""

    vpc: VpcSummary
    subnets: list[SubnetSummary] = Field(default_factory=list)
    internet_gateways: list[InternetGatewaySummary] = Field(default_factory=list)
    nat_gateways: list[NatGatewaySummary] = Field(default_factory=list)
    route_tables: list[RouteTableSummary] = Field(default_factory=list)
    security_groups: list[SecurityGroupSummary] = Field(default_factory=list)


class NetworkGraphNode(BaseModel):
    """A node in the network topology graph (Cytoscape-ready)."""

    id: str
    label: str = ""
    resource_type: str = ""
    parent: str = ""
    metadata: dict[str, str] = Field(default_factory=dict)


class NetworkGraphEdge(BaseModel):
    """An edge in the network topology graph."""

    source: str
    target: str
    label: str = ""
    style: str = "solid"


class NetworkTopologyGraph(BaseModel):
    """Cytoscape-ready graph data for a VPC topology."""

    nodes: list[NetworkGraphNode] = Field(default_factory=list)
    edges: list[NetworkGraphEdge] = Field(default_factory=list)

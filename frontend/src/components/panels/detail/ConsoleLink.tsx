interface ConsoleLinkProps {
  resourceType: string;
  resourceId: string;
  resourceName: string;
  region: string;
}

function buildConsoleUrl(
  resourceType: string,
  resourceId: string,
  resourceName: string,
  region: string,
): string {
  switch (resourceType) {
    case "AWS::EC2::Instance":
      return `https://${region}.console.aws.amazon.com/ec2/v2/home?region=${region}#InstanceDetails:instanceId=${resourceId}`;
    case "AWS::RDS::DBInstance":
      return `https://${region}.console.aws.amazon.com/rds/home?region=${region}#database:id=${resourceName}`;
    case "AWS::Lambda::Function":
      return `https://${region}.console.aws.amazon.com/lambda/home?region=${region}#/functions/${resourceName}`;
    case "AWS::S3::Bucket":
      return `https://s3.console.aws.amazon.com/s3/buckets/${resourceName}`;
    case "AWS::DynamoDB::Table":
      return `https://${region}.console.aws.amazon.com/dynamodbv2/home?region=${region}#table?name=${resourceName}`;
    default:
      return `https://${region}.console.aws.amazon.com/console/home?region=${region}`;
  }
}

export function ConsoleLink({
  resourceType,
  resourceId,
  resourceName,
  region,
}: ConsoleLinkProps) {
  const url = buildConsoleUrl(resourceType, resourceId, resourceName, region);

  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      className="inline-flex items-center gap-1 text-xs text-blue-400 hover:text-blue-300"
    >
      Open in AWS Console
      <span aria-hidden="true">&rarr;</span>
    </a>
  );
}

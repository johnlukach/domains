from aws_cdk import (
    RemovalPolicy,
    aws_cloudfront as _cloudfront,
    aws_logs as _logs,
)

from constructs import Construct


_CLOUDFRONT_ACCESS_LOG_FIELDS = [
    'date',
    'time',
    'x-edge-location',
    'c-ip',
    'cs-method',
    'cs(Host)',
    'x-host-header',
    'cs-uri-stem',
    'cs-protocol',
    'cs-protocol-version',
    'sc-status',
    'x-edge-result-type',
    'x-edge-response-result-type',
    'x-edge-detailed-result-type',
    'x-edge-request-id',
    'time-taken',
    'time-to-first-byte',
    'cs-bytes',
    'sc-bytes',
    'cs(User-Agent)',
    'x-forwarded-for',
    'ssl-protocol',
    'ssl-cipher',
]


def add_cloudfront_access_logs(
    scope: Construct,
    name: str,
    distribution: _cloudfront.IDistribution,
) -> None:
    log_group = _logs.LogGroup(
        scope, f'{name}AccessLogs',
        log_group_name = f'/aws/vendedlogs/cloudfront/{name}',
        retention = _logs.RetentionDays.THIRTEEN_MONTHS,
        removal_policy = RemovalPolicy.RETAIN
    )

    destination = _logs.CfnDeliveryDestination(
        scope, f'{name}AccessLogDestination',
        name = f'cloudfront-{name}',
        destination_resource_arn = log_group.log_group_arn,
        delivery_destination_type = 'CWL',
        output_format = 'json'
    )

    source = _logs.CfnDeliverySource(
        scope, f'{name}AccessLogSource',
        name = f'cloudfront-{name}',
        resource_arn = distribution.distribution_arn,
        log_type = 'ACCESS_LOGS'
    )

    _logs.CfnDelivery(
        scope, f'{name}AccessLogDelivery',
        delivery_destination_arn = destination.attr_arn,
        delivery_source_name = source.ref,
        record_fields = _CLOUDFRONT_ACCESS_LOG_FIELDS
    )

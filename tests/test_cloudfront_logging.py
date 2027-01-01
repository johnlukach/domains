import os
import unittest

os.environ.setdefault('JSII_RUNTIME_PACKAGE_CACHE_ROOT', os.path.expanduser('~/.jsii-package-cache'))

from aws_cdk import App, Environment
from aws_cdk.assertions import Template

from domains.domains_4n6ircom import Domains4n6irCom
from domains.domains_lostmediumcom import DomainsLostMediumCom
from domains.domains_lukachio import DomainsLukachIo
from domains.domains_lukachnet import DomainsLukachNet


ACCESS_LOG_FIELDS = [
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


class CloudFrontLoggingTest(unittest.TestCase):
    def test_all_distributions_deliver_selected_fields_to_13_month_log_groups(self):
        stacks = [
            (Domains4n6irCom, 'Domains4n6irCom', 4),
            (DomainsLostMediumCom, 'DomainsLostMediumCom', 2),
            (DomainsLukachIo, 'DomainsLukachIo', 2),
            (DomainsLukachNet, 'DomainsLukachNet', 2),
        ]

        for stack_type, stack_id, distribution_count in stacks:
            with self.subTest(stack=stack_id):
                app = App()
                stack = stack_type(
                    app, stack_id,
                    env=Environment(account='123456789012', region='us-east-1')
                )
                template = Template.from_stack(stack)

                self.assertEqual(
                    len(template.find_resources('AWS::CloudFront::Distribution')),
                    distribution_count
                )
                self.assertEqual(
                    len(template.find_resources('AWS::Logs::DeliverySource')),
                    distribution_count
                )
                self.assertEqual(
                    len(template.find_resources('AWS::Logs::DeliveryDestination')),
                    distribution_count
                )
                deliveries = template.find_resources('AWS::Logs::Delivery')
                self.assertEqual(len(deliveries), distribution_count)
                self.assertTrue(all(
                    delivery['Properties']['RecordFields'] == ACCESS_LOG_FIELDS
                    for delivery in deliveries.values()
                ))

                log_groups = [
                    resource['Properties']
                    for resource in template.find_resources('AWS::Logs::LogGroup').values()
                    if resource['Properties'].get('LogGroupName', '').startswith(
                        '/aws/vendedlogs/cloudfront/'
                    )
                ]
                self.assertEqual(len(log_groups), distribution_count)
                self.assertTrue(all(
                    group['RetentionInDays'] == 400
                    for group in log_groups
                ))

                destinations = template.find_resources('AWS::Logs::DeliveryDestination')
                self.assertTrue(all(
                    destination['Properties']['OutputFormat'] == 'json'
                    and destination['Properties']['DeliveryDestinationType'] == 'CWL'
                    for destination in destinations.values()
                ))


if __name__ == '__main__':
    unittest.main()

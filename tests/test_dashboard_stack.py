import os
import unittest

os.environ.setdefault('JSII_RUNTIME_PACKAGE_CACHE_ROOT', os.path.expanduser('~/.jsii-package-cache'))

from aws_cdk import App, Environment
from aws_cdk.assertions import Match, Template

from domains.domains_4n6ircom import Domains4n6irCom


class DashboardStackTest(unittest.TestCase):
    def test_notify_ses_dkim_records(self):
        app = App()
        stack = Domains4n6irCom(
            app, 'Test', env=Environment(account='123456789012', region='us-east-1')
        )
        template = Template.from_stack(stack)
        for token in (
            'rvrq3mguf735ez5llqupcwtpg6xvtp3s',
            'pcwdvzu3mkcwtanmje7m2pewqwrkulcy',
            'dcg7t4xjdogsl475ltru4xlcex5mgdgg',
            '5yvnx2kfetjc2dmskkcijk5jsqmrhhpf',
            'lrk7sfakh2jehrcbjvjrvoljdxdh3qq4',
            'p7o7bz2rczvi5bzjwogkhlw6w27lfwbh',
            'evck4pilv6op2u7ru344glgkulouz7ku',
            'gijzx3ackj6ih2lxujaowi2ga4llihds',
            'scklm4kzfw6mffb2msot6tpwhzzfksh6',
        ):
            template.has_resource_properties('AWS::Route53::RecordSet', {
                'Name': f'{token}._domainkey.4n6ir.com.',
                'Type': 'CNAME',
                'ResourceRecords': [f'{token}.dkim.amazonses.com'],
            })

    def test_indicator_distribution_forwards_uncached_requests_to_lambda_url(self):
        app = App()
        stack = Domains4n6irCom(
            app, 'Test', env=Environment(account='123456789012', region='us-east-1')
        )
        template = Template.from_stack(stack)
        distributions = template.find_resources('AWS::CloudFront::Distribution', {
            'Properties': {
                'DistributionConfig': Match.object_like({'Aliases': ['ioc.4n6ir.com']}),
            },
        })
        self.assertEqual(len(distributions), 1)
        distribution_id, distribution = next(iter(distributions.items()))
        config = distribution['Properties']['DistributionConfig']
        self.assertEqual(config['Origins'][0]['DomainName'],
                         'qc4i24rllovi3tbzavosjmv2ku0idwzj.lambda-url.us-east-2.on.aws')
        self.assertEqual(config['Origins'][0]['CustomOriginConfig']['OriginProtocolPolicy'], 'https-only')
        self.assertEqual(config['Origins'][0]['CustomOriginConfig']['OriginReadTimeout'], 120)
        controls = template.find_resources('AWS::CloudFront::OriginAccessControl', {
            'Properties': {'OriginAccessControlConfig': Match.object_like({
                'OriginAccessControlOriginType': 'lambda',
                'SigningBehavior': 'always',
                'SigningProtocol': 'sigv4',
            })},
        })
        self.assertEqual(len(controls), 3)
        control_id = next(
            resource_id for resource_id, control in controls.items()
            if control['Properties']['OriginAccessControlConfig']['Name'] == 'ioc-4n6ir-com'
        )
        self.assertEqual(config['Origins'][0]['OriginAccessControlId'],
                         {'Fn::GetAtt': [control_id, 'Id']})
        behavior = config['DefaultCacheBehavior']
        self.assertEqual(behavior['CachePolicyId'], '4135ea2d-6df8-44a3-9df3-4b5a84be39ad')
        self.assertEqual(behavior['OriginRequestPolicyId'], 'b689b0a8-53d0-40ab-baf2-68738e2966ac')
        self.assertEqual(behavior['ViewerProtocolPolicy'], 'redirect-to-https')
        self.assertEqual(behavior['AllowedMethods'],
                         ['GET', 'HEAD', 'OPTIONS', 'PUT', 'PATCH', 'POST', 'DELETE'])
        self.assertTrue(config['IPV6Enabled'])
        self.assertEqual({error['ErrorCode'] for error in config['CustomErrorResponses']},
                         {400, 403, 404, 405, 414, 416, 500, 501, 502, 503, 504})
        self.assertTrue(all(error['ErrorCachingMinTTL'] == 0
                            for error in config['CustomErrorResponses']))
        template.has_resource_properties('AWS::CertificateManager::Certificate', {
            'DomainName': 'ioc.4n6ir.com',
            'ValidationMethod': 'DNS',
        })
        for record_type in ['A', 'AAAA']:
            template.has_resource_properties('AWS::Route53::RecordSet', {
                'Name': 'ioc.4n6ir.com.',
                'Type': record_type,
                'AliasTarget': {
                    'DNSName': {'Fn::GetAtt': [distribution_id, 'DomainName']},
                    'HostedZoneId': Match.any_value(),
                },
            })
        self.assertEqual(template.find_resources('AWS::Route53::RecordSet', {
            'Properties': Match.object_like({'Name': 'ioc.4n6ir.com.', 'Type': 'CNAME'}),
        }), {})
        template.has_output('IocDistributionArn', {
            'Value': Match.any_value(),
        })

    def test_iam_distribution_forwards_uncached_requests_to_lambda_url(self):
        app = App()
        stack = Domains4n6irCom(
            app, 'Test', env=Environment(account='123456789012', region='us-east-1')
        )
        template = Template.from_stack(stack)
        distributions = template.find_resources('AWS::CloudFront::Distribution', {
            'Properties': {
                'DistributionConfig': Match.object_like({'Aliases': ['iam.4n6ir.com']}),
            },
        })
        self.assertEqual(len(distributions), 1)
        distribution_id, distribution = next(iter(distributions.items()))
        config = distribution['Properties']['DistributionConfig']
        self.assertEqual(config['Origins'][0]['DomainName'],
                         'ng4prncgwsanmgifwyhrjs7kxe0yhtnr.lambda-url.us-east-2.on.aws')
        self.assertEqual(config['Origins'][0]['CustomOriginConfig']['OriginProtocolPolicy'], 'https-only')
        self.assertNotIn('OriginReadTimeout', config['Origins'][0]['CustomOriginConfig'])
        controls = template.find_resources('AWS::CloudFront::OriginAccessControl', {
            'Properties': {'OriginAccessControlConfig': Match.object_like({
                'OriginAccessControlOriginType': 'lambda',
                'SigningBehavior': 'always',
                'SigningProtocol': 'sigv4',
            })},
        })
        self.assertEqual(len(controls), 3)
        control_id = next(
            resource_id for resource_id, control in controls.items()
            if control['Properties']['OriginAccessControlConfig']['Name'] == 'iam-4n6ir-com'
        )
        self.assertEqual(config['Origins'][0]['OriginAccessControlId'],
                         {'Fn::GetAtt': [control_id, 'Id']})
        behavior = config['DefaultCacheBehavior']
        self.assertEqual(behavior['CachePolicyId'], '4135ea2d-6df8-44a3-9df3-4b5a84be39ad')
        self.assertEqual(behavior['OriginRequestPolicyId'], 'b689b0a8-53d0-40ab-baf2-68738e2966ac')
        self.assertEqual(behavior['ViewerProtocolPolicy'], 'redirect-to-https')
        self.assertEqual(behavior['AllowedMethods'],
                         ['GET', 'HEAD', 'OPTIONS', 'PUT', 'PATCH', 'POST', 'DELETE'])
        self.assertTrue(config['IPV6Enabled'])
        self.assertEqual({error['ErrorCode'] for error in config['CustomErrorResponses']},
                         {400, 403, 404, 405, 414, 416, 500, 501, 502, 503, 504})
        self.assertTrue(all(error['ErrorCachingMinTTL'] == 0
                            for error in config['CustomErrorResponses']))
        template.has_resource_properties('AWS::CertificateManager::Certificate', {
            'DomainName': 'iam.4n6ir.com',
            'ValidationMethod': 'DNS',
        })
        for record_type in ['A', 'AAAA']:
            template.has_resource_properties('AWS::Route53::RecordSet', {
                'Name': 'iam.4n6ir.com.',
                'Type': record_type,
                'AliasTarget': {
                    'DNSName': {'Fn::GetAtt': [distribution_id, 'DomainName']},
                    'HostedZoneId': Match.any_value(),
                },
            })
        template.has_output('IamDistributionArn', {
            'Value': Match.any_value(),
        })

    def test_alert_distribution_matches_iam_and_targets_notify_lambda(self):
        app = App()
        stack = Domains4n6irCom(
            app, 'Test', env=Environment(account='123456789012', region='us-east-1')
        )
        template = Template.from_stack(stack)
        distributions = template.find_resources('AWS::CloudFront::Distribution')
        by_alias = {
            distribution['Properties']['DistributionConfig']['Aliases'][0]: (resource_id, distribution)
            for resource_id, distribution in distributions.items()
        }
        alert_id, alert = by_alias['alert.4n6ir.com']
        _, iam = by_alias['iam.4n6ir.com']
        alert_config = alert['Properties']['DistributionConfig']
        iam_config = iam['Properties']['DistributionConfig']
        origin = alert_config['Origins'][0]
        self.assertEqual(origin['DomainName'],
                         '3nueyl7xij3mw77lgniilxwrti0uedlx.lambda-url.us-east-2.on.aws')
        self.assertEqual(origin['CustomOriginConfig'], iam_config['Origins'][0]['CustomOriginConfig'])
        self.assertNotIn('OriginReadTimeout', origin['CustomOriginConfig'])
        controls = template.find_resources('AWS::CloudFront::OriginAccessControl', {
            'Properties': {'OriginAccessControlConfig': {
                'Name': 'alert-4n6ir-com',
                'OriginAccessControlOriginType': 'lambda',
                'SigningBehavior': 'always',
                'SigningProtocol': 'sigv4',
            }},
        })
        self.assertEqual(len(controls), 1)
        control_id = next(iter(controls))
        self.assertEqual(origin['OriginAccessControlId'], {'Fn::GetAtt': [control_id, 'Id']})
        alert_behavior = dict(alert_config['DefaultCacheBehavior'])
        iam_behavior = dict(iam_config['DefaultCacheBehavior'])
        self.assertEqual(alert_behavior.pop('TargetOriginId'), origin['Id'])
        iam_behavior.pop('TargetOriginId')
        self.assertEqual(alert_behavior, iam_behavior)
        for key in ['CustomErrorResponses', 'HttpVersion', 'IPV6Enabled', 'PriceClass']:
            self.assertEqual(alert_config[key], iam_config[key])
        self.assertEqual(alert_config['ViewerCertificate']['MinimumProtocolVersion'],
                         iam_config['ViewerCertificate']['MinimumProtocolVersion'])
        certificates = template.find_resources('AWS::CertificateManager::Certificate', {
            'Properties': Match.object_like({
                'DomainName': 'alert.4n6ir.com',
                'ValidationMethod': 'DNS',
            }),
        })
        self.assertEqual(len(certificates), 1)
        self.assertEqual(alert_config['ViewerCertificate']['AcmCertificateArn'],
                         {'Ref': next(iter(certificates))})
        for record_type in ['A', 'AAAA']:
            template.has_resource_properties('AWS::Route53::RecordSet', {
                'Name': 'alert.4n6ir.com.',
                'Type': record_type,
                'AliasTarget': {
                    'DNSName': {'Fn::GetAtt': [alert_id, 'DomainName']},
                    'HostedZoneId': Match.any_value(),
                },
            })
        self.assertEqual(template.find_resources('AWS::Route53::RecordSet', {
            'Properties': Match.object_like({'Name': 'alert.4n6ir.com.', 'Type': 'CNAME'}),
        }), {})
        template.has_output('AlertDistributionArn', {
            'Value': {'Fn::Join': ['', [
                'arn:', {'Ref': 'AWS::Partition'}, ':cloudfront::123456789012:distribution/',
                {'Ref': alert_id},
            ]]},
        })
        template.has_resource_properties('AWS::Logs::LogGroup', {
            'LogGroupName': '/aws/vendedlogs/cloudfront/4n6ircom-alert',
            'RetentionInDays': 400,
        })

    def test_dashboard_uses_uncached_viewer_request_lambda(self):
        app = App()
        stack = Domains4n6irCom(
            app, 'Test', env=Environment(account='123456789012', region='us-east-1')
        )
        template = Template.from_stack(stack)
        template.has_resource_properties('AWS::CloudFront::Distribution', {
            'DistributionConfig': Match.object_like({
                'Aliases': ['4n6ir.com', 'www.4n6ir.com'],
                'DefaultCacheBehavior': Match.object_like({
                    'CachePolicyId': '4135ea2d-6df8-44a3-9df3-4b5a84be39ad',
                    'AllowedMethods': [
                        'GET', 'HEAD', 'OPTIONS', 'PUT', 'PATCH', 'POST', 'DELETE',
                    ],
                    'LambdaFunctionAssociations': [{
                        'EventType': 'viewer-request',
                        'LambdaFunctionARN': Match.any_value(),
                    }],
                    'FunctionAssociations': Match.absent(),
                }),
            }),
        })
        template.has_resource_properties('AWS::Lambda::Function', {
            'Handler': 'index.handler',
            'Runtime': 'nodejs26.x',
            'Environment': Match.absent(),
        })
        template.has_resource('AWS::Lambda::Version', {
            'DeletionPolicy': 'Retain',
            'UpdateReplacePolicy': 'Retain',
        })
        policies = template.find_resources('AWS::IAM::Policy')
        policy_text = str(policies)
        self.assertIn('arn:aws:ssm:us-east-1:*:parameter/cognito/issuer', policy_text)
        self.assertIn('arn:aws:ssm:us-west-2:*:parameter/cognito/issuer', policy_text)
        self.assertIn('arn:aws:ssm:us-west-2:*:parameter/cognito/secret', policy_text)
        self.assertIn('arn:aws:secretsmanager:us-west-2:*:secret:credentials-*', policy_text)
        self.assertIn('secretsmanager.us-west-2.amazonaws.com', policy_text)


if __name__ == '__main__':
    unittest.main()

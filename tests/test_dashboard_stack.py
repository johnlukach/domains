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
        self.assertEqual(len(controls), 2)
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
        self.assertEqual(config['Origins'][0]['CustomOriginConfig']['OriginReadTimeout'], 120)
        controls = template.find_resources('AWS::CloudFront::OriginAccessControl', {
            'Properties': {'OriginAccessControlConfig': Match.object_like({
                'OriginAccessControlOriginType': 'lambda',
                'SigningBehavior': 'always',
                'SigningProtocol': 'sigv4',
            })},
        })
        self.assertEqual(len(controls), 2)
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

import os
import unittest

os.environ.setdefault('JSII_RUNTIME_PACKAGE_CACHE_ROOT', os.path.expanduser('~/.jsii-package-cache'))

from aws_cdk import App, Environment
from aws_cdk.assertions import Match, Template

from domains.domains_stack import DomainsStack


class DomainsStackTest(unittest.TestCase):
    def test_codebuild_runner_uses_existing_connection_and_queued_workflows(self):
        app = App()
        stack = DomainsStack(
            app, 'Test', env=Environment(account='123456789012', region='us-east-1')
        )
        template = Template.from_stack(stack)

        template.has_parameter('GitHubConnectionArn', {'Type': 'String'})
        template.has_resource_properties('AWS::CodeBuild::Project', {
            'Name': 'domains',
            'Source': Match.object_like({
                'Auth': {
                    'Type': 'CODECONNECTIONS',
                    'Resource': {'Ref': 'GitHubConnectionArn'},
                },
                'Location': 'https://github.com/johnlukach/domains.git',
                'Type': 'GITHUB',
            }),
            'Triggers': {
                'FilterGroups': [[{
                    'Pattern': 'WORKFLOW_JOB_QUEUED',
                    'Type': 'EVENT',
                }]],
                'Webhook': True,
            },
        })

        roles = template.find_resources('AWS::IAM::Role')
        runner_role = next(
            resource['Properties']
            for resource in roles.values()
            if any(
                statement.get('Principal') == {'Service': 'codebuild.amazonaws.com'}
                for statement in resource['Properties']['AssumeRolePolicyDocument']['Statement']
            )
        )
        github_trust = next(
            statement
            for resource in roles.values()
            for statement in resource['Properties']['AssumeRolePolicyDocument']['Statement']
            if statement.get('Action') == 'sts:AssumeRoleWithWebIdentity'
        )
        self.assertEqual(
            github_trust['Condition'],
            {
                'StringLike': {
                    'token.actions.githubusercontent.com:sub':
                        'repo:johnlukach@371050659/domains@1112742910:*',
                },
            },
        )

        connection_permissions = [
            statement
            for policy in runner_role['Policies']
            for statement in policy['PolicyDocument']['Statement']
            if statement.get('Resource') == {'Ref': 'GitHubConnectionArn'}
        ]
        self.assertEqual(len(connection_permissions), 1)
        self.assertCountEqual(
            connection_permissions[0]['Action'],
            [
                'codeconnections:GetConnection',
                'codeconnections:GetConnectionToken',
                'codeconnections:UseConnection',
            ],
        )


if __name__ == '__main__':
    unittest.main()

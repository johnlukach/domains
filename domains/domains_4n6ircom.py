from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    aws_certificatemanager as _acm,
    aws_cloudfront as _cloudfront,
    aws_cloudfront_origins as _origins,
    aws_iam as _iam,
    aws_lambda as _lambda,
    aws_logs as _logs,
    aws_route53 as _route53,
    aws_route53_targets as _targets,
    aws_s3 as _s3,
    aws_s3_deployment as _deployment
)

from constructs import Construct

from domains.cloudfront_logging import add_cloudfront_access_logs

class Domains4n6irCom(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        account = Stack.of(self).account
        region = Stack.of(self).region

    ### HOSTZONE ###

        policy_statement = _iam.PolicyStatement(
            principals = [
                _iam.ServicePrincipal('route53.amazonaws.com')
            ],
            actions = [
                'logs:CreateLogStream',
                'logs:PutLogEvents'
            ],
            resources=[
                'arn:aws:logs:'+region+':'+account+':log-group:*'
            ]
        )

        resourcepolicy = _logs.ResourcePolicy(
            self, 'resourcepolicy',
            policy_statements = [
                policy_statement
            ],
            resource_policy_name = 'Route53LogsPolicy4n6irCom'
        )

        logs = _logs.LogGroup(
            self, 'logs',
            log_group_name = '/aws/route53/4n6ircom',
            retention = _logs.RetentionDays.THIRTEEN_MONTHS,
            removal_policy = RemovalPolicy.DESTROY
        )

        hostzone = _route53.PublicHostedZone(
            self, 'hostzone', 
            zone_name = '4n6ir.com',
            comment = '4n6ir.com',
            accelerated_recovery_enabled = True,
            query_logs_log_group_arn = logs.log_group_arn
        )

        authzone = _route53.NsRecord(
            self, 'authzone',
            zone = hostzone,
            record_name = 'auth.4n6ir.com',
            values=[
                'ns-161.awsdns-20.com',
                'ns-1393.awsdns-46.org',
                'ns-834.awsdns-40.net',
                'ns-1835.awsdns-37.co.uk'
            ]
        )

    ### MAIL RECORDS ###

        mx = _route53.MxRecord(
            self, 'mx',
            values = [
                _route53.MxRecordValue(
                    host_name = 'mx01.mail.icloud.com',
                    priority = 10
                ),
                _route53.MxRecordValue(
                    host_name = 'mx02.mail.icloud.com',
                    priority = 10
                )
            ],
            zone = hostzone
        )

        spf = _route53.TxtRecord(
            self, 'spf',
            zone = hostzone,
            values = [
                'apple-domain=QrN2dB5mqCpHXDmp',
                'v=spf1 include:icloud.com ~all',
                'google-site-verification=48g-lZt5fMJAGuNoJeufLTBmpiZD_n9C1Ep7cg0paas'
            ]
        )

        dkim = _route53.CnameRecord(
            self, 'dkim',
            record_name = 'sig1._domainkey',
            zone = hostzone,
            domain_name = 'sig1.dkim.4n6ir.com.at.icloudmailadmin.com'
        )

        for token in (
            # us-east-1
            'rvrq3mguf735ez5llqupcwtpg6xvtp3s',
            'pcwdvzu3mkcwtanmje7m2pewqwrkulcy',
            'dcg7t4xjdogsl475ltru4xlcex5mgdgg',
            # us-east-2
            '5yvnx2kfetjc2dmskkcijk5jsqmrhhpf',
            'lrk7sfakh2jehrcbjvjrvoljdxdh3qq4',
            'p7o7bz2rczvi5bzjwogkhlw6w27lfwbh',
            # us-west-2
            'evck4pilv6op2u7ru344glgkulouz7ku',
            'gijzx3ackj6ih2lxujaowi2ga4llihds',
            'scklm4kzfw6mffb2msot6tpwhzzfksh6',
        ):
            _route53.CnameRecord(
                self, f'notify-dkim-{token}',
                zone = hostzone,
                record_name = f'{token}._domainkey',
                domain_name = f'{token}.dkim.amazonses.com'
            )

        _route53.TxtRecord(
            self, 'amazonses-verification',
            zone = hostzone,
            record_name = '_amazonses.4n6ir.com',
            values = [
                '4lH87CWlgwBk5Y62tSv9/5F8iZD6xoC3kD2DkD1mPp4=',
                '8HSobMcj7z22uIrFId9aF3UktT05KMoNvEiLV+Jhse4=',
                'K+lCWyMbgakDZPF0jz9GyaOvW9uA/W33tjmXDtEHoGQ='
            ],
            ttl = Duration.minutes(300)
        )

        dmarc = _route53.TxtRecord(
            self, 'dmarc',
            zone = hostzone,
            record_name = '_dmarc',
            values = ['v=DMARC1; p=reject; rua=mailto:hello@4n6ir.com; ruf=mailto:hello@4n6ir.com;'],
            ttl = Duration.minutes(300)
        )

    ### DOMAIN VALIDATION ###

        _route53.TxtRecord(
            self, '_gh-4n6ir-o.4n6ir.com',
            zone = hostzone,
            record_name = '_gh-4n6ir-o.4n6ir.com',
            values = [
                '78cd1b1e99'
            ],
            ttl = Duration.minutes(300)
        )

        _route53.TxtRecord(
            self, '_gh-4n6ir-o.www.4n6ir.com',
            zone = hostzone,
            record_name = '_gh-4n6ir-o.www.4n6ir.com',
            values = [
                '01b114cf2c'
            ],
            ttl = Duration.minutes(300)
        )

    ### ACM CERTIFICATE ###

        acm = _acm.Certificate(
            self, 'acm',
            domain_name = '4n6ir.com',
            subject_alternative_names = [
                'www.4n6ir.com'
            ],
            validation = _acm.CertificateValidation.from_dns(hostzone)
        )

        cdnacm = _acm.Certificate(
            self, 'cdnacm',
            domain_name = 'cdn.4n6ir.com',
            validation = _acm.CertificateValidation.from_dns(hostzone)
        )

        iocacm = _acm.Certificate(
            self, 'iocacm',
            domain_name = 'ioc.4n6ir.com',
            validation = _acm.CertificateValidation.from_dns(hostzone)
        )

        iamacm = _acm.Certificate(
            self, 'iamacm',
            domain_name = 'iam.4n6ir.com',
            validation = _acm.CertificateValidation.from_dns(hostzone)
        )

        alertacm = _acm.Certificate(
            self, 'alertacm',
            domain_name = 'alert.4n6ir.com',
            validation = _acm.CertificateValidation.from_dns(hostzone)
        )

    ### S3 BUCKET ###

        bucket = _s3.Bucket(
            self, 'bucket',
            encryption = _s3.BucketEncryption.S3_MANAGED,
            block_public_access = _s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy = RemovalPolicy.DESTROY,
            auto_delete_objects = True,
            enforce_ssl = True,
            versioned = False
        )

        cache = _s3.Bucket(
            self, 'cache',
            encryption = _s3.BucketEncryption.S3_MANAGED,
            block_public_access = _s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy = RemovalPolicy.DESTROY,
            auto_delete_objects = True,
            enforce_ssl = True,
            versioned = False
        )

        deployment = _deployment.BucketDeployment(
            self, 'deployment',
            sources = [_deployment.Source.asset('cache/4n6ir')],
            destination_bucket = cache,
            prune = False
        )

    ### DASHBOARD AUTHENTICATION ###

        edge_role = _iam.Role(
            self, 'dashboard-edge-role',
            assumed_by = _iam.CompositePrincipal(
                _iam.ServicePrincipal('lambda.amazonaws.com'),
                _iam.ServicePrincipal('edgelambda.amazonaws.com')
            ),
            managed_policies = [
                _iam.ManagedPolicy.from_aws_managed_policy_name('service-role/AWSLambdaBasicExecutionRole')
            ]
        )
        edge_role.add_to_policy(_iam.PolicyStatement(
            actions = ['ssm:GetParameter'],
            resources = [
                'arn:aws:ssm:us-east-1:*:parameter/cognito/issuer',
                'arn:aws:ssm:us-west-2:*:parameter/cognito/issuer'
            ]
        ))
        edge_role.add_to_policy(_iam.PolicyStatement(
            actions = ['ssm:DescribeParameters'],
            resources = ['*']
        ))
        edge_role.add_to_policy(_iam.PolicyStatement(
            actions = ['ssm:GetParameters'],
            resources = [
                'arn:aws:ssm:us-east-1:*:parameter/cognito/encrypt',
                'arn:aws:ssm:us-east-1:*:parameter/cognito/secret',
                'arn:aws:ssm:us-west-2:*:parameter/cognito/encrypt',
                'arn:aws:ssm:us-west-2:*:parameter/cognito/secret'
            ]
        ))
        edge_role.add_to_policy(_iam.PolicyStatement(
            actions = ['secretsmanager:GetSecretValue'],
            resources = [
                'arn:aws:secretsmanager:us-east-1:*:secret:credentials-*',
                'arn:aws:secretsmanager:us-west-2:*:secret:credentials-*'
            ]
        ))
        for cognito_region in ['us-east-1', 'us-west-2']:
            edge_role.add_to_policy(_iam.PolicyStatement(
                actions = ['kms:Decrypt'],
                resources = [f'arn:aws:kms:{cognito_region}:*:key/*'],
                conditions = {
                    'StringEquals': {
                        'kms:ViaService': f'secretsmanager.{cognito_region}.amazonaws.com'
                    },
                    'StringLike': {
                        'kms:EncryptionContext:SecretARN':
                            f'arn:aws:secretsmanager:{cognito_region}:*:secret:credentials-*'
                    }
                }
            ))
        dashboard_edge = _lambda.Function(
            self, 'dashboard-edge',
            runtime = _lambda.Runtime.NODEJS_26_X,
            handler = 'index.handler',
            code = _lambda.Code.from_asset('dashboard', exclude = ['*.test.js']),
            role = edge_role,
            current_version_options = _lambda.VersionOptions(
                removal_policy = RemovalPolicy.RETAIN
            ),
            timeout = Duration.seconds(20),
            memory_size = 256
        )

    ### CLOUDFRONT DISTRIBUTIONS ###

        distribution = _cloudfront.Distribution(
            self, 'distribution',
            comment = '4n6ir.com',
            default_behavior = _cloudfront.BehaviorOptions(
                origin = _origins.S3BucketOrigin.with_origin_access_control(bucket),
                viewer_protocol_policy = _cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                cache_policy = _cloudfront.CachePolicy.CACHING_DISABLED,
                allowed_methods = _cloudfront.AllowedMethods.ALLOW_ALL,
                edge_lambdas = [
                    _cloudfront.EdgeLambda(
                        function_version = dashboard_edge.current_version,
                        event_type = _cloudfront.LambdaEdgeEventType.VIEWER_REQUEST
                    )
                ]
            ),
            domain_names = [
                '4n6ir.com',
                'www.4n6ir.com'
            ],
            minimum_protocol_version = _cloudfront.SecurityPolicyProtocol.TLS_V1_3_2025,
            price_class = _cloudfront.PriceClass.PRICE_CLASS_ALL,
            http_version = _cloudfront.HttpVersion.HTTP2_AND_3,
            enable_ipv6 = True,
            certificate = acm
        )
        add_cloudfront_access_logs(self, '4n6ircom-primary', distribution)

        cdndistribution = _cloudfront.Distribution(
            self, 'cdndistribution',
            comment = 'cdn.4n6ir.com',
            default_behavior = _cloudfront.BehaviorOptions(
                origin = _origins.S3BucketOrigin.with_origin_access_control(cache),
                viewer_protocol_policy = _cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                cache_policy = _cloudfront.CachePolicy.CACHING_OPTIMIZED
            ),
            domain_names = [
                'cdn.4n6ir.com'
            ],
            error_responses = [
                _cloudfront.ErrorResponse(
                    http_status = 404,
                    response_http_status = 200,
                    response_page_path = '/'
                )
            ],
            minimum_protocol_version = _cloudfront.SecurityPolicyProtocol.TLS_V1_3_2025,
            price_class = _cloudfront.PriceClass.PRICE_CLASS_ALL,
            http_version = _cloudfront.HttpVersion.HTTP2_AND_3,
            enable_ipv6 = True,
            certificate = cdnacm
        )
        add_cloudfront_access_logs(self, '4n6ircom-cdn', cdndistribution)

        iocoac = _cloudfront.CfnOriginAccessControl(
            self, 'iocoac',
            origin_access_control_config = _cloudfront.CfnOriginAccessControl.OriginAccessControlConfigProperty(
                name = 'ioc-4n6ir-com',
                origin_access_control_origin_type = 'lambda',
                signing_behavior = 'always',
                signing_protocol = 'sigv4'
            )
        )

        iocdistribution = _cloudfront.Distribution(
            self, 'iocdistribution',
            comment = 'ioc.4n6ir.com',
            default_behavior = _cloudfront.BehaviorOptions(
                origin = _origins.HttpOrigin(
                    'qc4i24rllovi3tbzavosjmv2ku0idwzj.lambda-url.us-east-2.on.aws',
                    protocol_policy = _cloudfront.OriginProtocolPolicy.HTTPS_ONLY,
                    read_timeout = Duration.seconds(120),
                    origin_access_control_id = iocoac.attr_id
                ),
                viewer_protocol_policy = _cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                cache_policy = _cloudfront.CachePolicy.CACHING_DISABLED,
                origin_request_policy = _cloudfront.OriginRequestPolicy.ALL_VIEWER_EXCEPT_HOST_HEADER,
                allowed_methods = _cloudfront.AllowedMethods.ALLOW_ALL
            ),
            domain_names = ['ioc.4n6ir.com'],
            error_responses = [
                _cloudfront.ErrorResponse(http_status = status, ttl = Duration.seconds(0))
                for status in [400, 403, 404, 405, 414, 416, 500, 501, 502, 503, 504]
            ],
            minimum_protocol_version = _cloudfront.SecurityPolicyProtocol.TLS_V1_3_2025,
            price_class = _cloudfront.PriceClass.PRICE_CLASS_ALL,
            http_version = _cloudfront.HttpVersion.HTTP2_AND_3,
            enable_ipv6 = True,
            certificate = iocacm
        )
        add_cloudfront_access_logs(self, '4n6ircom-ioc', iocdistribution)

        iamcoac = _cloudfront.CfnOriginAccessControl(
            self, 'iamcoac',
            origin_access_control_config = _cloudfront.CfnOriginAccessControl.OriginAccessControlConfigProperty(
                name = 'iam-4n6ir-com',
                origin_access_control_origin_type = 'lambda',
                signing_behavior = 'always',
                signing_protocol = 'sigv4'
            )
        )

        iamdistribution = _cloudfront.Distribution(
            self, 'iamdistribution',
            comment = 'iam.4n6ir.com',
            default_behavior = _cloudfront.BehaviorOptions(
                origin = _origins.HttpOrigin(
                    'ng4prncgwsanmgifwyhrjs7kxe0yhtnr.lambda-url.us-east-2.on.aws',
                    protocol_policy = _cloudfront.OriginProtocolPolicy.HTTPS_ONLY,
                    origin_access_control_id = iamcoac.attr_id
                ),
                viewer_protocol_policy = _cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                cache_policy = _cloudfront.CachePolicy.CACHING_DISABLED,
                origin_request_policy = _cloudfront.OriginRequestPolicy.ALL_VIEWER_EXCEPT_HOST_HEADER,
                allowed_methods = _cloudfront.AllowedMethods.ALLOW_ALL
            ),
            domain_names = ['iam.4n6ir.com'],
            error_responses = [
                _cloudfront.ErrorResponse(http_status = status, ttl = Duration.seconds(0))
                for status in [400, 403, 404, 405, 414, 416, 500, 501, 502, 503, 504]
            ],
            minimum_protocol_version = _cloudfront.SecurityPolicyProtocol.TLS_V1_3_2025,
            price_class = _cloudfront.PriceClass.PRICE_CLASS_ALL,
            http_version = _cloudfront.HttpVersion.HTTP2_AND_3,
            enable_ipv6 = True,
            certificate = iamacm
        )
        add_cloudfront_access_logs(self, '4n6ircom-iam', iamdistribution)

        alertoac = _cloudfront.CfnOriginAccessControl(
            self, 'alertoac',
            origin_access_control_config = _cloudfront.CfnOriginAccessControl.OriginAccessControlConfigProperty(
                name = 'alert-4n6ir-com',
                origin_access_control_origin_type = 'lambda',
                signing_behavior = 'always',
                signing_protocol = 'sigv4'
            )
        )

        alertdistribution = _cloudfront.Distribution(
            self, 'alertdistribution',
            comment = 'alert.4n6ir.com',
            default_behavior = _cloudfront.BehaviorOptions(
                origin = _origins.HttpOrigin(
                    '3nueyl7xij3mw77lgniilxwrti0uedlx.lambda-url.us-east-2.on.aws',
                    protocol_policy = _cloudfront.OriginProtocolPolicy.HTTPS_ONLY,
                    origin_access_control_id = alertoac.attr_id
                ),
                viewer_protocol_policy = _cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                cache_policy = _cloudfront.CachePolicy.CACHING_DISABLED,
                origin_request_policy = _cloudfront.OriginRequestPolicy.ALL_VIEWER_EXCEPT_HOST_HEADER,
                allowed_methods = _cloudfront.AllowedMethods.ALLOW_ALL
            ),
            domain_names = ['alert.4n6ir.com'],
            error_responses = [
                _cloudfront.ErrorResponse(http_status = status, ttl = Duration.seconds(0))
                for status in [400, 403, 404, 405, 414, 416, 500, 501, 502, 503, 504]
            ],
            minimum_protocol_version = _cloudfront.SecurityPolicyProtocol.TLS_V1_3_2025,
            price_class = _cloudfront.PriceClass.PRICE_CLASS_ALL,
            http_version = _cloudfront.HttpVersion.HTTP2_AND_3,
            enable_ipv6 = True,
            certificate = alertacm
        )
        add_cloudfront_access_logs(self, '4n6ircom-alert', alertdistribution)

        CfnOutput(self, 'IocDistributionArn', value = iocdistribution.distribution_arn)
        CfnOutput(self, 'IamDistributionArn', value = iamdistribution.distribution_arn)
        CfnOutput(self, 'AlertDistributionArn', value = alertdistribution.distribution_arn)

    ### WEBSITE RECORDS ###

        alias = _route53.ARecord(
            self, 'alias',
            zone = hostzone,
            record_name = '4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(distribution))
        )

        cdn = _route53.ARecord(
            self, 'cdn',
            zone = hostzone,
            record_name = 'cdn.4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(cdndistribution))
        )

        ioc = _route53.ARecord(
            self, 'ioc',
            zone = hostzone,
            record_name = 'ioc.4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(iocdistribution))
        )

        iam = _route53.ARecord(
            self, 'iam',
            zone = hostzone,
            record_name = 'iam.4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(iamdistribution))
        )

        alert = _route53.ARecord(
            self, 'alert',
            zone = hostzone,
            record_name = 'alert.4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(alertdistribution))
        )

        www = _route53.ARecord(
            self, 'www',
            zone = hostzone,
            record_name = 'www.4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(distribution))
        )

        aliasaaa = _route53.AaaaRecord(
            self, 'aliasaaa',
            zone = hostzone,
            record_name = '4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(distribution))
        )

        cdnaaa = _route53.AaaaRecord(
            self, 'cdnaaa',
            zone = hostzone,
            record_name = 'cdn.4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(cdndistribution))
        )

        iocaaa = _route53.AaaaRecord(
            self, 'iocaaa',
            zone = hostzone,
            record_name = 'ioc.4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(iocdistribution))
        )

        iamaaa = _route53.AaaaRecord(
            self, 'iamaaa',
            zone = hostzone,
            record_name = 'iam.4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(iamdistribution))
        )

        alertaaa = _route53.AaaaRecord(
            self, 'alertaaa',
            zone = hostzone,
            record_name = 'alert.4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(alertdistribution))
        )

        wwwaaa = _route53.AaaaRecord(
            self, 'wwwaaa',
            zone = hostzone,
            record_name = 'www.4n6ir.com',
            target = _route53.RecordTarget.from_alias(_targets.CloudFrontTarget(distribution))
        )

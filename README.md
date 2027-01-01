# domains

This repository contains the Infrastructure-as-Code (AWS CDK in Python) for managing the **4n6ir.com**, **lostmedium.com**, **lukach.io**, and **lukach.net** domains using **GitHub OpenID Connect (OIDC)** and **AWS**.

It provides secure, credential-free deployments, full DNS management, CloudFront distributions, domain redirects, and long-term DNS query logging.

---

## ✨ Features

### 🔐 GitHub OpenID Connect (OIDC)
- Secure authentication between GitHub Actions and AWS.
- Eliminates the need for long-lived IAM access keys.
- IAM role trust scoped to the `johnlukach/domains` repository.
- Deployment permissions limited to CloudFormation, S3, KMS (via S3), SSM bootstrap parameters, and CDK `PassRole` in `us-east-1`, `us-east-2`, and `us-west-2`.

---

### 🌐 DNS & Domain Management (Route 53)
- Public hosted zones for **4n6ir.com**, **lostmedium.com**, **lukach.io**, and **lukach.net**.
- Accelerated recovery enabled for all four public hosted zones.
- **13 months of DNS query logging** stored in CloudWatch Logs.
- Fully managed DNS records:
  - **MX** (mail routing)
  - **SPF** (email sender validation)
  - **DKIM** (cryptographic signing, including SES DKIM for the notify account in `us-east-1`, `us-east-2`, and `us-west-2`)
  - **DMARC** (domain-level email security policy)
  - **NS** (delegated subdomains: `osint.4n6ir.com` and `api.lukach.io`)
  - **TXT** (SES identity verification and GitHub organization domain validation)

---

### 🔒 TLS Certificates (ACM)
- Automatically provisioned AWS ACM certificates with DNS validation.
- Supports both apex and subdomains.
- Integrated with CloudFront for HTTPS globally.

---

### 🌎 CloudFront CDN & Functions
- CloudFront distributions serving every domain over **IPv4** and **IPv6** with **HTTP/2 + HTTP/3** and a **TLS 1.3** minimum security policy.
- Standard CloudFront access logs delivered as JSON to CloudWatch Logs for every distribution, with **13 months of retention**. Logs exclude cookies and query strings.
- `4n6ir.com` / `www.4n6ir.com` use Lambda@Edge and Cognito Managed Login at `auth.4n6ir.com` for a customer dashboard restricted to the `Dashboard` group.
- `ioc.4n6ir.com`, `iam.4n6ir.com`, and `alert.4n6ir.com` use separate uncached CloudFront distributions, DNS-validated certificates, and Lambda origin access controls. Each application must authenticate users and enforce its own Cognito group membership; see the cross-account setup below.
- CloudFront Functions for lightweight permanent (HTTP 301) redirects:
  - `lostmedium.com` / `www.lostmedium.com` → `https://github.com/lostmedium`
  - `lukach.io`, `lukach.net`, and `www` variants → `https://github.com/jblukach`
- Static asset CDNs backed by private S3 buckets with Origin Access Control:
  - `https://cdn.4n6ir.com`
  - `https://cdn.lostmedium.com`
  - `https://cdn.lukach.io`
  - `https://cdn.lukach.net`
- Blog subdomains pointed at GitHub Pages:
  - `blog.4n6ir.com` → `4n6ir.github.io`
  - `blog.lukach.io` → `jblukach.github.io`

---

## 🧱 Stacks

| Stack | Purpose |
|-------|---------|
| `DomainsStack` | GitHub OIDC provider and deployment IAM role |
| `Domains4n6irCom` | DNS, certificates, authenticated dashboard, and CDN for 4n6ir.com |
| `DomainsLostMediumCom` | DNS, certificates, and redirects for lostmedium.com |
| `DomainsLukachIo` | DNS, certificates, redirects, and CDN for lukach.io |
| `DomainsLukachNet` | DNS, certificates, and redirects for lukach.net |

All stacks deploy to **us-east-1** using the CDK bootstrap qualifier `lukach`.

---

## 📁 Repository Layout

```
app.py              CDK application entry point
domains/            CDK stack definitions
redirect/           CloudFront Function redirect handlers
dashboard/          Lambda@Edge authentication and landing page
whoami/             CloudFront Function returning the viewer IP
cache/              Static assets deployed to the CDN buckets
.github/workflows/  GitHub Actions deployment workflow
```

---

## 🚀 Deployment

Deployments run automatically via GitHub Actions (`.github/workflows/domains.yaml`):

- On every push to `main`.
- On a monthly schedule to keep resources refreshed.
- Authenticates to AWS with OIDC and runs `cdk deploy --all`.

### 4n6ir dashboard prerequisites

Deploy the [Cognito identity provider](https://github.com/4n6ir/cognito) first.
The Cognito account shares `/cognito/issuer`, `/cognito/secret`, and
`/cognito/encrypt` with the Domains account in both `us-east-1` and
`us-west-2`. Both issuer parameters contain the primary pool's updated issuer;
the replica uses the same issuer. The edge function discovers the shared
parameter ARNs, reads the regional Secrets Manager
replica, and tries `us-west-2` if a primary-region lookup fails. The secret
contains the `Dashboard` app client credentials. Cognito's regional KMS key
and secret resource policies must delegate access to the Domains account, as
described in the Cognito repository. The Lambda role is restricted to the
regional Cognito credential secret and KMS use through Secrets Manager.

Accept RAM invitations if needed and verify both regional shares are active.
The Lambda execution role needs `ssm:GetParameter` on the shared issuer
parameter ARN in both Regions, `ssm:DescribeParameters` to discover the shared
parameter ARNs, `ssm:GetParameters` on those ARNs, and regional access to the
replicated secret and KMS key.

The edge handler uses authorization code + PKCE, validates the Cognito ID
token and nonce, checks its `cognito:groups` claim for `Dashboard`, and
displays its email claim. Visitors see public GitHub and Sponsor tiles and can
start sign-in from the upper-right link. Signed-in dashboard members also see
an applications section. All tiles open in a new tab. It stores the ID, access, and encrypted refresh
tokens in host-only, Secure, HttpOnly cookies and refreshes expired ID tokens
for up to one day. Group changes take effect when a new ID token is issued; existing
tokens can remain usable until they expire. Sign-out revokes the current
refresh token through Cognito, clears the local cookies, and redirects to
Cognito's logout endpoint. Sign-out requires a same-origin POST; the dashboard
only sends referrers on same-origin requests. If revocation fails, sign-out
reports an error and retains the session so it can be retried. Cognito also
revokes the associated tokens. Because ID tokens still verify offline after
revocation, every request with an unexpired ID token also presents the
session's access token to Cognito's `userInfo` endpoint and requires it to be
accepted for the same `sub`. A revoked, missing, or mismatched access token
falls back to the refresh token, which Cognito rejects for a revoked session,
so a copied session stops working once it is revoked. If Cognito cannot be
reached for this check, the dashboard returns 503 rather than trusting the
token. Sessions created before this check lack the access cookie and are
refreshed on their next request.
The two hostnames have separate local sessions; signing out on one does not
revoke the other's refresh token.
The dashboard shows application tiles in alphabetical group order only when the
verified ID token includes the corresponding group: `Agent` (4n6ir Agent),
`Beta` (4n6ir Beta), `Certificate` (Certificate R&D), `Identity` (Manage IAM),
`Indicator` (Indicator R&D), and `Notification` (Monitor Alerts). It shows an
empty applications message when none is present. Each
destination must independently authenticate users and enforce its own group
membership; hiding a tile is not access control. The dashboard does not use or
expose the Agent, Beta, or Indicator client credentials. The Indicator
application is responsible for configuring its `Indicator` Cognito client.

The `auth.4n6ir.com` Managed Login domain already routes to the Cognito
replica based on the health check configured by the Cognito repository. Keep
using that domain for authorize and token requests; the pool replica shares
the app client and primary issuer. On cold starts or configuration-cache
refresh, the edge function independently tries each Region for the issuer and
the client secret, and loads signing keys from either Region. If a primary SSM,
Secrets Manager, or JWKS lookup is unavailable, it falls back to `us-west-2`.
Configuration is cached in each edge execution environment for five minutes
after a successful load.

The old GitHub redirect is removed rather than preserved. Browsers and
intermediaries may retain the previous permanent 301; clear their caches if
they continue redirecting. Before production, test login, refresh, and
rejection of a copied session after sign-out on both
hostnames, regional Cognito failover, access to the cross-account secret, and
edge errors and logs. Synthesis and unit tests do not verify live AWS access.
Run the local edge tests with `node --test dashboard/index.test.js`.

The dashboard Lambda uses Node.js 26. Published versions are retained when
replaced, so CloudFormation does not wait while trying to delete replicated
Lambda@Edge versions. Delete unused versions manually after CloudFront has
finished removing their replicas.

If the currently deployed `AWS::Lambda::Version` predates the retention
setting, first update the existing `Domains4n6irCom` CloudFormation template
separately: add `DeletionPolicy: Retain` and `UpdateReplacePolicy: Retain` to
that resource without changing its logical ID or other resources, and wait for
the update to complete. Otherwise CloudFormation will still attempt to delete
that version when a new one is deployed.

### Lambda origin access

The IOC, IAM, and Alert hostnames use Route 53 A and AAAA aliases to CloudFront.
An existing CNAME for any of these hostnames cannot coexist with those records. Before
deploying, check who manages each CNAME and coordinate its removal: if
CloudFormation manages it, first deploy a version of that stack without the
CNAME; otherwise, remove it through its current owner. Then deploy the aliases.
DNS service may be interrupted during the cutover, and cached CNAME answers may
persist until their TTL expires.

The IOC, IAM, and Alert distributions sign requests to their Lambda function URLs using
CloudFront origin access control (OAC). The IOC origin response timeout is 120
seconds; IAM and Alert use CloudFront's 30-second default. All distributions have
caching disabled.
The Lambdas' own timeouts also need to allow the intended execution time.
Cookies, query strings, and viewer headers other than `Host` are forwarded, but
OAC replaces the viewer's `Authorization` header with its own signature.

Each Lambda account must grant the CloudFront service principal
`cloudfront.amazonaws.com` both `lambda:InvokeFunctionUrl` and
`lambda:InvokeFunction`, scoped by `AWS:SourceArn` to the distribution ARN
in the corresponding `IocDistributionArn`, `IamDistributionArn`, or
`AlertDistributionArn` stack output. Alert's permissions must be updated in
the notify account.
Then set each function URL's auth type to `AWS_IAM` and remove any unnecessary
direct-invocation permissions. Until the Lambda account makes these changes,
the URL is not protected by OAC and may remain publicly accessible. Coordinate
the deployment and policy changes: requests may fail until both accounts are
configured.

OAC does not authenticate application users. The Indicator application must
enforce Cognito and `Indicator` membership. It cannot rely on the viewer's
`Authorization` header surviving OAC; use a cookie or another header instead.
For POST and PUT, clients must send the SHA-256 hash of the request body in
`x-amz-content-sha256`, as required by
[CloudFront's Lambda OAC integration](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-lambda.html).
After deployment, verify login, application requests, and that unauthenticated
direct requests to the Lambda URL are denied.

To deploy manually:

```bash
pip install -r requirements.txt
aws codeconnections list-connections \
  --profile dns \
  --region us-east-1 \
  --query "Connections[?ProviderType=='GitHub' && ConnectionStatus=='AVAILABLE'].[ConnectionName,ConnectionArn]" \
  --output table
cdk deploy DomainsStack --profile dns \
  --parameters "DomainsStack:GitHubConnectionArn=<CONNECTION_ARN>"
cdk deploy --all --profile dns
```

`DomainsStack` provisions the `domains` CodeBuild GitHub Actions runner. It uses
an existing GitHub CodeConnections connection in the DNS account; the
connection must be available, and its GitHub App must have access to this
repository and permission to manage webhooks. The connection ARN is stored as
a CloudFormation parameter for later updates. The workflow runner label is
`codebuild-domains-${{ github.run_id }}-${{ github.run_attempt }}`, so deploy
the runner before relying on GitHub Actions deployments.

To diff all stacks with the `dns` profile, use a quoted stack wildcard.
`cdk diff` and `cdk list` do not accept `--all`:

```bash
cdk diff --profile dns '*'
```

The app defaults the jsii package cache to `~/.jsii-package-cache` to avoid
group-writable shared cache directories. Override it with
`JSII_RUNTIME_PACKAGE_CACHE_ROOT`, or set `JSII_RUNTIME_PACKAGE_CACHE=disabled`
to disable caching. The cache and its parent directories must be owned by you
or root and must not be writable by group or others.

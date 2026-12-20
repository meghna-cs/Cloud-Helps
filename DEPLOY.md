# Deploy from Windows

## Before you start

Use fictional data only. This is a public writable API with open cross-origin access. Anyone can generate requests and costs. Delete promptly after demonstrating.

Check Billing and Cost Management in your account before starting. [Free Tier and credits](https://aws.amazon.com/free/) depend on account type, signup date, remaining allowances and expiration. A zero bill is not guaranteed. Review [Amplify](https://aws.amazon.com/amplify/pricing/) build minutes, hosting storage and traffic, [HTTP API](https://aws.amazon.com/api-gateway/pricing/) calls and transfer, [Lambda](https://aws.amazon.com/lambda/pricing/) requests and compute time, [DynamoDB](https://aws.amazon.com/dynamodb/pricing/) reads, transactional writes and storage, and [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/) log ingestion and retention. SAM also uses [S3](https://aws.amazon.com/s3/pricing/) for deployment archives. Set a small billing alert before sharing. Alerts do not cap spending.

Install Python 3.12 from python.org with PATH enabled, Node.js 22 or 24 from nodejs.org, Git for Windows, [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) and [SAM CLI for Windows](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html). Reopen PowerShell in this folder. No Docker needed.

Use a deployment identity permitted to manage CloudFormation stacks, IAM roles, S3 artifacts, Lambda, HTTP API Gateway, DynamoDB and CloudWatch Logs. Avoid root credentials. If your organization uses IAM Identity Center, obtain the start URL and sign-in region from your administrator. Run:

```powershell
python --version
node --version
aws --version
sam --version
aws configure sso --profile relief
aws sso login --profile relief
$env:AWS_PROFILE='relief'
$region='ap-south-1'
aws sts get-caller-identity
```

Choose the intended account and role during setup. If you already have a configured CLI profile, skip SSO setup and set AWS_PROFILE to that name. For an account using IAM access keys instead, use `aws configure --profile relief` locally, entering the keys only into the CLI prompts, region ap-south-1 and output json. Never put secrets in Vite, Git or chat. Verify the account ID before proceeding. Reuse the profile and region variables in new windows.

## Backend

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy.ps1 -Region $region
```

The script downloads Linux Python 3.12 wheels into lambda-package, copies the handler, validates the SAM template and runs sam deploy directly. SAM uses CloudFormation to create a group of resources called a stack. Review the changes and confirm if correct. CAPABILITY_IAM allows creation of the Lambda execution role. SAM manages an S3 bucket for packaging. Wait for successful completion and find ApiUrl under Outputs, or run:

```powershell
$api = aws cloudformation describe-stacks --stack-name blanket-run --region $region --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" --output text
$api
Invoke-RestMethod "$api/api"
python seed.py $api
(Invoke-RestMethod "$api/api").stock
```

This loads fictional data directly into the deployed API. Local SQLite is never uploaded. The function uses STORAGE=dynamodb and TABLE from the stack. Errors appear in CloudWatch Logs under /aws/lambda/blanket-run-api for seven days. For troubleshooting run `sam logs -n Backend --stack-name blanket-run --region $region --tail`.

## Amplify Hosting

For a simple manual upload, build locally in the same PowerShell window:

```powershell
npm.cmd ci
$env:VITE_API_URL=$api
npm.cmd run build
Compress-Archive -Path dist\* -DestinationPath hosting.zip -Force
Remove-Item Env:VITE_API_URL
```

In the Amplify console choose Create new app, Deploy without Git, name it blanket-run, use branch main, upload hosting.zip and save and deploy. Upload only the built files with index.html at the archive root. Keep the full source ZIP private. Repeat the build and upload for changes.

Alternatively push the extracted source with .gitignore to a private Git repository. Connect the repository and branch in Amplify, use the repository root and included amplify.yml, and add VITE_API_URL under environment variables before building. Paste the ApiUrl output without /api or a trailing slash. Save and deploy. Rebuild whenever the variable changes. Vite embeds this public URL at build time.

Open the HTTPS address shown by Amplify. Compare the four totals with the API output. Follow the README walkthrough and reload to confirm persistence. If data is missing check the build variable and API response first.

## Cleanup

In Amplify select the app, open App settings or General settings and delete the app, confirming its name. Then in PowerShell with the same account and region:

```powershell
sam delete --stack-name blanket-run --region $region
```

Confirm stack and packaged artifact deletion. **This permanently deletes the demo table and records**, including entries you created. Verify deletion in CloudFormation and Amplify. Check S3 for leftover SAM archives and Billing for remaining usage. The SAM managed stack and bucket may be shared by other projects. Keep shared resources intact. Delete a dedicated empty packaging bucket and its managed stack only after verifying no other deployments use them. Remove any temporary access keys in IAM.

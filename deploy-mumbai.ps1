param([string]$Region='ap-south-1')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
python -m pip install --upgrade --target lambda-package --platform manylinux2014_x86_64 --implementation cp --python-version 3.12 --abi cp312 --only-binary=:all: --no-compile -r backend/requirements.txt
if ($LASTEXITCODE) { throw 'Linux dependency packaging failed' }
Copy-Item backend/app.py lambda-package/app.py -Force
sam validate --template-file template-mumbai.yaml --region $Region
if ($LASTEXITCODE) { throw 'Template validation failed' }
sam deploy --template-file template-mumbai.yaml --region $Region --stack-name blanket-run --resolve-s3 --capabilities CAPABILITY_IAM --confirm-changeset


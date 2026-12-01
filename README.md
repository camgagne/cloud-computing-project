# Group 4 Photo Share Gallery

## Project Description

Website hosted by AWS CloudFront, that utilizes AWS sevices (Lambda, DynamoDB, S3, etc.) to allow users to post and share images to a photo gallery. Users can interact with each other by comments, likes, and following each other.

## Prerequisites

- **Python 3.10+**
- **Node.js 18+** and npm
- **AWS CLI** configured with credentials that can deploy CloudFormation
- **AWS CDK CLI** (`npm install -g aws-cdk`)
- An AWS account

## Deploying Site

```bash
python3 -m venv .venv
source .venv/bin/activate # Windows
pip install -r requirements.txt
cd frontend && npm install && npm run build && cd ..
cdk bootstrap
cdk deploy -c name=<name>
```

To tear down:

```bash
cdk destroy -c name=<name>
```

## Unit Tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest
```

## Project Structure

```
.
├── app.py                      # CDK app entry
├── group4_project/             # CDK stack + DynamoDB construct
├── backend/                    # Lambda source
│   ├── posts/                  # feed, create post, upload, likes, comments
│   └── users/                  # profile, follow, search, Cognito triggers
├── frontend/                   # React + Vite app
│   └── src/                    # Auth, feed, profile, upload, search, likes/comments UI
├── website-dist/               # Frontend build output deployed to S3
├── scripts/                    # setup.sh, dev.sh, sync-config.sh
├── tests/unit/                 # pytest unit + stack tests
├── requirements.txt            # CDK + boto3
└── requirements-dev.txt        # pytest
```

## Scaling Behavior

Placeholder

## AI Usage

Placeholder

## Project Contributions

- **Sam** - Placeholder
- **Ronak** - Placeholder
- **Cam** - Placeholder


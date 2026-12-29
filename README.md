# Serverless URL Shortener with Click Analytics

## Features
Short links, custom aliases, optional expiry, clicks by date, device and country.

## Chat assistant
Works with built-in answers by default. For real AI answers, set an Anthropic API key before starting
(API use is billed). Never put the key in the code or share it.

    export ANTHROPIC_API_KEY=your-key        # Windows PowerShell: $env:ANTHROPIC_API_KEY="your-key"
    python local.py

On AWS, enter it at the `AnthropicApiKey` prompt of `sam deploy --guided`. The chat is public,
so anyone using the site spends your API credit; set a spend limit.

## Architecture
Browser -> CloudFront -> API Gateway (HTTP API) -> Lambda (Python) -> DynamoDB

## Run locally (Python 3.9+, no AWS needed)
    python local.py        # open http://localhost:8000
    python -m unittest discover tests
Country shows as "Unknown" locally, and data is lost on restart.

## Deploy to AWS
Needs an AWS account, AWS CLI (`aws configure`) and AWS SAM CLI.

    sam build
    sam deploy --guided

Accept the prompt about a function having no authentication (the app is public by design).
Open the `AppUrl` printed at the end. To remove everything: `sam delete`.
Set a billing alert; usage can cost money beyond the free allowances.

## Limitations (good "future work" for your report)
- No login: anyone can create links, and anyone who knows a code can see its stats.
- No phishing or malware check on submitted URLs.
- Stats read every click record, so very popular links need pre-aggregated counters.

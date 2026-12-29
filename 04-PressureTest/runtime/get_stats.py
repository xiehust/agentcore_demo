import boto3
import json
import os
import sys

client = boto3.client('bedrock-agentcore', region_name='us-west-2')
payload = json.dumps({
    "input": {"get_stats":True}
})

# Runtime ARNs: one or more arguments, or RUNTIME_ARN
runtime_arns = sys.argv[1:] or [os.environ["RUNTIME_ARN"]]
for runtime_arn in runtime_arns:
    response = client.invoke_agent_runtime(
        agentRuntimeArn=runtime_arn,
        runtimeSessionId='agentcore-load-test-session-12345',  # Must be 33+ chars
        payload=payload,
        qualifier="DEFAULT" # Optional
    )
    response_body = response['response'].read()
    response_data = json.loads(response_body)
    print("Agent Response:", response_data)

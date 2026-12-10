#!/usr/bin/env python3
"""Step 2 — package and deploy the help desk tools Lambda.

Zips lambda_src/ in memory and creates or updates the function. Safe to re-run:
an existing function is updated in place.
"""

import io
import os
import sys
import time
import zipfile

import common


def build_zip(source_dir):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for filename in sorted(os.listdir(source_dir)):
            if filename.endswith(".py"):
                archive.write(os.path.join(source_dir, filename), filename)
    return buffer.getvalue()


def deploy(name, source_dir, role_arn, description, *, timeout=30, memory=256):
    """Create or update one function from a source directory. Returns its ARN."""
    code = build_zip(source_dir)
    awslambda = common.client("lambda")

    try:
        awslambda.get_function(FunctionName=name)
        exists = True
    except common.ClientError as error:
        if error.response["Error"]["Code"] != "ResourceNotFoundException":
            raise
        exists = False

    if exists:
        awslambda.update_function_code(FunctionName=name, ZipFile=code)
        common.step(f"updated {name} code ({len(code)} bytes)")
    else:
        # The freshly created role may not be assumable yet.
        for attempt in range(10):
            try:
                awslambda.create_function(
                    FunctionName=name,
                    Runtime="python3.12",
                    Role=role_arn,
                    Handler="handler.handler",
                    Code={"ZipFile": code},
                    Timeout=timeout,
                    MemorySize=memory,
                    Description=description,
                )
                break
            except common.ClientError as error:
                if (
                    error.response["Error"]["Code"] != "InvalidParameterValueException"
                    or attempt == 9
                ):
                    raise
                time.sleep(3)
        common.step(f"created {name} ({len(code)} bytes)")

    common.wait_until(
        lambda: awslambda.get_function(FunctionName=name),
        lambda result: result["Configuration"].get("LastUpdateStatus") != "InProgress",
        label=f"{name} to settle",
    )
    return awslambda.get_function(FunctionName=name)["Configuration"]["FunctionArn"]


def main():
    arn = deploy(
        common.LAMBDA_NAME,
        common.LAMBDA_SRC,
        common.need("lambda_role_arn"),
        "AWS Greenlight for Agents help desk sample: HelpDeskAgent help desk tools",
    )
    common.save_state(lambda_arn=arn)
    print(f"\nlambda: {arn}\ntools : {', '.join(common.tool_names())}")


if __name__ == "__main__":
    sys.exit(main())

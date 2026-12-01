import json
import os

import boto3
from boto3.dynamodb.conditions import Key

comments = boto3.resource("dynamodb").Table(os.environ["COMMENTS_TABLE"])
users = boto3.resource("dynamodb").Table(os.environ["USERS_TABLE"])


# API Gateway runs this for GET /posts/{postId}/comments.
def handler(event, context):
    post_id = event["pathParameters"]["postId"]

    result = comments.query(
        KeyConditionExpression=Key("postId").eq(post_id),
        ScanIndexForward=True,  # oldest first
    )
    items = result.get("Items") or []

    username_cache = {}
    for comment in items:
        user_id = comment["userId"]
        if user_id not in username_cache:
            user = users.get_item(Key={"userId": user_id}).get("Item") or {}
            username_cache[user_id] = user.get("username", "Unknown")
        comment["username"] = username_cache[user_id]

    return {"statusCode": 200, "body": json.dumps({"comments": items}, default=int)}

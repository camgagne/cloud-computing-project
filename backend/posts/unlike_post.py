import json
import os

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

posts = boto3.resource("dynamodb").Table(os.environ["POSTS_TABLE"])
likes = boto3.resource("dynamodb").Table(os.environ["LIKES_TABLE"])


# API Gateway runs this for POST /posts/{postId}/unlike.
def handler(event, context):
    user_id = event["requestContext"]["authorizer"]["jwt"]["claims"]["sub"]
    post_id = event["pathParameters"]["postId"]

    post = _get_post(post_id)
    if not post:
        return {"statusCode": 404, "body": json.dumps({"error": "Post not found"})}

    try:
        likes.delete_item(
            Key={"postId": post_id, "userId": user_id},
            ConditionExpression="attribute_exists(postId) AND attribute_exists(userId)",
        )
    except ClientError as err:
        if err.response["Error"]["Code"] == "ConditionalCheckFailedException":
            # Not liked — treat as success
            return {"statusCode": 200, "body": json.dumps({"liked": False})}
        raise

    _decrement_like_count(post)

    return {"statusCode": 200, "body": json.dumps({"liked": False})}


def _get_post(post_id):
    result = posts.query(
        IndexName="byPostId",
        KeyConditionExpression=Key("postId").eq(post_id),
        Limit=1,
    )
    items = result.get("Items") or []
    return items[0] if items else None


def _decrement_like_count(post):
    try:
        posts.update_item(
            Key={"userId": post["userId"], "createdAt": post["createdAt"]},
            UpdateExpression="ADD likeCount :neg",
            ExpressionAttributeValues={":neg": -1, ":zero": 0},
            ConditionExpression="likeCount > :zero",
        )
    except ClientError as err:
        if err.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise

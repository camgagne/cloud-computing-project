import json
import os
import uuid
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key

posts = boto3.resource("dynamodb").Table(os.environ["POSTS_TABLE"])
comments = boto3.resource("dynamodb").Table(os.environ["COMMENTS_TABLE"])
users = boto3.resource("dynamodb").Table(os.environ["USERS_TABLE"])

MAX_COMMENT_LENGTH = 500


# API Gateway runs this for POST /posts/{postId}/comments.
def handler(event, context):
    user_id = event["requestContext"]["authorizer"]["jwt"]["claims"]["sub"]
    post_id = event["pathParameters"]["postId"]
    body = json.loads(event.get("body") or "{}")
    text = (body.get("text") or "").strip()

    if not text:
        return {"statusCode": 400, "body": json.dumps({"error": "Comment text is required"})}
    if len(text) > MAX_COMMENT_LENGTH:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": f"Comment must be {MAX_COMMENT_LENGTH} characters or fewer"}),
        }

    post = _get_post(post_id)
    if not post:
        return {"statusCode": 404, "body": json.dumps({"error": "Post not found"})}

    comment_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    # Append commentId so the sort key stays unique under concurrent comments
    created_at = f"{timestamp}#{comment_id}"

    comment = {
        "postId": post_id,
        "createdAt": created_at,
        "commentId": comment_id,
        "userId": user_id,
        "text": text,
        "timestamp": timestamp,
    }
    comments.put_item(Item=comment)

    posts.update_item(
        Key={"userId": post["userId"], "createdAt": post["createdAt"]},
        UpdateExpression="ADD commentCount :one",
        ExpressionAttributeValues={":one": 1},
    )

    user = users.get_item(Key={"userId": user_id}).get("Item") or {}
    comment["username"] = user.get("username", "Unknown")

    return {"statusCode": 201, "body": json.dumps(comment)}


def _get_post(post_id):
    result = posts.query(
        IndexName="byPostId",
        KeyConditionExpression=Key("postId").eq(post_id),
        Limit=1,
    )
    items = result.get("Items") or []
    return items[0] if items else None

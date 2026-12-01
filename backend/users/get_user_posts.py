import json
import os

import boto3
from boto3.dynamodb.conditions import Key

# connect to the posts table.
dynamodb = boto3.resource("dynamodb")
posts = dynamodb.Table(os.environ["POSTS_TABLE"])
likes = dynamodb.Table(os.environ["LIKES_TABLE"])
s3 = boto3.client("s3")
IMAGE_BUCKET = os.environ["IMAGE_BUCKET"]


# API Gateway runs this function for GET /users/{userId}/posts.
def handler(event, context):
    viewer_id = event["requestContext"]["authorizer"]["jwt"]["claims"]["sub"]
    # get posts from specific user
    user_id = event["pathParameters"]["userId"]

    # query all posts by this user, sorted by createdAt
    # ScanIndexForward=False sorts by createdAt, newest first.
    items = posts.query(KeyConditionExpression=Key("userId").eq(user_id),
    ScanIndexForward=False,
    )["Items"]  # returns a dictionary with an "Items" key containing the list of posts

    liked_ids = _liked_post_ids(viewer_id, items)

    # the images bucket is private, so give each post a temporary URL the browser
    # can use to display its image
    for post in items:
        post["imageUrl"] = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": IMAGE_BUCKET, "Key": post["imageKey"]},
            ExpiresIn=3600,    # link works for 1 hour
        )
        post["likedByMe"] = post["postId"] in liked_ids

    # default=int converts DynamoDB's Decimal numbers (likeCount etc.) for JSON
    return {"statusCode": 200, "body": json.dumps(items, default=int)}


def _liked_post_ids(viewer_id, items):
    if not items:
        return set()
    keys = [{"postId": post["postId"], "userId": viewer_id} for post in items]
    response = dynamodb.batch_get_item(
        RequestItems={likes.table_name: {"Keys": keys}}
    )
    liked_items = response.get("Responses", {}).get(likes.table_name, [])
    return {item["postId"] for item in liked_items}

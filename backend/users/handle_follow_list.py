import json
import os

import boto3
from boto3.dynamodb.conditions import Key

users = boto3.resource("dynamodb").Table(os.environ["USERS_TABLE"])
follows = boto3.resource("dynamodb").Table(os.environ["FOLLOWS_TABLE"])


def handler(event, context):
    user_id = event["pathParameters"]["userId"]
    route = event["routeKey"]

    # Determine whether we want followers or following
    if route.endswith("/followers"):
        query_params = {
            "IndexName": "byFollowee",
            "KeyConditionExpression": Key("followeeId").eq(user_id)
        }
        relationship_key = "followerId"

    elif route.endswith("/following"):
        query_params = {
            "KeyConditionExpression": Key("followerId").eq(user_id)
        }
        relationship_key = "followeeId"

    else:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "Invalid route"})
        }

    # Retrieve follow relationships
    relationships = []

    while True:
        response = follows.query(**query_params)
        relationships.extend(response["Items"])

        if "LastEvaluatedKey" not in response:
            break

        query_params["ExclusiveStartKey"] = response["LastEvaluatedKey"]

    # Retrieve the user information for each relationship
    result = []

    for relationship in relationships:
        related_user_id = relationship[relationship_key]

        user = users.get_item(
            Key={"userId": related_user_id}
        ).get("Item")

        if user:
            result.append({
                "userId": user["userId"],
                "username": user["username"]
            })

    return {
        "statusCode": 200,
        "body": json.dumps(result)
    }
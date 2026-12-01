import importlib
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

BACKEND_DIR = str(Path(__file__).resolve().parents[2] / "backend")


def _clear_posts_modules():
    for name in list(sys.modules):
        if name == "posts" or name.startswith("posts."):
            sys.modules.pop(name, None)


def _client_error(code):
    return ClientError({"Error": {"Code": code, "Message": code}}, "Operation")


def _auth_event(user_id="user-1", post_id="post-1", body=None):
    event = {
        "requestContext": {
            "authorizer": {"jwt": {"claims": {"sub": user_id}}}
        },
        "pathParameters": {"postId": post_id},
    }
    if body is not None:
        event["body"] = json.dumps(body)
    return event


@pytest.fixture
def like_module(monkeypatch):
    monkeypatch.setenv("POSTS_TABLE", "Posts")
    monkeypatch.setenv("LIKES_TABLE", "Likes")
    monkeypatch.syspath_prepend(BACKEND_DIR)

    mock_posts = MagicMock()
    mock_likes = MagicMock()
    mock_posts.table_name = "Posts"
    mock_likes.table_name = "Likes"

    def table_for(name):
        return {"Posts": mock_posts, "Likes": mock_likes}[name]

    mock_resource = MagicMock()
    mock_resource.Table.side_effect = table_for

    _clear_posts_modules()
    with patch("boto3.resource", return_value=mock_resource):
        like_post = importlib.import_module("posts.like_post")
        yield like_post, mock_posts, mock_likes
    _clear_posts_modules()


@pytest.fixture
def unlike_module(monkeypatch):
    monkeypatch.setenv("POSTS_TABLE", "Posts")
    monkeypatch.setenv("LIKES_TABLE", "Likes")
    monkeypatch.syspath_prepend(BACKEND_DIR)

    mock_posts = MagicMock()
    mock_likes = MagicMock()

    def table_for(name):
        return {"Posts": mock_posts, "Likes": mock_likes}[name]

    mock_resource = MagicMock()
    mock_resource.Table.side_effect = table_for

    _clear_posts_modules()
    with patch("boto3.resource", return_value=mock_resource):
        unlike_post = importlib.import_module("posts.unlike_post")
        yield unlike_post, mock_posts, mock_likes
    _clear_posts_modules()


@pytest.fixture
def create_comment_module(monkeypatch):
    monkeypatch.setenv("POSTS_TABLE", "Posts")
    monkeypatch.setenv("COMMENTS_TABLE", "Comments")
    monkeypatch.setenv("USERS_TABLE", "Users")
    monkeypatch.syspath_prepend(BACKEND_DIR)

    mock_posts = MagicMock()
    mock_comments = MagicMock()
    mock_users = MagicMock()

    def table_for(name):
        return {
            "Posts": mock_posts,
            "Comments": mock_comments,
            "Users": mock_users,
        }[name]

    mock_resource = MagicMock()
    mock_resource.Table.side_effect = table_for

    _clear_posts_modules()
    with patch("boto3.resource", return_value=mock_resource):
        create_comment = importlib.import_module("posts.create_comment")
        yield create_comment, mock_posts, mock_comments, mock_users
    _clear_posts_modules()


@pytest.fixture
def get_comments_module(monkeypatch):
    monkeypatch.setenv("COMMENTS_TABLE", "Comments")
    monkeypatch.setenv("USERS_TABLE", "Users")
    monkeypatch.syspath_prepend(BACKEND_DIR)

    mock_comments = MagicMock()
    mock_users = MagicMock()

    def table_for(name):
        return {"Comments": mock_comments, "Users": mock_users}[name]

    mock_resource = MagicMock()
    mock_resource.Table.side_effect = table_for

    _clear_posts_modules()
    with patch("boto3.resource", return_value=mock_resource):
        get_comments = importlib.import_module("posts.get_comments")
        yield get_comments, mock_comments, mock_users
    _clear_posts_modules()


def test_like_post_creates_like_and_increments_count(like_module):
    like_post, mock_posts, mock_likes = like_module
    mock_posts.query.return_value = {
        "Items": [{"postId": "post-1", "userId": "author-1", "createdAt": "2024-01-01T00:00:00+00:00"}]
    }

    response = like_post.handler(_auth_event(), None)

    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"liked": True}
    mock_likes.put_item.assert_called_once()
    mock_posts.update_item.assert_called_once()


def test_like_post_is_idempotent_when_already_liked(like_module):
    like_post, mock_posts, mock_likes = like_module
    mock_posts.query.return_value = {
        "Items": [{"postId": "post-1", "userId": "author-1", "createdAt": "2024-01-01T00:00:00+00:00"}]
    }
    mock_likes.put_item.side_effect = _client_error("ConditionalCheckFailedException")

    response = like_post.handler(_auth_event(), None)

    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"liked": True}
    mock_posts.update_item.assert_not_called()


def test_like_post_returns_404_when_missing(like_module):
    like_post, mock_posts, mock_likes = like_module
    mock_posts.query.return_value = {"Items": []}

    response = like_post.handler(_auth_event(), None)

    assert response["statusCode"] == 404
    mock_likes.put_item.assert_not_called()


def test_unlike_post_deletes_like_and_decrements_count(unlike_module):
    unlike_post, mock_posts, mock_likes = unlike_module
    mock_posts.query.return_value = {
        "Items": [{"postId": "post-1", "userId": "author-1", "createdAt": "2024-01-01T00:00:00+00:00"}]
    }

    response = unlike_post.handler(_auth_event(), None)

    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"liked": False}
    mock_likes.delete_item.assert_called_once()
    mock_posts.update_item.assert_called_once()


def test_create_comment_requires_text(create_comment_module):
    create_comment, mock_posts, mock_comments, mock_users = create_comment_module

    response = create_comment.handler(_auth_event(body={"text": "   "}), None)

    assert response["statusCode"] == 400
    mock_comments.put_item.assert_not_called()


def test_create_comment_saves_and_increments_count(create_comment_module):
    create_comment, mock_posts, mock_comments, mock_users = create_comment_module
    mock_posts.query.return_value = {
        "Items": [{"postId": "post-1", "userId": "author-1", "createdAt": "2024-01-01T00:00:00+00:00"}]
    }
    mock_users.get_item.return_value = {"Item": {"userId": "user-1", "username": "cam"}}

    response = create_comment.handler(_auth_event(body={"text": "Nice shot!"}), None)

    assert response["statusCode"] == 201
    body = json.loads(response["body"])
    assert body["text"] == "Nice shot!"
    assert body["username"] == "cam"
    assert body["postId"] == "post-1"
    mock_comments.put_item.assert_called_once()
    mock_posts.update_item.assert_called_once()


def test_get_comments_returns_enriched_list(get_comments_module):
    get_comments, mock_comments, mock_users = get_comments_module
    mock_comments.query.return_value = {
        "Items": [
            {
                "postId": "post-1",
                "createdAt": "2024-01-01T00:00:00+00:00#c1",
                "commentId": "c1",
                "userId": "user-2",
                "text": "Hello",
                "timestamp": "2024-01-01T00:00:00+00:00",
            }
        ]
    }
    mock_users.get_item.return_value = {"Item": {"username": "alex"}}

    response = get_comments.handler(_auth_event(), None)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert len(body["comments"]) == 1
    assert body["comments"][0]["username"] == "alex"
    assert body["comments"][0]["text"] == "Hello"

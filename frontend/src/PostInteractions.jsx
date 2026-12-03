import { useState } from "react";
import { fetchAuthSession } from "aws-amplify/auth";
import "./PostInteractions.css";

async function getAuthContext() {
  const config = await fetch("/config.json").then((res) => res.json());
  if (!config.apiUrl || config.apiUrl === "None") {
    throw new Error("API is not configured");
  }
  const session = await fetchAuthSession();
  const accessToken = session.tokens?.accessToken?.toString();
  if (!accessToken) {
    throw new Error("You must be signed in");
  }
  return { apiUrl: config.apiUrl, accessToken };
}

export default function PostInteractions({ post, onPostChange }) {
  const [likeBusy, setLikeBusy] = useState(false);
  const [showComments, setShowComments] = useState(false);
  const [comments, setComments] = useState([]);
  const [commentsLoading, setCommentsLoading] = useState(false);
  const [commentText, setCommentText] = useState("");
  const [commentBusy, setCommentBusy] = useState(false);
  const [error, setError] = useState("");

  const likeCount = Number(post.likeCount) || 0;
  const commentCount = Number(post.commentCount) || 0;

  async function toggleLike() {
    if (likeBusy) return;
    setLikeBusy(true);
    setError("");
    try {
      const { apiUrl, accessToken } = await getAuthContext();
      const action = post.likedByMe ? "unlike" : "like";
      const response = await fetch(`${apiUrl}/posts/${post.postId}/${action}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      if (!response.ok) {
        throw new Error(`Failed to ${action} post`);
      }
      const data = await response.json();
      onPostChange?.({
        ...post,
        likedByMe: data.liked,
        likeCount: data.liked
          ? likeCount + (post.likedByMe ? 0 : 1)
          : Math.max(0, likeCount - (post.likedByMe ? 1 : 0)),
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLikeBusy(false);
    }
  }

  async function loadComments() {
    setCommentsLoading(true);
    setError("");
    try {
      const { apiUrl, accessToken } = await getAuthContext();
      const response = await fetch(`${apiUrl}/posts/${post.postId}/comments`, {
        method: "GET",
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      if (!response.ok) {
        throw new Error("Failed to load comments");
      }
      const data = await response.json();
      setComments(data.comments || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setCommentsLoading(false);
    }
  }

  async function toggleComments() {
    const next = !showComments;
    setShowComments(next);
    if (next && comments.length === 0) {
      await loadComments();
    }
  }

  async function submitComment(event) {
    event.preventDefault();
    const text = commentText.trim();
    if (!text || commentBusy) return;

    setCommentBusy(true);
    setError("");
    try {
      const { apiUrl, accessToken } = await getAuthContext();
      const response = await fetch(`${apiUrl}/posts/${post.postId}/comments`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${accessToken}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ text }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.error || "Failed to post comment");
      }
      const comment = await response.json();
      setComments((prev) => [...prev, comment]);
      setCommentText("");
      onPostChange?.({
        ...post,
        commentCount: commentCount + 1,
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setCommentBusy(false);
    }
  }

  return (
    <div className="post-interactions">
      <div className="post-interactions-actions">
        <button
          type="button"
          className={`post-like-btn ${post.likedByMe ? "liked" : ""}`}
          onClick={toggleLike}
          disabled={likeBusy}
          aria-pressed={Boolean(post.likedByMe)}
          aria-label="Like post"
        >
          <svg
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill={post.likedByMe ? "currentColor" : "none"}
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67
              l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78
              l1.06 1.06L12 21.23l7.78-7.78
              1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
          </svg>
          <span>{likeCount}</span>
        </button>
        <button
          type="button"
          className={`post-comment-toggle ${showComments ? "open" : ""}`}
          onClick={toggleComments}
        >
          Comments
          <span>{commentCount}</span>
        </button>
      </div>

      {error && <p className="post-interactions-error">{error}</p>}

      {showComments && (
        <div className="post-comments">
          {commentsLoading ? (
            <p className="post-comments-empty">Loading comments…</p>
          ) : comments.length === 0 ? (
            <p className="post-comments-empty">No comments yet.</p>
          ) : (
            <ul className="post-comments-list">
              {comments.map((comment) => (
                <li key={comment.commentId || comment.createdAt}>
                  <strong>{comment.username}</strong>
                  <span>{comment.text}</span>
                  <time>
                    {new Date(comment.timestamp || comment.createdAt).toLocaleString()}
                  </time>
                </li>
              ))}
            </ul>
          )}

          <form className="post-comment-form" onSubmit={submitComment}>
            <input
              type="text"
              value={commentText}
              onChange={(e) => setCommentText(e.target.value)}
              placeholder="Write a comment…"
              maxLength={500}
              disabled={commentBusy}
            />
            <button type="submit" disabled={commentBusy || !commentText.trim()}>
              {commentBusy ? "Posting…" : "Post"}
            </button>
          </form>
        </div>
      )}
    </div>
  );
}

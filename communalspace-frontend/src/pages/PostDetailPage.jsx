import { useState, useEffect } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import PostCard from "../components/PostCard";
import { getPost } from "../api/posts";
import { getCurrentUser } from "../api/accounts";
import { formatTimeAgo } from "../utils/time";

export default function PostDetailPage() {
  const { postId } = useParams();
  const [post, setPost] = useState(null);
  const [currentUserId, setCurrentUserId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [searchParams] = useSearchParams();
  const rawComment = Number(searchParams.get("comment"));
  const highlightCommentId =
    Number.isInteger(rawComment) && rawComment > 0 ? rawComment : null;

  useEffect(() => {
    let ignore = false;

    async function load() {
      setLoading(true);
      setError("");
      setPost(null);
      try {
        const [postData, me] = await Promise.all([
          getPost(postId),
          getCurrentUser(),
        ]);
        if (ignore) return;
        setPost(postData);
        setCurrentUserId(me.id);
      } catch (err) {
        if (!ignore) setError(err.message);
      } finally {
        if (!ignore) setLoading(false);
      }
    }

    load();
    return () => {
      ignore = true;
    };
  }, [postId]);

  const notFound = error === "Post not found.";

  return (
    <div className="w-full max-w-2xl mx-auto p-4 sm:p-8">
      <Link
        to="/feed"
        className="inline-block text-sm font-semibold text-cs-muted hover:text-cs-orange mb-4"
      >
        ← Back to feed
      </Link>

      {loading && <p className="text-cs-muted text-sm">Loading post...</p>}

      {!loading && error && (
        <p className="text-sm text-cs-muted">
          {notFound ? "This post is no longer available." : error}
        </p>
      )}

      {post && (
        <PostCard
          key={`${post.id}-${highlightCommentId ?? "none"}`}
          id={post.id}
          authorName={post.author_name}
          community={post.community_name}
          timeAgo={formatTimeAgo(post.created_at)}
          content={post.content}
          media={post.media}
          likeCount={post.like_count}
          commentCount={post.comment_count}
          isBusiness={post.post_type === "business"}
          userHasLiked={post.user_has_liked}
          currentUserId={currentUserId}
          initialCommentsOpen
          highlightCommentId={highlightCommentId}
        />
      )}
    </div>
  );
}

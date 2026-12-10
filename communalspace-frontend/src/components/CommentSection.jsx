import { useState, useEffect, useRef } from "react";
import { motion } from "motion/react";
import { getComments, createComment, getComment } from "../api/comments";
import { extractCursor } from "../utils/pagination";
import CommentItem from "./CommentItem";
import CharCounter from "./CharCounter";
import { COMMENT_MAX_LENGTH, countChars } from "../utils/text";

export default function CommentSection({
  postId,
  currentUserId,
  onCommentAdded,
  autoFocus = false,
  highlightCommentId = null,
}) {
  const [comments, setComments] = useState([]);
  const [nextCursor, setNextCursor] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState("");
  const [shakeKey, setShakeKey] = useState(0);
  const [focus, setFocus] = useState(null); // { topId, reply }

  const [newComment, setNewComment] = useState("");
  const [posting, setPosting] = useState(false);
  const isOver = countChars(newComment) > COMMENT_MAX_LENGTH;
  const textareaRef = useRef(null);

  async function resolveFocus(postId, target) {
    if (!target || target.post !== postId) return null;
    if (!target.parent) return { top: target, reply: null };

    const parent = await getComment(target.parent).catch(() => null);
    return parent ? { top: parent, reply: target } : null;
  }

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setLoading(true);

      try {
        const [data, target] = await Promise.all([
          getComments(postId),
          highlightCommentId
            ? getComment(highlightCommentId).catch(() => null)
            : null,
        ]);
        const resolved = await resolveFocus(postId, target);

        if (cancelled) return;

        if (resolved) {
          setComments([
            resolved.top,
            ...data.results.filter((c) => c.id !== resolved.top.id),
          ]);
          setFocus({ topId: resolved.top.id, reply: resolved.reply });
        } else {
          setComments(data.results);
        }
        setNextCursor(extractCursor(data.next));
      } catch (err) {
        if (!cancelled) setError(err.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();

    return () => {
      cancelled = true;
    };
  }, [postId, highlightCommentId]);

  useEffect(() => {
    if (autoFocus) {
      setTimeout(() => {
        textareaRef.current?.focus();
      }, 0);
    }
  }, [autoFocus]);

  async function loadMore() {
    if (!nextCursor) return;

    setLoadingMore(true);

    try {
      const data = await getComments(postId, nextCursor);

      setComments((prev) => {
        const seen = new Set(prev.map((c) => c.id));
        return [...prev, ...data.results.filter((c) => !seen.has(c.id))];
      });
      setNextCursor(extractCursor(data.next));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingMore(false);
    }
  }

  function handleChange(e) {
    setNewComment(e.target.value);

    const textarea = textareaRef.current;

    if (textarea) {
      textarea.style.height = "auto";
      textarea.style.height = `${textarea.scrollHeight}px`;
    }
  }

  async function handleSubmit() {
    if (!newComment.trim() || posting) return;
    if (isOver) {
      setShakeKey((k) => k + 1);
      return;
    }
    setPosting(true);

    try {
      const created = await createComment(postId, newComment);

      setComments((prev) => [created, ...prev]);
      setNewComment("");

      if (textareaRef.current) {
        textareaRef.current.style.height = "auto";
      }

      onCommentAdded?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setPosting(false);
    }
  }

  return (
    <div className="mt-4 pt-4 border-t-2 border-cs-line min-w-0">
      <div className="flex items-end gap-2 mb-3 min-w-0">
        <textarea
          ref={textareaRef}
          value={newComment}
          onChange={handleChange}
          placeholder="Write a comment..."
          rows={1}
          onFocus={() => {
            textareaRef.current?.focus();
          }}
          className={`flex-1 min-w-0 text-sm border-2 rounded-2xl px-4 py-2 outline-none resize-none overflow-hidden bg-transparent ${isOver ? "border-cs-red" : "border-cs-line"}`}
        />

        <motion.button
          whileTap={{ scale: 0.96 }}
          onClick={handleSubmit}
          disabled={posting || !newComment.trim()}
          className="bg-cs-orange text-white font-bold text-xs px-4 py-2 rounded-full disabled:opacity-50 flex-shrink-0"
        >
          Post
        </motion.button>
      </div>
      <div className="flex justify-end -mt-2 mb-3 pr-2">
        <CharCounter
          value={newComment}
          max={COMMENT_MAX_LENGTH}
          shakeKey={shakeKey}
        />
      </div>

      {error && <p className="text-xs text-cs-red mb-2">{error}</p>}

      {loading && <p className="text-xs text-cs-muted">Loading comments...</p>}

      {!loading && comments.length === 0 && (
        <p className="text-xs text-cs-muted">No comments yet.</p>
      )}

      {comments.map((comment) => (
        <CommentItem
          key={comment.id}
          comment={comment}
          currentUserId={currentUserId}
          onReplyAdded={onCommentAdded}
          onCommentChanged={(updated) =>
            setComments((prev) =>
              prev.map((c) => (c.id === updated.id ? updated : c)),
            )
          }
          onCommentDeleted={(deletedId, replyTotal = 0) => {
            setComments((prev) => prev.filter((c) => c.id !== deletedId));
            onCommentAdded?.(-(1 + replyTotal));
          }}
          highlight={focus?.topId === comment.id && !focus.reply}
          focusReply={focus?.topId === comment.id ? focus.reply : null}
        />
      ))}

      {nextCursor && (
        <button
          onClick={loadMore}
          disabled={loadingMore}
          className="text-xs font-semibold text-cs-orange mt-2"
        >
          {loadingMore ? "Loading..." : "Load more comments"}
        </button>
      )}
    </div>
  );
}

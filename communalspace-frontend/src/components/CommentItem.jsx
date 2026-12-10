import { useState, useRef, useEffect } from "react";
import { motion } from "motion/react";
import {
  getReplies,
  createReply,
  toggleCommentLike,
  updateComment,
  deleteComment,
} from "../api/comments";
import { extractCursor } from "../utils/pagination";
import { formatTimeAgo } from "../utils/time";
import CharCounter from "./CharCounter";
import { COMMENT_MAX_LENGTH, countChars } from "../utils/text";

function EditableTextarea({ value, onChange, onSubmit, onCancel, submitting }) {
  const ref = useRef(null);
  const [shakeKey, setShakeKey] = useState(0);
  const isOver = countChars(value) > COMMENT_MAX_LENGTH;

  useEffect(() => {
    const textarea = ref.current;

    if (textarea) {
      textarea.style.height = "auto";
      textarea.style.height = `${textarea.scrollHeight}px`;
    }
  }, []);

  function handleChange(e) {
    onChange(e.target.value);

    const textarea = ref.current;

    if (textarea) {
      textarea.style.height = "auto";
      textarea.style.height = `${textarea.scrollHeight}px`;
    }
  }

  function handleSave() {
    if (isOver) {
      setShakeKey((k) => k + 1);
      return;
    }
    onSubmit();
  }

  return (
    <div className="mt-1 min-w-0">
      <div className="flex items-end gap-2 min-w-0">
        <textarea
          ref={ref}
          value={value}
          onChange={handleChange}
          rows={1}
          autoFocus
          className={`flex-1 min-w-0 text-xs border-2 rounded-2xl px-3 py-1.5 outline-none resize-none overflow-hidden bg-transparent ${
            isOver ? "border-cs-red" : "border-cs-orange"
          }`}
        />

        <button
          onClick={handleSave}
          disabled={submitting || !value.trim()}
          className="text-xs font-bold text-cs-orange disabled:opacity-40 flex-shrink-0"
        >
          Save
        </button>

        <button
          onClick={onCancel}
          className="text-xs font-semibold text-cs-muted flex-shrink-0"
        >
          Cancel
        </button>
      </div>

      <div className="flex justify-end pr-2 mt-0.5">
        <CharCounter
          value={value}
          max={COMMENT_MAX_LENGTH}
          shakeKey={shakeKey}
        />
      </div>
    </div>
  );
}

export default function CommentItem({
  comment,
  currentUserId,
  onReplyAdded,
  onCommentChanged,
  onCommentDeleted,
  highlight = false,
  focusReply = null,
}) {
  const isOwn = currentUserId != null && comment.author === currentUserId;

  const [liked, setLiked] = useState(comment.user_has_liked);
  const [likeCount, setLikeCount] = useState(comment.like_count);

  const [repliesOpen, setRepliesOpen] = useState(Boolean(focusReply));
  const [replies, setReplies] = useState(focusReply ? [focusReply] : []);
  const [loadingReplies, setLoadingReplies] = useState(Boolean(focusReply));
  const [repliesLoaded, setRepliesLoaded] = useState(false);
  const [repliesNextCursor, setRepliesNextCursor] = useState(null);

  const [replyBoxOpen, setReplyBoxOpen] = useState(false);
  const [replyText, setReplyText] = useState("");
  const [postingReply, setPostingReply] = useState(false);

  const replyTextareaRef = useRef(null);

  const [editing, setEditing] = useState(false);
  const [editText, setEditText] = useState(comment.content);
  const [savingEdit, setSavingEdit] = useState(false);

  const [editingReplyId, setEditingReplyId] = useState(null);
  const [editReplyText, setEditReplyText] = useState("");
  const [savingReplyEdit, setSavingReplyEdit] = useState(false);

  const [replyShakeKey, setReplyShakeKey] = useState(0);
  const replyIsOver = countChars(replyText) > COMMENT_MAX_LENGTH;

  const [replyCount, setReplyCount] = useState(comment.reply_count);
  const targetRef = useRef(null);
  const hasFocus = highlight || Boolean(focusReply);
  const [flash, setFlash] = useState(hasFocus);

  useEffect(() => {
    if (!hasFocus) return;
    targetRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
    const timer = setTimeout(() => setFlash(false), 2200);
    return () => clearTimeout(timer);
  }, [hasFocus]);

  useEffect(() => {
    if (!focusReply) return;
    let ignore = false;

    async function loadThread() {
      try {
        const data = await getReplies(comment.id);
        if (ignore) return;
        setReplies([
          focusReply,
          ...data.results.filter((r) => r.id !== focusReply.id),
        ]);
        setRepliesNextCursor(extractCursor(data.next));
        setRepliesLoaded(true);
      } catch {
        // keep showing just the focused reply
      } finally {
        if (!ignore) setLoadingReplies(false);
      }
    }

    loadThread();
    return () => {
      ignore = true;
    };
  }, [comment.id, focusReply]);

  async function handleToggleLike() {
    const prevLiked = liked;
    const prevCount = likeCount;

    setLiked(!liked);
    setLikeCount(liked ? likeCount - 1 : likeCount + 1);

    try {
      await toggleCommentLike(comment.id);
    } catch {
      setLiked(prevLiked);
      setLikeCount(prevCount);
    }
  }

  async function loadReplies() {
    setLoadingReplies(true);

    try {
      const data = await getReplies(comment.id);

      setReplies(data.results);
      setRepliesNextCursor(extractCursor(data.next));
      setRepliesLoaded(true);
    } finally {
      setLoadingReplies(false);
    }
  }

  async function loadMoreReplies() {
    if (!repliesNextCursor) return;

    setLoadingReplies(true);

    try {
      const data = await getReplies(comment.id, repliesNextCursor);

      setReplies((prev) => {
        const seen = new Set(prev.map((r) => r.id));
        return [...prev, ...data.results.filter((r) => !seen.has(r.id))];
      });
      setRepliesNextCursor(extractCursor(data.next));
    } finally {
      setLoadingReplies(false);
    }
  }

  function handleToggleReplies() {
    if (!repliesOpen && !repliesLoaded) {
      loadReplies();
    }

    setRepliesOpen((prev) => !prev);
  }

  function handleReplyChange(e) {
    setReplyText(e.target.value);

    const textarea = replyTextareaRef.current;

    if (textarea) {
      textarea.style.height = "auto";
      textarea.style.height = `${textarea.scrollHeight}px`;
    }
  }

  function handleOpenReplyBox() {
    setReplyBoxOpen(true);

    // Wait for the textarea to be rendered, then focus it.
    setTimeout(() => {
      replyTextareaRef.current?.focus();
    }, 0);
  }

  async function handleSubmitReply() {
    if (!replyText.trim() || postingReply) return;
    if (replyIsOver) {
      setReplyShakeKey((k) => k + 1);
      return;
    }

    setPostingReply(true);

    try {
      const newReply = await createReply(comment.id, replyText);
      setReplyCount((c) => c + 1);

      if (repliesLoaded) {
        setReplies((prev) => [...prev, newReply]);
      } else {
        await loadReplies(); // fetches everything from the server, new reply included
      }

      setReplyText("");

      if (replyTextareaRef.current) {
        replyTextareaRef.current.style.height = "auto";
      }

      setReplyBoxOpen(false);
      setRepliesOpen(true);

      onReplyAdded?.();
    } finally {
      setPostingReply(false);
    }
  }

  async function handleSaveEdit() {
    if (!editText.trim() || savingEdit) return;

    setSavingEdit(true);

    try {
      const updated = await updateComment(comment.id, editText);

      onCommentChanged?.(updated);
      setEditing(false);
    } finally {
      setSavingEdit(false);
    }
  }

  async function handleDelete() {
    try {
      await deleteComment(comment.id);
      onCommentDeleted?.(comment.id, replyCount);
    } catch {
      // Leave the comment in place if deletion failed.
    }
  }

  function startEditingReply(reply) {
    setEditingReplyId(reply.id);
    setEditReplyText(reply.content);
  }

  async function handleSaveReplyEdit(replyId) {
    if (!editReplyText.trim() || savingReplyEdit) return;

    setSavingReplyEdit(true);

    try {
      const updated = await updateComment(replyId, editReplyText);

      setReplies((prev) =>
        prev.map((reply) => (reply.id === replyId ? updated : reply)),
      );

      setEditingReplyId(null);
    } finally {
      setSavingReplyEdit(false);
    }
  }

  async function handleDeleteReply(replyId) {
    try {
      await deleteComment(replyId);

      setReplies((prev) => prev.filter((reply) => reply.id !== replyId));

      const next = Math.max(0, replyCount - 1);
      setReplyCount(next);
      if (next === 0) setRepliesOpen(false);

      onReplyAdded?.(-1);
    } catch {
      // Leave the reply in place if deletion failed.
    }
  }

  return (
    <div
      ref={highlight ? targetRef : undefined}
      className={`py-3 border-b border-cs-line last:border-b-0 min-w-0 transition-colors duration-700 ${
        highlight && flash ? "bg-cs-orange/10 rounded-xl" : ""
      }`}
    >
      <div className="flex items-start gap-2.5 min-w-0">
        {/* Comment avatar */}
        <div className="w-8 h-8 rounded-full bg-cs-magenta flex-shrink-0" />

        {/* Comment content */}
        <div className="flex-1 min-w-0 max-w-full">
          {editing ? (
            <EditableTextarea
              value={editText}
              onChange={setEditText}
              onSubmit={handleSaveEdit}
              onCancel={() => {
                setEditing(false);
                setEditText(comment.content);
              }}
              submitting={savingEdit}
            />
          ) : (
            <div className="w-full max-w-full min-w-0 overflow-hidden bg-cs-bg rounded-2xl px-3 py-2">
              <span className="text-xs font-bold text-cs-ink block">
                {comment.author_name}
              </span>

              <p className="text-sm text-cs-ink whitespace-pre-wrap break-words">
                {comment.content}
              </p>
            </div>
          )}

          {/* Comment actions */}
          <div className="flex items-center gap-3 mt-1 pl-1 min-w-0">
            <span className="text-[11px] text-cs-muted">
              {formatTimeAgo(comment.created_at)}
            </span>

            <button
              onClick={handleToggleLike}
              className={`text-[11px] font-semibold ${
                liked ? "text-cs-red" : "text-cs-muted"
              }`}
            >
              Like{likeCount > 0 ? ` (${likeCount})` : ""}
            </button>

            <button
              onClick={handleOpenReplyBox}
              className="text-[11px] font-semibold text-cs-muted"
            >
              Reply
            </button>

            {isOwn && !editing && (
              <>
                <button
                  onClick={() => setEditing(true)}
                  className="text-[11px] font-semibold text-cs-muted"
                >
                  Edit
                </button>

                <button
                  onClick={handleDelete}
                  className="text-[11px] font-semibold text-cs-red"
                >
                  Delete
                </button>
              </>
            )}
          </div>

          {/* Reply input */}
          {replyBoxOpen && (
            <div className="mt-2 min-w-0">
              <div className="flex items-end gap-2 min-w-0">
                <textarea
                  ref={replyTextareaRef}
                  value={replyText}
                  onChange={handleReplyChange}
                  placeholder={`Reply to ${comment.author_name}...`}
                  rows={1}
                  className={`flex-1 min-w-0 text-xs border-2 rounded-2xl px-3 py-1.5 outline-none resize-none overflow-hidden bg-transparent ${
                    replyIsOver ? "border-cs-red" : "border-cs-line"
                  }`}
                />

                <motion.button
                  whileTap={{ scale: 0.95 }}
                  onClick={handleSubmitReply}
                  disabled={postingReply || !replyText.trim()}
                  className="text-xs font-bold text-cs-orange disabled:opacity-40 flex-shrink-0"
                >
                  Send
                </motion.button>
              </div>

              <div className="flex justify-end pr-2 mt-0.5">
                <CharCounter
                  value={replyText}
                  max={COMMENT_MAX_LENGTH}
                  shakeKey={replyShakeKey}
                />
              </div>
            </div>
          )}

          {/* Replies toggle */}
          {replyCount > 0 && (
            <button
              onClick={handleToggleReplies}
              className="text-[11px] font-bold text-cs-muted mt-2 block"
            >
              {repliesOpen
                ? "Hide replies"
                : `View ${replyCount} repl${replyCount === 1 ? "y" : "ies"}`}
            </button>
          )}

          {/* Replies */}
          {repliesOpen && (
            <div className="pl-4 mt-2 border-l-2 border-cs-line flex flex-col gap-2 min-w-0 max-w-full">
              {replies.map((reply) => {
                const isOwnReply =
                  currentUserId != null && reply.author === currentUserId;
                const isEditingThisReply = editingReplyId === reply.id;
                const isFocusedReply = focusReply?.id === reply.id;

                return (
                  <div
                    key={reply.id}
                    ref={isFocusedReply ? targetRef : undefined}
                    className={`flex items-start gap-2 min-w-0 max-w-full transition-colors duration-700 ${
                      isFocusedReply && flash
                        ? "bg-cs-orange/10 rounded-xl"
                        : ""
                    }`}
                  >
                    {/* Reply avatar */}
                    <div className="w-6 h-6 rounded-full bg-cs-magenta flex-shrink-0" />

                    {/* Reply content */}
                    <div className="flex-1 min-w-0 max-w-full">
                      {isEditingThisReply ? (
                        <EditableTextarea
                          value={editReplyText}
                          onChange={setEditReplyText}
                          onSubmit={() => handleSaveReplyEdit(reply.id)}
                          onCancel={() => setEditingReplyId(null)}
                          submitting={savingReplyEdit}
                        />
                      ) : (
                        <div className="w-full max-w-full min-w-0 overflow-hidden bg-cs-bg rounded-2xl px-3 py-1.5">
                          <span className="text-[11px] font-bold text-cs-ink block">
                            {reply.author_name}
                          </span>

                          <p className="text-xs text-cs-ink whitespace-pre-wrap break-words">
                            {reply.content}
                          </p>
                        </div>
                      )}

                      {/* Reply actions */}
                      <div className="flex items-center gap-2 pl-1 mt-0.5">
                        <span className="text-[10px] text-cs-muted">
                          {formatTimeAgo(reply.created_at)}
                        </span>

                        {isOwnReply && !isEditingThisReply && (
                          <>
                            <button
                              onClick={() => startEditingReply(reply)}
                              className="text-[10px] font-semibold text-cs-muted"
                            >
                              Edit
                            </button>

                            <button
                              onClick={() => handleDeleteReply(reply.id)}
                              className="text-[10px] font-semibold text-cs-red"
                            >
                              Delete
                            </button>
                          </>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}

              {repliesNextCursor && (
                <button
                  onClick={loadMoreReplies}
                  disabled={loadingReplies}
                  className="text-[11px] font-semibold text-cs-orange self-start"
                >
                  {loadingReplies ? "Loading..." : "Load more replies"}
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

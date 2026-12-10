import { apiRequest } from "./client";

export function getComments(postId, cursor) {
  const query = cursor ? `?cursor=${encodeURIComponent(cursor)}` : "";
  return apiRequest(`/posts/${postId}/comments/${query}`);
}

export function getComment(commentId) {
  return apiRequest(`/posts/comments/${commentId}/`);
}

export function createComment(postId, content) {
  return apiRequest(`/posts/${postId}/comments/create/`, {
    method: "POST",
    body: JSON.stringify({ content }),
  });
}

export function updateComment(commentId, content) {
  return apiRequest(`/posts/comments/${commentId}/update/`, {
    method: "PATCH",
    body: JSON.stringify({ content }),
  });
}

export function deleteComment(commentId) {
  return apiRequest(`/posts/comments/${commentId}/delete/`, {
    method: "DELETE",
  });
}

export function getReplies(commentId, cursor) {
  const query = cursor ? `?cursor=${encodeURIComponent(cursor)}` : "";
  return apiRequest(`/posts/comments/${commentId}/replies/${query}`);
}

export function createReply(commentId, content) {
  return apiRequest(`/posts/comments/${commentId}/reply/`, {
    method: "POST",
    body: JSON.stringify({ content }),
  });
}

export function toggleCommentLike(commentId) {
  return apiRequest(`/posts/comments/${commentId}/like/`, {
    method: "POST",
  });
}

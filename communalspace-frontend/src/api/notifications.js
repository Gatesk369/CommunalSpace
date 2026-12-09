import { apiRequest } from "./client";

export function getNotifications({ cursor } = {}) {
  const params = new URLSearchParams();
  if (cursor) params.set("cursor", cursor);

  const query = params.toString();
  return apiRequest(`/notifications/${query ? `?${query}` : ""}`);
}

export function getUnreadCount() {
  return apiRequest("/notifications/unread-count/");
}

export function markNotificationRead(id) {
  return apiRequest(`/notifications/${id}/read/`, { method: "PATCH" });
}

export function markAllNotificationsRead() {
  return apiRequest("/notifications/mark-all-read/", { method: "PATCH" });
}

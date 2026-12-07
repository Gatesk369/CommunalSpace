import { apiRequest } from "./client";

export function getCommunities() {
  return apiRequest("/communities/");
}

export function getCommunityDetail(communityId) {
  return apiRequest(`/communities/${communityId}/`);
}

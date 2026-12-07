import { useState, useEffect, useRef, useCallback } from "react";
import { extractCursor } from "../utils/pagination";
import AnnouncementBanner from "../components/AnnouncementBanner";
import PostComposer from "../components/PostComposer";
import PostCard from "../components/PostCard";
import NearbyBusinessesCard from "../components/NearbyBusinessesCard";
import CommunityAdminsCard from "../components/CommunityAdminsCard";
import MessagesBar from "../components/MessagesBar";
import { getPosts } from "../api/posts";
import { getBusinesses } from "../api/businesses";
import { getCurrentUser } from "../api/accounts";
import { getCommunityDetail } from "../api/communities";
import { getAnnouncements } from "../api/announcements";
import { formatTimeAgo } from "../utils/time";
import { useFeedScope } from "../context/FeedScopeContext"; // adjust path

export default function FeedPage() {
  const { scope, myCommunityId, ready } = useFeedScope();
  const [showBanner, setShowBanner] = useState(true);
  const [posts, setPosts] = useState([]);
  const [businesses, setBusinesses] = useState([]);
  const [admins, setAdmins] = useState([]);
  const [announcement, setAnnouncement] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [currentUserId, setCurrentUserId] = useState(null);
  const [nextCursor, setNextCursor] = useState(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const feedVersion = useRef(0);
  const sentinelRef = useRef(null);
  const [loadMoreError, setLoadMoreError] = useState("");

  // Effect A: sidebar data, runs once
  useEffect(() => {
    let ignore = false;

    async function loadSidebar() {
      try {
        const [businessesData, currentUser, announcementsData] =
          await Promise.all([
            getBusinesses(),
            getCurrentUser(),
            getAnnouncements(),
          ]);
        if (ignore) return;

        setCurrentUserId(currentUser.id);
        setBusinesses(businessesData);

        if (currentUser.community) {
          const community = await getCommunityDetail(currentUser.community);
          if (ignore) return;
          setAdmins(community.admin_names);

          const relevant = announcementsData.filter((a) =>
            a.communities.includes(currentUser.community),
          );
          if (relevant.length > 0) {
            setAnnouncement(relevant[0]);
          }
        }
      } catch (err) {
        console.error("Feed sidebar failed to load:", err);
      }
    }

    loadSidebar();
    return () => {
      ignore = true;
    };
  }, []);

  // Effect B: posts, re-runs whenever the scope changes
  useEffect(() => {
    if (!ready) return;
    let ignore = false;
    feedVersion.current += 1;

    async function loadPosts() {
      setLoadMoreError("");
      setLoading(true);
      setLoadingMore(false);
      setError("");
      setPosts([]);
      setNextCursor(null);
      try {
        const data = await getPosts({
          community: scope === "everyone" ? undefined : scope,
        });
        if (ignore) return;
        setPosts(data.results);
        setNextCursor(data.next ? extractCursor(data.next) : null);
      } catch (err) {
        if (!ignore) setError(err.message);
      } finally {
        if (!ignore) setLoading(false);
      }
    }

    loadPosts();
    return () => {
      ignore = true;
    };
  }, [scope, ready]);

  function handlePostCreated(newPost) {
    if (scope === "everyone" || newPost.community === scope) {
      setPosts((prev) => [newPost, ...prev]);
    }
  }

  const handleLoadMore = useCallback(async () => {
    if (!nextCursor || loadingMore) return;
    const version = feedVersion.current;
    setLoadingMore(true);
    setLoadMoreError("");
    try {
      const data = await getPosts({
        community: scope === "everyone" ? undefined : scope,
        cursor: nextCursor,
      });
      if (version !== feedVersion.current) return; // scope changed mid-flight

      setPosts((prev) => {
        const seen = new Set(prev.map((p) => p.id));
        return [...prev, ...data.results.filter((p) => !seen.has(p.id))];
      });
      setNextCursor(data.next ? extractCursor(data.next) : null);
    } catch (err) {
      if (version === feedVersion.current) setLoadMoreError(err.message);
    } finally {
      if (version === feedVersion.current) setLoadingMore(false);
    }
  }, [nextCursor, loadingMore, scope]);

  useEffect(() => {
    const el = sentinelRef.current;
    if (!el || !nextCursor || loadingMore || error || loadMoreError) return;

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) handleLoadMore();
      },
      { rootMargin: "400px" },
    );

    observer.observe(el);
    return () => observer.disconnect();
  }, [nextCursor, loadingMore, error, loadMoreError, handleLoadMore]);

  const viewingOtherCommunity = scope !== "everyone" && scope !== myCommunityId;

  return (
    <div className="w-full grid grid-cols-[minmax(0,1.3fr)_28rem] gap-8 p-4 sm:p-8">
      <main className="w-full min-w-0">
        {showBanner && announcement && (
          <AnnouncementBanner
            urgency={announcement.urgency}
            message={announcement.title}
            onDismiss={() => setShowBanner(false)}
          />
        )}
        <PostComposer onPostCreated={handlePostCreated} />

        {loading && <p className="text-cs-muted text-sm">Loading posts...</p>}
        {error && <p className="text-cs-red text-sm">{error}</p>}
        {!loading && !error && posts.length === 0 && (
          <p className="text-cs-muted text-sm">
            {viewingOtherCommunity
              ? "No posts in this community yet."
              : "No posts yet. Be the first to share something!"}
          </p>
        )}

        {posts.map((post) => (
          <PostCard
            key={post.id}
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
          />
        ))}
        {nextCursor && <div ref={sentinelRef} className="h-px" />}

        {loadingMore && (
          <p className="text-cs-muted text-sm text-center py-4">
            Loading more...
          </p>
        )}

        {loadMoreError && (
          <div className="text-center py-4">
            <p className="text-cs-red text-sm mb-1">
              Couldn&apos;t load more posts.
            </p>
            <button
              type="button"
              onClick={handleLoadMore}
              className="text-sm font-medium text-cs-coral hover:underline"
            >
              Try again
            </button>
          </div>
        )}
      </main>

      <aside className="flex flex-col gap-8">
        <NearbyBusinessesCard
          businesses={businesses.map((b) => ({
            id: b.id,
            name: b.name,
            initiallyFollowing: b.is_following,
          }))}
        />
        <CommunityAdminsCard admins={admins} />
        <MessagesBar unreadCount={13} />
      </aside>
    </div>
  );
}

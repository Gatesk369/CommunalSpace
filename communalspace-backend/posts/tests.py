from accounts.models import User
from businesses.models import Business, BusinessBranch
from communities.models import Community
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from notifications.models import Notification
from rest_framework import status
from rest_framework.test import APIClient

from posts.serializers import CommentSerializer

from .models import Comment, CommentLike, Like, Post, PostMedia, Report


class PostAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.community_1 = Community.objects.create(
            name="Community One",
            city="Kampala",
            address="Address One",
        )

        self.community_2 = Community.objects.create(
            name="Community Two",
            city="Kampala",
            address="Address Two",
        )

        self.resident = User.objects.create_user(
            email="resident@example.com",
            password="password123",
            first_name="John",
            last_name="Resident",
            role=User.RESIDENT,
            community=self.community_1,
            is_active=True,
        )

        self.resident_2 = User.objects.create_user(
            email="resident2@example.com",
            password="password123",
            first_name="Jane",
            last_name="Resident",
            role=User.RESIDENT,
            community=self.community_2,
            is_active=True,
        )

        self.resident_3 = User.objects.create_user(
            email="resident3@example.com",
            password="password123",
            first_name="Jamis",
            last_name="Resident",
            role=User.RESIDENT,
            community=self.community_2,
            is_active=True,
        )

        self.business_owner = User.objects.create_user(
            email="business@example.com",
            password="password123",
            first_name="Business",
            last_name="Owner",
            role=User.BUSINESS_OWNER,
            community=self.community_1,
            is_active=True,
        )

        self.non_owner = User.objects.create_user(
            email="notowner@example.com",
            password="password123",
            first_name="Not",
            last_name="Owner",
            role=User.BUSINESS_OWNER,
            community=self.community_1,
            is_active=True,
        )

        self.business = Business.objects.create(
            name="Test Business",
            owner=self.business_owner,
            community=self.community_1,
            status=Business.APPROVED,
        )

        self.branch = BusinessBranch.objects.create(
            business=self.business,
            community=self.community_1,
            address="Branch Address",
            city="Kampala",
            contact_phone="0700000000",
            contact_email="branch@example.com",
            status=BusinessBranch.APPROVED,
        )

        self.post = Post.objects.create(
            author=self.resident,
            community=self.community_1,
            post_type=Post.USER,
            content="Test post",
        )
        self.community_admin = User.objects.create_user(
            email="commadmin@example.com",
            password="password123",
            first_name="Comm",
            last_name="Admin",
            role=User.COMMUNITY_ADMIN,
            community=self.community_1,
            is_active=True,
        )
        self.community_1.admins.add(self.community_admin)

        self.community_admin_2 = User.objects.create_user(
            email="commadmin2@example.com",
            password="password123",
            first_name="Comm2",
            last_name="Admin",
            role=User.COMMUNITY_ADMIN,
            community=self.community_2,
            is_active=True,
        )
        self.community_2.admins.add(self.community_admin_2)

        self.platform_admin = User.objects.create_user(
            email="platformadmin@example.com",
            password="password123",
            first_name="Platform",
            last_name="Admin",
            role=User.ADMIN,
            is_active=True,
        )

    def authenticate(self, user=None):
        self.client.force_authenticate(
            user=user or self.resident,
        )

    # ---------------------------------------------------------
    # POST LIST
    # ---------------------------------------------------------

    def test_post_list_requires_authentication(self):
        response = self.client.get(reverse("post-list"))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_post_list_returns_active_posts(self):
        self.authenticate()

        Post.objects.create(
            author=self.resident,
            community=self.community_1,
            post_type=Post.USER,
            content="Active post",
            status=Post.ACTIVE,
        )

        Post.objects.create(
            author=self.resident,
            community=self.community_1,
            post_type=Post.USER,
            content="Removed post",
            status=Post.REMOVED,
        )

        response = self.client.get(reverse("post-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

    def test_post_list_can_filter_by_community(self):
        self.authenticate()

        Post.objects.create(
            author=self.resident_2,
            community=self.community_2,
            post_type=Post.USER,
            content="Community two post",
        )

        response = self.client.get(
            reverse("post-list"),
            {"community": self.community_2.id},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["community"],
            self.community_2.id,
        )

    def test_post_list_can_filter_by_post_type(self):
        self.authenticate()

        Post.objects.create(
            author=self.business_owner,
            branch=self.branch,
            community=self.community_1,
            post_type=Post.BUSINESS,
            content="Business post",
        )

        response = self.client.get(
            reverse("post-list"),
            {"post_type": Post.BUSINESS},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["post_type"],
            Post.BUSINESS,
        )

    def test_post_list_can_filter_by_community_and_type(self):
        self.authenticate()

        Post.objects.create(
            author=self.business_owner,
            branch=self.branch,
            community=self.community_1,
            post_type=Post.BUSINESS,
            content="Business post",
        )

        Post.objects.create(
            author=self.business_owner,
            branch=self.branch,
            community=self.community_2,
            post_type=Post.BUSINESS,
            content="Other community business post",
        )

        response = self.client.get(
            reverse("post-list"),
            {
                "community": self.community_1.id,
                "post_type": Post.BUSINESS,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)

    def test_invalid_community_id_returns_400(self):
        self.authenticate()

        Post.objects.create(
            author=self.business_owner,
            branch=self.branch,
            community=self.community_1,
            post_type=Post.BUSINESS,
            content="Business post",
        )

        response = self.client.get(
            reverse("post-list"),
            {"community": "ksckdc"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_post_comment_count_excludes_removed_comments(self):
        self.authenticate()
        post = Post.objects.create(
            author=self.resident,
            community=self.community_1,
            post_type=Post.USER,
            content="hi",
        )
        Comment.objects.create(post=post, author=self.resident, content="visible")
        Comment.objects.create(post=post, author=self.resident, content="visible too")
        Comment.objects.create(
            post=post, author=self.resident, content="removed", is_active=False
        )

        response = self.client.get(reverse("post-list"))
        result = next(p for p in response.data["results"] if p["id"] == post.id)

        self.assertEqual(result["comment_count"], 2)

    def test_comment_reply_count_excludes_removed_replies(self):
        post = Post.objects.create(
            author=self.resident,
            community=self.community_1,
            post_type=Post.USER,
            content="hi",
        )
        parent = Comment.objects.create(
            post=post, author=self.resident, content="parent"
        )
        Comment.objects.create(
            post=post, author=self.resident, parent=parent, content="a"
        )
        Comment.objects.create(
            post=post,
            author=self.resident,
            parent=parent,
            content="b",
            is_active=False,
        )

        data = CommentSerializer(parent).data  # un-annotated -> exercises the fallback

        self.assertEqual(data["reply_count"], 1)

    # ---------------------------------------------------------
    # POST CREATE
    # ---------------------------------------------------------

    def test_resident_can_create_user_post(self):
        self.authenticate()

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": "Hello community!",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        post = Post.objects.get(content="Hello community!")

        self.assertEqual(post.author, self.resident)
        self.assertEqual(post.community, self.community_1)
        self.assertEqual(post.post_type, Post.USER)

    def test_business_owner_can_create_user_post(self):
        self.authenticate(self.business_owner)

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": "Business owner user post",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        post = Post.objects.get(content="Business owner user post")

        self.assertEqual(post.post_type, Post.USER)
        self.assertEqual(post.community, self.community_1)

    def test_business_owner_can_create_business_post(self):
        self.authenticate(self.business_owner)

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.BUSINESS,
                "branch": self.branch.id,
                "content": "Business announcement",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        post = Post.objects.get(content="Business announcement")

        self.assertEqual(post.author, self.business_owner)
        self.assertEqual(post.branch, self.branch)
        self.assertEqual(post.community, self.branch.community)
        self.assertEqual(post.post_type, Post.BUSINESS)

    def test_resident_cannot_create_business_post(self):
        self.authenticate(self.resident)

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.BUSINESS,
                "branch": self.branch.id,
                "content": "Unauthorized business post",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_business_owner_cannot_create_business_post_for_someone_elses_branch(
        self,
    ):
        other_business = Business.objects.create(
            name="Other Business",
            owner=self.non_owner,
            community=self.community_1,
            status=Business.APPROVED,
        )

        other_branch = BusinessBranch.objects.create(
            business=other_business,
            community=self.community_1,
            address="Other Address",
            city="Kampala",
            contact_phone="0711111111",
            contact_email="other@example.com",
            status=BusinessBranch.APPROVED,
        )

        self.authenticate(self.business_owner)

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.BUSINESS,
                "branch": other_branch.id,
                "content": "Someone else's branch",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_business_post_requires_branch(self):
        self.authenticate(self.business_owner)

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.BUSINESS,
                "content": "No branch",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_post_content_at_max_length_is_accepted(self):
        self.authenticate()

        content = "a" * Post.CONTENT_MAX_LENGTH

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": content,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_post_content_over_max_length_is_rejected(self):
        self.authenticate()

        content = "a" * (Post.CONTENT_MAX_LENGTH + 1)

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": content,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Post.objects.filter(content=content).exists())

    # ---------------------------------------------------------
    # POST DETAIL
    # ---------------------------------------------------------

    def test_post_detail(self):
        self.authenticate()

        response = self.client.get(reverse("post-detail", kwargs={"pk": self.post.id}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.post.id)

    def test_removed_post_is_not_visible(self):
        self.authenticate()

        self.post.status = Post.REMOVED
        self.post.save()

        response = self.client.get(reverse("post-detail", kwargs={"pk": self.post.id}))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_user_post_author_name_is_full_name(self):
        self.authenticate()

        response = self.client.get(reverse("post-detail", kwargs={"pk": self.post.id}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["author_name"], "John Resident")

    def test_business_post_author_name_is_business_name(self):
        self.authenticate(self.business_owner)

        business_post = Post.objects.create(
            author=self.business_owner,
            branch=self.branch,
            community=self.community_1,
            post_type=Post.BUSINESS,
            content="Business announcement",
        )

        response = self.client.get(
            reverse("post-detail", kwargs={"pk": business_post.id})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["author_name"], "Test Business")

    def test_post_with_deleted_author_shows_fallback_name(self):
        self.authenticate()

        self.post.author = None
        self.post.save()

        response = self.client.get(reverse("post-detail", kwargs={"pk": self.post.id}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["author_name"], "Deleted User")

    def test_post_detail_includes_counts(self):
        self.authenticate(self.resident)
        post = self.post
        Like.objects.create(user=self.resident, post=post)
        Comment.objects.create(post=post, author=self.resident_2, content="visible")
        Comment.objects.create(
            post=post, author=self.resident_2, content="removed", is_active=False
        )
        response = self.client.get(reverse("post-detail", args=[post.pk]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["like_count"], 1)
        self.assertEqual(response.data["comment_count"], 1)

    # ---------------------------------------------------------
    # POST UPDATE
    # ---------------------------------------------------------

    def test_author_can_update_post(self):
        self.authenticate()

        response = self.client.patch(
            reverse("post-update", kwargs={"pk": self.post.id}),
            {"content": "Updated content"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.post.refresh_from_db()

        self.assertEqual(self.post.content, "Updated content")

    def test_user_cannot_update_someone_elses_post(self):
        self.authenticate(self.resident_2)

        response = self.client.patch(
            reverse("post-update", kwargs={"pk": self.post.id}),
            {"content": "Hacked content"},
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ---------------------------------------------------------
    # POST DELETE
    # ---------------------------------------------------------

    def test_author_can_delete_post(self):
        self.authenticate()

        response = self.client.delete(
            reverse("post-delete", kwargs={"pk": self.post.id})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Post.objects.filter(id=self.post.id).exists())

    def test_user_cannot_delete_someone_elses_post(self):
        self.authenticate(self.resident_2)

        response = self.client.delete(
            reverse("post-delete", kwargs={"pk": self.post.id})
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ---------------------------------------------------------
    # POST LIKES
    # ---------------------------------------------------------

    def test_user_can_like_post(self):
        self.authenticate()

        response = self.client.post(reverse("post-like", kwargs={"pk": self.post.id}))

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Like.objects.filter(
                user=self.resident,
                post=self.post,
            ).exists()
        )

    def test_user_can_unlike_post(self):
        self.authenticate()

        Like.objects.create(
            user=self.resident,
            post=self.post,
        )

        response = self.client.post(reverse("post-like", kwargs={"pk": self.post.id}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(
            Like.objects.filter(
                user=self.resident,
                post=self.post,
            ).exists()
        )

    # ---------------------------------------------------------
    # COMMENTS
    # ---------------------------------------------------------
    def test_comment_detail_returns_comment_with_parent(self):
        self.authenticate()
        parent = Comment.objects.create(
            author=self.resident, post=self.post, content="parent"
        )
        reply = Comment.objects.create(
            author=self.resident, post=self.post, parent=parent, content="reply"
        )

        response = self.client.get(reverse("comment-detail", kwargs={"pk": reply.id}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["parent"], parent.id)
        self.assertEqual(response.data["post"], self.post.id)

    def test_comment_detail_top_level_has_no_parent(self):
        self.authenticate()
        comment = Comment.objects.create(
            author=self.resident, post=self.post, content="top"
        )

        response = self.client.get(reverse("comment-detail", kwargs={"pk": comment.id}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["parent"])

    def test_comment_detail_404_for_removed_comment(self):
        self.authenticate()
        comment = Comment.objects.create(
            author=self.resident,
            post=self.post,
            content="removed",
            is_active=False,
        )

        response = self.client.get(reverse("comment-detail", kwargs={"pk": comment.id}))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_comment_detail_404_when_post_removed(self):
        self.authenticate()
        comment = Comment.objects.create(
            author=self.resident, post=self.post, content="orphaned"
        )
        self.post.status = Post.REMOVED
        self.post.save()

        response = self.client.get(reverse("comment-detail", kwargs={"pk": comment.id}))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_comment_detail_requires_authentication(self):
        comment = Comment.objects.create(
            author=self.resident, post=self.post, content="private-ish"
        )

        response = self.client.get(reverse("comment-detail", kwargs={"pk": comment.id}))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_comments_endpoint_reply_count_excludes_removed_replies(self):
        post = Post.objects.create(
            author=self.resident,
            community=self.community_1,
            post_type=Post.USER,
            content="hi",
        )
        parent = Comment.objects.create(
            post=post, author=self.resident, content="parent"
        )
        Comment.objects.create(
            post=post, author=self.resident, parent=parent, content="a"
        )
        Comment.objects.create(
            post=post,
            author=self.resident,
            parent=parent,
            content="b",
            is_active=False,
        )

        self.client.force_authenticate(user=self.resident)
        response = self.client.get(reverse("post-comments", kwargs={"pk": post.id}))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["reply_count"], 1)

    def test_comments_paginate_after_five(self):
        self.authenticate()

        for i in range(7):
            Comment.objects.create(
                author=self.resident, post=self.post, content=f"Comment {i}"
            )

        response = self.client.get(
            reverse("post-comments", kwargs={"pk": self.post.id})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 5)
        self.assertIsNotNone(response.data["next"])

    def test_can_get_post_comments(self):
        self.authenticate()

        Comment.objects.create(
            author=self.resident,
            post=self.post,
            content="Nice post!",
        )

        response = self.client.get(
            reverse("post-comments", kwargs={"pk": self.post.id})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)

    def test_can_create_comment(self):
        self.authenticate()

        response = self.client.post(
            reverse("comment-create", kwargs={"pk": self.post.id}),
            {"content": "This is a comment"},
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.assertTrue(
            Comment.objects.filter(
                author=self.resident,
                post=self.post,
                content="This is a comment",
            ).exists()
        )

    def test_can_delete_own_comment(self):
        self.authenticate()

        comment = Comment.objects.create(
            author=self.resident,
            post=self.post,
            content="Delete me",
        )

        response = self.client.delete(
            reverse("comment-delete", kwargs={"pk": comment.id})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Comment.objects.filter(id=comment.id).exists())

    def test_cannot_delete_someone_elses_comment(self):
        self.authenticate(self.resident_2)

        comment = Comment.objects.create(
            author=self.resident,
            post=self.post,
            content="Not yours",
        )

        response = self.client.delete(
            reverse("comment-delete", kwargs={"pk": comment.id})
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_comment_content_at_max_length_is_accepted(self):
        self.authenticate()

        content = "a" * Comment.CONTENT_MAX_LENGTH

        response = self.client.post(
            reverse("comment-create", kwargs={"pk": self.post.id}),
            {"content": content},
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_comment_content_over_max_length_is_rejected(self):
        self.authenticate()

        content = "a" * (Comment.CONTENT_MAX_LENGTH + 1)

        response = self.client.post(
            reverse("comment-create", kwargs={"pk": self.post.id}),
            {"content": content},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Comment.objects.filter(content=content).exists())

    def test_author_can_edit_own_comment(self):
        self.authenticate()

        comment = Comment.objects.create(
            author=self.resident, post=self.post, content="Original"
        )

        response = self.client.patch(
            reverse("comment-update", kwargs={"pk": comment.id}),
            {"content": "Edited content"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        comment.refresh_from_db()
        self.assertEqual(comment.content, "Edited content")

    def test_user_cannot_edit_someone_elses_comment(self):
        self.authenticate(self.resident_2)

        comment = Comment.objects.create(
            author=self.resident, post=self.post, content="Original"
        )

        response = self.client.patch(
            reverse("comment-update", kwargs={"pk": comment.id}),
            {"content": "Hacked"},
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        comment.refresh_from_db()
        self.assertEqual(comment.content, "Original")

    def test_comment_edit_enforces_max_length(self):
        self.authenticate()

        comment = Comment.objects.create(
            author=self.resident, post=self.post, content="Original"
        )

        response = self.client.patch(
            reverse("comment-update", kwargs={"pk": comment.id}),
            {"content": "a" * (Comment.CONTENT_MAX_LENGTH + 1)},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_can_edit_a_reply(self):
        self.authenticate()

        parent = Comment.objects.create(
            author=self.resident, post=self.post, content="Parent"
        )
        reply = Comment.objects.create(
            author=self.resident,
            post=self.post,
            parent=parent,
            content="Original reply",
        )

        response = self.client.patch(
            reverse("comment-update", kwargs={"pk": reply.id}),
            {"content": "Edited reply"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        reply.refresh_from_db()
        self.assertEqual(reply.content, "Edited reply")

    # ---------------------------------------------------------
    # COMMENT REPLIES
    # ---------------------------------------------------------

    def test_can_reply_to_comment(self):
        self.authenticate()

        comment = Comment.objects.create(
            author=self.resident,
            post=self.post,
            content="Parent comment",
        )

        response = self.client.post(
            reverse("comment-reply", kwargs={"pk": comment.id}),
            {"content": "This is a reply"},
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        reply = Comment.objects.get(content="This is a reply")

        self.assertEqual(reply.parent, comment)
        self.assertEqual(reply.post, self.post)
        self.assertEqual(reply.author, self.resident)

    def test_comment_includes_author_name(self):
        self.authenticate()

        Comment.objects.create(author=self.resident, post=self.post, content="Hello")

        response = self.client.get(
            reverse("post-comments", kwargs={"pk": self.post.id})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"][0]["author_name"], "John Resident")

    def test_comment_with_deleted_author_shows_fallback_name(self):
        self.authenticate()

        comment = Comment.objects.create(
            author=self.resident, post=self.post, content="Hello"
        )
        comment.author = None
        comment.save()

        response = self.client.get(
            reverse("post-comments", kwargs={"pk": self.post.id})
        )

        self.assertEqual(response.data["results"][0]["author_name"], "Deleted User")

    def test_can_fetch_replies_to_a_comment(self):
        self.authenticate()

        parent = Comment.objects.create(
            author=self.resident, post=self.post, content="Parent comment"
        )
        Comment.objects.create(
            author=self.resident_2,
            post=self.post,
            parent=parent,
            content="Reply one",
        )

        response = self.client.get(reverse("comment-replies", kwargs={"pk": parent.id}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["content"], "Reply one")

    def test_replies_endpoint_excludes_inactive_replies(self):
        self.authenticate()

        parent = Comment.objects.create(
            author=self.resident, post=self.post, content="Parent comment"
        )
        Comment.objects.create(
            author=self.resident_2,
            post=self.post,
            parent=parent,
            content="Removed reply",
            is_active=False,
        )

        response = self.client.get(reverse("comment-replies", kwargs={"pk": parent.id}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 0)

    def test_replies_endpoint_404_for_nonexistent_comment(self):
        self.authenticate()

        response = self.client.get(reverse("comment-replies", kwargs={"pk": 99999}))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_comment_list_only_returns_top_level_comments(self):
        self.authenticate()

        parent = Comment.objects.create(
            author=self.resident,
            post=self.post,
            content="Parent",
        )

        Comment.objects.create(
            author=self.resident_2,
            post=self.post,
            parent=parent,
            content="Reply",
        )

        response = self.client.get(
            reverse("post-comments", kwargs={"pk": self.post.id})
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["content"], "Parent")

    # ---------------------------------------------------------
    # COMMENT LIKES
    # ---------------------------------------------------------

    def test_user_can_like_comment(self):
        self.authenticate()

        comment = Comment.objects.create(
            author=self.resident,
            post=self.post,
            content="Like me",
        )

        response = self.client.post(reverse("comment-like", kwargs={"pk": comment.id}))

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.assertTrue(
            CommentLike.objects.filter(
                user=self.resident,
                comment=comment,
            ).exists()
        )

    def test_user_can_unlike_comment(self):
        self.authenticate()

        comment = Comment.objects.create(
            author=self.resident,
            post=self.post,
            content="Unlike me",
        )

        CommentLike.objects.create(
            user=self.resident,
            comment=comment,
        )

        response = self.client.post(reverse("comment-like", kwargs={"pk": comment.id}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertFalse(
            CommentLike.objects.filter(
                user=self.resident,
                comment=comment,
            ).exists()
        )

    # ---------------------------------------------------------
    # REPORT CREATE
    # ---------------------------------------------------------

    def test_report_create_requires_authentication(self):
        response = self.client.post(
            reverse("report-create"),
            {"post": self.post.id, "reason": "spam"},
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_can_report_a_post(self):
        self.authenticate(self.resident_2)

        response = self.client.post(
            reverse("report-create"),
            {"post": self.post.id, "reason": "spam"},
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Report.objects.filter(
                reporter=self.resident_2,
                post=self.post,
                reason="spam",
            ).exists()
        )

    def test_can_report_a_comment(self):
        self.authenticate(self.resident_2)

        comment = Comment.objects.create(
            author=self.resident,
            post=self.post,
            content="Reportable comment",
        )

        response = self.client.post(
            reverse("report-create"),
            {"comment": comment.id, "reason": "abuse"},
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Report.objects.filter(
                reporter=self.resident_2,
                comment=comment,
                reason="abuse",
            ).exists()
        )

    def test_report_requires_post_or_comment(self):
        self.authenticate(self.resident_2)

        response = self.client.post(
            reverse("report-create"),
            {"reason": "spam"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_report_cannot_target_both_post_and_comment(self):
        self.authenticate(self.resident_2)

        comment = Comment.objects.create(
            author=self.resident,
            post=self.post,
            content="Some comment",
        )

        response = self.client.post(
            reverse("report-create"),
            {"post": self.post.id, "comment": comment.id, "reason": "spam"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # ---------------------------------------------------------
    # REPORT QUEUE
    # ---------------------------------------------------------

    def test_resident_cannot_view_report_queue(self):
        self.authenticate(self.resident)

        response = self.client.get(reverse("report-list"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_community_admin_sees_only_their_community_reports(self):
        Report.objects.create(
            reporter=self.resident_2, post=self.post, reason=Report.SPAM
        )

        other_post = Post.objects.create(
            author=self.resident_2,
            community=self.community_2,
            post_type=Post.USER,
            content="Other community post",
        )
        Report.objects.create(
            reporter=self.resident, post=other_post, reason=Report.ABUSE
        )

        self.authenticate(self.community_admin)

        response = self.client.get(reverse("report-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["post"], self.post.id)

    def test_platform_admin_sees_all_reports(self):
        Report.objects.create(
            reporter=self.resident_2, post=self.post, reason=Report.SPAM
        )

        other_post = Post.objects.create(
            author=self.resident_2,
            community=self.community_2,
            post_type=Post.USER,
            content="Other community post",
        )
        Report.objects.create(
            reporter=self.resident, post=other_post, reason=Report.ABUSE
        )

        self.authenticate(self.platform_admin)

        response = self.client.get(reverse("report-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    def test_report_queue_excludes_reviewed_reports(self):
        Report.objects.create(
            reporter=self.resident_2,
            post=self.post,
            reason=Report.SPAM,
            is_reviewed=True,
        )

        self.authenticate(self.community_admin)

        response = self.client.get(reverse("report-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    # ---------------------------------------------------------
    # REPORT REVIEW
    # ---------------------------------------------------------

    def test_community_admin_can_dismiss_report(self):
        report = Report.objects.create(
            reporter=self.resident_2, post=self.post, reason=Report.SPAM
        )

        self.authenticate(self.community_admin)

        response = self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "dismiss"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        report.refresh_from_db()
        self.post.refresh_from_db()

        self.assertTrue(report.is_reviewed)
        self.assertIsNotNone(report.reviewed_at)
        self.assertEqual(self.post.status, Post.ACTIVE)

    def test_community_admin_can_remove_reported_post(self):
        report = Report.objects.create(
            reporter=self.resident_2, post=self.post, reason=Report.SPAM
        )

        self.authenticate(self.community_admin)

        response = self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "remove", "takedown_reason": "Violates community guidelines"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        report.refresh_from_db()
        self.post.refresh_from_db()

        self.assertTrue(report.is_reviewed)
        self.assertEqual(self.post.status, Post.REMOVED)
        self.assertEqual(self.post.takedown_reason, "Violates community guidelines")

    def test_remove_action_requires_takedown_reason(self):
        report = Report.objects.create(
            reporter=self.resident_2, post=self.post, reason=Report.SPAM
        )

        self.authenticate(self.community_admin)

        response = self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "remove"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        report.refresh_from_db()
        self.assertFalse(report.is_reviewed)

    def test_community_admin_can_remove_reported_comment(self):
        comment = Comment.objects.create(
            author=self.resident, post=self.post, content="Bad comment"
        )
        report = Report.objects.create(
            reporter=self.resident_2, comment=comment, reason=Report.ABUSE
        )

        self.authenticate(self.community_admin)

        response = self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "remove", "takedown_reason": "Abusive language"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        report.refresh_from_db()
        comment.refresh_from_db()

        self.assertTrue(report.is_reviewed)
        self.assertFalse(comment.is_active)
        self.assertEqual(comment.takedown_reason, "Abusive language")

    def test_community_admin_cannot_review_report_outside_their_community(self):
        report = Report.objects.create(
            reporter=self.resident_2, post=self.post, reason=Report.SPAM
        )

        self.authenticate(self.community_admin_2)

        response = self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "dismiss"},
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        report.refresh_from_db()
        self.assertFalse(report.is_reviewed)

    def test_resident_cannot_review_reports(self):
        report = Report.objects.create(
            reporter=self.resident_2, post=self.post, reason=Report.SPAM
        )

        self.authenticate(self.resident)

        response = self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "dismiss"},
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_cannot_review_already_reviewed_report(self):
        report = Report.objects.create(
            reporter=self.resident_2,
            post=self.post,
            reason=Report.SPAM,
            is_reviewed=True,
        )

        self.authenticate(self.community_admin)

        response = self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "dismiss"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_action_rejected(self):
        report = Report.objects.create(
            reporter=self.resident_2, post=self.post, reason=Report.SPAM
        )

        self.authenticate(self.community_admin)

        response = self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "banish_to_the_shadow_realm"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        report.refresh_from_db()
        self.assertFalse(report.is_reviewed)

    def test_platform_admin_can_review_any_community_report(self):
        other_post = Post.objects.create(
            author=self.resident_2,
            community=self.community_2,
            post_type=Post.USER,
            content="Other community post",
        )
        report = Report.objects.create(
            reporter=self.resident, post=other_post, reason=Report.MISINFO
        )

        self.authenticate(self.platform_admin)

        response = self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "remove", "takedown_reason": "False information"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        other_post.refresh_from_db()
        self.assertEqual(other_post.status, Post.REMOVED)


class ReportNotificationTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.community_1 = Community.objects.create(
            name="Community One",
            city="Kampala",
            address="Address One",
        )

        self.resident = User.objects.create_user(
            email="reporter@example.com",
            password="password123",
            first_name="Reporter",
            last_name="One",
            role=User.RESIDENT,
            community=self.community_1,
            is_active=True,
        )

        self.other_reporter = User.objects.create_user(
            email="reporter2@example.com",
            password="password123",
            first_name="Reporter",
            last_name="Two",
            role=User.RESIDENT,
            community=self.community_1,
            is_active=True,
        )

        self.post_author = User.objects.create_user(
            email="postauthor@example.com",
            password="password123",
            first_name="Post",
            last_name="Author",
            role=User.RESIDENT,
            community=self.community_1,
            is_active=True,
        )

        self.community_admin = User.objects.create_user(
            email="commadmin@example.com",
            password="password123",
            first_name="Comm",
            last_name="Admin",
            role=User.COMMUNITY_ADMIN,
            community=self.community_1,
            is_active=True,
        )
        self.community_1.admins.add(self.community_admin)

        self.post = Post.objects.create(
            author=self.post_author,
            community=self.community_1,
            post_type=Post.USER,
            content="Reported content",
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_dismiss_does_not_notify_reporter(self):
        report = Report.objects.create(
            reporter=self.resident, post=self.post, reason=Report.SPAM
        )

        self.authenticate(self.community_admin)

        response = self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "dismiss"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(
            Notification.objects.filter(
                recipient=self.resident, notification_type=Notification.REPORT_OUTCOME
            ).exists()
        )

    def test_remove_notifies_reporter(self):
        report = Report.objects.create(
            reporter=self.resident, post=self.post, reason=Report.SPAM
        )

        self.authenticate(self.community_admin)

        response = self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "remove", "takedown_reason": "Violates guidelines"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.resident, notification_type=Notification.REPORT_OUTCOME
            ).exists()
        )

    def test_remove_notifies_content_author(self):
        report = Report.objects.create(
            reporter=self.resident, post=self.post, reason=Report.SPAM
        )

        self.authenticate(self.community_admin)

        self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "remove", "takedown_reason": "Violates guidelines"},
        )

        notification = Notification.objects.filter(
            recipient=self.post_author, notification_type=Notification.REPORT_OUTCOME
        ).first()

        self.assertIsNotNone(notification)
        self.assertIn("Violates guidelines", notification.message)

    def test_remove_auto_reviews_other_reports_on_same_post(self):
        report_1 = Report.objects.create(
            reporter=self.resident, post=self.post, reason=Report.SPAM
        )
        report_2 = Report.objects.create(
            reporter=self.other_reporter, post=self.post, reason=Report.ABUSE
        )

        self.authenticate(self.community_admin)

        self.client.patch(
            reverse("report-review", kwargs={"pk": report_1.id}),
            {"action": "remove", "takedown_reason": "Violates guidelines"},
        )

        report_2.refresh_from_db()

        self.assertTrue(report_2.is_reviewed)
        self.assertIsNotNone(report_2.reviewed_at)

    def test_remove_notifies_other_reporters(self):
        report_1 = Report.objects.create(
            reporter=self.resident, post=self.post, reason=Report.SPAM
        )
        Report.objects.create(
            reporter=self.other_reporter, post=self.post, reason=Report.ABUSE
        )

        self.authenticate(self.community_admin)

        self.client.patch(
            reverse("report-review", kwargs={"pk": report_1.id}),
            {"action": "remove", "takedown_reason": "Violates guidelines"},
        )

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.other_reporter,
                notification_type=Notification.REPORT_OUTCOME,
            ).exists()
        )

    def test_dismiss_does_not_auto_review_other_reports(self):
        report_1 = Report.objects.create(
            reporter=self.resident, post=self.post, reason=Report.SPAM
        )
        report_2 = Report.objects.create(
            reporter=self.other_reporter, post=self.post, reason=Report.ABUSE
        )

        self.authenticate(self.community_admin)

        self.client.patch(
            reverse("report-review", kwargs={"pk": report_1.id}),
            {"action": "dismiss"},
        )

        report_2.refresh_from_db()

        self.assertFalse(report_2.is_reviewed)

    def test_remove_notification_has_post_fk(self):
        report = Report.objects.create(
            reporter=self.resident, post=self.post, reason=Report.SPAM
        )

        self.authenticate(self.community_admin)

        self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "remove", "takedown_reason": "Violates guidelines"},
        )

        notification = Notification.objects.get(
            recipient=self.resident, notification_type=Notification.REPORT_OUTCOME
        )
        self.assertEqual(notification.post, self.post)
        self.assertIsNone(notification.comment)

    def test_remove_notification_has_comment_fk_for_comment_reports(self):
        comment = Comment.objects.create(
            author=self.post_author, post=self.post, content="Bad comment"
        )
        report = Report.objects.create(
            reporter=self.resident, comment=comment, reason=Report.ABUSE
        )

        self.authenticate(self.community_admin)

        self.client.patch(
            reverse("report-review", kwargs={"pk": report.id}),
            {"action": "remove", "takedown_reason": "Abusive"},
        )

        notification = Notification.objects.get(
            recipient=self.resident, notification_type=Notification.REPORT_OUTCOME
        )
        self.assertEqual(notification.comment, comment)
        self.assertIsNone(notification.post)


class LikeCommentNotificationTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.community_1 = Community.objects.create(
            name="Community One",
            city="Kampala",
            address="Address One",
        )

        self.post_author = User.objects.create_user(
            email="postauthor@example.com",
            password="password123",
            first_name="Post",
            last_name="Author",
            role=User.RESIDENT,
            community=self.community_1,
            is_active=True,
        )

        self.liker_1 = User.objects.create_user(
            email="liker1@example.com",
            password="password123",
            first_name="Liker",
            last_name="One",
            role=User.RESIDENT,
            community=self.community_1,
            is_active=True,
        )

        self.liker_2 = User.objects.create_user(
            email="liker2@example.com",
            password="password123",
            first_name="Liker",
            last_name="Two",
            role=User.RESIDENT,
            community=self.community_1,
            is_active=True,
        )

        self.commenter = User.objects.create_user(
            email="commenter@example.com",
            password="password123",
            first_name="Commenter",
            last_name="One",
            role=User.RESIDENT,
            community=self.community_1,
            is_active=True,
        )

        self.post = Post.objects.create(
            author=self.post_author,
            community=self.community_1,
            post_type=Post.USER,
            content="Test post",
        )

    def _toggle_like(self, liker):
        self.client.force_authenticate(user=liker)
        return self.client.post(reverse("post-like", args=[self.post.pk]))

    def _like_notifications(self):
        return Notification.objects.filter(
            recipient=self.post_author, notification_type=Notification.LIKE
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    # ---------------------------------------------------------
    # LIKE NOTIFICATIONS
    # ---------------------------------------------------------

    def test_liking_post_notifies_author(self):
        self.authenticate(self.liker_1)

        response = self.client.post(reverse("post-like", kwargs={"pk": self.post.id}))

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        notification = Notification.objects.filter(
            recipient=self.post_author,
            notification_type=Notification.LIKE,
            post=self.post,
        ).first()

        self.assertIsNotNone(notification)
        self.assertEqual(notification.actor, self.liker_1)
        self.assertEqual(notification.actor_count, 1)

    def test_self_like_does_not_notify(self):
        self.authenticate(self.post_author)

        self.client.post(reverse("post-like", kwargs={"pk": self.post.id}))

        self.assertFalse(
            Notification.objects.filter(
                recipient=self.post_author, notification_type=Notification.LIKE
            ).exists()
        )

    def test_unliking_removes_unread_notification(self):
        self._toggle_like(self.liker_1)
        self._toggle_like(self.liker_1)  # unlike

        self.assertFalse(self._like_notifications().exists())

    def test_second_like_groups_into_existing_notification(self):
        self.authenticate(self.liker_1)
        self.client.post(reverse("post-like", kwargs={"pk": self.post.id}))

        self.authenticate(self.liker_2)
        self.client.post(reverse("post-like", kwargs={"pk": self.post.id}))

        notifications = Notification.objects.filter(
            recipient=self.post_author,
            notification_type=Notification.LIKE,
            post=self.post,
        )

        self.assertEqual(notifications.count(), 1)

        notification = notifications.first()
        self.assertEqual(notification.actor, self.liker_2)
        self.assertEqual(notification.actor_count, 2)

    def test_like_after_read_starts_new_group(self):
        self.authenticate(self.liker_1)
        self.client.post(reverse("post-like", kwargs={"pk": self.post.id}))

        notification = Notification.objects.get(
            recipient=self.post_author,
            notification_type=Notification.LIKE,
            post=self.post,
        )
        notification.is_read = True
        notification.save()

        self.authenticate(self.liker_2)
        self.client.post(reverse("post-like", kwargs={"pk": self.post.id}))

        notifications = Notification.objects.filter(
            recipient=self.post_author,
            notification_type=Notification.LIKE,
            post=self.post,
        )

        self.assertEqual(notifications.count(), 2)

        new_notification = notifications.exclude(pk=notification.pk).first()
        self.assertEqual(new_notification.actor, self.liker_2)
        self.assertEqual(new_notification.actor_count, 1)
        self.assertFalse(new_notification.is_read)

    def test_likes_on_different_posts_do_not_group_together(self):
        other_post = Post.objects.create(
            author=self.post_author,
            community=self.community_1,
            post_type=Post.USER,
            content="Another post",
        )

        self.authenticate(self.liker_1)
        self.client.post(reverse("post-like", kwargs={"pk": self.post.id}))
        self.client.post(reverse("post-like", kwargs={"pk": other_post.id}))

        notifications = Notification.objects.filter(
            recipient=self.post_author, notification_type=Notification.LIKE
        )

        self.assertEqual(notifications.count(), 2)

    def test_like_unlike_like_counts_once(self):
        self._toggle_like(self.liker_1)  # like
        self._toggle_like(self.liker_1)  # unlike
        self._toggle_like(self.liker_1)  # like again

        notes = self._like_notifications()
        self.assertEqual(notes.count(), 1)
        self.assertEqual(notes[0].actor_count, 1)
        self.assertEqual(notes[0].message, "Liker liked your post.")

    def test_two_likers_aggregate(self):
        self._toggle_like(self.liker_1)
        self._toggle_like(self.liker_2)

        note = self._like_notifications().get()
        self.assertEqual(note.actor_count, 2)
        self.assertEqual(note.actor, self.liker_2)
        self.assertEqual(note.message, "Liker and 1 other liked your post.")

    def test_unlike_by_one_of_two_keeps_the_other(self):
        self._toggle_like(self.liker_1)
        self._toggle_like(self.liker_2)
        self._toggle_like(self.liker_2)  # liker_2 unlikes

        note = self._like_notifications().get()
        self.assertEqual(note.actor_count, 1)
        self.assertEqual(note.actor, self.liker_1)
        self.assertEqual(note.message, "Liker liked your post.")

    def test_unlike_does_not_touch_a_read_notification(self):
        self._toggle_like(self.liker_1)
        note = self._like_notifications().get()
        note.is_read = True
        note.save()

        self._toggle_like(self.liker_1)  # unlike

        note.refresh_from_db()
        self.assertEqual(note.actor_count, 1)
        self.assertEqual(self._like_notifications().count(), 1)

    # ---------------------------------------------------------
    # COMMENT NOTIFICATIONS
    # ---------------------------------------------------------

    def test_commenting_notifies_post_author(self):
        self.authenticate(self.commenter)

        response = self.client.post(
            reverse("comment-create", kwargs={"pk": self.post.id}),
            {"content": "Nice post!"},
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        notification = Notification.objects.filter(
            recipient=self.post_author,
            notification_type=Notification.COMMENT,
            post=self.post,
        ).first()

        self.assertIsNotNone(notification)
        self.assertEqual(notification.actor, self.commenter)
        self.assertIn("Nice post!", notification.message)

    def test_self_comment_does_not_notify(self):
        self.authenticate(self.post_author)

        self.client.post(
            reverse("comment-create", kwargs={"pk": self.post.id}),
            {"content": "My own comment"},
        )

        self.assertFalse(
            Notification.objects.filter(
                recipient=self.post_author, notification_type=Notification.COMMENT
            ).exists()
        )

    def test_each_comment_creates_its_own_notification(self):
        self.authenticate(self.commenter)

        self.client.post(
            reverse("comment-create", kwargs={"pk": self.post.id}),
            {"content": "First comment"},
        )
        self.client.post(
            reverse("comment-create", kwargs={"pk": self.post.id}),
            {"content": "Second comment"},
        )

        notifications = Notification.objects.filter(
            recipient=self.post_author,
            notification_type=Notification.COMMENT,
            post=self.post,
        )

        self.assertEqual(notifications.count(), 2)

    # ---------------------------------------------------------
    # REPLY NOTIFICATIONS
    # ---------------------------------------------------------

    def test_replying_notifies_parent_comment_author(self):
        parent = Comment.objects.create(
            author=self.commenter,
            post=self.post,
            content="Parent comment",
        )

        self.authenticate(self.liker_1)

        response = self.client.post(
            reverse("comment-reply", kwargs={"pk": parent.id}),
            {"content": "This is a reply"},
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        notification = Notification.objects.filter(
            recipient=self.commenter, notification_type=Notification.COMMENT
        ).first()

        self.assertIsNotNone(notification)
        self.assertEqual(notification.actor, self.liker_1)
        self.assertIn("This is a reply", notification.message)

    def test_reply_does_not_notify_post_author_if_different_from_parent_author(self):
        parent = Comment.objects.create(
            author=self.commenter,
            post=self.post,
            content="Parent comment",
        )

        self.authenticate(self.liker_1)

        self.client.post(
            reverse("comment-reply", kwargs={"pk": parent.id}),
            {"content": "This is a reply"},
        )

        self.assertFalse(
            Notification.objects.filter(
                recipient=self.post_author, notification_type=Notification.COMMENT
            ).exists()
        )

    def test_self_reply_does_not_notify(self):
        parent = Comment.objects.create(
            author=self.commenter,
            post=self.post,
            content="Parent comment",
        )

        self.authenticate(self.commenter)

        self.client.post(
            reverse("comment-reply", kwargs={"pk": parent.id}),
            {"content": "Replying to myself"},
        )

        self.assertFalse(
            Notification.objects.filter(
                recipient=self.commenter, notification_type=Notification.COMMENT
            ).exists()
        )

    def test_reply_to_own_post_comment_notifies_correctly(self):
        # post author replies to a comment from someone else on their own post
        parent = Comment.objects.create(
            author=self.commenter,
            post=self.post,
            content="Comment on your post",
        )

        self.authenticate(self.post_author)

        self.client.post(
            reverse("comment-reply", kwargs={"pk": parent.id}),
            {"content": "Thanks for the comment"},
        )

        notification = Notification.objects.filter(
            recipient=self.commenter, notification_type=Notification.COMMENT
        ).first()

        self.assertIsNotNone(notification)
        self.assertEqual(notification.actor, self.post_author)


class PostMediaUploadTests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.community = Community.objects.create(
            name="Media Test Community",
            city="Kampala",
            address="1 Media St",
        )

        self.resident = User.objects.create_user(
            email="mediauser@example.com",
            password="password123",
            first_name="Media",
            last_name="Uploader",
            role=User.RESIDENT,
            community=self.community,
            is_active=True,
        )

    def authenticate(self):
        self.client.force_authenticate(user=self.resident)

    def make_image(self, name="test.jpg", content_type="image/jpeg"):
        return SimpleUploadedFile(name, b"fake-image-bytes", content_type=content_type)

    def make_video(self, name="test.mp4", content_type="video/mp4"):
        return SimpleUploadedFile(name, b"fake-video-bytes", content_type=content_type)

    def make_gif(self, name="test.gif", content_type="image/gif"):
        return SimpleUploadedFile(name, b"fake-gif-bytes", content_type=content_type)

    # ---------------------------------------------------------
    # SUCCESSFUL UPLOADS
    # ---------------------------------------------------------

    def test_can_create_post_with_single_image(self):
        self.authenticate()

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": "Check out this photo",
                "media": [self.make_image()],
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        post = Post.objects.get(content="Check out this photo")
        self.assertEqual(post.media.count(), 1)
        self.assertEqual(post.media.first().media_type, "image")

    def test_can_create_post_with_multiple_media_items(self):
        self.authenticate()

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": "Multiple media items",
                "media": [
                    self.make_image(),
                    self.make_image("test2.jpg"),
                    self.make_video(),
                ],
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        post = Post.objects.get(content="Multiple media items")
        self.assertEqual(post.media.count(), 3)

    def test_video_media_type_detected_correctly(self):
        self.authenticate()

        self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": "A video post",
                "media": [self.make_video()],
            },
            format="multipart",
        )

        post = Post.objects.get(content="A video post")
        self.assertEqual(post.media.first().media_type, "video")

    def test_gif_media_type_detected_correctly(self):
        self.authenticate()

        self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": "A gif post",
                "media": [self.make_gif()],
            },
            format="multipart",
        )

        post = Post.objects.get(content="A gif post")
        self.assertEqual(post.media.first().media_type, "gif")

    def test_media_file_size_recorded(self):
        self.authenticate()

        image = self.make_image()

        self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": "Size check",
                "media": [image],
            },
            format="multipart",
        )

        post = Post.objects.get(content="Size check")
        media = post.media.first()
        self.assertEqual(media.file_size, len(b"fake-image-bytes"))

    def test_post_with_media_only_and_no_content_succeeds(self):
        self.authenticate()

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "media": [self.make_image()],
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    # ---------------------------------------------------------
    # VALIDATION / REJECTION
    # ---------------------------------------------------------

    def test_post_requires_content_or_media(self):
        self.authenticate()

        response = self.client.post(
            reverse("post-create"),
            {"post_type": Post.USER},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_upload_more_than_four_media_items(self):
        self.authenticate()

        files = [self.make_image(f"test{i}.jpg") for i in range(5)]

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": "Too many files",
                "media": files,
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Post.objects.filter(content="Too many files").exists())

    def test_unsupported_media_type_rejected(self):
        self.authenticate()

        bad_file = SimpleUploadedFile(
            "document.pdf", b"fake-pdf-bytes", content_type="application/pdf"
        )

        response = self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": "Sneaky pdf",
                "media": [bad_file],
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unsupported_media_type_does_not_leave_orphaned_post(self):
        self.authenticate()

        bad_file = SimpleUploadedFile(
            "document.pdf", b"fake-pdf-bytes", content_type="application/pdf"
        )

        self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": "Sneaky pdf",
                "media": [bad_file],
            },
            format="multipart",
        )

        self.assertFalse(Post.objects.filter(content="Sneaky pdf").exists())

    def test_valid_media_before_invalid_media_does_not_persist_either(self):
        self.authenticate()

        good_file = self.make_image()
        bad_file = SimpleUploadedFile(
            "document.pdf", b"fake-pdf-bytes", content_type="application/pdf"
        )

        self.client.post(
            reverse("post-create"),
            {
                "post_type": Post.USER,
                "content": "Mixed valid and invalid",
                "media": [good_file, bad_file],
            },
            format="multipart",
        )

        self.assertFalse(
            Post.objects.filter(content="Mixed valid and invalid").exists()
        )
        self.assertEqual(PostMedia.objects.count(), 0)

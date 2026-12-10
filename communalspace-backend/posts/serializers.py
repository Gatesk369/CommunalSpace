from rest_framework import serializers

from .models import Comment, Like, Post, PostMedia, Report


class PostMediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = PostMedia
        fields = ["id", "file", "media_type", "file_size", "duration", "created_at"]
        read_only_fields = [
            "id",
            "media_type",
            "file_size",
            "duration",
            "created_at",
        ]


class PostSerializer(serializers.ModelSerializer):
    media = PostMediaSerializer(many=True, read_only=True)
    like_count = serializers.IntegerField(read_only=True)
    comment_count = serializers.IntegerField(read_only=True)
    user_has_liked = serializers.SerializerMethodField()
    author_name = serializers.SerializerMethodField()
    community_name = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            "id",
            "author",
            "author_name",
            "branch",
            "community",
            "community_name",
            "post_type",
            "content",
            "status",
            "takedown_reason",
            "media",
            "like_count",
            "user_has_liked",
            "comment_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "author",
            "community",
            "status",
            "takedown_reason",
            "created_at",
            "updated_at",
        ]

    def get_author_name(self, obj):
        if obj.post_type == Post.BUSINESS and obj.branch:
            return obj.branch.business.name
        if not obj.author:
            return "Deleted User"
        return f"{obj.author.first_name} {obj.author.last_name}"

    def get_community_name(self, obj):
        return obj.community.name if obj.community else None

    def get_user_has_liked(self, obj):
        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            return False

        return obj.likes.filter(user=request.user).exists()

    def validate(self, data):
        request = self.context.get("request")
        media_files = request.FILES.getlist("media") if request else []
        if len(media_files) > 4:
            raise serializers.ValidationError("A post can have at most 4 media items.")
        if not data.get("content") and not media_files:
            raise serializers.ValidationError(
                "A post must have content or at least one media item."
            )

        content = data.get("content")
        if content and len(content) > Post.CONTENT_MAX_LENGTH:
            raise serializers.ValidationError(
                f"Content cannot exceed {Post.CONTENT_MAX_LENGTH} characters."
            )

        post_type = data.get("post_type")
        branch = data.get("branch")

        if post_type == Post.USER and branch:
            raise serializers.ValidationError(
                "User posts cannot belong to a business branch."
            )

        if post_type == Post.BUSINESS and not branch:
            raise serializers.ValidationError(
                "Business posts must specify a business branch."
            )
        return data


class CommentSerializer(serializers.ModelSerializer):
    like_count = serializers.SerializerMethodField()
    user_has_liked = serializers.SerializerMethodField()
    reply_count = serializers.SerializerMethodField()
    author_name = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = [
            "id",
            "author",
            "author_name",
            "post",
            "parent",
            "content",
            "is_active",
            "takedown_reason",
            "like_count",
            "user_has_liked",
            "reply_count",
            "created_at",
        ]
        read_only_fields = [
            "author",
            "post",
            "parent",
            "is_active",
            "takedown_reason",
            "created_at",
        ]

    def get_author_name(self, obj):
        if not obj.author:
            return "Deleted User"
        return f"{obj.author.first_name} {obj.author.last_name}"

    def validate(self, data):
        content = data.get("content")
        if content and len(content) > Comment.CONTENT_MAX_LENGTH:
            raise serializers.ValidationError(
                f"Content cannot exceed {Comment.CONTENT_MAX_LENGTH} characters."
            )
        return data

    def get_user_has_liked(self, obj):
        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            return False

        return obj.likes.filter(user=request.user).exists()

    def get_like_count(self, obj):
        annotated = getattr(obj, "like_count", None)
        if annotated is not None:
            return annotated
        return obj.likes.count()

    def get_reply_count(self, obj):
        annotated = getattr(obj, "reply_count", None)
        if annotated is not None:
            return annotated
        return obj.replies.filter(is_active=True).count()


class LikeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Like
        fields = ["id", "user", "post", "created_at"]
        read_only_fields = ["user", "created_at"]


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = [
            "id",
            "reporter",
            "post",
            "comment",
            "reason",
            "is_reviewed",
            "reviewed_at",
            "created_at",
        ]
        read_only_fields = ["reporter", "is_reviewed", "reviewed_at", "created_at"]

    def validate(self, data):
        post = data.get("post")
        comment = data.get("comment")
        if not post and not comment:
            raise serializers.ValidationError(
                "A report must target either a post or a comment."
            )
        if post and comment:
            raise serializers.ValidationError(
                "A report cannot target both a post and a comment."
            )
        return data

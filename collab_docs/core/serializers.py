from rest_framework import serializers
from .models import Document, DocumentVersion, Tag, User, Workspace, WorkspaceMember, Comment, AuditLog

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "first_name",
            "last_name",
            "email",
            "phone",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
        ]


class WorkspaceSerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Workspace
        fields = [
            "id",
            "name",
            "owner",
            "is_active",
            "created_at",
            "member_count",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "member_count",
        ]

    def validate_owner(self, value):
        if not User.objects.filter(id=value.id).exists():
            raise serializers.ValidationError(
                "The specified owner does not exist."
            )

        return value


class WorkspaceMemberSerializer(serializers.ModelSerializer):
    user_details = UserSerializer(
        source="user",
        read_only=True
    )

    role_display = serializers.CharField(
        source="get_role_display",
        read_only=True
    )

    class Meta:
        model = WorkspaceMember
        fields = [
            "id",
            "workspace",
            "user",
            "user_details",
            "role",
            "role_display",
            "joined_at",
        ]
        read_only_fields = [
            "id",
            "joined_at",
            "user_details",
            "role_display",
            "workspace",
        ]

    def validate_user(self, value):
        if not User.objects.filter(id=value.id).exists():
            raise serializers.ValidationError(
                "The specified user does not exist."
            )

        return value

    def validate_role(self, value):
        valid_roles = {
            WorkspaceMember.Role.ADMIN,
            WorkspaceMember.Role.EDITOR,
            WorkspaceMember.Role.VIEWER,
        }

        if value not in valid_roles:
            raise serializers.ValidationError(
                "Role must be admin, editor, or viewer."
            )

        return value


class DocumentSerializer(serializers.ModelSerializer):
    tags = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            "id",
            "title",
            "content",
            "workspace",
            "created_by",
            "status",
            "tags",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
            "tags",
        ]

    def get_tags(self, obj):
        return [
            {
                "id": str(tag.id),
                "name": tag.name
            }
            for tag in obj.tags.all()
        ]


class DocumentVersionSerializer(serializers.ModelSerializer):
    saved_by_details = UserSerializer(
        source="saved_by",
        read_only=True
    )

    class Meta:
        model = DocumentVersion
        fields = [
            "id",
            "document",
            "content",
            "version_number",
            "saved_by",
            "saved_by_details",
            "saved_at",
        ]
        read_only_fields = [
            "id",
            "document",
            "version_number",
            "saved_by",
            "saved_by_details",
            "saved_at",
        ]

class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = [
            "id",
            "name",
        ]
        read_only_fields = [
            "id",
        ]


class CommentSerializer(serializers.ModelSerializer):
    author_details = UserSerializer(
        source="author",
        read_only=True
    )

    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = [
            "id",
            "document",
            "author",
            "author_details",
            "content",
            "parent",
            "replies",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "author_details",
            "replies",
            "created_at",
        ]

    def get_replies(self, obj):
        replies = (
            obj.replies
            .select_related("author")
            .order_by("created_at")
        )

        return [
            {
                "id": str(reply.id),
                "document": str(reply.document_id),
                "author": (
                    str(reply.author_id)
                    if reply.author_id
                    else None
                ),
                "author_details": (
                    UserSerializer(reply.author).data
                    if reply.author
                    else None
                ),
                "content": reply.content,
                "parent": (
                    str(reply.parent_id)
                    if reply.parent_id
                    else None
                ),
                "replies": [],
                "created_at": reply.created_at,
            }
            for reply in replies
        ]

    def validate(self, attrs):
        document = attrs.get("document")
        parent = attrs.get("parent")

        if parent is not None:
            if parent.document_id != document.id:
                raise serializers.ValidationError({
                    "parent": (
                        "Parent comment must belong "
                        "to the same document."
                    )
                })

        return attrs


class TagSerializer(serializers.ModelSerializer):

    class Meta:
        model = Tag
        fields = [
            "id",
            "name",
        ]

        read_only_fields = [
            "id",
        ]

    def validate_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Tag name cannot be empty."
            )

        return value


class AuditLogSerializer(serializers.ModelSerializer):

    actor_details = UserSerializer(
        source="actor",
        read_only=True
    )

    class Meta:
        model = AuditLog

        fields = [
            "id",
            "actor",
            "actor_details",
            "action",
            "model_name",
            "object_id",
            "timestamp",
        ]

        read_only_fields = [
            "id",
            "actor_details",
            "timestamp",
        ]
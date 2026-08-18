from django.db import transaction, IntegrityError
from django.shortcuts import get_object_or_404
from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q

from .serializers import UserSerializer
from .models import User, Workspace, WorkspaceMember, Document, DocumentVersion, Tag, Comment, AuditLog
from .serializers import (
    WorkspaceMemberSerializer,
    WorkspaceSerializer,
    DocumentSerializer,
    DocumentVersionSerializer,
    TagSerializer,
    CommentSerializer,
    AuditLogSerializer
)


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer


class WorkspaceViewSet(viewsets.ModelViewSet):
    serializer_class = WorkspaceSerializer

    def get_queryset(self):
        return (
            Workspace.objects
            .select_related("owner")
            .annotate(
                member_count=Count(
                    "members",
                    distinct=True
                )
            )
        )

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        workspace = serializer.save()

        WorkspaceMember.objects.create(
            workspace=workspace,
            user=workspace.owner,
            role=WorkspaceMember.Role.ADMIN
        )

        return Response(
            self.get_serializer(workspace).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=["get", "post"], url_path="members")
    def members(self, request, pk=None):
        workspace = self.get_object()

        # GET members
        if request.method == "GET":
            members = (
                WorkspaceMember.objects
                .filter(workspace=workspace)
                .select_related("user")
                .order_by("joined_at")
            )

            serializer = WorkspaceMemberSerializer(
                members,
                many=True
            )

            return Response(
                serializer.data,
                status=status.HTTP_200_OK
            )

        # POST member
        serializer = WorkspaceMemberSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        role = serializer.validated_data["role"]

        if WorkspaceMember.objects.filter(
            workspace=workspace,
            user=user
        ).exists():
            return Response(
                {
                    "detail": (
                        "This user is already a member "
                        "of this workspace."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        member = WorkspaceMember.objects.create(
            workspace=workspace,
            user=user,
            role=role
        )

        return Response(
            WorkspaceMemberSerializer(member).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=["get"], url_path="summary")
    def summary(self, request, pk=None):
        workspace = self.get_object()

        summary = (
            Workspace.objects
            .filter(id=workspace.id)
            .annotate(
                member_count=Count(
                    "members",
                    distinct=True
                ),
                document_count=Count(
                    "documents",
                    distinct=True
                ),
                comment_count=Count(
                    "documents__comments",
                    distinct=True
                )
            )
            .values(
                "id",
                "name",
                "member_count",
                "document_count",
                "comment_count"
            )
            .first()
        )

        return Response(
            summary,
            status=status.HTTP_200_OK
        )


class DocumentViewSet(viewsets.ModelViewSet):

    serializer_class = DocumentSerializer

    def get_queryset(self):
        queryset = (
            Document.objects
            .select_related(
                "workspace",
                "created_by"
            )
            .prefetch_related("tags")
        )

        # ---------------------------------------------
        # Filter by workspace
        # ?workspace=<uuid>
        # ---------------------------------------------
        workspace_id = self.request.query_params.get("workspace")

        if workspace_id:
            queryset = queryset.filter(
                workspace_id=workspace_id
            )

        # ---------------------------------------------
        # Filter by status
        # ?status=draft
        # ---------------------------------------------
        document_status = self.request.query_params.get("status")

        if document_status:
            queryset = queryset.filter(
                status=document_status
            )

        # ---------------------------------------------
        # Filter by tag name
        # ?tag=python
        # ---------------------------------------------
        tag_name = self.request.query_params.get("tag")

        if tag_name:
            queryset = queryset.filter(
                tags__name__iexact=tag_name
            )

        # ---------------------------------------------
        # Search title
        # ?search=django
        # ---------------------------------------------
        search = self.request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
            )

        return queryset.distinct()

    # =================================================
    # CREATE DOCUMENT + FIRST VERSION
    # =================================================

    @transaction.atomic
    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        document = serializer.save()

        # First version = 1
        version_number = (
            document.versions.count() + 1
        )

        DocumentVersion.objects.create(
            document=document,
            content=document.content,
            version_number=version_number,
            saved_by=document.created_by
        )

        return Response(
            self.get_serializer(document).data,
            status=status.HTTP_201_CREATED
        )

    # =================================================
    # UPDATE DOCUMENT + NEW VERSION
    # =================================================

    @transaction.atomic
    def update(self, request, *args, **kwargs):

        document = self.get_object()

        serializer = self.get_serializer(
            document,
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        document = serializer.save()

        # New version number
        version_number = (
            document.versions.count() + 1
        )

        DocumentVersion.objects.create(
            document=document,
            content=document.content,
            version_number=version_number,
            saved_by=document.created_by
        )

        return Response(
            self.get_serializer(document).data,
            status=status.HTTP_200_OK
        )

    # =================================================
    # GET ALL VERSIONS
    # =================================================

    @action(detail=True, methods=["get"], url_path="versions")
    def versions(self, request, pk=None):

        document = self.get_object()

        versions = (
            DocumentVersion.objects
            .filter(document=document)
            .select_related("saved_by")
            .order_by("version_number")
        )

        serializer = DocumentVersionSerializer(
            versions,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    # =================================================
    # DOCUMENT STATISTICS
    # =================================================

    @action(detail=True, methods=["get"], url_path="stats")
    def stats(self, request, pk=None):

        document = self.get_object()

        stats = (
            Document.objects
            .filter(id=document.id)
            .annotate(
                version_count=Count(
                    "versions",
                    distinct=True
                ),
                comment_count=Count(
                    "comments",
                    distinct=True
                ),
                contributor_count=Count(
                    "versions__saved_by",
                    distinct=True
                )
            )
            .values(
                "id",
                "version_count",
                "comment_count",
                "contributor_count"
            )
            .first()
        )

        return Response(
            stats,
            status=status.HTTP_200_OK
        )

    # =================================================
    # ADD TAGS
    # =================================================

    @action(detail=True, methods=["post"], url_path="tags")
    def add_tags(self, request, pk=None):

        document = self.get_object()

        tag_ids = request.data.get("tags")

        if not tag_ids:
            return Response(
                {
                    "detail": (
                        "The 'tags' field is required "
                        "and must contain at least one tag ID."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if not isinstance(tag_ids, list):
            return Response(
                {
                    "detail": (
                        "The 'tags' field must be a list "
                        "of tag IDs."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        tags = Tag.objects.filter(
            id__in=tag_ids
        )

        found_tag_ids = {
            str(tag.id)
            for tag in tags
        }

        requested_tag_ids = {
            str(tag_id)
            for tag_id in tag_ids
        }

        missing_tag_ids = (
            requested_tag_ids - found_tag_ids
        )

        if missing_tag_ids:
            return Response(
                {
                    "detail": "One or more tags do not exist.",
                    "missing_tag_ids": list(
                        missing_tag_ids
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ManyToManyField.add()
        document.tags.add(*tags)

        return Response(
            {
                "detail": "Tags added successfully.",
                "tags": TagSerializer(
                    document.tags.all(),
                    many=True
                ).data
            },
            status=status.HTTP_200_OK
        )
    

class CommentViewSet(viewsets.ModelViewSet):

    serializer_class = CommentSerializer

    http_method_names = [
        "get",
        "post",
        "head",
        "options",
    ]

    def get_queryset(self):
        queryset = (
            Comment.objects
            .select_related(
                "document",
                "author",
                "parent",
            )
            .prefetch_related(
                "replies__author"
            )
            .order_by("created_at")
        )

        document_id = self.request.query_params.get(
            "document"
        )

        if document_id:
            queryset = queryset.filter(
                document_id=document_id
            )

        return queryset


class TagViewSet(viewsets.ModelViewSet):

    serializer_class = TagSerializer

    http_method_names = [
        "get",
        "post",
        "head",
        "options",
    ]

    queryset = Tag.objects.all().order_by("name")

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            tag = serializer.save()

        except IntegrityError:
            return Response(
                {
                    "detail": (
                        "A tag with this name "
                        "already exists."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            self.get_serializer(tag).data,
            status=status.HTTP_201_CREATED
        )


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):

    serializer_class = AuditLogSerializer

    queryset = (
        AuditLog.objects
        .select_related("actor")
        .order_by("-timestamp")
    )

    def get_queryset(self):

        queryset = self.queryset

        # --------------------------------------------
        # Filter by actor
        # ?actor=<uuid>
        # --------------------------------------------

        actor_id = self.request.query_params.get(
            "actor"
        )

        if actor_id:
            queryset = queryset.filter(
                actor_id=actor_id
            )

        # --------------------------------------------
        # Filter from date
        # ?from_date=2026-08-01
        # --------------------------------------------

        from_date = self.request.query_params.get(
            "from_date"
        )

        if from_date:
            queryset = queryset.filter(
                timestamp__gte=from_date
            )

        # --------------------------------------------
        # Filter until date
        # ?to_date=2026-08-17
        # --------------------------------------------

        to_date = self.request.query_params.get(
            "to_date"
        )

        if to_date:
            queryset = queryset.filter(
                timestamp__lte=to_date
            )

        return queryset
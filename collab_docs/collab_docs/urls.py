from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from core.views import DocumentViewSet, UserViewSet, WorkspaceViewSet, CommentViewSet, TagViewSet, AuditLogViewSet

router = DefaultRouter()

router.register(r"users", UserViewSet, basename="user")
router.register(r"workspaces", WorkspaceViewSet, basename="workspace")
router.register(r"documents", DocumentViewSet, basename="document")
router.register(r"comments", CommentViewSet, basename="comment")
router.register(r"tags", TagViewSet, basename="tag")
router.register(r"audit-logs", AuditLogViewSet, basename="audit-log")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
]
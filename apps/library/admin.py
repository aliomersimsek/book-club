from django.contrib import admin

from .models import UserBook


class PublicReview(UserBook):
    class Meta:
        proxy = True
        verbose_name = "herkese açık yorum"
        verbose_name_plural = "herkese açık yorumlar"


@admin.register(PublicReview)
class PublicReviewAdmin(admin.ModelAdmin):
    """Moderation only: private reviews never appear and nothing but the flag can change."""

    list_display = ["book", "user", "excerpt", "review_hidden", "updated_at"]
    list_filter = ["review_hidden"]
    search_fields = ["review", "book__title", "user__username"]
    list_select_related = ["book", "user"]
    fields = ["book", "user", "review", "review_hidden"]
    readonly_fields = ["book", "user", "review"]
    actions = ["hide", "show"]

    def get_queryset(self, request):
        return super().get_queryset(request).filter(
            review_visibility=UserBook.Visibility.PUBLIC
        ).exclude(review="").order_by("-updated_at")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Yorum")
    def excerpt(self, obj):
        return obj.review[:80]

    @admin.action(description="Seçilen yorumları gizle", permissions=["change"])
    def hide(self, request, queryset):
        queryset.update(review_hidden=True)

    @admin.action(description="Seçilen yorumları göster", permissions=["change"])
    def show(self, request, queryset):
        queryset.update(review_hidden=False)

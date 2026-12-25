from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import services
from .models import Notification


def index(request):
    return render(request, "notifications/index.html", {
        "notifications": Notification.objects.filter(user=request.user)[:50],
    })


@require_POST
def open_notification(request, pk):
    item = get_object_or_404(Notification, pk=pk, user=request.user)
    services.mark_read(Notification.objects.filter(pk=item.pk))
    return redirect(item.url or "notifications")


@require_POST
def read_all(request):
    services.mark_read(Notification.objects.filter(user=request.user))
    return redirect("notifications")

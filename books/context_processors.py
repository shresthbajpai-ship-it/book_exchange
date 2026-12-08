from .models import BookRequest


def nav_notifications(request):
    """Provides pending incoming request count for authenticated users in the navbar."""
    if request.user.is_authenticated:
        pending_count = BookRequest.objects.filter(
            book__owner=request.user,
            status=BookRequest.STATUS_PENDING,
        ).count()
        return {'pending_incoming_count': pending_count}
    return {'pending_incoming_count': 0}

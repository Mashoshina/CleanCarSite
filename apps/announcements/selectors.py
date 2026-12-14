from .models import Announcement


def list_active_announcements():
    """Вернуть все активные объявления."""
    return Announcement.objects.filter(is_active=True).order_by("title")
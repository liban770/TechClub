from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from .models import Announcement, AnnouncementCategory, AnnouncementAudience, PublicationStatus
from .forms import AnnouncementForm
from accounts.models import log_activity

def is_organizer(user):
    return user.is_authenticated and user.is_organizer

@login_required
@user_passes_test(is_organizer)
def admin_announcements_list_view(request):
    announcements = Announcement.objects.all().order_by('-is_pinned', '-created_at')

    context = {
        'announcements': announcements,
        'categories': AnnouncementCategory.choices,
        'audiences': AnnouncementAudience.choices,
        'total_count': announcements.count(),
        'published_count': announcements.filter(publication_status=PublicationStatus.PUBLISHED).count(),
    }
    return render(request, 'announcements/admin_announcements.html', context)

@login_required
@user_passes_test(is_organizer)
@require_POST
def admin_announcement_create_view(request):
    form = AnnouncementForm(request.POST)
    if not form.is_valid():
        for field, errs in form.errors.items():
            for err in errs:
                messages.error(request, f"{field.replace('_', ' ').title()}: {err}")
        return redirect('admin_announcements')

    announcement = form.save(commit=False)
    announcement.publication_status = PublicationStatus.PUBLISHED
    announcement.created_by = request.user
    announcement.save()
    log_activity(
        request.user,
        'ANNOUNCEMENT_PUBLISHED',
        f"Broadcast: {announcement.title}",
        f"Organizer published broadcast '{announcement.title}' for {announcement.audience}.",
        request=request
    )
    messages.success(request, f"Published broadcast: '{announcement.title}' successfully.")
    return redirect('admin_announcements')

@login_required
@user_passes_test(is_organizer)
@require_POST
def admin_announcement_action_view(request, announcement_id):
    announcement = get_object_or_404(Announcement, id=announcement_id)
    action = request.POST.get('action')

    if action == 'TOGGLE_PIN':
        announcement.is_pinned = not announcement.is_pinned
        announcement.save()
        messages.info(request, f"Updated pin status for '{announcement.title}'.")
    elif action == 'ARCHIVE':
        announcement.publication_status = PublicationStatus.ARCHIVED
        announcement.save()
        messages.info(request, f"Archived announcement '{announcement.title}'.")
    elif action == 'DELETE':
        announcement.delete()
        messages.warning(request, "Announcement deleted.")

    return redirect('admin_announcements')

@login_required
@user_passes_test(is_organizer)
@require_POST
def admin_announcement_edit_view(request, announcement_id):
    announcement = get_object_or_404(Announcement, id=announcement_id)
    form = AnnouncementForm(request.POST, instance=announcement)
    if not form.is_valid():
        for field, errs in form.errors.items():
            for err in errs:
                messages.error(request, f"{field.replace('_', ' ').title()}: {err}")
        return redirect('admin_announcements')

    announcement = form.save()
    log_activity(
        request.user,
        'ANNOUNCEMENT_UPDATED',
        f"Updated Broadcast: {announcement.title}",
        f"Organizer {request.user.email} updated announcement '{announcement.title}'.",
        request=request
    )
    messages.success(request, f"Announcement '{announcement.title}' updated successfully.")
    return redirect('admin_announcements')

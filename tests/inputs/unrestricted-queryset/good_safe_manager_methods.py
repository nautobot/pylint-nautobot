from django.views.generic import View
from nautobot.extras.models import Job, Note


class AddNoteView(View):
    def post(self, request):
        if not Job.objects.check_perms(request.user, action="run"):
            return Note.objects.none()
        return Note.objects.create(note=request.POST["note"], user=request.user)

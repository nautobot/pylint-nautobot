from django.contrib.contenttypes.models import ContentType
from django.views.generic import View
from nautobot.dcim.models import Device


class ContentTypeView(View):
    def get(self, request):
        return ContentType.objects.get_for_model(Device)

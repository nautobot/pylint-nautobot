from django.shortcuts import get_object_or_404
from nautobot.core.views.generic import ObjectView
from nautobot.dcim.models import Device


class DeviceView(ObjectView):
    queryset = Device.objects.all()

    def get(self, request, *args, **kwargs):
        return get_object_or_404(self.queryset, **kwargs)

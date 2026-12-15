from django.views.generic import View
from nautobot.dcim.models import Device


class DeviceNamesView(View):
    def get(self, request):
        def names():
            return Device.objects.values_list("name", flat=True)

        return list(names())

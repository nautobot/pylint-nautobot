from django.shortcuts import get_object_or_404
from django.views.generic import View
from nautobot.dcim.models import Device, Location


class LocationDevicesView(View):
    def get(self, request, pk):
        location = get_object_or_404(Location.objects.restrict(request.user, "view"), pk=pk)
        devices = Device.objects.restrict(request.user, "view").filter(location=location)
        count = Device.objects.filter(location=location).restrict(request.user, "view").count()
        return devices, count

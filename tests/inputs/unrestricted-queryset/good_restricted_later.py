from django.views.generic import View
from nautobot.core.models.querysets import restrict_queryset
from nautobot.dcim.models import Device, Location


class DevicesView(View):
    def get(self, request):
        devices = Device.objects.filter(name__startswith="core")
        devices = devices.restrict(request.user, "view")
        locations = Location.objects.all()
        all_locations = restrict_queryset(Location.objects.all(), request.user)
        return devices, restrict_queryset(locations, request.user), all_locations

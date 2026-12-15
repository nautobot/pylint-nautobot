from nautobot.apps.views import NautobotUIViewSet
from nautobot.dcim.models import Device


class DeviceUIViewSet(NautobotUIViewSet):
    def bulk_rename(self, request):
        Device.objects.filter(pk__in=request.POST.getlist("pk")).update(name="renamed")

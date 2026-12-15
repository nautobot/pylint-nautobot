from nautobot.apps.views import NautobotUIViewSet
from nautobot.dcim.models import Device


class DeviceUIViewSet(NautobotUIViewSet):
    queryset = Device.objects.select_related("location")

    def get_extra_context(self, request, instance=None):
        return {"devices": self.queryset.filter(location=instance.location)}

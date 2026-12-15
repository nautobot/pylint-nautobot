from nautobot.core.api.views import ModelViewSet
from nautobot.dcim.models import Device


class DeviceViewSet(ModelViewSet):
    def get_queryset(self):
        return Device.objects.select_related("location").all()

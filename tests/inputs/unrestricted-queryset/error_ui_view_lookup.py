from nautobot.core.views.generic import ObjectView
from nautobot.extras.models import Status


class DeviceStatusView(ObjectView):
    def get(self, request, *args, **kwargs):
        status = Status.objects.get(pk=request.GET["status"])
        return super().get(request, *args, status=status, **kwargs)

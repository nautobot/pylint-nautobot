from nautobot.core.ui.object_detail import ObjectsTablePanel
from nautobot.dcim.models import Device


class LocationDevicesPanel(ObjectsTablePanel):
    def get_table_data_queryset(self, instance, request):
        return Device.objects.filter(location=instance)

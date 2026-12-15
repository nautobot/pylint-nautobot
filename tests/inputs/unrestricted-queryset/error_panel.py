from nautobot.core.ui.object_detail import ObjectsTablePanel
from nautobot.dcim.models import Device


class ChildDevicesPanel(ObjectsTablePanel):
    def get_extra_context(self, context):
        context["has_devices"] = Device.objects.filter(location=context["object"].location).exists()
        return context

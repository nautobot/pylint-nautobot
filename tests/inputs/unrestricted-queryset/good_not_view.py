from nautobot.dcim.models import Device


class DeviceHelper:
    def names(self):
        return Device.objects.values_list("name", flat=True)


def count_devices(location):
    return Device.objects.filter(location=location).count()

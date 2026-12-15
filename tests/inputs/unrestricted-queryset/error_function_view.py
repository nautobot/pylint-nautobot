from django.http import JsonResponse
from nautobot.dcim.models import Device


def device_count(request):
    return JsonResponse({"count": Device.objects.count()})

from django.shortcuts import get_object_or_404
from django.views.generic import View
from nautobot.dcim.models import Device


class DeviceDetailView(View):
    def get(self, request, pk):
        return get_object_or_404(Device.objects, pk=pk)

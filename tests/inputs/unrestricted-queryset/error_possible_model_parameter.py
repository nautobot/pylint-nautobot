from django.views.generic import View


class GenericLookupView(View):
    def get(self, request, model, pk):
        return model.objects.get(pk=pk)

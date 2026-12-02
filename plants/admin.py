from django.contrib import admin
from .models import Plant, Comment, Country


@admin.register(Plant)
class PlantAdmin(admin.ModelAdmin):
    filter_horizontal = ['countries']


admin.site.register([Comment, Country])

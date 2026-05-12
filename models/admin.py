from django.contrib import admin
from .models import ModelFile

@admin.register(ModelFile)
class ModelFileAdmin(admin.ModelAdmin):
    list_display = ('name', 'uploaded_by', 'uploaded_at', 'is_approved')
    list_filter = ('is_approved', 'uploaded_at')
    search_fields = ('name', 'description')
    list_editable = ('is_approved',)
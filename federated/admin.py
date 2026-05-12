from django.contrib import admin
from .models import FederatedClientNode, PersonalizedModelRegistry, FederatedUploadLog

@admin.register(FederatedClientNode)
class FederatedClientNodeAdmin(admin.ModelAdmin):
    list_display = ('node_name', 'region', 'is_online', 'last_heartbeat', 'hardware_status')
    list_filter = ('is_online', 'region')
    search_fields = ('node_name', 'api_key')
    readonly_fields = ('node_id',)

@admin.register(PersonalizedModelRegistry)
class PersonalizedModelRegistryAdmin(admin.ModelAdmin):
    list_display = ('node', 'model_version', 'local_map_score', 'global_sync_round', 'is_active')
    list_filter = ('is_active',)

@admin.register(FederatedUploadLog)
class FederatedUploadLogAdmin(admin.ModelAdmin):
    list_display = ('node', 'upload_type', 'uploaded_at', 'is_merged')
    list_filter = ('upload_type', 'is_merged')
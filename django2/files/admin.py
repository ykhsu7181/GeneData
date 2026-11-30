from django.contrib import admin
from .models import FileType


@admin.register(FileType)
class FileTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'extension', 'description')
    search_fields = ('name', 'extension')

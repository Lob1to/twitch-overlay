from django.contrib import admin
from django.urls import path

admin.site.site_header = "Overlay · datos"
admin.site.site_title = "Overlay"

urlpatterns = [path("admin/", admin.site.urls)]

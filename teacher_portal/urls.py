
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    # portal app included with namespace
    path('', include(('portal.urls', 'portal'), namespace='portal')),
]

from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'Heartbeatt Advisors Pvt Ltd Administration'
admin.site.site_title = 'Heartbeatt Advisors Pvt Ltd'
admin.site.index_title = 'Heartbeatt Advisors Pvt Ltd — Loan Database'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('customers.urls')),
]

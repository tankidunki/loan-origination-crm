from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='customers/login.html',
            redirect_authenticated_user=True,
        ),
        name='login',
    ),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', views.customer_list, name='customer_list'),
    path('customers/add/', views.customer_create, name='customer_create'),
    path('customers/<int:pk>/', views.customer_detail, name='customer_detail'),
    path('customers/<int:pk>/edit/', views.customer_edit, name='customer_edit'),
    path('customers/<int:pk>/delete/', views.customer_delete, name='customer_delete'),
    path('partners/', views.partner_list, name='partner_list'),
    path('partners/add/', views.partner_create, name='partner_create'),
    path('partners/<int:pk>/edit/', views.partner_edit, name='partner_edit'),
    path('partners/<int:pk>/delete/', views.partner_delete, name='partner_delete'),
    path('lender-masters/', views.lender_masters, name='lender_masters'),
    path(
        'lender-masters/add/',
        views.lender_master_create,
        name='lender_master_create',
    ),
    path('banks/', views.banks_analytics, name='banks_analytics'),
    path('export-csv/', views.export_customers_csv, name='export_customers_csv'),
    path('import-csv/', views.import_customers_csv, name='import_customers_csv'),
    path('sample-csv/', views.download_sample_csv, name='download_sample_csv'),
]

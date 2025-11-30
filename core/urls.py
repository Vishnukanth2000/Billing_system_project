from django.urls import path
from . import views

urlpatterns = [
    path('', views.billing_page, name='billing_page'),
    path('api/product/<str:product_id>/', views.ProductDetailAPI.as_view(), name='api_product'),
    path('api/generate-bill/', views.GenerateBillAPI.as_view(), name='api_generate_bill'),
    path('api/history/', views.PurchaseHistoryAPI.as_view(), name='api_history'),
]
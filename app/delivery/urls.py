# in delivery/urls.py

from django.urls import path
from . import views

app_name = 'delivery'

urlpatterns = [
    # Example URL: GET /api/delivery/orders/assigned/
    path('orders/assigned/', views.AssignedOrdersListView.as_view(), name='assigned_orders'),

    # Example URL: GET /api/delivery/orders/history/
    path('orders/history/', views.DeliveryHistoryListView.as_view(), name='delivery_history'),

    # Example URL: PATCH /api/delivery/orders/5/update-status/
    path('orders/<int:pk>/update-status/', views.OrderStatusUpdateView.as_view(), name='update_order_status'),
]
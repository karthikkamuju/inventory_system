from django.urls import path
from . import views

urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("products/add/", views.add_product, name="add_product"),
    path("products/<int:pk>/restock/", views.restock_product, name="restock_product"),
    path("orders/new/", views.create_order, name="create_order"),
    path("orders/", views.order_list, name="order_list"),
]
from django.contrib import admin
from .models import Category, Order, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "sku", "category", "price", "stock")
    list_filter = ("category",)
    list_editable = ("price", "stock")
    search_fields = ("name", "sku")
    ordering = ("name",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "quantity", "created_at")
    list_filter = ("created_at", "product")
    search_fields = ("product__name", "product__sku")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
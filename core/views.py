from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.db.models import DecimalField, ExpressionWrapper, F, Q
from django.shortcuts import get_object_or_404, redirect, render

from .models import Category, Order, Product


def product_list(request):
    query = request.GET.get("q", "").strip()
    selected_category = request.GET.get("category", "").strip()

    products = Product.objects.select_related("category").order_by("name")

    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(sku__icontains=query)
        )

    if selected_category:
        products = products.filter(category_id=selected_category)

    categories = Category.objects.order_by("name")

    context = {
        "products": products,
        "categories": categories,
        "query": query,
        "selected_category": selected_category,
    }
    return render(request, "core/product_list.html", context)


def create_order(request):
    products = Product.objects.select_related("category").order_by("name")
    error = None

    if request.method == "POST":
        product_id = request.POST.get("product")
        quantity_raw = request.POST.get("quantity", "").strip()

        try:
            quantity = int(quantity_raw)
            if quantity <= 0:
                raise ValueError("Quantity must be positive.")
        except (ValueError, TypeError):
            error = "Please enter a valid quantity greater than 0."
            return render(
                request,
                "core/order_form.html",
                {"products": products, "error": error},
            )

        with transaction.atomic():
            product = get_object_or_404(
                Product.objects.select_for_update(), pk=product_id
            )

            if quantity > product.stock:
                error = (
                    f"Only {product.stock} unit(s) of '{product.name}' "
                    f"available in stock."
                )
                return render(
                    request,
                    "core/order_form.html",
                    {"products": products, "error": error},
                )

            Order.objects.create(product=product, quantity=quantity)
            product.stock = F("stock") - quantity
            product.save(update_fields=["stock"])

        return redirect("product_list")

    return render(
        request,
        "core/order_form.html",
        {"products": products, "error": error},
    )


def order_list(request):
    orders = (
        Order.objects.select_related("product", "product__category")
        .annotate(
            total_price=ExpressionWrapper(
                F("quantity") * F("product__price"),
                output_field=DecimalField(max_digits=10, decimal_places=2),
            )
        )
        .order_by("-created_at")
    )
    return render(request, "core/order_list.html", {"orders": orders})


def add_product(request):
    categories = Category.objects.order_by("name")
    error = None

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        sku = request.POST.get("sku", "").strip()
        category_id = request.POST.get("category", "").strip()
        price_raw = request.POST.get("price", "").strip()
        stock_raw = request.POST.get("stock", "").strip()

        if not name or not sku or not category_id:
            error = "Name, SKU, and category are required."
        else:
            try:
                price = Decimal(price_raw)
                stock = int(stock_raw)
                if price < 0 or stock < 0:
                    raise ValueError("Price and stock cannot be negative.")
            except Exception:
                error = "Enter a valid non-negative price and integer stock."
            else:
                category = get_object_or_404(Category, pk=category_id)
                if Product.objects.filter(sku__iexact=sku).exists():
                    error = f"A product with SKU '{sku}' already exists."
                else:
                    Product.objects.create(
                        name=name,
                        sku=sku,
                        category=category,
                        price=price,
                        stock=stock,
                    )
                    messages.success(request, f"Added '{name}' ({sku}).")
                    return redirect("product_list")

    return render(
        request,
        "core/product_form.html",
        {"categories": categories, "error": error},
    )


def restock_product(request, pk):
    product = get_object_or_404(Product.objects.select_related("category"), pk=pk)
    error = None

    if request.method == "POST":
        amount_raw = request.POST.get("amount", "").strip()
        try:
            amount = int(amount_raw)
            if amount <= 0:
                raise ValueError("Amount must be positive.")
        except (ValueError, TypeError):
            error = "Enter a valid restock quantity greater than 0."
        else:
            with transaction.atomic():
                locked = get_object_or_404(
                    Product.objects.select_for_update(), pk=product.pk
                )
                locked.stock = F("stock") + amount
                locked.save(update_fields=["stock"])
            messages.success(request, f"Added +{amount} units to '{product.name}'.")
            return redirect("product_list")

    return render(
        request,
        "core/restock_form.html",
        {"product": product, "error": error},
    )
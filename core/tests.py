from decimal import Decimal
from django.test import TestCase
from django.urls import reverse

from .models import Category, Order, Product


class InventorySystemTests(TestCase):
    def setUp(self):
        self.electronics = Category.objects.create(name="Electronics")
        self.accessories = Category.objects.create(name="Accessories")

        self.mouse = Product.objects.create(
            name="Wireless Mouse",
            sku="ELEC-101",
            category=self.electronics,
            price=Decimal("25.00"),
            stock=10,
        )
        self.hub = Product.objects.create(
            name="USB-C Hub",
            sku="ACC-201",
            category=self.accessories,
            price=Decimal("30.00"),
            stock=5,
        )

    def test_product_list_search_and_category_filter(self):
        response = self.client.get(reverse("product_list"), {"q": "Mouse"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Wireless Mouse")
        self.assertNotContains(response, "USB-C Hub")

        filtered = self.client.get(
            reverse("product_list"), {"category": self.accessories.pk}
        )
        self.assertEqual(filtered.status_code, 200)
        self.assertContains(filtered, "USB-C Hub")
        self.assertNotContains(filtered, "Wireless Mouse")

    def test_create_order_deducts_stock_and_shows_in_history(self):
        response = self.client.post(
            reverse("create_order"),
            {"product": self.mouse.pk, "quantity": "3"},
        )
        self.assertRedirects(response, reverse("product_list"))

        self.mouse.refresh_from_db()
        self.assertEqual(self.mouse.stock, 7)
        self.assertEqual(Order.objects.count(), 1)

        history_response = self.client.get(reverse("order_list"))
        self.assertEqual(history_response.status_code, 200)
        self.assertContains(history_response, "Wireless Mouse")

    def test_create_order_rejects_over_stock(self):
        response = self.client.post(
            reverse("create_order"),
            {"product": self.hub.pk, "quantity": "10"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "available in stock")

        self.hub.refresh_from_db()
        self.assertEqual(self.hub.stock, 5)
        self.assertEqual(Order.objects.count(), 0)

    def test_add_and_restock_product(self):
        add_response = self.client.post(
            reverse("add_product"),
            {
                "name": "Mechanical Keyboard",
                "sku": "ELEC-102",
                "category": self.electronics.pk,
                "price": "75.00",
                "stock": "4",
            },
        )
        self.assertRedirects(add_response, reverse("product_list"))
        keyboard = Product.objects.get(sku="ELEC-102")
        self.assertEqual(keyboard.stock, 4)

        restock_response = self.client.post(
            reverse("restock_product", args=[keyboard.pk]),
            {"amount": "6"},
        )
        self.assertRedirects(restock_response, reverse("product_list"))
        keyboard.refresh_from_db()
        self.assertEqual(keyboard.stock, 10)
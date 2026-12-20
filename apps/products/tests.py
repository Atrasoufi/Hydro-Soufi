
from django.test import TestCase, override_settings
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.products.models import Product, ProductCategories


class ProductCategoryCacheTests(TestCase):
    def setUp(self):
        cache.clear()
        self.category = ProductCategories.objects.create(
            name="Hydraulic Pumps",
            description="Hydraulic pump products",
        )

    def tearDown(self):
        cache.clear()

    def test_category_list_returns_categories(self):
        response = self.client.get(reverse("product_category"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["name"],
            "Hydraulic Pumps",
        )


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "product-api-tests",
        }
    }
)
class PublicProductActiveStatusTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.active_category = ProductCategories.objects.create(
            name="Active category",
            description="Visible category",
            is_active=True,
        )
        self.inactive_category = ProductCategories.objects.create(
            name="Inactive category",
            description="Hidden category",
            is_active=False,
        )
        self.active_product = self.create_product(
            "active-product", self.active_category, is_active=True, is_featured=True
        )
        self.inactive_product = self.create_product(
            "inactive-product", self.active_category, is_active=False, is_featured=True
        )
        self.product_in_inactive_category = self.create_product(
            "hidden-category-product",
            self.inactive_category,
            is_active=True,
            is_featured=True,
        )

    def tearDown(self):
        cache.clear()

    def create_product(self, slug, category, *, is_active, is_featured):
        return Product.objects.create(
            category=category,
            name=slug,
            slug=slug,
            short_description="Product description",
            full_description="Product details",
            is_active=is_active,
            is_featured=is_featured,
            updated_at=timezone.now(),
        )

    def test_public_product_list_only_returns_active_products_in_active_categories(self):
        response = self.client.get(reverse("product_list"))

        self.assertEqual(response.status_code, 200)
        slugs = {item["slug"] for item in response.data["results"]}
        self.assertIn(self.active_product.slug, slugs)
        self.assertNotIn(self.inactive_product.slug, slugs)
        self.assertNotIn(self.product_in_inactive_category.slug, slugs)

    def test_featured_list_only_returns_active_products_in_active_categories(self):
        response = self.client.get(reverse("product_featured"))

        self.assertEqual(response.status_code, 200)
        slugs = {item["slug"] for item in response.data}
        self.assertIn(self.active_product.slug, slugs)
        self.assertNotIn(self.inactive_product.slug, slugs)
        self.assertNotIn(self.product_in_inactive_category.slug, slugs)

    def test_detail_returns_active_product(self):
        response = self.client.get(
            reverse("product_detail", kwargs={"slug": self.active_product.slug})
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["slug"], self.active_product.slug)

    def test_detail_hides_inactive_product(self):
        response = self.client.get(
            reverse("product_detail", kwargs={"slug": self.inactive_product.slug})
        )

        self.assertEqual(response.status_code, 404)

    def test_detail_hides_product_in_inactive_category(self):
        response = self.client.get(
            reverse(
                "product_detail",
                kwargs={"slug": self.product_in_inactive_category.slug},
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_category_filters_only_return_active_categories(self):
        response = self.client.get(reverse("product_category"))

        self.assertEqual(response.status_code, 200)
        names = {item["name"] for item in response.data}
        self.assertIn(self.active_category.name, names)
        self.assertNotIn(self.inactive_category.name, names)

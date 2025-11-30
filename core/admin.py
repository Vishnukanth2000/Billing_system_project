from django.contrib import admin
from .models import Product, Bill, BillItem

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('product_id', 'name', 'available_stock', 'price', 'tax_percentage')

class BillItemInline(admin.TabularInline):
    model = BillItem
    readonly_fields = ('product_id', 'quantity', 'unit_price', 'total_price')

@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer_email', 'created_at', 'net_price')
    inlines = [BillItemInline]
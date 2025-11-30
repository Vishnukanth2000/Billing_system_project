from django.db import models

class Product(models.Model):
    product_id = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    available_stock = models.PositiveIntegerField(default=0)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    tax_percentage = models.DecimalField(max_digits=5, decimal_places=2)

    def __str__(self):
        return f"{self.name} ({self.product_id})"

class Bill(models.Model):
    customer_email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)
    total_amount_without_tax = models.DecimalField(max_digits=12, decimal_places=2)
    total_tax_payable = models.DecimalField(max_digits=12, decimal_places=2)
    net_price = models.DecimalField(max_digits=12, decimal_places=2)
    rounded_price = models.DecimalField(max_digits=12, decimal_places=2)
    
    def __str__(self):
        return f"Bill #{self.id} - {self.customer_email}"

class BillItem(models.Model):
    bill = models.ForeignKey(Bill, related_name='items', on_delete=models.CASCADE)
    product_id = models.CharField(max_length=50) # Storing ID string to preserve history even if product deleted
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    tax_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2) # Incl tax for this line
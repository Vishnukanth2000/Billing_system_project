from rest_framework import serializers
from .models import Product, Bill, BillItem

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'

class BillRequestItemSerializer(serializers.Serializer):
    product_id = serializers.CharField()
    quantity = serializers.IntegerField(min_value=1)

class DenominationSerializer(serializers.Serializer):
    count_500 = serializers.IntegerField(min_value=0, default=0)
    count_50 = serializers.IntegerField(min_value=0, default=0)
    count_20 = serializers.IntegerField(min_value=0, default=0)
    count_10 = serializers.IntegerField(min_value=0, default=0)
    count_5 = serializers.IntegerField(min_value=0, default=0)
    count_2 = serializers.IntegerField(min_value=0, default=0)
    count_1 = serializers.IntegerField(min_value=0, default=0)

class BillGenerateRequestSerializer(serializers.Serializer):
    customer_email = serializers.EmailField()
    items = BillRequestItemSerializer(many=True)
    denominations = DenominationSerializer()
    cash_paid = serializers.DecimalField(max_digits=12, decimal_places=2)
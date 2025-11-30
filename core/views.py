from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import render, get_object_or_404
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from .models import Product, Bill, BillItem
from .serializers import BillGenerateRequestSerializer, ProductSerializer
import threading
import math
from decimal import Decimal
from rest_framework.permissions import AllowAny

# --- Helper: Async Email Task ---
class EmailThread(threading.Thread):
    def __init__(self, subject, message, recipient_list):
        self.subject = subject
        self.message = message
        self.recipient_list = recipient_list
        threading.Thread.__init__(self)

    def run(self):
        send_mail(
            self.subject,
            self.message,
            settings.EMAIL_HOST_USER,
            self.recipient_list,
            fail_silently=True, # Prevent crash if email fails
        )

# --- View: Render Page ---
def billing_page(request):
    return render(request, 'billing.html')

# --- API: Get Product Info ---
class ProductDetailAPI(APIView):
    def get(self, request, product_id):
        product = get_object_or_404(Product, product_id=product_id)
        return Response(ProductSerializer(product).data)

# --- API: Get Purchase History ---
class PurchaseHistoryAPI(APIView):
    def get(self, request):
        email = request.query_params.get('email')
        if not email:
            return Response({'error': 'Email required'}, status=status.HTTP_400_BAD_REQUEST)
        
        bills = Bill.objects.filter(customer_email=email).order_by('-created_at')
        history_data = []
        for bill in bills:
            items = bill.items.all().values('product_id', 'quantity', 'unit_price', 'total_price')
            history_data.append({
                'bill_id': bill.id,
                'date': bill.created_at,
                'total': bill.rounded_price,
                'items': list(items)
            })
        return Response(history_data)

# --- API: Generate Bill ---
class GenerateBillAPI(APIView):
    # --- SECURITY FIX START ---
    # Indha irandu lines 403 Forbidden error-a fix pannum
    permission_classes = [AllowAny] 
    authentication_classes = [] 
    # --- SECURITY FIX END ---

    @transaction.atomic
    def post(self, request):
        serializer = BillGenerateRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        items_req = data['items']
        shop_denominations = data['denominations']
        cash_paid = data['cash_paid']
        email = data['customer_email']

        # 1. Calculate Bill
        total_without_tax = Decimal('0.00')
        total_tax = Decimal('0.00')
        bill_items_data = []
        
        # Check stock and calculate
        for item in items_req:
            try:
                product = Product.objects.select_for_update().get(product_id=item['product_id'])
            except Product.DoesNotExist:
                return Response({'error': f'Product ID {item["product_id"]} not found'}, status=400)

            if product.available_stock < item['quantity']:
                return Response({'error': f'Insufficient stock for {product.name}'}, status=400)

            # Calculations
            price_for_items = product.price * item['quantity']
            tax_amount = price_for_items * (product.tax_percentage / 100)
            total_item_price = price_for_items + tax_amount

            total_without_tax += price_for_items
            total_tax += tax_amount
            
            # Reduce Stock
            product.available_stock -= item['quantity']
            product.save()

            bill_items_data.append({
                'product_obj': product,
                'quantity': item['quantity'],
                'unit_price': product.price,
                'tax_percent': product.tax_percentage,
                'purchase_price': price_for_items,
                'tax_payable': tax_amount,
                'total_line_price': total_item_price
            })

        net_price = total_without_tax + total_tax
        rounded_net_price = Decimal(math.floor(net_price)) # Round down as per req
        balance_to_pay = cash_paid - rounded_net_price

        if balance_to_pay < 0:
             return Response({'error': 'Insufficient cash paid by customer'}, status=400)

        # 2. Denomination Algorithm (Greedy)
        # Map denomination keys to values
        denom_map = {
            500: shop_denominations['count_500'],
            50: shop_denominations['count_50'],
            20: shop_denominations['count_20'],
            10: shop_denominations['count_10'],
            5: shop_denominations['count_5'],
            2: shop_denominations['count_2'],
            1: shop_denominations['count_1']
        }
        
        balance_denom_result = {}
        remaining_balance = int(balance_to_pay) # Assuming currency is integer friendly for this part

        sorted_notes = sorted(denom_map.keys(), reverse=True)
        
        for note in sorted_notes:
            available_count = denom_map[note]
            if remaining_balance >= note and available_count > 0:
                needed = remaining_balance // note
                take = min(needed, available_count)
                
                remaining_balance -= (take * note)
                balance_denom_result[note] = take

        if remaining_balance > 0:
            # Rollback transaction manually if needed, or just return error (Transaction atomic handles db rollback)
            # raising exception to trigger atomic rollback
            raise Exception("Shop does not have sufficient denominations to return balance.")

        # 3. Save Bill to DB
        bill = Bill.objects.create(
            customer_email=email,
            total_amount_without_tax=total_without_tax,
            total_tax_payable=total_tax,
            net_price=net_price,
            rounded_price=rounded_net_price
        )

        for b_item in bill_items_data:
            BillItem.objects.create(
                bill=bill,
                product_id=b_item['product_obj'].product_id,
                quantity=b_item['quantity'],
                unit_price=b_item['unit_price'],
                tax_percentage=b_item['tax_percent'],
                total_price=b_item['total_line_price']
            )

        # 4. Async Email
        email_body = f"""
        Invoice for your purchase.
        Total Net Price: {rounded_net_price}
        Balance Returned: {balance_to_pay}
        Thank you for shopping!
        """
        EmailThread("Your Invoice", email_body, [email]).start()

        # 5. Response Data
        response_data = {
            'customer_email': email,
            'items': [
                {
                    'product_id': x['product_obj'].product_id,
                    'unit_price': x['unit_price'],
                    'quantity': x['quantity'],
                    'purchase_price': x['purchase_price'],
                    'tax_percent': x['tax_percent'],
                    'tax_payable': x['tax_payable'],
                    'total_price': x['total_line_price']
                } for x in bill_items_data
            ],
            'summary': {
                'total_without_tax': total_without_tax,
                'total_tax': total_tax,
                'net_price': net_price,
                'rounded_price': rounded_net_price,
                'balance_payable': balance_to_pay
            },
            'balance_denominations': balance_denom_result
        }

        return Response(response_data)
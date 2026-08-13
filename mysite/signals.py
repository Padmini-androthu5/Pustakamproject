from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from books.models import Book, Order, OrderItem, SellerOrder

@receiver(post_save, sender=Book)
def send_book_status_notification(sender, instance, created, **kwargs):
    """
    Sends email to the seller when book status changes.
    """
    subject = ""
    message = ""
    recipient_list = [instance.seller.email]
    
    if created:
        subject = f"Book Uploaded: {instance.title}"
        message = f"Hello {instance.seller.username},\n\nYour book '{instance.title}' has been uploaded successfully. It is currently Pending review. The Admin will set a price shortly."
    
    elif instance.status == 'Priced':
        subject = f"Valid Price Set: {instance.title}"
        message = f"Hello {instance.seller.username},\n\nGreat news! The Admin has set a price of ₹{instance.price} for your book '{instance.title}'.\nPlease log in to your dashboard and 'Approve' it to publish the book."

    elif instance.status == 'Published':
        subject = f"Book Published: {instance.title}"
        message = f"Hello {instance.seller.username},\n\nYour book '{instance.title}' is now LIVE and visible to buyers!"

    elif instance.status == 'Rejected':
        subject = f"Book Rejected: {instance.title}"
        message = f"Hello {instance.seller.username},\n\nUnfortunately, your book '{instance.title}' has been rejected by the admin."
    
    if subject and message:
        send_mail(subject, message, settings.EMAIL_HOST_USER if hasattr(settings, 'EMAIL_HOST_USER') else 'noreply@pustakam.com', recipient_list)

@receiver(post_save, sender=Order)
def send_order_confirmation(sender, instance, created, **kwargs):
    if created:
        # Email to Buyer
        subject_buyer = f"Order Confirmed #{instance.id}"
        message_buyer = f"Hello {instance.user.username},\n\nThank you for your order! Your order #{instance.id} for ₹{instance.total_amount} has been placed successfully."
        send_mail(subject_buyer, message_buyer, 'noreply@pustakam.com', [instance.user.email])

def generate_seller_orders(order):
    """
    Creates SellerOrder objects and sends emails to sellers.
    """
    seller_items = {}
    for item in order.items.all():
        seller = item.book.seller
        if seller not in seller_items:
            seller_items[seller] = []
        seller_items[seller].append(item)
    
    for seller, items in seller_items.items():
        # Calculate total for this seller
        total_amount = sum(item.price * item.quantity for item in items)
        
        # Create SellerOrder
        seller_order = SellerOrder.objects.create(
            order=order,
            seller=seller,
            total_amount=total_amount,
            status='Pending'
        )
        seller_order.items.set(items)
        seller_order.save()

        # Email Seller
        subject = f"You made a sale! Order #{order.id}"
        item_list = "\n".join([f"- {item.book.title} (Qty: {item.quantity})" for item in items])
        message = f"Hello {seller.username},\n\nGood news! You have sold the following books:\n\n{item_list}\n\nTotal Earnings: ₹{total_amount}\n\nPlease prepare them for shipping."
        send_mail(subject, message, 'noreply@pustakam.com', [seller.email])

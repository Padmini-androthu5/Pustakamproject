from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

class Category(models.Model):
    name = models.CharField(max_length=100)
    image = models.ImageField(upload_to='categories/')
    
    class Meta:
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name

class Book(models.Model):
    CONDITION_CHOICES = [
        ('New', 'New Book'),
        ('Reused', 'Reused Book'),
        ('Notes', 'Notes / Written Materials'),
    ]
    
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Priced', 'Priced - Waiting User Approval'),
        ('Published', 'Published'),
        ('Requested', 'Requested for Delivery'),
        ('Sold', 'Sold'),
        ('Rejected', 'Rejected'),
    ]

    title = models.CharField(max_length=200)
    author = models.CharField(max_length=200)
    isbn = models.CharField(max_length=13, blank=True, help_text="13 Digit ISBN")
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default='Reused')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='books')
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='uploaded_books')
    image = models.ImageField(upload_to='books/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    
    # Phase 2 Features
    is_donation = models.BooleanField(default=False, help_text="If True, buyer only pays base service/shipping fee.")
    pickup_available = models.BooleanField(default=False, help_text="Allow local pickup without shipping.")
    
    # Phase 4 Features
    allow_bidding = models.BooleanField(default=False, help_text="Allow buyers to place bids on this book.")
    
    # Phase 5 Features
    is_premium = models.BooleanField(default=False, help_text="Paid promotion to appear at the top of the homepage.")
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title

class BookImage(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='books/gallery/')
    
    def __str__(self):
        return f"Image for {self.book.title}"

class Wishlist(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    books = models.ManyToManyField(Book, related_name='wishlisted_by')

    def __str__(self):
        return f"Wishlist of {self.user.username}"

class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField()
    image = models.ImageField(upload_to='reviews/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.book.title} ({self.rating})"

class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Cart of {self.user.username}"

    @property
    def total_price(self):
        return sum(item.total_price for item in self.items.all())

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.quantity} x {self.book.title}"
    
    @property
    def total_price(self):
        return self.book.price * self.quantity

class Order(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Shipped', 'Shipped'),
        ('Delivered', 'Delivered'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    full_name = models.CharField(max_length=200)
    address = models.TextField()
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.id} by {self.user.username}"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    book = models.ForeignKey(Book, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.book.title} in Order #{self.order.id}"

class CampusHub(models.Model):
    name = models.CharField(max_length=200, unique=True)
    city = models.CharField(max_length=100)
    logo = models.ImageField(upload_to='campuses/', blank=True, null=True)
    
    def __str__(self):
        return f"{self.name} - {self.city}"

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone_number = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True, help_text="Default shipping address")
    avatar = models.ImageField(upload_to='avatars/', default='avatars/default.png')
    campus = models.ForeignKey(CampusHub, on_delete=models.SET_NULL, null=True, blank=True, related_name='students')
    trust_score = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    total_ratings = models.IntegerField(default=0)
    
    def update_trust_score(self):
        ratings = self.user.received_ratings.all()
        if ratings.exists():
            avg = sum([r.score for r in ratings]) / float(ratings.count())
            self.trust_score = round(avg, 2)
            self.total_ratings = ratings.count()
            self.save()

    def __str__(self):
        return f"Profile of {self.user.username}"

class Wallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wallet')
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def __str__(self):
        return f"Wallet of {self.user.username}"

class WalletTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('CREDIT', 'Credit'),
        ('DEBIT', 'Debit'),
    ]
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPES)
    description = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.transaction_type} of {self.amount} for {self.wallet.user.username}"

class BookRequest(models.Model):
    STATUS_CHOICES = [
        ('Pending Shipment', 'Pending Shipment'),
        ('Shipped', 'Shipped'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]
    
    DELIVERY_CHOICES = [
        ('Postal', 'India Post'),
        ('Pickup', 'Local Pickup'),
    ]

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='requests', null=True, blank=True)
    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name='book_requests', null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending Shipment')
    
    # Phase 2 Features
    delivery_method = models.CharField(max_length=10, choices=DELIVERY_CHOICES, default='Postal')
    pickup_pin = models.CharField(max_length=4, blank=True, help_text="4-digit PIN for local pickup verification")
    
    postal_receipt = models.ImageField(upload_to='receipts/', blank=True, null=True)
    tracking_number = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Request for {self.book.title} by {self.requester.username}"

    @property
    def has_dispute(self):
        return hasattr(self, 'dispute')

class UserBadge(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='badges')
    name = models.CharField(max_length=100)
    icon_class = models.CharField(max_length=50, help_text="FontAwesome icon class")
    description = models.CharField(max_length=255)
    earned_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.name} badge for {self.user.username}"

class SellerRating(models.Model):
    book_request = models.OneToOneField('BookRequest', on_delete=models.CASCADE, related_name='rating')
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_ratings')
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_ratings')
    score = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.score} stars to {self.seller.username} by {self.buyer.username}"

class Dispute(models.Model):
    STATUS_CHOICES = [
        ('Open', 'Open - Under Review'),
        ('Resolved - Refunded', 'Resolved - Refunded to Buyer'),
        ('Resolved - Released', 'Resolved - Funds Released to Seller'),
        ('Closed', 'Closed - Invalid Claim'),
    ]

    book_request = models.OneToOneField(BookRequest, on_delete=models.CASCADE, related_name='dispute')
    reason = models.CharField(max_length=100)
    description = models.TextField()
    evidence_image = models.ImageField(upload_to='disputes/', blank=True, null=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='Open')
    created_at = models.DateTimeField(auto_now_add=True)
    admin_notes = models.TextField(blank=True, help_text="Notes from admin after resolution")

    def __str__(self):
        return f"Dispute for {self.book_request.book.title} by {self.book_request.requester.username}"

class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    book_context = models.ForeignKey(Book, on_delete=models.SET_NULL, null=True, blank=True, related_name='related_messages')
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Msg from {self.sender.username} to {self.receiver.username}"

    class Meta:
        ordering = ['created_at']

class BookSwap(models.Model):
    STATUS_CHOICES = [
        ('Proposed', 'Proposed'),
        ('Accepted', 'Accepted'),
        ('Rejected', 'Rejected'),
        ('Completed', 'Completed'),
    ]

    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name='proposed_swaps')
    requested_book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='swap_requests_received')
    offered_book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='swap_requests_sent')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Proposed')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Swap: {self.offered_book.title} for {self.requested_book.title}"

class BookAlertWaitlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='book_waitlists')
    title_query = models.CharField(max_length=200, blank=True)
    author_query = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} waiting for '{self.title_query}' by '{self.author_query}'"

class Bid(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Accepted', 'Accepted'),
        ('Rejected', 'Rejected'),
    ]

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='bids')
    bidder = models.ForeignKey(User, on_delete=models.CASCADE, related_name='placed_bids')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Bid of Rs. {self.amount} for {self.book.title} by {self.bidder.username}"

from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=User)
def create_user_wallet(sender, instance, created, **kwargs):
    if created:
        Wallet.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_wallet(sender, instance, **kwargs):
    try:
        instance.wallet.save()
    except Wallet.DoesNotExist:
        Wallet.objects.create(user=instance)

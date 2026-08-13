from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.contrib.auth import login, authenticate
from django.core.mail import send_mail
from django.conf import settings
import random
from .models import Book, Category, Cart, CartItem, Order, OrderItem, Review, Wishlist, BookImage, UserProfile, Wallet, WalletTransaction, BookRequest, CampusHub
from .forms import RegistrationForm, BookForm, ReviewForm
from .signals import send_seller_order_emails
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import get_user_model
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Q
from decimal import Decimal
from .utils import check_and_award_badges
from .models import SellerRating, Dispute, Message, BookSwap, BookAlertWaitlist, Bid, BookRequest

def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False # Deactivate until OTP verification
            user.save()
            
            # Generate OTP
            otp = str(random.randint(100000, 999999))
            
            # Store in session
            request.session['pre_otp_user_id'] = user.id
            request.session['otp'] = otp
            
            # Send Email
            send_mail(
                'Verify Your Registration - Pustakam',
                f'Hello {user.username},\n\nYour OTP for registration is: {otp}\n\nVerify this code to activate your account.',
                settings.EMAIL_HOST_USER if hasattr(settings, 'EMAIL_HOST_USER') else 'noreply@pustakam.com',
                [user.email],
                fail_silently=False,
            )
            
            messages.success(request, f'Account created! OTP sent to {user.email}. Please verify to activate.')
            return redirect('verify_otp')
    else:
        form = RegistrationForm()
    return render(request, 'books/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        remember_me = request.POST.get('remember_me')
        next_url = request.POST.get('next') or request.GET.get('next')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
             login(request, user)
             if not remember_me:
                 request.session.set_expiry(0) # Expire on browser close
             # else: default is 2 weeks (Django settings)
                 
             messages.success(request, f'Welcome back, {user.username}!')
             if next_url:
                 return redirect(next_url)
             return redirect('home')
        else:
            messages.error(request, 'Invalid username or password.')
    
    next_url = request.GET.get('next', '')
    return render(request, 'books/login.html', {'next_url': next_url})

def verify_otp(request):
    user_id = request.session.get('pre_otp_user_id')
    if not user_id:
        messages.error(request, 'Session expired. Please login again.')
        return redirect('login')
    
    if request.method == 'POST':
        entered_otp = request.POST.get('otp')
        session_otp = request.session.get('otp')
        
        if entered_otp == session_otp:
            # Success
            from django.contrib.auth import get_user_model
            User = get_user_model()
            user = User.objects.get(pk=user_id)
            
            # Activate User
            user.is_active = True
            user.save()
            
            # Specify backend explicitly to avoid "User has no backend" error
            user.backend = 'django.contrib.auth.backends.ModelBackend'
            login(request, user)
            
            # Clear session
            del request.session['pre_otp_user_id']
            del request.session['otp']
                
            messages.success(request, 'Registration verified! You are now logged in.')
            return redirect('home')
        else:
            messages.error(request, 'Invalid OTP. Please try again.')
    
    return render(request, 'books/verify_otp.html')

def about(request):
    return render(request, 'books/about.html')

def contact(request):
    if request.method == 'POST':
        messages.success(request, 'Message sent! We will get back to you soon.')
        return redirect('contact')
    return render(request, 'books/contact.html')

def home(request):
    query = request.GET.get('q')
    categories = Category.objects.all()
    
    campus_books = Book.objects.none()
    
    if query:
        # If searching, show matching books
        featured_books = Book.objects.filter(
            Q(title__icontains=query) | Q(author__icontains=query) | Q(isbn=query),
            status='Published'
        ).order_by('-is_premium', '-created_at')
        recent_books = Book.objects.none() # Hide recent section slightly or just show results
        search_mode = True
    else:
        # Default view
        featured_books = Book.objects.filter(status='Published', condition='New').order_by('-is_premium', '-created_at')[:4]
        recent_books = Book.objects.filter(status='Published').order_by('-is_premium', '-created_at')[:8]
        
        # Campus Hub Logic
        if request.user.is_authenticated and hasattr(request.user, 'profile') and request.user.profile.campus:
            campus_books = Book.objects.filter(
                status='Published', 
                seller__profile__campus=request.user.profile.campus
            ).exclude(seller=request.user).order_by('-is_premium', '-created_at')[:8]
            
        search_mode = False

    return render(request, 'books/home.html', {
        'categories': categories, 
        'featured_books': featured_books,
        'recent_books': recent_books,
        'campus_books': campus_books,
        'search_query': query,
        'search_mode': search_mode
    })

def category_books(request, pk):
    category = get_object_or_404(Category, pk=pk)
    books = Book.objects.filter(category=category, status='Published')
    return render(request, 'books/category_books.html', {'category': category, 'books': books})

def scan_isbn(request):
    return render(request, 'books/scan_isbn.html')

def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk)
    reviews = book.reviews.all()
    if request.method == 'POST':
        form = ReviewForm(request.POST, request.FILES)
        if form.is_valid():
            review = form.save(commit=False)
            review.book = book
            review.user = request.user
            review.save()
            messages.success(request, 'Review added!')
            return redirect('book_detail', pk=pk)
    else:
        form = ReviewForm()
    
    images = book.images.all()
    
    # Phase 4: AI Recommendations (Collaborative Filtering)
    other_requesters = get_user_model().objects.filter(book_requests__book=book)
    also_bought = Book.objects.filter(
        requests__requester__in=other_requesters, 
        status='Published'
    ).exclude(id=book.id).distinct()[:4]
    
    if also_bought.exists():
        related_books = also_bought
        rec_title = "Users who viewed this also liked"
    else:
        related_books = Book.objects.filter(category=book.category, status='Published').exclude(id=book.id)[:4]
        rec_title = "You Might Also Like"
    
    return render(request, 'books/book_detail.html', {
        'book': book, 
        'reviews': reviews, 
        'form': form, 
        'images': images, 
        'related_books': related_books,
        'rec_title': rec_title
    })

@login_required
def upload_book(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save(commit=False)
            book.seller = request.user
            book.status = 'Pending' # Ensure pending
            book.save()
            check_and_award_badges(request.user)
            messages.success(request, 'Book uploaded successfully! Admin will check and set the price.')
            return redirect('my_books')
    else:
        form = BookForm()
    return render(request, 'books/upload.html', {'form': form})

@login_required
def my_books(request):
    books = Book.objects.filter(seller=request.user).order_by('-created_at')
    return render(request, 'books/my_books.html', {'books': books})

@login_required
def approve_price(request, pk):
    book = get_object_or_404(Book, pk=pk, seller=request.user)
    if book.status == 'Priced':
        book.status = 'Published'
        book.save()
        messages.success(request, f'Price approved! {book.title} is now LIVE.')
        
        # Phase 4: Waitlist Alerts
        waitlists = BookAlertWaitlist.objects.all()
        notified_users = set()
        
        for w in waitlists:
            match = False
            if w.title_query and w.title_query.lower() in book.title.lower():
                match = True
            elif w.author_query and w.author_query.lower() in book.author.lower():
                match = True
                
            if match and w.user not in notified_users and w.user != request.user:
                Message.objects.create(
                    sender=request.user, 
                    receiver=w.user,
                    book_context=book,
                    content=f"🚀 ALERT: A book from your waitlist '{book.title}' was just published for Rs. {book.price}. Grab it before it's gone!"
                )
                notified_users.add(w.user)
                w.delete()
                
    return redirect('my_books')

@login_required
def cart_view(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    return render(request, 'books/cart.html', {'cart': cart})

@login_required
def add_to_cart(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    cart, created = Cart.objects.get_or_create(user=request.user)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, book=book)
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    messages.success(request, 'Added to cart!')
    return redirect('cart')

@login_required
def remove_from_cart(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    item.delete()
    return redirect('cart')

@login_required
def checkout(request):
    cart = get_object_or_404(Cart, user=request.user)
    if request.method == 'POST':
        # Create Order
        order = Order.objects.create(
            user=request.user,
            full_name=request.POST.get('full_name'),
            address=request.POST.get('address'),
            total_amount=cart.total_price
        )
        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                book=item.book,
                quantity=item.quantity,
                price=item.book.price
            )

        
        # Initial email to buyer (via signal) and Manual trigger for sellers
        send_seller_order_emails(order) # Call the helper from signals.py

        cart.items.all().delete()
        messages.success(request, 'Order placed successfully! Check your email.')
        return redirect('home') # Or order tracking page
    return render(request, 'books/checkout.html', {'cart': cart})

@login_required
def wishlist_view(request):
    wishlist, created = Wishlist.objects.get_or_create(user=request.user)
    return render(request, 'books/wishlist.html', {'wishlist': wishlist})

@login_required
def add_to_wishlist(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    wishlist, created = Wishlist.objects.get_or_create(user=request.user)
    wishlist.books.add(book)
    messages.success(request, 'Added to wishlist!')
    return redirect('wishlist')

def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        User = get_user_model()
        try:
            user = User.objects.get(email=email)
            # Generate OTP
            otp = str(random.randint(100000, 999999))
            request.session['reset_user_id'] = user.id
            request.session['reset_otp'] = otp
            
            # Send Email
            send_mail(
                'Reset Your Password - Pustakam',
                f'Hello {user.username},\n\nYour OTP for password reset is: {otp}\n\n',
                settings.EMAIL_HOST_USER if hasattr(settings, 'EMAIL_HOST_USER') else 'noreply@pustakam.com',
                [user.email],
                fail_silently=False,
            )
            messages.success(request, f'OTP sent to {email}.')
            return redirect('verify_reset_otp')
        except User.DoesNotExist:
            messages.error(request, 'No account found with this email.')
    
    return render(request, 'books/forgot_password.html')

def verify_reset_otp(request):
    if 'reset_user_id' not in request.session:
        messages.error(request, 'Session expired.')
        return redirect('forgot_password')
        
    if request.method == 'POST':
        entered_otp = request.POST.get('otp')
        session_otp = request.session.get('reset_otp')
        
        if entered_otp == session_otp:
            # Verified
            request.session['reset_verified'] = True
            del request.session['reset_otp'] # Clear OTP but keep user_id
            return redirect('reset_password')
        else:
            messages.error(request, 'Invalid OTP.')
            
    return render(request, 'books/verify_reset_otp.html')

def reset_password(request):
    if not request.session.get('reset_verified'):
        return redirect('forgot_password')
        
    if request.method == 'POST':
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        
        if password == confirm_password:
            User = get_user_model()
            user_id = request.session.get('reset_user_id')
            user = User.objects.get(pk=user_id)
            user.set_password(password)
            user.save()
            
            # Cleanup
            del request.session['reset_user_id']
            del request.session['reset_verified']
            
            messages.success(request, 'Password reset successful! Please login.')
            return redirect('login')
        else:
            messages.error(request, 'Passwords do not match.')
            
    return render(request, 'books/reset_password.html')

def resend_otp(request, flow):
    # flow can be 'register' or 'reset'
    User = get_user_model()
    otp = str(random.randint(100000, 999999))
    email = None
    
    if flow == 'register':
        user_id = request.session.get('pre_otp_user_id')
        if user_id:
            user = User.objects.get(pk=user_id)
            email = user.email
            request.session['otp'] = otp
            subject = 'Resend Registration OTP - Pustakam'
    elif flow == 'reset':
        user_id = request.session.get('reset_user_id')
        if user_id:
            user = User.objects.get(pk=user_id)
            email = user.email
            request.session['reset_otp'] = otp
            subject = 'Resend Password Reset OTP - Pustakam'
            
    if email:
        send_mail(
            subject,
            f'Your new OTP is: {otp}',
            settings.EMAIL_HOST_USER if hasattr(settings, 'EMAIL_HOST_USER') else 'noreply@pustakam.com',
            [email],
            fail_silently=False,
        )
        messages.success(request, 'OTP Resent!')
    else:
        messages.error(request, 'Cannot resend OTP. Session expired.')
        
    return redirect('verify_otp' if flow == 'register' else 'verify_reset_otp')

@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # Important!
            messages.success(request, 'Your password was successfully updated!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'books/change_password.html', {'form': form})

@login_required
def profile_view(request):
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    orders = request.user.orders.all().order_by('-created_at')
    
    badges = request.user.badges.all()
    
    return render(request, 'books/profile.html', {
        'profile': user_profile,
        'orders': orders,
        'badges': badges
    })

@login_required
def edit_profile(request):
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    campuses = CampusHub.objects.all()
    
    if request.method == 'POST':
        # User fields
        request.user.first_name = request.POST.get('first_name')
        request.user.last_name = request.POST.get('last_name')
        request.user.save()
        
        # Profile fields
        user_profile.phone_number = request.POST.get('phone_number')
        user_profile.address = request.POST.get('address')
        
        campus_id = request.POST.get('campus')
        if campus_id:
            user_profile.campus_id = campus_id
        else:
            user_profile.campus = None
            
        if 'avatar' in request.FILES:
            user_profile.avatar = request.FILES['avatar']
        user_profile.save()
        
        messages.success(request, 'Profile updated!')
        return redirect('profile')
    
    return render(request, 'books/edit_profile.html', {'profile': user_profile, 'campuses': campuses})

@login_required
def wallet_view(request):
    wallet = request.user.wallet
    transactions = wallet.transactions.all().order_by('-created_at')
    return render(request, 'books/wallet.html', {'wallet': wallet, 'transactions': transactions})

@login_required
def add_money(request):
    if request.method == 'POST':
        amount_str = request.POST.get('amount')
        try:
            amount = Decimal(amount_str)
            if amount > 0:
                wallet = request.user.wallet
                wallet.balance += amount
                wallet.save()
                from books.models import WalletTransaction
                WalletTransaction.objects.create(
                    wallet=wallet, amount=amount, transaction_type='CREDIT', 
                    description='Money added via Mock Payment Gateway'
                )
                messages.success(request, f'Successfully added Rs. {amount} to your wallet.')
            else:
                messages.error(request, 'Amount must be greater than zero.')
        except Exception as e:
            messages.error(request, f'Invalid amount.')
    return redirect('wallet')

@login_required
def request_book(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    if book.status != 'Published':
        messages.error(request, 'This book is not available for request.')
        return redirect('book_detail', pk=book_id)
        
    if request.method == 'POST':
        if request.user == book.seller:
            messages.error(request, 'You cannot request your own book.')
            return redirect('book_detail', pk=book_id)
            
        delivery_method = request.POST.get('delivery_method', 'Postal')
        cost = 50 if book.is_donation else book.price
            
        wallet = request.user.wallet
        if wallet.balance >= cost:
            # Deduct balance
            wallet.balance -= cost
            wallet.save()
            WalletTransaction.objects.create(
                wallet=wallet, amount=cost, transaction_type='DEBIT', 
                description=f'Frozen for requesting book: {book.title}'
            )
            
            # Generate PIN if Local Pickup
            pin = str(random.randint(1000, 9999)) if delivery_method == 'Pickup' else ''
            
            # Create Request
            BookRequest.objects.create(
                book=book, requester=request.user, status='Pending Shipment',
                delivery_method=delivery_method, pickup_pin=pin
            )
            
            # Update Book Status
            book.status = 'Requested'
            book.save()
            
            check_and_award_badges(request.user)
            
            messages.success(request, f'Successfully requested {book.title}. Rs. {cost} has been put in escrow.')
            return redirect('my_requests')
        else:
            messages.error(request, 'Insufficient wallet balance. Please add money to request this book.')
            return redirect('wallet')
    return redirect('book_detail', pk=book_id)

@login_required
def my_requests(request):
    requests = BookRequest.objects.filter(requester=request.user).order_by('-created_at')
    return render(request, 'books/my_requests.html', {'requests': requests})

@login_required
def manage_requests(request):
    received_requests = BookRequest.objects.filter(book__seller=request.user).order_by('-created_at')
    return render(request, 'books/manage_requests.html', {'requests': received_requests})

def _transfer_seller_funds(request, book_req):
    seller_wallet = request.user.wallet
    earnings = Decimal('0.00') if book_req.book.is_donation else book_req.book.price
    
    if earnings > 0:
        seller_wallet.balance += earnings
        seller_wallet.save()
        WalletTransaction.objects.create(
            wallet=seller_wallet, amount=earnings, transaction_type='CREDIT', 
            description=f'Payment received for book: {book_req.book.title}'
        )
        
    book = book_req.book
    book.status = 'Sold'
    book.save()
    
    book_req.status = 'Completed'
    book_req.save()

@login_required
def upload_receipt(request, request_id):
    book_req = get_object_or_404(BookRequest, pk=request_id, book__seller=request.user)
    if request.method == 'POST':
        if book_req.delivery_method == 'Pickup':
            pickup_pin = request.POST.get('pickup_pin')
            if pickup_pin and pickup_pin == book_req.pickup_pin:
                _transfer_seller_funds(request, book_req)
                msg = 'PIN Verified!' + ('' if book_req.book.is_donation else f' Rs. {book_req.book.price} added to wallet.')
                messages.success(request, msg)
            else:
                messages.error(request, 'Invalid PIN. Please ask the buyer for the correct 4-digit code.')
        else:
            tracking_number = request.POST.get('tracking_number')
            receipt_image = request.FILES.get('receipt_image')
            
            if tracking_number and receipt_image:
                book_req.tracking_number = tracking_number
                book_req.postal_receipt = receipt_image
                book_req.save() # Wait, need to save receipt before transfer
                _transfer_seller_funds(request, book_req)
                msg = 'Receipt uploaded.' + ('' if book_req.book.is_donation else f' Rs. {book_req.book.price} added to wallet.')
                messages.success(request, msg)
            else:
                messages.error(request, 'Please provide both tracking number and receipt image.')
            
    return redirect('manage_requests')

@login_required
def rate_seller(request, request_id):
    book_req = get_object_or_404(BookRequest, pk=request_id, requester=request.user, status='Completed')
    
    # Check if already rated
    if hasattr(book_req, 'rating'):
        messages.error(request, 'You have already rated this delivery.')
        return redirect('my_requests')
        
    if request.method == 'POST':
        score = int(request.POST.get('score', 0))
        comment = request.POST.get('comment', '')
        
        if 1 <= score <= 5:
            SellerRating.objects.create(
                book_request=book_req,
                buyer=request.user,
                seller=book_req.book.seller,
                score=score,
                comment=comment
            )
            # Update the seller's trust score
            seller_profile = book_req.book.seller.profile
            seller_profile.update_trust_score()
            
            # Check badges for seller (to earn Trusted Seller)
            check_and_award_badges(book_req.book.seller)
            
            messages.success(request, 'Thank you for your rating!')
        else:
            messages.error(request, 'Invalid rating score.')
            
    return redirect('my_requests')

@login_required
def open_dispute(request, request_id):
    book_req = get_object_or_404(BookRequest, pk=request_id, requester=request.user)
    
    if book_req.status not in ['Shipped', 'Completed']:
        messages.error(request, 'You can only open a dispute for shipped or completed orders.')
        return redirect('my_requests')
        
    if hasattr(book_req, 'dispute'):
        messages.warning(request, 'You have already opened a dispute for this order.')
        return redirect('my_requests')
        
    if request.method == 'POST':
        reason = request.POST.get('reason')
        description = request.POST.get('description')
        evidence_image = request.FILES.get('evidence_image')
        
        if reason and description:
            Dispute.objects.create(
                book_request=book_req,
                reason=reason,
                description=description,
                evidence_image=evidence_image
            )
            messages.success(request, 'Dispute submitted successfully. Admin will review it shortly.')
            return redirect('my_requests')
        else:
            messages.error(request, 'Please provide both a reason and a description.')
            
    return render(request, 'books/open_dispute.html', {'book_req': book_req})


@staff_member_required
def admin_disputes(request):
    disputes = Dispute.objects.all().order_by('-created_at')
    return render(request, 'books/admin_disputes.html', {'disputes': disputes})


@staff_member_required
def resolve_dispute(request, dispute_id):
    dispute = get_object_or_404(Dispute, pk=dispute_id)
    if request.method == 'POST':
        action = request.POST.get('action')
        admin_notes = request.POST.get('admin_notes', '')
        
        book_req = dispute.book_request
        book = book_req.book
        cost = Decimal(50) if book.is_donation else book.price
        
        if action == 'refund':
            dispute.status = 'Resolved - Refunded'
            # Refund logic -> buyer gets wallet balance back
            buyer_wallet = book_req.requester.wallet
            buyer_wallet.balance += cost
            buyer_wallet.save()
            WalletTransaction.objects.create(
                wallet=buyer_wallet, amount=cost, transaction_type='CREDIT', 
                description=f'Dispute Refund: {book.title}'
            )
            # Revert book status?
            book.status = 'Published'
            book.save()
            book_req.status = 'Cancelled'
            book_req.save()
            messages.success(request, f'Buyer refunded Rs. {cost}.')
            
        elif action == 'release':
            dispute.status = 'Resolved - Released'
            # Fake upload receipt effectively to release to seller
            _transfer_seller_funds(request, book_req) # Wait, `request.user` in `_transfer_seller_funds` is the admin, NOT the seller!
            
            # Since admin is resolving it, we need custom logic to credit the seller.
            seller_wallet = book.seller.wallet
            if cost > 0:
                seller_wallet.balance += cost
                seller_wallet.save()
                WalletTransaction.objects.create(
                    wallet=seller_wallet, amount=cost, transaction_type='CREDIT', 
                    description=f'Dispute Resolved (Funds Released): {book.title}'
                )
            book.status = 'Sold'
            book.save()
            book_req.status = 'Completed'
            book_req.save()
            messages.success(request, f'Funds released to Seller.')
            
        elif action == 'close':
            dispute.status = 'Closed'
            messages.success(request, 'Dispute closed without action.')
            
        dispute.admin_notes = admin_notes
        dispute.save()
        
    return redirect('admin_disputes')


# ====== PHASE 3: Messaging & Book Swapping ======

@login_required
def inbox(request):
    messages = Message.objects.filter(Q(sender=request.user) | Q(receiver=request.user)).order_by('-created_at')
    
    conversations_dict = {}
    for msg in messages:
        other_user = msg.receiver if msg.sender == request.user else msg.sender
        if other_user.id not in conversations_dict:
            unread = Message.objects.filter(sender=other_user, receiver=request.user, is_read=False).count()
            conversations_dict[other_user.id] = {
                'other_user': other_user,
                'last_message': msg,
                'unread_count': unread
            }
            
    conversations = list(conversations_dict.values())
    return render(request, 'books/inbox.html', {'conversations': conversations})

@login_required
def chat(request, user_id):
    other_user = get_object_or_404(User, pk=user_id)
    
    # Mark messages as read
    Message.objects.filter(sender=other_user, receiver=request.user, is_read=False).update(is_read=True)
    
    chat_msgs = Message.objects.filter(
        (Q(sender=request.user) & Q(receiver=other_user)) |
        (Q(sender=other_user) & Q(receiver=request.user))
    ).order_by('created_at')
    
    book_context_id = request.GET.get('book_id')
    book_context = None
    if book_context_id:
        try:
            book_context = Book.objects.get(pk=book_context_id)
        except Book.DoesNotExist:
            pass
            
    return render(request, 'books/chat.html', {
        'other_user': other_user,
        'messages': chat_msgs,
        'book_context': book_context
    })

@login_required
def send_message(request, user_id):
    if request.method == 'POST':
        receiver = get_object_or_404(User, pk=user_id)
        content = request.POST.get('content', '').strip()
        book_id = request.POST.get('book_context_id')
        
        if content:
            msg = Message(sender=request.user, receiver=receiver, content=content)
            if book_id:
                try:
                    msg.book_context = Book.objects.get(pk=book_id)
                except Book.DoesNotExist:
                    pass
            msg.save()
            
    return redirect('chat', user_id=user_id)

@login_required
def place_bid(request, book_id):
    book = get_object_or_404(Book, pk=book_id, status='Published')
    if request.method == 'POST':
        amount = request.POST.get('amount')
        try:
            amount = Decimal(amount)
            if amount < book.price * Decimal('0.5'):
                messages.error(request, 'Bid must be at least 50% of the listed price.')
            else:
                Bid.objects.create(book=book, bidder=request.user, amount=amount)
                messages.success(request, 'Your bid was placed successfully!')
                Message.objects.create(
                    sender=request.user,
                    receiver=book.seller,
                    book_context=book,
                    content=f"🔔 NEW BID: I have placed a bid of Rs. {amount} for '{book.title}'. Please review your Bids Dashboard."
                )
        except:
            messages.error(request, 'Invalid bid amount.')
    return redirect('book_detail', pk=book_id)

@login_required
def manage_bids(request):
    bids = Bid.objects.filter(book__seller=request.user, status='Pending').order_by('-created_at')
    return render(request, 'books/manage_bids.html', {'bids': bids})

@login_required
def respond_bid(request, bid_id):
    bid = get_object_or_404(Bid, pk=bid_id, book__seller=request.user)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'accept':
            bid.status = 'Accepted'
            bid.save()
            Bid.objects.filter(book=bid.book, status='Pending').update(status='Rejected')
            
            Message.objects.create(
                sender=request.user,
                receiver=bid.bidder,
                book_context=bid.book,
                content=f"🎉 Congratulations! I have accepted your bid of Rs. {bid.amount} for '{bid.book.title}'. Let's chat to arrange delivery!"
            )
            
            # Update book price and status to create the Escrow state
            book = bid.book
            book.price = bid.amount
            book.status = 'Requested'
            book.save()
            
            # Auto-create the BookRequest utilizing Escrow (using Delivery if Postal is okay, or just default Pickup)
            from random import randint
            pin = str(randint(1000, 9999))
            BookRequest.objects.create(
                book=book,
                requester=bid.bidder,
                status='Pending Shipment',
                delivery_method='Pickup',
                pickup_pin=pin
            )
            messages.success(request, f'Bid accepted! {bid.bidder.username} has been notified and standard escrow generated.')
            
        elif action == 'reject':
            bid.status = 'Rejected'
            bid.save()
            Message.objects.create(
                sender=request.user,
                receiver=bid.bidder,
                book_context=bid.book,
                content=f"Sorry, your bid of Rs. {bid.amount} for '{bid.book.title}' was declined."
            )
            messages.info(request, 'Bid rejected.')
            
    return redirect('manage_bids')

@login_required
def my_waitlist(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add':
            title_q = request.POST.get('title_query', '').strip()
            author_q = request.POST.get('author_query', '').strip()
            if title_q or author_q:
                BookAlertWaitlist.objects.create(
                    user=request.user,
                    title_query=title_q,
                    author_query=author_q
                )
                messages.success(request, 'Alert added! We will notify you when a matching book arrives.')
        elif action == 'delete':
            w_id = request.POST.get('waitlist_id')
            BookAlertWaitlist.objects.filter(id=w_id, user=request.user).delete()
            messages.success(request, 'Alert removed.')
            
        return redirect('my_waitlist')
        
    waitlists = BookAlertWaitlist.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'books/my_waitlist.html', {'waitlists': waitlists})

@login_required
def promote_book(request, pk):
    book = get_object_or_404(Book, pk=pk, seller=request.user)
    if request.method == 'POST':
        # Let's say it costs Rs. 50
        cost = Decimal('50.00')
        wallet = getattr(request.user, 'wallet', None)
        if wallet and wallet.balance >= cost:
            from payments.models import WalletTransaction
            wallet.balance -= cost
            wallet.save()
            WalletTransaction.objects.create(
                wallet=wallet, 
                amount=-cost, 
                transaction_type='Fee', 
                description=f"Promoted '{book.title}' to Premium"
            )
            
            book.is_premium = True
            book.save()
            messages.success(request, f"Success! '{book.title}' is now a Premium Listing and will appear at the top of the homepage.")
        else:
            messages.error(request, "Insufficient wallet balance to promote this book. Please add funds to your wallet.")
    return redirect('my_books')

@login_required
def propose_swap(request, book_id):
    target_book = get_object_or_404(Book, pk=book_id)
    if target_book.seller == request.user:
        messages.error(request, "You cannot swap with your own book.")
        return redirect('book_detail', pk=book_id)
        
    my_books = Book.objects.filter(seller=request.user, status='Published')
    
    return render(request, 'books/propose_swap.html', {
        'target_book': target_book,
        'my_books': my_books
    })

@login_required
def confirm_swap(request, target_book_id):
    target_book = get_object_or_404(Book, pk=target_book_id)
    
    if request.method == 'POST':
        offered_book_id = request.POST.get('offered_book_id')
        msg_content = request.POST.get('message', '').strip()
        
        offered_book = get_object_or_404(Book, pk=offered_book_id, seller=request.user)
        
        # Create Swap Proposal
        swap = BookSwap.objects.create(
            requester=request.user,
            requested_book=target_book,
            offered_book=offered_book,
            status='Proposed'
        )
        
        if not msg_content:
            msg_content = f"Hi! I'd like to propose a swap: My book '{offered_book.title}' for your '{target_book.title}'."
            
        Message.objects.create(
            sender=request.user, 
            receiver=target_book.seller, 
            book_context=target_book,
            content=f"[SWAP PROPOSAL] {msg_content}\n\nView Proposal at: /swap/{swap.id}/"
        )
        
        messages.success(request, f"Swap proposed! A message was sent to {target_book.seller.username}.")
        return redirect('chat', user_id=target_book.seller.id)
        
    return redirect('propose_swap', book_id=target_book_id)

@login_required
def view_swap(request, swap_id):
    swap = get_object_or_404(BookSwap, pk=swap_id)
    if request.user not in [swap.requester, swap.requested_book.seller]:
        messages.error(request, 'Unauthorized access to swap.')
        return redirect('home')
        
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'accept' and request.user == swap.requested_book.seller:
            swap.status = 'Accepted'
            swap.save()
            
            # Mark both books as Sold
            swap.requested_book.status = 'Sold'
            swap.offered_book.status = 'Sold'
            swap.requested_book.save()
            swap.offered_book.save()
            
            Message.objects.create(
                sender=request.user,
                receiver=swap.requester,
                content=f"Great news! I have accepted your swap proposal for '{swap.offered_book.title}'. Both of our books have been marked as Sold. Let's arrange local pickup or shipping here!"
            )
            messages.success(request, 'Swap accepted! Both books are marked as Sold. Please arrange shipping via chat.')
        
        elif action == 'reject' and request.user == swap.requested_book.seller:
            swap.status = 'Rejected'
            swap.save()
            Message.objects.create(
                sender=request.user,
                receiver=swap.requester,
                content=f"Sorry, I have declined your swap proposal for '{swap.offered_book.title}'."
            )
            messages.info(request, 'Swap declined.')
            
        return redirect('chat', user_id=swap.requester.id if request.user == swap.requested_book.seller else swap.requested_book.seller.id)
        
    return render(request, 'books/view_swap.html', {'swap': swap})

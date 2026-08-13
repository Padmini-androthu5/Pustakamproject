from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),
    path('logout/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    
    path('book/<int:pk>/', views.book_detail, name='book_detail'),
    path('category/<int:pk>/', views.category_books, name='category_books'),
    path('scan/', views.scan_isbn, name='scan_isbn'),
    
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:book_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    
    path('checkout/', views.checkout, name='checkout'),
    
    path('upload/', views.upload_book, name='upload_book'),
    path('my-books/', views.my_books, name='my_books'),
    path('approve-price/<int:pk>/', views.approve_price, name='approve_price'),
    
    path('wishlist/', views.wishlist_view, name='wishlist'),
    path('wishlist/add/<int:book_id>/', views.add_to_wishlist, name='add_to_wishlist'),
    
    # Auth & Profile
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('verify-reset-otp/', views.verify_reset_otp, name='verify_reset_otp'),
    path('reset-password/', views.reset_password, name='reset_password'),
    path('resend-otp/<str:flow>/', views.resend_otp, name='resend_otp'),
    path('change-password/', views.change_password, name='change_password'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    
    # Wallet & Delivery System
    path('wallet/', views.wallet_view, name='wallet'),
    path('wallet/add/', views.add_money, name='add_money'),
    path('request/<int:book_id>/', views.request_book, name='request_book'),
    path('my-requests/', views.my_requests, name='my_requests'),
    path('manage-requests/', views.manage_requests, name='manage_requests'),
    path('upload-receipt/<int:request_id>/', views.upload_receipt, name='upload_receipt'),
    path('rate-seller/<int:request_id>/', views.rate_seller, name='rate_seller'),
    path('open-dispute/<int:request_id>/', views.open_dispute, name='open_dispute'),
    path('admin-disputes/', views.admin_disputes, name='admin_disputes'),
    path('resolve-dispute/<int:dispute_id>/', views.resolve_dispute, name='resolve_dispute'),
    
    # Phase 3
    path('inbox/', views.inbox, name='inbox'),
    path('chat/<int:user_id>/', views.chat, name='chat'),
    path('chat/<int:user_id>/send/', views.send_message, name='send_message'),
    path('swap/propose/<int:book_id>/', views.propose_swap, name='propose_swap'),
    path('swap/confirm/<int:target_book_id>/', views.confirm_swap, name='confirm_swap'),
    path('swap/<int:swap_id>/', views.view_swap, name='view_swap'),
    
    # Phase 4
    path('my-waitlist/', views.my_waitlist, name='my_waitlist'),
    path('book/<int:book_id>/bid/', views.place_bid, name='place_bid'),
    path('manage-bids/', views.manage_bids, name='manage_bids'),
    path('respond-bid/<int:bid_id>/', views.respond_bid, name='respond_bid'),
    
    # Phase 5
    path('promote/<int:pk>/', views.promote_book, name='promote_book'),
]

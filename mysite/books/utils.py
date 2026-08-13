from .models import UserBadge, BookRequest, Book, Order

def check_and_award_badges(user):
    """
    Evaluates a user's activity and awards badges if thresholds are met.
    Called asynchronously or post-action.
    """
    # 1. "First Upload" Badge
    if user.uploaded_books.count() >= 1 and not user.badges.filter(name="First Upload").exists():
        UserBadge.objects.create(
            user=user,
            name="First Upload",
            icon_class="fas fa-upload",
            description="Uploaded your first book to the platform."
        )

    # 2. "Eco-Warrior" Badge (5 uploads)
    if user.uploaded_books.count() >= 5 and not user.badges.filter(name="Eco-Warrior").exists():
        UserBadge.objects.create(
            user=user,
            name="Eco-Warrior",
            icon_class="fas fa-leaf",
            description="Uploaded 5 reusable books!"
        )

    # 3. "First Request" Badge
    if user.book_requests.count() >= 1 and not user.badges.filter(name="Early Adopter").exists():
        UserBadge.objects.create(
            user=user,
            name="Early Adopter",
            icon_class="fas fa-hand-holding-heart",
            description="Requested your first book."
        )

    # 4. "Trusted Seller" Badge
    if hasattr(user, 'profile') and user.profile.trust_score >= 4.5 and user.profile.total_ratings >= 3:
         if not user.badges.filter(name="Trusted Seller").exists():
            UserBadge.objects.create(
                user=user,
                name="Trusted Seller",
                icon_class="fas fa-medal",
                description="Maintained a 4.5+ star rating over 3+ deliveries."
            )

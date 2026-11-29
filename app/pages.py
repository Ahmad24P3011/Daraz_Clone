"""
pages.py — Simple information pages linked from the footer
(About, Help, Policies, Contact). Blueprint "pages":

    /pages/<slug>      e.g. /pages/about, /pages/privacy-policy

All page text lives in the PAGES dictionary below, so adding or editing a
page never needs a new route or template. Unknown slugs return the 404 page.
The text describes how this demo shop actually works (Cash on Delivery only,
which orders can be cancelled, and so on).
"""

from flask import Blueprint, abort, render_template

pages_bp = Blueprint("pages", __name__)

# slug -> {"title": ..., "intro": ..., "sections": [(heading, [paragraph, ...]), ...]}
PAGES = {
    # ---------- About ----------
    "about": {
        "title": "About Us",
        "intro": "Daraz Clone is an educational online shop built as a university "
                 "Software Quality Engineering project. It is not affiliated with Daraz.",
        "sections": [
            ("What you can do here", [
                "Browse and search products, save favourites to your wishlist, add items to "
                "your cart and place orders paid with Cash on Delivery.",
                "Track your orders, cancel them while they are still Pending or Processing, "
                "and review products you have bought.",
            ]),
            ("How it is built", [
                "Python and Flask on the server, MySQL for data, and hand-written HTML, CSS "
                "and a little vanilla JavaScript in the browser.",
            ]),
        ],
    },
    "careers": {
        "title": "Careers",
        "intro": "Thanks for your interest in working with us!",
        "sections": [
            ("Open positions", [
                "Daraz Clone is a student project, so there are no open positions right now.",
                "If you would like to give feedback on the shop, please use the "
                "Customer Support page.",
            ]),
        ],
    },
    "blog": {
        "title": "Blog",
        "intro": "News and shopping tips from the Daraz Clone team.",
        "sections": [
            ("Big Winter Sale is on", [
                "Look for the orange discount badges on product cards: discounted prices are "
                "already applied, and the original price is shown crossed out.",
            ]),
            ("Save more with coupons", [
                "Have a coupon code? Enter it in the order summary on the checkout page. The "
                "discount is shown before you place your order.",
            ]),
        ],
    },
    "sell-with-us": {
        "title": "Sell With Us",
        "intro": "Daraz Clone is a single-store demo: all products are added by the shop admin.",
        "sections": [
            ("Becoming a seller", [
                "There is no seller marketplace in this project, so third-party sellers can't "
                "list products. Admins manage the catalogue from the Admin dashboard.",
            ]),
        ],
    },

    # ---------- Help ----------
    "help-center": {
        "title": "Help Center",
        "intro": "Answers to the most common questions.",
        "sections": [
            ("Do I need an account?", [
                "You can browse and search without one. To use the cart, wishlist, checkout "
                "and reviews, create a free account from Sign Up.",
            ]),
            ("How do I pay?", [
                "Cash on Delivery is the only payment method. You pay the courier when your "
                "order arrives.",
            ]),
            ("Can I change or cancel an order?", [
                "You can cancel an order from My Orders while its status is Pending or "
                "Processing. Once it is Shipped it can no longer be cancelled.",
            ]),
            ("Why can't I review a product?", [
                "Only customers who bought a product (in an order that wasn't cancelled) can "
                "review it, and each customer can review a product once.",
            ]),
        ],
    },
    "how-to-buy": {
        "title": "How to Buy",
        "intro": "Ordering takes just a few steps.",
        "sections": [
            ("Step by step", [
                "1. Sign up or log in.",
                "2. Find a product with the search bar or the category strip, then open it.",
                "3. Choose a quantity and click Add to Cart.",
                "4. Open your cart (the cart icon in the top bar) and click Proceed to Checkout.",
                "5. Enter your delivery address, apply a coupon if you have one, and click "
                "Place Order.",
                "6. Pay in cash when your order is delivered.",
            ]),
        ],
    },
    "returns-and-refunds": {
        "title": "Returns & Refunds",
        "intro": "How cancellations and returns work at Daraz Clone.",
        "sections": [
            ("Cancelling before delivery", [
                "Pending and Processing orders can be cancelled from My Orders at any time. "
                "Because you pay on delivery, nothing has been charged, so no refund is needed.",
            ]),
            ("After delivery", [
                "This demo shop has no online returns process. If there is a problem with a "
                "delivered order, please contact Customer Support with your order number.",
            ]),
        ],
    },

    # ---------- Policies ----------
    "privacy-policy": {
        "title": "Privacy Policy",
        "intro": "What we store about you and why.",
        "sections": [
            ("Information we keep", [
                "Your username, email address and a securely hashed password (we never store "
                "the password itself).",
                "Your cart, wishlist, recently viewed products, orders, delivery addresses "
                "and reviews, so the shop can work for you.",
            ]),
            ("How it is protected", [
                "Your session cookie can't be read by scripts on the page, every form is "
                "protected against cross-site request forgery, and you only ever see your own "
                "cart, wishlist and orders.",
            ]),
            ("Sharing", [
                "Your information is not sold or shared. This is a student project and its "
                "data stays on the machine it runs on.",
            ]),
        ],
    },
    "terms-and-conditions": {
        "title": "Terms & Conditions",
        "intro": "By using Daraz Clone you agree to these simple terms.",
        "sections": [
            ("Orders and prices", [
                "Prices are in Pakistani Rupees (Rs.). The price, any discount and the order "
                "total are always calculated by our server when you place the order.",
                "An order is only accepted if the products are still in stock at that moment.",
            ]),
            ("Coupons", [
                "Each coupon gives a percentage discount, must be active and not expired, and "
                "is checked again when you place the order.",
            ]),
            ("Reviews", [
                "Reviews must be about a product you bought. Please keep them honest and "
                "respectful.",
            ]),
        ],
    },
    "shipping-policy": {
        "title": "Shipping Policy",
        "intro": "How your order gets to you.",
        "sections": [
            ("Order statuses", [
                "Pending: we have received your order. Processing: it is being prepared. "
                "Shipped: it is on the way. Delivered: it has arrived. Cancelled: it was "
                "cancelled and the items were returned to stock.",
            ]),
            ("Payment on delivery", [
                "Please keep the order total ready in cash for the courier.",
            ]),
        ],
    },

    # ---------- Contact ----------
    "customer-support": {
        "title": "Customer Support",
        "intro": "We're happy to help.",
        "sections": [
            ("Before you contact us", [
                "Many questions are answered in the Help Center. For an existing order, open "
                "My Orders to see its current status.",
            ]),
            ("Get in touch", [
                "Email: support@darazclone.local (a demo address).",
                "Phone: 0300-0000000 (a demo number), Monday to Saturday, 9 am to 6 pm.",
                "Please include your order number if your question is about an order.",
            ]),
        ],
    },
}


@pages_bp.route("/pages/<slug>")
def page(slug):
    """Show one information page, or the 404 page for an unknown slug."""
    content = PAGES.get(slug)
    if content is None:
        abort(404)
    return render_template("info_page.html", page=content, slug=slug)

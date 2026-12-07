from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from flask_login import login_user, login_required, current_user, logout_user
from passlib.hash import sha256_crypt
from extentions import db
from models.Payment import Payment
from models.cart import Cart
from models.cart_item import CartItem
from models.product import Product
from models.user import User
from models.comment import Comment
from models.author_follow import AuthorFollow
from models.article_like import ArticleLike
import hashlib
import secrets
import time
import re
import requests
import config

app = Blueprint('user', __name__)


def normalize_phone(phone):
    phone = re.sub(r"\s+", "", phone or "")
    if phone.startswith("+98"):
        phone = "0" + phone[3:]
    elif phone.startswith("0098"):
        phone = "0" + phone[4:]
    return phone


@app.route('/user/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('user.dashboard'))
    if request.method == 'GET':
        return render_template('user/login.html')
    if request.form.get('register') == '1':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        phone = normalize_phone(request.form.get('phone', ''))
        address = request.form.get('address', '').strip()
        if not username or not password or not address:
            flash('نام کاربری، رمز عبور و آدرس الزامی است'); return redirect(url_for('user.login'))
        if not re.fullmatch(r"09\d{9}", phone):
            flash('شماره موبایل معتبر وارد کنید؛ مثال: 09123456789'); return redirect(url_for('user.login'))
        if len(password) < 6:
            flash('رمز عبور باید حداقل ۶ کاراکتر باشد'); return redirect(url_for('user.login'))
        if User.query.filter_by(username=username).first() or User.query.filter_by(phone=phone).first():
            flash('این نام کاربری یا شماره موبایل قبلاً ثبت شده است'); return redirect(url_for('user.login'))
        user = User(username=username, password=sha256_crypt.encrypt(password), phone=phone, address=address, account_approved=0)
        db.session.add(user); db.session.commit()
        flash('ثبت نام انجام شد. حساب شما پس از تأیید ادمین فعال خواهد شد.')
        return redirect(url_for('user.login'))
    phone = normalize_phone(request.form.get('phone', '')); password = request.form.get('password', '')
    if not re.fullmatch(r"09\d{9}", phone):
        flash('شماره موبایل معتبر وارد کنید؛ مثال: 09123456789'); return redirect(url_for('user.login'))
    user = User.query.filter_by(phone=phone).first()
    if user is None or not sha256_crypt.verify(password, user.password):
        flash('شماره موبایل یا رمز عبور اشتباه است'); return redirect(url_for('user.login'))
    if not user.account_approved:
        flash('حساب شما هنوز توسط ادمین تأیید نشده است. پس از تماس یا بررسی ادمین، می‌توانید وارد شوید.')
        return redirect(url_for('user.login'))
    login_user(user); return redirect(url_for('user.dashboard'))


@app.route('/add-to-cart', methods=['POST'])
@login_required
def add_to_cart():
    product_id = request.form.get('id', type=int)
    if product_id is None:
        abort(400)

    product = Product.query.filter(
        Product.id == product_id,
        Product.active == 1,
        Product.content_type == 'product'
    ).first_or_404()

    cart = current_user.carts.filter(Cart.status == 'pending').first()
    if cart is None:
        cart = Cart()
        current_user.carts.append(cart)
        db.session.add(cart)

    cart_item = cart.cart_items.filter(CartItem.product == product).first()
    if cart_item is None:
        item = CartItem(quantity=1, price=product.price, cart=cart, product=product)
        db.session.add(item)
    else:
        cart_item.quantity += 1
    db.session.commit()
    return redirect(url_for('user.cart'))


@app.route('/remove-from-cart', methods=['POST'])
@login_required
def remove_from_cart():
    item_id = request.form.get('id', type=int)
    cart_item = CartItem.query.join(Cart).filter(
        CartItem.id == item_id,
        Cart.user_id == current_user.id,
        Cart.status == 'pending'
    ).first_or_404()
    if cart_item.quantity > 1:
        cart_item.quantity -= 1
    else:
        db.session.delete(cart_item)
    db.session.commit()
    return redirect(url_for('user.cart'))


@app.route('/cart')
@login_required
def cart():
    cart = current_user.carts.filter(Cart.status == 'pending').first()
    return render_template('user/cart.html', cart=cart)


@app.route('/payment')
@login_required
def payment():
    cart = current_user.carts.filter(Cart.status == 'pending').first()
    if cart is None or not list(cart.cart_items):
        flash('سبد خرید خالی است')
        return redirect(url_for('user.cart'))
    r = requests.post(config.PAYMENT_FIRST_REQUEST_URL, data={
        'api': config.PAYMENT_MERCHANT,
        'amount': cart.total_price(),
        'callback': config.PAYMENT_CALLBACK
    }, timeout=15)
    data = r.json()
    token = data['result']['token']
    url = data['result']['url']
    pay = Payment(price=cart.total_price(), token=token)
    pay.cart = cart
    db.session.add(pay)
    db.session.commit()
    return redirect(url)


@app.route('/verify')
@login_required
def verify():
    token = request.args.get('token')
    pay = Payment.query.filter(Payment.token == token).first_or_404()
    if pay.cart.user_id != current_user.id:
        abort(403)
    if pay.status == 'success':
        return redirect(url_for('user.dashboard'))

    r = requests.post(config.PAYMENT_VERIFY_REQUEST_URL, data={
        'api': config.PAYMENT_MERCHANT,
        'amount': pay.price,
        'token': token
    }, timeout=15)
    data = r.json()
    if bool(data.get('success')):
        result = data['result']
        pay.card_pan = result.get('card_pan')
        pay.transaction_id = result.get('transaction_id')
        pay.refid = result.get('refid')
        pay.status = 'success'
        pay.cart.status = 'paid'
        flash('پرداخت موفق آمیز بود')
    else:
        pay.status = 'failed'
        flash('پرداخت با خطا مواجه شد')
    db.session.commit()
    return redirect(url_for('user.dashboard'))


@app.route('/comment', methods=['POST'])
@login_required
def add_comment():
    content_id = request.form.get('content_id', type=int)
    text = request.form.get('text', '').strip()
    content = Product.query.filter(
        Product.id == content_id,
        Product.active == 1,
        Product.content_type.in_(['product', 'article'])
    ).first_or_404()

    if not text:
        flash('متن نظر را وارد کنید')
        return redirect(request.referrer or url_for('general.main'))
    if len(text) > 2000:
        flash('نظر نمی‌تواند بیشتر از ۲۰۰۰ کاراکتر باشد')
        return redirect(request.referrer or url_for('general.main'))

    comment = Comment(
        product_id=content.id,
        user_id=current_user.id,
        text=text,
        approved=0,
        is_admin_reply=0,
        author_name=current_user.username
    )
    db.session.add(comment)
    db.session.commit()
    flash('نظر شما ثبت شد و پس از تأیید مدیر نمایش داده می‌شود')
    return redirect(request.referrer or url_for('general.main'))


@app.route('/user/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    if request.method == 'GET':
        return render_template('user/dashboard.html')
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    phone = request.form.get('phone', '').strip()
    address = request.form.get('address', '').strip()
    if current_user.username != username and User.query.filter_by(username=username).first():
        flash('نام کاربری از قبل انتخاب شده است')
        return redirect(url_for('user.dashboard'))
    current_user.username = username
    if password:
        current_user.password = sha256_crypt.encrypt(password)
    current_user.address = address
    current_user.phone = phone
    db.session.commit()
    flash('تغییرات با موفقیت ثبت شد')
    return redirect(url_for('user.dashboard'))



@app.route('/author/<int:author_id>')
def public_author(author_id):
    author_user = User.query.filter_by(id=author_id, author_approved=1).first_or_404()
    articles = Product.query.filter_by(author_id=author_user.id, content_type='article', article_approved=1, active=1).order_by(Product.id.desc()).all()
    followers_count = AuthorFollow.query.filter_by(author_id=author_user.id).count()
    following = False
    if current_user.is_authenticated:
        following = AuthorFollow.query.filter_by(author_id=author_user.id, follower_id=current_user.id).first() is not None
    total_views = sum((a.view_count or 0) for a in articles)
    total_likes = sum(ArticleLike.query.filter_by(article_id=a.id).count() for a in articles)
    return render_template('user/author_profile.html', author_user=author_user, articles=articles, followers_count=followers_count, total_views=total_views, total_likes=total_likes, following=following, ArticleLike=ArticleLike)


@app.route('/user/author/request', methods=['POST'])
@login_required
def request_author():
    if current_user.author_approved:
        flash('شما از قبل نویسنده تأییدشده هستید')
        return redirect(url_for('user.author'))
    current_user.author_requested = 1
    db.session.commit()
    flash('درخواست نویسندگی برای ادمین ارسال شد')
    return redirect(url_for('user.author'))


@app.route('/user/author', methods=['GET', 'POST'])
@login_required
def author():
    if not current_user.author_approved:
        if request.method == 'POST':
            flash('حساب شما هنوز توسط ادمین به عنوان نویسنده تأیید نشده است')
        return render_template('user/author.html', author_approved=False, author_requested=current_user.author_requested, articles=[])

    articles = Product.query.filter_by(author_id=current_user.id, content_type='article').order_by(Product.id.desc()).all()
    followers_count = AuthorFollow.query.filter_by(author_id=current_user.id).count()
    total_views = sum((a.view_count or 0) for a in articles)
    total_likes = sum(ArticleLike.query.filter_by(article_id=a.id).count() for a in articles)
    if request.method == 'GET':
        return render_template('user/author.html', author_approved=True, articles=articles, followers_count=followers_count, total_views=total_views, total_likes=total_likes, ArticleLike=ArticleLike, Comment=Comment)

    title = request.form.get('name', '').strip()
    body = request.form.get('description', '').strip()
    if not title or not body:
        flash('عنوان و متن مقاله الزامی است')
        return render_template('user/author.html', author_approved=True, articles=articles, followers_count=followers_count, total_views=total_views, total_likes=total_likes, ArticleLike=ArticleLike, Comment=Comment)
    if len(title) > 200:
        flash('عنوان مقاله نباید بیشتر از ۲۰۰ کاراکتر باشد')
        return render_template('user/author.html', author_approved=True, articles=articles, followers_count=followers_count, total_views=total_views, total_likes=total_likes, ArticleLike=ArticleLike, Comment=Comment)
    if len(body) > 100000:
        flash('متن مقاله بیش از حد طولانی است')
        return render_template('user/author.html', author_approved=True, articles=articles, followers_count=followers_count, total_views=total_views, total_likes=total_likes, ArticleLike=ArticleLike, Comment=Comment)

    article = Product(
        name=title,
        description=body,
        content_type='article',
        price=None,
        active=1,
        author_id=current_user.id,
        article_approved=0,
    )
    db.session.add(article)
    db.session.commit()
    flash('مقاله ثبت شد و پس از تأیید ادمین منتشر می‌شود')
    return redirect(url_for('user.author'))


@app.route('/user/author/delete/<int:id>', methods=['POST'])
@login_required
def delete_author_article(id):
    article = Product.query.filter_by(id=id, author_id=current_user.id, content_type='article').first_or_404()
    if article.article_approved == 1:
        flash('مقاله منتشرشده را نمی‌توانید حذف کنید؛ با ادمین تماس بگیرید')
        return redirect(url_for('user.author'))
    db.session.delete(article)
    db.session.commit()
    flash('مقاله حذف شد')
    return redirect(url_for('user.author'))


@app.route('/article/<int:article_id>/like', methods=['POST'])
@login_required
def toggle_article_like(article_id):
    article = Product.query.filter_by(id=article_id, content_type='article', active=1, article_approved=1).first_or_404()
    like = ArticleLike.query.filter_by(article_id=article.id, user_id=current_user.id).first()
    if like:
        db.session.delete(like)
        flash('لایک مقاله برداشته شد')
    else:
        db.session.add(ArticleLike(article_id=article.id, user_id=current_user.id))
        flash('مقاله را لایک کردید')
    db.session.commit()
    return redirect(request.referrer or url_for('general.article', id=article.id, name=article.name))


@app.route('/author/<int:author_id>/follow', methods=['POST'])
@login_required
def toggle_author_follow(author_id):
    author = User.query.filter_by(id=author_id, author_approved=1).first_or_404()
    if author.id == current_user.id:
        flash('نمی‌توانید خودتان را دنبال کنید')
        return redirect(request.referrer or url_for('user.author'))
    follow = AuthorFollow.query.filter_by(author_id=author.id, follower_id=current_user.id).first()
    if follow:
        db.session.delete(follow)
        flash('دنبال کردن نویسنده لغو شد')
    else:
        db.session.add(AuthorFollow(author_id=author.id, follower_id=current_user.id))
        flash('نویسنده را دنبال کردید')
    db.session.commit()
    return redirect(request.referrer or url_for('user.public_author', author_id=author.id))


@app.route('/user/author/comment/<int:id>/reply', methods=['POST'])
@login_required
def reply_as_author(id):
    parent = Comment.query.get_or_404(id)
    article = Product.query.filter_by(id=parent.product_id, content_type='article', active=1, article_approved=1).first_or_404()
    if article.author_id != current_user.id or not current_user.author_approved:
        abort(403)
    if parent.approved != 1:
        flash('فقط به نظرهای تأییدشده می‌توانید پاسخ دهید')
        return redirect(request.referrer or url_for('general.article', id=article.id, name=article.name))
    text = request.form.get('text', '').strip()
    if not text or len(text) > 2000:
        flash('متن پاسخ باید بین ۱ تا ۲۰۰۰ کاراکتر باشد')
        return redirect(request.referrer or url_for('general.article', id=article.id, name=article.name))
    reply = Comment(product_id=article.id, user_id=current_user.id, parent_id=parent.id, text=text, approved=1, is_admin_reply=0, author_name=current_user.username)
    db.session.add(reply)
    db.session.commit()
    flash('پاسخ شما به عنوان نویسنده منتشر شد')
    return redirect(request.referrer or url_for('general.article', id=article.id, name=article.name))


@app.route('/user/logout')
@login_required
def logout():
    if session.get('impersonating'):
        return redirect(url_for('admin.return_to_admin'))
    logout_user()
    flash('با موفقیت خارج شدید')
    return redirect(url_for('general.main'))


@app.route('/user/dashboard/order/<int:id>')
@login_required
def order(id):
    cart = current_user.carts.filter(Cart.id == id).first_or_404()
    return render_template('user/order.html', cart=cart)

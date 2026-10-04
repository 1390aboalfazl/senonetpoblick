from functools import wraps
import os

from flask import Blueprint, render_template, request, session, redirect, abort, url_for, flash
from flask_login import login_user, logout_user

import config
from models.cart import Cart
from models.product import Product
from models.user import User
from models.comment import Comment
from models.author_leaderboard import AuthorLeaderboard
from extentions import db

app = Blueprint("admin", __name__)


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get('admin_login'):
            return redirect(url_for('admin.login'))
        return view(*args, **kwargs)
    return wrapped


def valid_image(file):
    if not file or not file.filename:
        return False
    allowed = {'jpg', 'jpeg'}
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    return ext in allowed


def save_cover(file, content_id):
    if not valid_image(file):
        return
    os.makedirs('static/cover', exist_ok=True)
    file.save(f'static/cover/{content_id}.jpg')


@app.route('/admin/login', methods=['POST', 'GET'])
def login():
    if request.method == 'GET':
        if session.get('admin_login'):
            return redirect(url_for('admin.dashboard'))
        return render_template('admin/login.html')

    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    if username == config.ADMIN_USERNAME and password == config.ADMIN_PASSWORD:
        session['admin_login'] = True
        session.permanent = True
        return redirect(url_for('admin.dashboard'))

    flash('نام کاربری یا رمز عبور ادمین اشتباه است')
    return redirect(url_for('admin.login'))


@app.route('/admin/logout')
def logout():
    if session.get('impersonating'):
        logout_user()
    session.clear()
    flash('از پنل مدیریت خارج شدید')
    return redirect(url_for('general.main'))


@app.route('/admin/dashboard')
@admin_required
def dashboard():
    carts = Cart.query.filter(Cart.status != 'pending').all()
    return render_template(
        'admin/dashboard.html',
        carts=carts,
        products_count=Product.query.filter_by(content_type='product').count(),
        articles_count=Product.query.filter_by(content_type='article').count(),
        users_count=User.query.count(),
        pending_comments_count=Comment.query.filter_by(approved=0).count(),
        pending_articles_count=Product.query.filter_by(content_type='article', article_approved=0).count(),
        pending_authors_count=User.query.filter_by(author_approved=0, author_requested=1).count(),
        pending_users_count=User.query.filter_by(account_approved=0).count()
    )


@app.route('/admin/dashboard/order/<int:id>', methods=['GET', 'POST'])
@admin_required
def order(id):
    cart = Cart.query.filter(Cart.id == id).first_or_404()
    if request.method == 'GET':
        return render_template('admin/order.html', cart=cart)
    status = request.form.get('status')
    if status not in {'pending', 'paid', 'sent', 'rejected'}:
        abort(400)
    cart.status = status
    db.session.commit()
    flash('وضعیت سفارش با موفقیت تغییر کرد')
    return redirect(url_for('admin.order', id=id))


@app.route('/admin/dashboard/products', methods=['GET', 'POST'])
@admin_required
def products():
    if request.method == 'GET':
        products = Product.query.filter_by(content_type='product').order_by(Product.id.desc()).all()
        return render_template('admin/products.html', products=products)
    return add_content()


@app.route('/admin/dashboard/content/add', methods=['GET', 'POST'])
@admin_required
def add_content():
    if request.method == 'GET':
        return render_template('admin/add-content.html')

    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    content_type = request.form.get('content_type', 'product')
    price_raw = request.form.get('price', '').strip()
    active = 1 if request.form.get('active') else 0

    if not name or not description:
        flash('عنوان و توضیحات الزامی است')
        return redirect(url_for('admin.add_content'))
    if content_type not in {'product', 'article'}:
        abort(400)

    price = None
    if content_type == 'product':
        try:
            price = int(price_raw)
            if price < 0:
                raise ValueError
        except (ValueError, TypeError):
            flash('قیمت کالا نامعتبر است')
            return redirect(url_for('admin.add_content'))

    content = Product(
        name=name,
        description=description,
        content_type=content_type,
        price=price,
        active=active
    )
    db.session.add(content)
    db.session.commit()
    save_cover(request.files.get('cover'), content.id)
    flash('محتوا با موفقیت اضافه شد')
    return redirect(url_for('admin.content'))


@app.route('/admin/dashboard/content')
@admin_required
def content():
    contents = Product.query.order_by(Product.id.desc()).all()
    return render_template('admin/content.html', contents=contents)


@app.route('/admin/dashboard/content/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_content(id):
    content = Product.query.get_or_404(id)
    if request.method == 'GET':
        return render_template('admin/edit-content.html', content=content)

    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    content_type = request.form.get('content_type', 'product')
    price_raw = request.form.get('price', '').strip()
    if not name or not description or content_type not in {'product', 'article'}:
        flash('اطلاعات وارد شده معتبر نیست')
        return redirect(url_for('admin.edit_content', id=id))

    price = None
    if content_type == 'product':
        try:
            price = int(price_raw)
            if price < 0:
                raise ValueError
        except (ValueError, TypeError):
            flash('قیمت کالا نامعتبر است')
            return redirect(url_for('admin.edit_content', id=id))

    content.name = name
    content.description = description
    content.content_type = content_type
    content.price = price
    content.active = 1 if request.form.get('active') else 0
    db.session.commit()
    save_cover(request.files.get('cover'), content.id)
    flash('تغییرات با موفقیت ذخیره شد')
    return redirect(url_for('admin.content'))


@app.route('/admin/dashboard/edit-product/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_product(id):
    return edit_content(id)


@app.route('/admin/dashboard/users')
@admin_required
def users():
    users = User.query.order_by(User.id.desc()).all()
    return render_template('admin/users.html', users=users)


@app.route('/admin/dashboard/users/<int:user_id>/approve', methods=['POST'])
@admin_required
def approve_user(user_id):
    user = User.query.get_or_404(user_id); user.account_approved = 1; db.session.commit(); flash(f'حساب «{user.username}» تأیید و فعال شد'); return redirect(url_for('admin.users'))

@app.route('/admin/dashboard/users/<int:user_id>/revoke', methods=['POST'])
@admin_required
def revoke_user(user_id):
    user = User.query.get_or_404(user_id); user.account_approved = 0; db.session.commit(); flash(f'دسترسی ورود «{user.username}» لغو شد'); return redirect(url_for('admin.users'))


@app.route('/admin/dashboard/users/login-as/<int:user_id>')
@admin_required
def login_as_user(user_id):
    user = User.query.get_or_404(user_id)
    session['impersonating'] = True
    session['admin_login'] = True
    login_user(user)
    flash(f'اکنون با حساب «{user.username}» وارد شده‌اید')
    return redirect(url_for('user.dashboard'))


@app.route('/admin/dashboard/return-to-admin')
@admin_required
def return_to_admin():
    if session.get('impersonating'):
        logout_user()
        session.pop('impersonating', None)
    return redirect(url_for('admin.dashboard'))



@app.route('/admin/dashboard/authors')
@admin_required
def authors():
    users = User.query.filter(User.author_requested == 1).order_by(User.author_approved.asc(), User.id.desc()).all()
    return render_template('admin/authors.html', users=users)


@app.route('/admin/dashboard/authors/<int:user_id>/approve', methods=['POST'])
@admin_required
def approve_author(user_id):
    user = User.query.get_or_404(user_id)
    user.author_approved = 1
    user.author_requested = 1
    db.session.commit()
    flash(f'کاربر «{user.username}» به عنوان نویسنده تأیید شد')
    return redirect(url_for('admin.authors'))


@app.route('/admin/dashboard/authors/<int:user_id>/revoke', methods=['POST'])
@admin_required
def revoke_author(user_id):
    user = User.query.get_or_404(user_id)
    user.author_approved = 0
    db.session.commit()
    flash(f'دسترسی نویسندگی «{user.username}» لغو شد')
    return redirect(url_for('admin.authors'))


@app.route('/admin/dashboard/articles/pending')
@admin_required
def pending_articles():
    articles = Product.query.filter_by(content_type='article', article_approved=0).order_by(Product.id.desc()).all()
    return render_template('admin/pending-articles.html', articles=articles)


@app.route('/admin/dashboard/articles/<int:id>/approve', methods=['POST'])
@admin_required
def approve_article(id):
    article = Product.query.filter_by(id=id, content_type='article').first_or_404()
    article.article_approved = 1
    article.active = 1
    db.session.commit()
    flash('مقاله تأیید و منتشر شد')
    return redirect(url_for('admin.pending_articles'))


@app.route('/admin/dashboard/articles/<int:id>/reject', methods=['POST'])
@admin_required
def reject_article(id):
    article = Product.query.filter_by(id=id, content_type='article').first_or_404()
    article.article_approved = 0
    article.active = 0
    db.session.commit()
    flash('مقاله رد شد و از انتشار خارج شد')
    return redirect(url_for('admin.pending_articles'))


@app.route('/admin/dashboard/leaderboard')
@admin_required
def leaderboard():
    entries = AuthorLeaderboard.query.order_by(AuthorLeaderboard.position.asc()).all()
    authors = User.query.filter_by(author_approved=1).order_by(User.username.asc()).all()
    return render_template('admin/leaderboard.html', entries=entries, authors=authors)


@app.route('/admin/dashboard/leaderboard/add', methods=['POST'])
@admin_required
def add_leaderboard_author():
    author_id = request.form.get('author_id', type=int)
    position = request.form.get('position', type=int)
    author = User.query.filter_by(id=author_id, author_approved=1).first_or_404()
    if position is None or position < 1:
        flash('جایگاه باید یک عدد مثبت باشد')
        return redirect(url_for('admin.leaderboard'))
    if AuthorLeaderboard.query.filter_by(author_id=author.id).first():
        flash('این نویسنده قبلاً در لیدربورد قرار گرفته است')
        return redirect(url_for('admin.leaderboard'))
    existing = AuthorLeaderboard.query.filter_by(position=position).first()
    if existing:
        # جایگاه‌های موجود را یک پله عقب می‌بریم تا ترتیب حفظ شود.
        for entry in AuthorLeaderboard.query.filter(AuthorLeaderboard.position >= position).order_by(AuthorLeaderboard.position.desc()).all():
            entry.position += 1
    db.session.add(AuthorLeaderboard(author_id=author.id, position=position))
    db.session.commit()
    flash(f'«{author.username}» به لیدربورد اضافه شد')
    return redirect(url_for('admin.leaderboard'))


@app.route('/admin/dashboard/leaderboard/<int:id>/remove', methods=['POST'])
@admin_required
def remove_leaderboard_author(id):
    entry = AuthorLeaderboard.query.get_or_404(id)
    removed_position = entry.position
    db.session.delete(entry)
    db.session.flush()
    for other in AuthorLeaderboard.query.filter(AuthorLeaderboard.position > removed_position).order_by(AuthorLeaderboard.position.asc()).all():
        other.position -= 1
    db.session.commit()
    flash('نویسنده از لیدربورد حذف شد')
    return redirect(url_for('admin.leaderboard'))


@app.route('/admin/dashboard/leaderboard/<int:id>/move', methods=['POST'])
@admin_required
def move_leaderboard_author(id):
    entry = AuthorLeaderboard.query.get_or_404(id)
    new_position = request.form.get('position', type=int)
    max_position = AuthorLeaderboard.query.count()
    if new_position is None or new_position < 1 or new_position > max_position:
        flash(f'جایگاه باید بین ۱ تا {max_position} باشد')
        return redirect(url_for('admin.leaderboard'))
    if new_position == entry.position:
        return redirect(url_for('admin.leaderboard'))

    old_position = entry.position
    # موقتاً مقدار منفی می‌گذاریم تا UniqueConstraint موقع جابه‌جایی برخورد نکند.
    entry.position = -entry.id
    db.session.flush()
    if new_position < old_position:
        for other in AuthorLeaderboard.query.filter(
            AuthorLeaderboard.position >= new_position,
            AuthorLeaderboard.position < old_position,
            AuthorLeaderboard.id != entry.id
        ).order_by(AuthorLeaderboard.position.desc()).all():
            other.position += 1
    else:
        for other in AuthorLeaderboard.query.filter(
            AuthorLeaderboard.position > old_position,
            AuthorLeaderboard.position <= new_position,
            AuthorLeaderboard.id != entry.id
        ).order_by(AuthorLeaderboard.position.asc()).all():
            other.position -= 1
    entry.position = new_position
    db.session.commit()
    flash('ترتیب لیدربورد تغییر کرد')
    return redirect(url_for('admin.leaderboard'))


@app.route('/admin/dashboard/comments')
@admin_required
def comments():
    comments = Comment.query.order_by(Comment.approved.asc(), Comment.id.desc()).all()
    contents = Product.query.filter(Product.content_type.in_(['product', 'article'])).order_by(Product.name.asc()).all()
    return render_template('admin/comments.html', comments=comments, contents=contents)


@app.route('/admin/dashboard/comments/<int:id>/approve', methods=['POST'])
@admin_required
def approve_comment(id):
    comment = Comment.query.get_or_404(id)
    comment.approved = 1
    db.session.commit()
    flash('نظر تأیید و منتشر شد')
    return redirect(url_for('admin.comments'))


@app.route('/admin/dashboard/comments/<int:id>/delete', methods=['POST'])
@admin_required
def delete_comment(id):
    comment = Comment.query.get_or_404(id)
    db.session.delete(comment)
    db.session.commit()
    flash('نظر حذف شد')
    return redirect(url_for('admin.comments'))


@app.route('/admin/dashboard/comments/reply/<int:id>', methods=['POST'])
@admin_required
def reply_comment(id):
    parent = Comment.query.get_or_404(id)
    text = request.form.get('text', '').strip()
    if not text:
        flash('متن پاسخ را وارد کنید')
        return redirect(url_for('admin.comments'))
    if len(text) > 2000:
        flash('پاسخ نمی‌تواند بیشتر از ۲۰۰۰ کاراکتر باشد')
        return redirect(url_for('admin.comments'))

    reply = Comment(
        product_id=parent.product_id,
        user_id=None,
        parent_id=parent.id,
        text=text,
        approved=1,
        is_admin_reply=1,
        author_name='مدیریت سینو نت'
    )
    db.session.add(reply)
    db.session.commit()
    flash('پاسخ ادمین منتشر شد')
    return redirect(url_for('admin.comments'))


@app.route('/admin/dashboard/comments/content/<int:content_id>', methods=['POST'])
@admin_required
def add_admin_comment(content_id):
    content = Product.query.get_or_404(content_id)
    if content.content_type not in {'product', 'article'}:
        abort(400)
    text = request.form.get('text', '').strip()
    if not text:
        flash('متن نظر را وارد کنید')
        return redirect(url_for('admin.comments'))
    if len(text) > 2000:
        flash('نظر نمی‌تواند بیشتر از ۲۰۰۰ کاراکتر باشد')
        return redirect(url_for('admin.comments'))

    comment = Comment(
        product_id=content.id,
        user_id=None,
        parent_id=None,
        text=text,
        approved=1,
        is_admin_reply=1,
        author_name='مدیریت سینو نت'
    )
    db.session.add(comment)
    db.session.commit()
    flash('نظر ادمین منتشر شد')
    return redirect(url_for('admin.comments'))

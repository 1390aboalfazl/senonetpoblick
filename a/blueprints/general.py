from flask import Blueprint, render_template, request, abort
from sqlalchemy.sql.expression import func
from models.product import Product
from models.comment import Comment
from models.article_like import ArticleLike
from models.author_follow import AuthorFollow
from models.author_leaderboard import AuthorLeaderboard

app = Blueprint("general", __name__)


def approved_comments_for(content):
    return Comment.query.filter(
        Comment.product_id == content.id,
        Comment.approved == 1,
        Comment.parent_id.is_(None)
    ).order_by(Comment.id.asc()).all()


@app.route('/')
def main():
    search = request.args.get('search')
    products = Product.query.filter(
        Product.active == 1,
        Product.content_type == 'product'
    )
    if search:
        products = products.filter(Product.name.like(f'%{search}%'))
    products = products.order_by(func.random()).all()
    return render_template('main.html', products=products, search=search)


@app.route('/product/<int:id>/<name>')
def product(id, name):
    product = Product.query.filter(
        Product.id == id,
        Product.name == name,
        Product.active == 1,
        Product.content_type == 'product'
    ).first_or_404()
    another_products = Product.query.filter(
        Product.active == 1,
        Product.content_type == 'product',
        Product.name.like(f'%{product.name[0:5]}%')
    ).order_by(func.random()).limit(3).all()
    comments = approved_comments_for(product)
    return render_template(
        'product.html',
        product=product,
        another_products=another_products,
        comments=comments
    )


@app.route('/articles')
def articles():
    articles = Product.query.filter(
        Product.active == 1,
        Product.content_type == 'article',
        Product.article_approved == 1
    ).order_by(Product.id.desc()).all()
    return render_template('articles.html', articles=articles)


@app.route('/article/<int:id>/<name>')
def article(id, name):
    article = Product.query.filter(
        Product.id == id,
        Product.name == name,
        Product.active == 1,
        Product.content_type == 'article',
        Product.article_approved == 1
    ).first_or_404()
    # هر مرورگر در هر نشست، یک بار بازدید مقاله را ثبت می‌کند.
    viewed_key = f'article_viewed_{article.id}'
    from flask import session
    if not session.get(viewed_key):
        article.view_count = (article.view_count or 0) + 1
        session[viewed_key] = True
        from extentions import db
        db.session.commit()
    comments = approved_comments_for(article)
    like_count = ArticleLike.query.filter_by(article_id=article.id).count()
    liked = False
    from flask_login import current_user
    if current_user.is_authenticated:
        liked = ArticleLike.query.filter_by(article_id=article.id, user_id=current_user.id).first() is not None
    return render_template('article.html', article=article, comments=comments, like_count=like_count, liked=liked)


@app.route('/leaderboard')
def leaderboard():
    entries = AuthorLeaderboard.query.order_by(AuthorLeaderboard.position.asc()).all()
    leaderboard_data = []
    for entry in entries:
        author = entry.author
        if not author or not author.author_approved:
            continue
        articles = Product.query.filter_by(author_id=author.id, content_type='article', article_approved=1, active=1).all()
        total_views = sum((article.view_count or 0) for article in articles)
        total_likes = sum(ArticleLike.query.filter_by(article_id=article.id).count() for article in articles)
        followers = AuthorFollow.query.filter_by(author_id=author.id).count()
        leaderboard_data.append({
            'position': entry.position,
            'author': author,
            'articles_count': len(articles),
            'views': total_views,
            'likes': total_likes,
            'followers': followers,
        })
    return render_template('leaderboard.html', leaderboard=leaderboard_data)


@app.route('/about')
def about():
    return render_template('about.html')

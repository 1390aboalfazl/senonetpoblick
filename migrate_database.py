"""Add content_type and price columns to an existing SQLite database."""
from sqlalchemy import inspect, text
from app import app
from extentions import db

with app.app_context():
    inspector = inspect(db.engine)
    columns = {c['name'] for c in inspector.get_columns('products')}
    with db.engine.begin() as conn:
        if 'content_type' not in columns:
            conn.execute(text("ALTER TABLE products ADD COLUMN content_type VARCHAR(20) NOT NULL DEFAULT 'product'"))
        if 'price' not in columns:
            conn.execute(text("ALTER TABLE products ADD COLUMN price INTEGER"))
    print('Database migration completed.')

# Author system migrations
with app.app_context():
    from sqlalchemy import inspect
    inspector = inspect(db.engine)
    user_columns = {c['name'] for c in inspector.get_columns('users')}
    product_columns = {c['name'] for c in inspector.get_columns('products')}
    if 'author_requested' not in user_columns:
        db.session.execute(db.text("ALTER TABLE users ADD COLUMN author_requested INTEGER NOT NULL DEFAULT 0"))
    if 'author_approved' not in user_columns:
        db.session.execute(db.text("ALTER TABLE users ADD COLUMN author_approved INTEGER NOT NULL DEFAULT 0"))
    if 'account_approved' not in user_columns:
        db.session.execute(db.text("ALTER TABLE users ADD COLUMN account_approved INTEGER NOT NULL DEFAULT 1"))
    if 'author_id' not in product_columns:
        db.session.execute(db.text("ALTER TABLE products ADD COLUMN author_id INTEGER"))
    if 'article_approved' not in product_columns:
        db.session.execute(db.text("ALTER TABLE products ADD COLUMN article_approved INTEGER NOT NULL DEFAULT 1"))
    if 'view_count' not in product_columns:
        db.session.execute(db.text("ALTER TABLE products ADD COLUMN view_count INTEGER NOT NULL DEFAULT 0"))
    db.session.commit()
    print('Author system migration completed.')

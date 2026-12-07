from sqlalchemy import Column, Integer, Text, ForeignKey, String
from extentions import db, get_current_time


class Comment(db.Model):
    __tablename__ = 'comments'

    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    parent_id = Column(Integer, ForeignKey('comments.id', ondelete='CASCADE'), nullable=True, index=True)
    text = Column(Text, nullable=False)
    approved = Column(Integer, nullable=False, default=0, index=True)
    is_admin_reply = Column(Integer, nullable=False, default=0, index=True)
    author_name = Column(String(200), nullable=True)
    created_at = Column(Integer, default=get_current_time, nullable=False)

    user = db.relationship('User', foreign_keys=[user_id])
    product = db.relationship('Product', backref=db.backref('comments', lazy='dynamic'))
    parent = db.relationship(
        'Comment',
        remote_side=[id],
        backref=db.backref('replies', lazy='dynamic')
    )

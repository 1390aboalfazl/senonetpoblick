from sqlalchemy import Column, Integer, ForeignKey, UniqueConstraint
from extentions import db

class ArticleLike(db.Model):
    __tablename__ = "article_likes"
    id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    __table_args__ = (UniqueConstraint("article_id", "user_id", name="uq_article_like"),)

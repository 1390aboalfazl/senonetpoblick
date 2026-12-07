from sqlalchemy import Column, Integer, String, Text, ForeignKey
from extentions import db
from sqlalchemy.orm import relationship


class Product(db.Model):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    name = Column(String(200), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=False)
    # product = کالا | article = مقاله
    content_type = Column(String(20), nullable=False, default="product", index=True)
    # فقط برای کالا
    price = Column(Integer, nullable=True, index=True)
    active = Column(Integer, nullable=False, default=1, index=True)
    view_count = Column(Integer, nullable=False, default=0, index=True)
    # نویسنده کاربر برای مقالات کاربران؛ مقالات ادمین می‌توانند بدون نویسنده باشند
    author_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    # 0 = پیش‌نویس/در انتظار بررسی | 1 = تأییدشده
    article_approved = Column(Integer, nullable=False, default=1, index=True)
    author = relationship("User", foreign_keys=[author_id], backref="authored_articles")

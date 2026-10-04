from sqlalchemy import *
from extentions import db,get_current_time
from flask_login import UserMixin

class User(db.Model, UserMixin):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, nullable=False, index=True)
    password = Column(String, nullable=False, index=True)
    phone = Column(String(11), nullable=False, index=True)
    address = Column(String, nullable=False, index=True)
    date_created = Column(String(15), default=get_current_time)
    # 0 = هنوز نویسنده نیست | 1 = نویسنده تأییدشده
    author_requested = Column(Integer, nullable=False, default=0, index=True)
    author_approved = Column(Integer, nullable=False, default=0, index=True)
    account_approved = Column(Integer, nullable=False, default=0, index=True)
from sqlalchemy import Column, Integer, ForeignKey, UniqueConstraint
from extentions import db

class AuthorFollow(db.Model):
    __tablename__ = "author_follows"
    id = Column(Integer, primary_key=True)
    author_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    follower_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    __table_args__ = (UniqueConstraint("author_id", "follower_id", name="uq_author_follower"),)

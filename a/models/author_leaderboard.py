from sqlalchemy import Column, Integer, ForeignKey, UniqueConstraint
from extentions import db
from sqlalchemy.orm import relationship


class AuthorLeaderboard(db.Model):
    __tablename__ = "author_leaderboard"

    id = Column(Integer, primary_key=True)
    author_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    position = Column(Integer, nullable=False, default=1, index=True)

    author = relationship("User", foreign_keys=[author_id], backref="leaderboard_entry")

    __table_args__ = (
        UniqueConstraint("author_id", name="uq_leaderboard_author"),
        UniqueConstraint("position", name="uq_leaderboard_position"),
    )

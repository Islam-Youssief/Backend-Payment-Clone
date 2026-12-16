import datetime

import flask_migrate as migrate_ext
import flask_sqlalchemy as sqlalchemy

import api.core.validation as validation


db = sqlalchemy.SQLAlchemy()
migrate = migrate_ext.Migrate()


def _utcnow():
    """Return the current time as a timezone-aware UTC datetime."""
    return datetime.datetime.now(datetime.timezone.utc)



class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=_utcnow, nullable=False, onupdate=_utcnow)


class User(db.Model, TimestampMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.Text, nullable=False)
    salt = db.Column(db.Text, nullable=False)


class PaymentStatus:
    PENDING = 'pending'
    ACCEPTED = 'accepted'
    FAILED = 'failed'


class Payment(db.Model, TimestampMixin):
    __tablename__ = 'payments'
    id = db.Column(db.String(36), primary_key=True)
    provider = db.Column(db.String(32), nullable=False, index=True)
    amount_minor = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(3), nullable=False)
    customer_name = db.Column(db.String(validation.CUSTOMER_NAME_MAX_LENGTH))
    status = db.Column(db.String(16), nullable=False)
    __table_args__ = (
        db.CheckConstraint('amount_minor > 0', name='ck_payments_amount_positive'),
        db.CheckConstraint(f"status IN ('{PaymentStatus.PENDING}', '{PaymentStatus.ACCEPTED}', '{PaymentStatus.FAILED}')", name='ck_payments_status'),
    )

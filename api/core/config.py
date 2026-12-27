import os
import pathlib


PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]


class AppConfig:
    
    @property
    def env(self):
        return os.environ.get('ENV', 'lcl')

    @property
    def wiremock_url(self):
        return f'http://127.0.0.1:{self.wiremock_port}'
        
    @property
    def wiremock_port(self):
        return '8080'

    @property
    def database_url(self):
        return os.environ.get('DATABASE_URL') or 'sqlite:///db.sqlite3'

    @property
    def uploads_dir(self):
        return os.environ.get('UPLOADS_DIR') or PROJECT_ROOT / 'storage' / 'uploads'


class PaymentsConfig:
    @property
    def fawry_merchant_code(self):
        return os.environ.get('FAWRY_MERCHANT_CODE')
    
    @property
    def fawry_security_key(self):
        return os.environ.get('FAWRY_SECURITY_KEY')

    @property
    def stripe_secret_key(self):
        return os.environ.get('STRIPE_SECRET_KEY')
    

    @property
    def checkout_prefix_code(self):
        return os.environ.get('CHECKOUT_PREFIX_CODE') or 'sl73izp6'

    @property
    def checkout_secret_key(self):
        return os.environ.get('CHECKOUT_SECRET_KEY')
    
    
    
    @property
    def meeza_login(self):
        return os.environ.get("MEZZA_LOGIN") or 'test-login'

    @property
    def meeza_trans_key(self):
        return os.environ.get("MEZZA_TRANS_KEY") or 'test-trans-key'

    @property
    def paymob_secret_key(self):
        return os.environ.get('PAYMOB_SECRET_KEY') or 'test-secret-key'

    @property
    def checkout_processing_channel_id(self):
        return os.environ.get('CHECKOUT_PROCESSING_CHANNEL_ID') or 'pc_test_123'

    @property
    def payment_callback_url(self):
        return os.environ.get('PAYMENT_CALLBACK_URL') or 'http://localhost/callback'

    @property
    def payment_notification_url(self):
        return os.environ.get('PAYMENT_NOTIFICATION_URL') or 'http://localhost/webhook'

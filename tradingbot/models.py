# tradingbot/models.py
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from cryptography.fernet import Fernet
import base64
import logging
from django.core.validators import MinValueValidator

logger = logging.getLogger(__name__)

class UserManager(BaseUserManager):
    def create_user(self, supabase_uuid, email, **extra_fields):
        if not email:
            raise ValueError(_('The Email must be set'))
        email = self.normalize_email(email)
        user = self.model(supabase_uuid=supabase_uuid, email=email, **extra_fields)
        user.save(using=self._db)
        return user

    def create_superuser(self, supabase_uuid, email, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(supabase_uuid, email, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin):
    # Supabase UUID as primary identifier
    supabase_uuid = models.CharField(
        max_length=255,
        unique=True,
        primary_key=True
    )
    
    # User information
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Permissions fields
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    
    # Tell Django to use UUID as the username equivalent
    USERNAME_FIELD = 'supabase_uuid'
    REQUIRED_FIELDS = ['email']
    
    objects = UserManager()

    def __str__(self):
        return f"{self.supabase_uuid} ({self.email})"

# Encryption utilities
def encrypt_value(value: str) -> bytes:
    """Encrypt a string value using Fernet symmetric encryption"""
    try:
        f = Fernet(base64.urlsafe_b64encode(settings.ENCRYPTION_KEY.encode()))
        return f.encrypt(value.encode())
    except Exception as e:
        logger.error(f"Encryption failed: {str(e)}")
        return b''

def decrypt_value(encrypted: bytes) -> str:
    """Decrypt a value encrypted with encrypt_value"""
    try:
        f = Fernet(base64.urlsafe_b64encode(settings.ENCRYPTION_KEY.encode()))
        return f.decrypt(encrypted).decode()
    except Exception as e:
        logger.error(f"Decryption failed: {str(e)}")
        return ''

class ExchangeConnection(models.Model):
    """Stores encrypted exchange API credentials"""
    EXCHANGE_CHOICES = [
        ('binance', 'Binance'),
        ('coinbase', 'Coinbase Pro'),
        ('kraken', 'Kraken'),
        ('kucoin', 'KuCoin'),
        ('okx', 'OKX'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exchange_connections')
    exchange_name = models.CharField(max_length=20, choices=EXCHANGE_CHOICES)
    api_key_encrypted = models.BinaryField()  # Store encrypted binary data
    api_secret_encrypted = models.BinaryField()  # Store encrypted binary data
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    testnet = models.BooleanField(default=False, help_text="Use test/sandbox environment")
    
    # Additional fields for security
    is_locked = models.BooleanField(default=False, help_text="Prevent modifications when locked")
    last_used = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("Exchange Connection")
        verbose_name_plural = _("Exchange Connections")
        unique_together = ('user', 'exchange_name')

    def set_api_key(self, value):
        """Encrypt and store API key"""
        self.api_key_encrypted = encrypt_value(value)
    
    def get_api_key(self):
        """Decrypt and return API key"""
        return decrypt_value(self.api_key_encrypted)
    
    def set_api_secret(self, value):
        """Encrypt and store API secret"""
        self.api_secret_encrypted = encrypt_value(value)
    
    def get_api_secret(self):
        """Decrypt and return API secret"""
        return decrypt_value(self.api_secret_encrypted)
    
    def __str__(self):
        return f"{self.user.supabase_uuid} - {self.get_exchange_name_display()}"

class DcaBot(models.Model):
    """Stores DCA bot configuration"""
    class Status(models.TextChoices):
        ACTIVE = 'active', _('Active')
        PAUSED = 'paused', _('Paused')
        COMPLETED = 'completed', _('Completed')
        ERROR = 'error', _('Error')

    class Mode(models.TextChoices):
        LONG = 'long', _('Long')
        SHORT = 'short', _('Short')

    class Strategy(models.TextChoices):
        MANUAL = 'manual', _('Manual')
        INDICATOR = 'indicator', _('Indicator-Based')

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='dca_bots')
    exchange_connection = models.ForeignKey(ExchangeConnection, on_delete=models.PROTECT, related_name='bots')
    name = models.CharField(max_length=100, default="My DCA Bot")
    pair = models.CharField(max_length=20, help_text="Trading pair, e.g., BTC/USDT")
    
    # Base order parameters
    base_order_size = models.DecimalField(
        max_digits=20, 
        decimal_places=8,
        validators=[MinValueValidator(0)]
    )
    
    # Safety order parameters
    max_safety_orders = models.PositiveIntegerField(
        default=5,
        help_text="Maximum number of safety orders to place"
    )
    safety_order_step_percentage = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        default=1.0,
        help_text="Percentage price drop between safety orders"
    )
    safety_order_volume_scale = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        default=1.5,
        help_text="Multiplier for each subsequent safety order size"
    )
    
    # Take profit parameters
    take_profit_percentage = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        validators=[MinValueValidator(0.1)],
        help_text="Profit percentage to close the deal"
    )
    
    # Bot state
    status = models.CharField(
        max_length=10, 
        choices=Status.choices, 
        default=Status.ACTIVE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Advanced parameters
    mode = models.CharField(
        max_length=10, 
        choices=Mode.choices, 
        default=Mode.LONG
    )
    strategy = models.CharField(
        max_length=10, 
        choices=Strategy.choices, 
        default=Strategy.MANUAL
    )
    start_condition = models.JSONField(
        null=True, 
        blank=True,
        help_text="Condition to start a new deal (e.g., RSI value)"
    )

    class Meta:
        verbose_name = _("DCA Bot")
        verbose_name_plural = _("DCA Bots")

    def __str__(self):
        return f"{self.name} ({self.pair})"

class DcaDeal(models.Model):
    """Tracks an active deal created by a DCA bot"""
    class Status(models.TextChoices):
        ACTIVE = 'active', _('Active')
        COMPLETED = 'completed', _('Completed')
        PANIC_SOLD = 'panic_sold', _('Panic Sold')
        CANCELLED = 'cancelled', _('Cancelled')
        ERROR = 'error', _('Error')

    bot = models.ForeignKey(DcaBot, on_delete=models.CASCADE, related_name='deals')
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)
    
    # Order details
    base_order_price = models.DecimalField(max_digits=20, decimal_places=8, null=True)
    base_order_volume = models.DecimalField(max_digits=20, decimal_places=8, null=True)
    
    # Safety order tracking
    safety_orders_placed = models.PositiveIntegerField(default=0)
    safety_orders_executed = models.PositiveIntegerField(default=0)
    
    # Deal metrics
    current_average_price = models.DecimalField(max_digits=20, decimal_places=8, null=True)
    total_volume_traded = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    total_cost = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    
    # Profit tracking
    take_profit_price = models.DecimalField(max_digits=20, decimal_places=8, null=True)
    profit_usd = models.DecimalField(max_digits=20, decimal_places=8, null=True)
    profit_percentage = models.DecimalField(max_digits=10, decimal_places=4, null=True)
    
    # Timestamps
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("DCA Deal")
        verbose_name_plural = _("DCA Deals")
        ordering = ['-start_time']

    def __str__(self):
        return f"Deal #{self.id} for {self.bot}"

class DcaDealOrder(models.Model):
    """Stores individual orders within a deal"""
    class OrderType(models.TextChoices):
        BASE = 'base', _('Base Order')
        SAFETY = 'safety', _('Safety Order')
        TAKE_PROFIT = 'take_profit', _('Take Profit')
        STOP_LOSS = 'stop_loss', _('Stop Loss')

    class OrderStatus(models.TextChoices):
        OPEN = 'open', _('Open')
        FILLED = 'filled', _('Filled')
        PARTIALLY_FILLED = 'partial', _('Partially Filled')
        CANCELLED = 'cancelled', _('Cancelled')
        REJECTED = 'rejected', _('Rejected')
        EXPIRED = 'expired', _('Expired')

    deal = models.ForeignKey(DcaDeal, on_delete=models.CASCADE, related_name='orders')
    order_type = models.CharField(max_length=12, choices=OrderType.choices)
    
    # Exchange order details
    exchange_order_id = models.CharField(max_length=100, null=True, blank=True)
    price = models.DecimalField(max_digits=20, decimal_places=8, null=True)
    amount = models.DecimalField(max_digits=20, decimal_places=8)
    cost = models.DecimalField(max_digits=20, decimal_places=8, null=True)
    
    # Status tracking
    status = models.CharField(max_length=12, choices=OrderStatus.choices, default=OrderStatus.OPEN)
    filled_amount = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    filled_price = models.DecimalField(max_digits=20, decimal_places=8, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("DCA Deal Order")
        verbose_name_plural = _("DCA Deal Orders")
        ordering = ['created_at']

    def __str__(self):
        return f"{self.get_order_type_display()} for Deal #{self.deal.id}"
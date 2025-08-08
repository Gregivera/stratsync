# tradingbot/views.py
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from .authentication import SupabaseAuthentication
from .models import ExchangeConnection, DcaBot, DcaDeal, DcaDealOrder
from .serializers import (
    ExchangeConnectionSerializer,
    DcaBotSerializer,
    DcaDealSerializer,
    DcaDealOrderSerializer,
)
import logging

logger = logging.getLogger(__name__)

class BaseViewSet(viewsets.ModelViewSet):
    authentication_classes = [SupabaseAuthentication]
    permission_classes = [IsAuthenticated]

class ExchangeConnectionViewSet(BaseViewSet):
    serializer_class = ExchangeConnectionSerializer
    queryset = ExchangeConnection.objects.none()  # Add this line
    
    def get_queryset(self):
        return ExchangeConnection.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class DcaBotViewSet(BaseViewSet):
    serializer_class = DcaBotSerializer
    queryset = DcaBot.objects.none()  # Add this line
    
    def get_queryset(self):
        return DcaBot.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        # Get exchange connection
        exchange_conn = serializer.validated_data.get('exchange_connection')
        
        # Verify user owns the exchange connection
        if exchange_conn.user != self.request.user:
            raise PermissionDenied("You don't own this exchange connection")
        
        # Create and save the bot
        bot = serializer.save(user=self.request.user)
        
        # Initialize first deal (optional)
        self.create_initial_deal(bot)
        
        # Log creation
        logger.info(f"Created DCA Bot #{bot.id} for user {self.request.user.supabase_uuid}")

    def create_initial_deal(self, bot):
        """Create the first deal when bot is created"""
        deal = DcaDeal.objects.create(
            bot=bot,
            status=DcaDeal.Status.ACTIVE
        )
        logger.info(f"Created initial deal #{deal.id} for bot #{bot.id}")
        return deal

class DcaDealViewSet(BaseViewSet):
    serializer_class = DcaDealSerializer
    queryset = DcaDeal.objects.none()  # Add this line
    
    def get_queryset(self):
        return DcaDeal.objects.filter(bot__user=self.request.user)

    def perform_create(self, serializer):
        bot = serializer.validated_data.get('bot')
        if bot.user != self.request.user:
            raise PermissionDenied("You do not own this bot.")
        serializer.save()

class DcaDealOrderViewSet(BaseViewSet):
    serializer_class = DcaDealOrderSerializer
    queryset = DcaDealOrder.objects.none()  # Add this line
    
    def get_queryset(self):
        return DcaDealOrder.objects.filter(deal__bot__user=self.request.user)

    def perform_create(self, serializer):
        deal = serializer.validated_data.get('deal')
        if deal.bot.user != self.request.user:
            raise PermissionDenied("You do not own this deal.")
        serializer.save()